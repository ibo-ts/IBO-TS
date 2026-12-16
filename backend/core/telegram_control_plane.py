from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Unified Telegram Automation Control Plane (Stage A).

Provides centralized governance, job inventory, kill-switch enforcement,
secret-redacted audit logging, and staged approval queuing without
touching the core scanner, analyzer, or trading engines.
"""
logger = logging.getLogger(__name__)

import json
import re
from typing import Any, Dict, List, Optional

from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.models import (
    TelegramApprovalItem,
    TelegramAuditEvent,
    TelegramAutomationJob,
    TelegramEmergencyState,
    get_utc_now,
)

VALID_JOB_STATUSES = {"enabled", "paused", "disabled", "failed"}
VALID_APPROVAL_DECISIONS = {"approved", "rejected", "suppressed"}

# Redact tokens, secrets, Bearer headers, and auth codes from logs/audit
_SECRET_PATTERNS = [
    (re.compile(r"(?:bot)?\d{6,12}:[A-Za-z0-9_-]{20,}\b"), "[REDACTED_BOT_TOKEN]"),
    (re.compile(r"(?i)(bearer\s+)[A-Za-z0-9._\-+/=]{8,}"), r"\1[REDACTED_TOKEN]"),
    (re.compile(r"(?i)((?:api_secret|api_key|secret|token|password|otp|code)\s*[=:]\s*)([^\s,;\"']+)"), r"\1[REDACTED]"),
    (re.compile(r"(api_secret=)[^&\s]+", re.IGNORECASE), r"\1[REDACTED]"),
]

DEFAULT_CONTROL_JOBS: List[Dict[str, Any]] = [
    {
        "job_key": "telegram_signal_notifier",
        "owner_agent": "telegram-control",
        "purpose": "Existing read-only signal broadcaster (detected_signals.json -> channel & subscribers)",
        "trigger_type": "schedule",
        "schedule_or_event": "poll:15s",
        "permission_scope": "bot_api:sendMessage_readonly_journal",
        "rate_limit_per_min": 20,
        "concurrency_limit": 1,
        "timeout_sec": 30,
        "status": "enabled",
    },
    {
        "job_key": "super_agent_system",
        "owner_agent": "manager_main",
        "purpose": "Unified Super-Agent system: debug/security/analytics/ui/affiliate/planner loops with Telegram reporting (real send only when configured).",
        "trigger_type": "schedule",
        "schedule_or_event": "interval:60s_supervisor+hourly_reports",
        "permission_scope": "read_only_plus_admin_notify",
        "rate_limit_per_min": 4,
        "concurrency_limit": 1,
        "timeout_sec": 120,
        "status": "enabled",
    },
    {
        "job_key": "subscription_expiry_notifier",
        "owner_agent": "backend-engineer",
        "purpose": "Subscription renewal & expiry reminder notifications",
        "trigger_type": "schedule",
        "schedule_or_event": "interval:3600s",
        "permission_scope": "bot_api:subscriber_notify",
        "rate_limit_per_min": 10,
        "concurrency_limit": 1,
        "timeout_sec": 30,
        "status": "enabled",
    },
    {
        "job_key": "p001_event_editorial_pipeline",
        "owner_agent": "telegram-control",
        "purpose": "Event-driven content drafting, SEO/AEO/GEO check, and approval queue (disabled by default)",
        "trigger_type": "event",
        "schedule_or_event": "verified_market_or_platform_event",
        "permission_scope": "draft_and_queue_only",
        "rate_limit_per_min": 5,
        "concurrency_limit": 1,
        "timeout_sec": 45,
        "status": "disabled",
    },
    {
        "job_key": "p001_pnl_trigger_monitor",
        "owner_agent": "telegram-control",
        "purpose": "Verified PNL threshold announcement monitor (disabled pending formula & test channel sign-off)",
        "trigger_type": "event",
        "schedule_or_event": "verified_pnl_threshold",
        "permission_scope": "draft_and_queue_only",
        "rate_limit_per_min": 2,
        "concurrency_limit": 1,
        "timeout_sec": 30,
        "status": "disabled",
    },
]


def redact_secrets(value: Any) -> str:
    """Return a clean string with bot tokens, API secrets, OTPs, and auth headers redacted."""
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        try:
            raw = json.dumps(value, ensure_ascii=False, default=str)
        except Exception as exc:
            logger.debug("suppressed exception in telegram_control_plane.py: %s", exc)
            raw = str(value)
    else:
        raw = str(value)
    out = raw
    for pat, repl in _SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out[:2000]


async def record_audit_event(
    db: AsyncSession,
    actor: str,
    action: str,
    resource: str,
    decision: str,
    details: Any = None,
) -> TelegramAuditEvent:
    """Append an immutable, secret-redacted audit entry."""
    ev = TelegramAuditEvent(
        actor=str(actor)[:80],
        action=str(action)[:80],
        resource=str(resource)[:120],
        decision=str(decision)[:32],
        details_redacted=redact_secrets(details),
    )
    db.add(ev)
    await db.flush()
    return ev


async def get_emergency_state(db: AsyncSession) -> TelegramEmergencyState:
    """Fetch singleton emergency kill-switch row, initializing safely to halted on first access."""
    state = (await db.execute(select(TelegramEmergencyState).where(TelegramEmergencyState.id == 1))).scalar_one_or_none()
    if state is None:
        state = TelegramEmergencyState(
            id=1,
            outbound_halted=True,
            reason="Stage A safety default: outbound halted until explicitly enabled",
            updated_by="system",
        )
        db.add(state)
        await db.flush()
    return state


async def set_emergency_halt(db: AsyncSession, halted: bool, reason: str, actor: str) -> TelegramEmergencyState:
    """Toggle global kill switch and record audit event without erasing credentials or logs."""
    state = await get_emergency_state(db)
    state.outbound_halted = bool(halted)
    state.reason = redact_secrets(reason or ("Emergency halt activated" if halted else "Emergency halt cleared"))[:255]
    state.updated_by = str(actor)[:80]
    state.updated_at = get_utc_now()
    await record_audit_event(
        db,
        actor=actor,
        action="emergency_halt" if halted else "emergency_resume",
        resource="telegram_emergency_state",
        decision="halt" if halted else "resume",
        details={"outbound_halted": halted, "reason": state.reason},
    )
    await db.commit()
    return state


async def seed_default_jobs(db: AsyncSession) -> None:
    """Ensure baseline Telegram & Super-Agent job inventory exists without overwriting operator states."""
    await get_emergency_state(db)
    for spec in DEFAULT_CONTROL_JOBS:
        existing = (
            await db.execute(select(TelegramAutomationJob).where(TelegramAutomationJob.job_key == spec["job_key"]))
        ).scalar_one_or_none()
        if existing is None:
            db.add(TelegramAutomationJob(**spec))
    await db.commit()


async def list_jobs(db: AsyncSession) -> List[TelegramAutomationJob]:
    """Return full inventory of controlled Telegram jobs."""
    await seed_default_jobs(db)
    rows = (await db.execute(select(TelegramAutomationJob).order_by(TelegramAutomationJob.job_key))).scalars().all()
    return list(rows)


async def update_job_status(db: AsyncSession, job_key: str, new_status: str, actor: str) -> Optional[TelegramAutomationJob]:
    """Pause, resume (enable), or disable an inventoried job with audit trail."""
    norm = new_status.strip().lower()
    if norm not in VALID_JOB_STATUSES:
        raise ValueError(f"Unsupported job status: {new_status}")
    job = (
        await db.execute(select(TelegramAutomationJob).where(TelegramAutomationJob.job_key == job_key))
    ).scalar_one_or_none()
    if job is None:
        return None
    old_status = job.status
    job.status = norm
    job.updated_at = get_utc_now()
    await record_audit_event(
        db,
        actor=actor,
        action="job_status_change",
        resource=job_key,
        decision="allow",
        details={"from": old_status, "to": norm},
    )
    await db.commit()
    return job


async def create_approval_draft(
    db: AsyncSession,
    *,
    event_type: str,
    source_ref: str,
    title: str,
    content_body: str,
    language: str = "fa",
    utm_url: Optional[str] = None,
    seo_score: Optional[Dict[str, Any]] = None,
    target_surface: str = "test_channel",
    actor: str = "telegram-super-agent",
) -> TelegramApprovalItem:
    """Queue a deduplicated draft item; raises ValueError on duplicate source_ref."""
    dup = (
        await db.execute(select(TelegramApprovalItem).where(TelegramApprovalItem.source_ref == source_ref))
    ).scalar_one_or_none()
    if dup is not None:
        raise ValueError(f"Duplicate event source_ref suppressed: {source_ref}")

    item = TelegramApprovalItem(
        event_type=event_type[:64],
        source_ref=source_ref[:160],
        title=redact_secrets(title)[:200],
        content_body=redact_secrets(content_body),
        language="en" if language == "en" else "fa",
        utm_url=utm_url[:512] if utm_url else None,
        seo_score_json=json.dumps(seo_score, ensure_ascii=False) if seo_score else None,
        target_surface=target_surface[:64],
        approval_status="pending",
    )
    db.add(item)
    await db.flush()
    await record_audit_event(
        db,
        actor=actor,
        action="draft_queued",
        resource=f"approval:{item.id}",
        decision="info",
        details={"event_type": item.event_type, "source_ref": item.source_ref, "target_surface": item.target_surface},
    )
    await db.commit()
    return item


async def decide_approval_draft(
    db: AsyncSession,
    draft_id: int,
    decision: str,
    actor: str,
    note: Optional[str] = None,
) -> Optional[TelegramApprovalItem]:
    """Approve, reject, or suppress a queued draft; blocks 'approved' if emergency halt is active."""
    norm = decision.strip().lower()
    if norm not in VALID_APPROVAL_DECISIONS:
        raise ValueError(f"Invalid decision: {decision}")

    item = (await db.execute(select(TelegramApprovalItem).where(TelegramApprovalItem.id == draft_id))).scalar_one_or_none()
    if item is None:
        return None

    if norm == "approved":
        emerg = await get_emergency_state(db)
        if emerg.outbound_halted:
            await record_audit_event(
                db,
                actor=actor,
                action="draft_approve_blocked",
                resource=f"approval:{draft_id}",
                decision="deny",
                details={"reason": emerg.reason},
            )
            await db.commit()
            raise PermissionError(f"Outbound Telegram publishing is halted by kill switch: {emerg.reason}")
        item.approved_at = get_utc_now()

    item.approval_status = norm
    item.reviewer_id = str(actor)[:64]
    item.decision_note = redact_secrets(note)[:500] if note else None
    await record_audit_event(
        db,
        actor=actor,
        action="draft_decision",
        resource=f"approval:{draft_id}",
        decision="allow" if norm == "approved" else "deny",
        details={"status": norm, "note": item.decision_note},
    )
    await db.commit()
    return item


async def list_recent_audit(db: AsyncSession, limit: int = 50) -> List[TelegramAuditEvent]:
    """Return latest secret-redacted audit entries."""
    rows = (
        await db.execute(select(TelegramAuditEvent).order_by(desc(TelegramAuditEvent.id)).limit(max(1, min(200, limit))))
    ).scalars().all()
    return list(rows)

