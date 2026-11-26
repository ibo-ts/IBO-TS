# -*- coding: utf-8 -*-
"""Event-Driven Editorial Engine, UTM Builder & SEO/AEO/GEO Quality Pipeline (Stage B).

Implements P001 Sections 7, 9, and 10:
- Rejects duplicate, unverified, stale, non-material, or non-opted-in events.
- Enforces per-event-class cooldowns to avoid notification storms.
- Builds valid, PII/secret-free UTM campaign URLs for ibo-ts.com and ibo-ts.ir.
- Audits content for readability, Persian/English quality, non-spammy hashtags,
  absence of keyword stuffing, zero misleading profit guarantees, and zero PII leaks.
- Queues compliant drafts into Stage A's TelegramApprovalItem queue (never sends live).
"""
from __future__ import annotations

import re
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional
from urllib.parse import urlencode, urlparse

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.ga_measurement_protocol import resolve_domain_key
from core.telegram_control_plane import create_approval_draft, record_audit_event, redact_secrets
from core.vault.models import TelegramApprovalItem, get_utc_now

ALLOWED_EVENT_TYPES = {
    "market_news",
    "platform_release",
    "educational_notice",
    "verified_pnl",
    "campaign_milestone",
}

ALLOWED_SURFACES = {"test_channel", "public_channel", "public_web_aeo_geo", "vip_subscriber"}

_UTM_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{1,63}$")
_HASHTAG_RE = re.compile(r"^#[\w\u0600-\u06FF\u200c]{2,40}$")
_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?98|0098|0)?9\d{9}\b|\+\d{8,15}")

_MISLEADING_CLAIMS = [
    "guaranteed profit",
    "risk-free",
    "risk free",
    "100% win",
    "never loses",
    "سود تضمینی",
    "تضمینی",
    "بدون ریسک",
    "سود قطعی",
    "صددرصد سود",
]


@dataclass(frozen=True)
class VerifiedEventInput:
    """Authoritative input payload representing a candidate editorial/campaign event."""

    event_type: str
    event_id: str
    source_name: str
    occurred_at: datetime
    verified: bool = False
    material: bool = True
    language: str = "fa"
    target_surface: str = "test_channel"
    recipient_opted_in: bool = True
    domain: str = "ir"
    landing_path: str = "/"
    source_url: Optional[str] = None
    hashtags: List[str] = field(default_factory=list)
    summary_facts: Dict[str, Any] = field(default_factory=dict)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def _contains_pii_or_secret(text: str) -> List[str]:
    issues: List[str] = []
    if not text:
        return issues
    for i in range(0, len(text), 1800):
        chunk = text[i : i + 1800]
        if redact_secrets(chunk) != chunk:
            issues.append("secret_or_token_detected")
            break
    if _EMAIL_RE.search(text):
        issues.append("email_pii_detected")
    if _PHONE_RE.search(text):
        issues.append("phone_number_pii_detected")
    return issues


def build_campaign_url(
    domain: str = "com",
    path: str = "/",
    *,
    source: str = "telegram",
    medium: str = "channel",
    campaign: str,
    content: str = "post",
    term: Optional[str] = None,
) -> str:
    """Construct a clean, validated UTM URL targeting ibo-ts.com or ibo-ts.ir."""
    d_key = resolve_domain_key(domain)
    base_url = "https://ibo-ts.ir" if d_key == "ir" else "https://ibo-ts.com"

    clean_path = (path or "/").strip()
    if not clean_path.startswith("/") or "?" in clean_path or "#" in clean_path or "://" in clean_path:
        raise ValueError("Invalid landing path; must be a relative path without query or fragment")

    for label, val in (("utm_source", source), ("utm_medium", medium), ("utm_campaign", campaign), ("utm_content", content)):
        norm = (val or "").strip().lower()
        if not _UTM_SLUG_RE.match(norm):
            raise ValueError(f"Invalid {label} identifier: must match [a-z0-9_-] (2-64 chars)")
        if _contains_pii_or_secret(norm):
            raise ValueError(f"Unsafe PII or secret pattern in {label}")

    params: Dict[str, str] = {
        "utm_source": source.strip().lower(),
        "utm_medium": medium.strip().lower(),
        "utm_campaign": campaign.strip().lower(),
        "utm_content": content.strip().lower(),
    }
    if term:
        t_norm = term.strip().lower()
        if not _UTM_SLUG_RE.match(t_norm) or _contains_pii_or_secret(t_norm):
            raise ValueError("Invalid utm_term identifier")
        params["utm_term"] = t_norm

    return f"{base_url}{clean_path}?{urlencode(params)}"


def evaluate_content_quality(
    *,
    title: str,
    body: str,
    language: str = "fa",
    hashtags: Optional[List[str]] = None,
    destination_url: Optional[str] = None,
    surface: str = "public_channel",
) -> Dict[str, Any]:
    """Audit public or channel content for SEO/AEO/GEO clarity, compliance, and anti-spam rules."""
    blocking: List[str] = []
    warnings: List[str] = []
    score = 100

    title_s = (title or "").strip()
    body_s = (body or "").strip()
    combined = f"{title_s}\n{body_s}"

    if len(title_s) < 6:
        blocking.append("title_too_short")
        score -= 20
    if len(body_s) < 25:
        blocking.append("body_too_short")
        score -= 25

    pii_hits = _contains_pii_or_secret(combined)
    if pii_hits:
        blocking.extend(pii_hits)
        score -= 40

    lowered = combined.lower()
    if any(phrase in lowered for phrase in _MISLEADING_CLAIMS):
        blocking.append("misleading_guarantee_or_risk_free_claim")
        score -= 35

    # Keyword stuffing / repetitive token check (words length >= 4)
    tokens = [w.lower() for w in re.findall(r"[\w\u0600-\u06FF]{4,}", body_s)]
    if tokens:
        most_common_word, count = Counter(tokens).most_common(1)[0]
        if count >= 6 or (len(tokens) >= 12 and (count / len(tokens)) > 0.25):
            blocking.append(f"keyword_stuffing_detected:{most_common_word}")
            score -= 25

    # Hashtag hygiene only for public discoverability surfaces (not forced on private/VIP alerts)
    tags = [t.strip() for t in (hashtags or []) if t and t.strip()]
    if surface in {"public_channel", "test_channel", "public_web_aeo_geo"}:
        if len(tags) > 5:
            blocking.append("excessive_hashtags_spam")
            score -= 20
        elif len(tags) == 0 and surface == "public_channel":
            warnings.append("no_discovery_hashtags_provided")
            score -= 5
        for tag in tags:
            if not _HASHTAG_RE.match(tag):
                blocking.append(f"invalid_hashtag_format:{tag[:24]}")
                score -= 10
        if len(set(t.lower() for t in tags)) != len(tags):
            blocking.append("duplicate_hashtags")
            score -= 10
    elif tags:
        warnings.append("hashtags_omitted_for_non_public_surface")

    # Canonical UTM URL check
    if destination_url:
        parsed = urlparse(destination_url)
        if parsed.scheme != "https" or parsed.netloc not in {"ibo-ts.com", "ibo-ts.ir"}:
            blocking.append("unapproved_destination_domain")
            score -= 25
        elif "utm_campaign=" not in parsed.query or "utm_source=" not in parsed.query:
            blocking.append("missing_required_utm_parameters")
            score -= 15
        if _contains_pii_or_secret(destination_url):
            blocking.append("pii_or_secret_in_url")
            score -= 40

    if language == "fa" and not re.search(r"[\u0600-\u06FF]", body_s):
        warnings.append("persian_language_expected_no_persian_script")
        score -= 10

    score = max(0, min(100, score))
    return {
        "passed": len(blocking) == 0,
        "score": score,
        "surface": surface,
        "blocking_issues": blocking,
        "warnings": warnings,
        "discoverability_note": (
            "Public web pages use Schema.org/SEO; private Telegram chats are non-indexable by Google."
        ),
    }


def draft_event_message(ev: VerifiedEventInput, utm_url: str) -> tuple[str, str]:
    """Render structured Persian-first or English content strictly from verified event facts."""
    facts = ev.summary_facts or {}
    headline = str(facts.get("headline") or "").strip()
    detail = str(facts.get("detail") or "").strip()
    metric_note = str(facts.get("disclosure") or "").strip()
    tags_line = " ".join(ev.hashtags[:5]).strip()

    if ev.language == "en":
        title = headline or f"IBO-TS {ev.event_type.replace('_', ' ').title()}"
        lines = [
            title,
            "",
            detail or f"Verified update from {ev.source_name}.",
        ]
        if metric_note:
            lines.extend(["", f"Verification: {metric_note}"])
        lines.extend(["", f"Source: {ev.source_name}", f"Details: {utm_url}"])
        if tags_line:
            lines.append(tags_line)
        return title[:200], "\n".join(lines)[:4096]

    title = headline or f"به‌روزرسانی تاییدشده IBO-TS ({ev.event_type})"
    lines = [
        title,
        "",
        detail or f"اطلاعیه مستند و تاییدشده از منبع: {ev.source_name}.",
    ]
    if metric_note:
        lines.extend(["", f"توضیح شفافیت: {metric_note}"])
    lines.extend(["", f"منبع: {ev.source_name}", f"مشاهده جزئیات: {utm_url}"])
    if tags_line:
        lines.append(tags_line)
    return title[:200], "\n".join(lines)[:4096]


async def process_verified_event(
    db: AsyncSession,
    ev: VerifiedEventInput,
    *,
    max_age_minutes: int = 180,
    cooldown_minutes: int = 30,
    actor: str = "telegram-super-agent",
    now: Optional[datetime] = None,
) -> Dict[str, Any]:
    """Validate, deduplicate, score, and queue a verified event for human/council approval."""
    current_utc = _ensure_utc(now or get_utc_now())
    event_type = ev.event_type.strip().lower()
    source_ref = f"{event_type}:{ev.event_id.strip()}"

    async def _reject(reason: str, decision: str = "deny", details: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        await record_audit_event(
            db,
            actor=actor,
            action="event_draft_rejected",
            resource=source_ref[:120],
            decision=decision,
            details={"reason": reason, **(details or {})},
        )
        await db.commit()
        return {"accepted": False, "reason": reason, "source_ref": source_ref}

    if event_type not in ALLOWED_EVENT_TYPES:
        return await _reject("unsupported_event_type")
    if ev.target_surface not in ALLOWED_SURFACES:
        return await _reject("unsupported_target_surface")
    if not ev.verified:
        return await _reject("unverified_event")
    if not ev.material:
        return await _reject("immaterial_event")
    if not ev.recipient_opted_in:
        return await _reject("recipient_not_opted_in")

    occurred_utc = _ensure_utc(ev.occurred_at)
    age_minutes = (current_utc - occurred_utc).total_seconds() / 60.0
    if age_minutes > max_age_minutes or age_minutes < -2:
        return await _reject("stale_or_future_event", details={"age_minutes": round(age_minutes, 2)})

    # Deduplicate by authoritative source_ref
    existing = (
        await db.execute(select(TelegramApprovalItem).where(TelegramApprovalItem.source_ref == source_ref))
    ).scalar_one_or_none()
    if existing is not None:
        return await _reject("duplicate_event", details={"existing_id": existing.id})

    # Per-event-class cooldown check against recent active/pending/approved/published drafts
    if cooldown_minutes > 0:
        recent = (
            await db.execute(
                select(TelegramApprovalItem)
                .where(
                    TelegramApprovalItem.event_type == event_type,
                    TelegramApprovalItem.approval_status.in_(("pending", "approved", "published")),
                )
                .order_by(desc(TelegramApprovalItem.created_at))
                .limit(1)
            )
        ).scalar_one_or_none()
        if recent is not None and recent.created_at is not None:
            recent_dt = _ensure_utc(recent.created_at)
            if current_utc - recent_dt < timedelta(minutes=cooldown_minutes):
                return await _reject("event_class_cooldown_active", details={"recent_draft_id": recent.id})

    campaign_slug = re.sub(r"[^a-z0-9_-]+", "_", f"{event_type}_{ev.event_id}".lower()).strip("_")[:60]
    utm_url = build_campaign_url(
        domain=ev.domain,
        path=ev.landing_path,
        source="telegram",
        medium="channel" if "channel" in ev.target_surface else "bot",
        campaign=campaign_slug or event_type,
        content=ev.language,
    )

    title, body = draft_event_message(ev, utm_url)
    quality = evaluate_content_quality(
        title=title,
        body=body,
        language=ev.language,
        hashtags=ev.hashtags,
        destination_url=utm_url,
        surface=ev.target_surface,
    )
    if not quality["passed"]:
        return await _reject("content_quality_blocked", details={"blocking_issues": quality["blocking_issues"]})

    draft = await create_approval_draft(
        db,
        event_type=event_type,
        source_ref=source_ref,
        title=title,
        content_body=body,
        language=ev.language,
        utm_url=utm_url,
        seo_score=quality,
        target_surface=ev.target_surface,
        actor=actor,
    )
    return {
        "accepted": True,
        "draft_id": draft.id,
        "approval_status": draft.approval_status,
        "source_ref": draft.source_ref,
        "utm_url": draft.utm_url,
        "quality": quality,
    }

