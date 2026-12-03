from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Official Telegram Bot API Transport Adapter & Rate-Limit Circuit Breaker (Stage B).

Strictly Bot API only (no TDLib user login, no member scraping, no bulk DM,
and zero rate-limit/anti-spam evasion). Fails closed unless:
- TELEGRAM_AUTOMATION_ENABLED is true (or explicitly overridden in mock tests)
- Global emergency halt is False
- Draft approval_status is 'approved'
- Target surface is authorized and body contains zero leaked secrets
On HTTP 429 or platform restriction, pauses the job and trips halt without retrying.
"""
logger = logging.getLogger(__name__)

import os
from typing import Any, Dict, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.telegram_control_plane import (
    get_emergency_state,
    record_audit_event,
    redact_secrets,
    seed_default_jobs,
    set_emergency_halt,
    update_job_status,
)
from core.vault.models import TelegramApprovalItem


def _resolve_target_chat_id(target_surface: str) -> str:
    if target_surface == "test_channel":
        return os.getenv("TELEGRAM_TEST_CHANNEL_ID", "").strip()
    if target_surface == "public_channel":
        return os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
    return ""


async def check_delivery_preconditions(
    db: AsyncSession,
    draft_id: int,
    *,
    enabled_override: Optional[bool] = None,
    target_chat_override: Optional[str] = None,
) -> tuple[TelegramApprovalItem, str]:
    """Enforce kill switch, env flag, approval state, and surface before any Bot API call."""
    is_enabled = (
        enabled_override
        if enabled_override is not None
        else os.getenv("TELEGRAM_AUTOMATION_ENABLED", "false").strip().lower() in {"1", "true", "yes"}
    )
    if not is_enabled:
        raise PermissionError("TELEGRAM_AUTOMATION_ENABLED is false; outbound dispatch disabled")

    emerg = await get_emergency_state(db)
    if emerg.outbound_halted:
        raise PermissionError(f"Global kill switch halted outbound delivery: {emerg.reason}")

    item = (await db.execute(select(TelegramApprovalItem).where(TelegramApprovalItem.id == draft_id))).scalar_one_or_none()
    if item is None:
        raise LookupError(f"Approval draft {draft_id} not found")
    if item.approval_status != "approved":
        raise PermissionError(f"Draft {draft_id} is '{item.approval_status}', expected 'approved'")

    if redact_secrets(item.content_body) != item.content_body[:2000]:
        raise PermissionError("Draft content contains potential unredacted secret pattern")

    chat_id = (target_chat_override or _resolve_target_chat_id(item.target_surface)).strip()
    if not chat_id:
        raise PermissionError(f"No authorized chat_id configured for surface '{item.target_surface}'")

    return item, chat_id


async def dispatch_approved_draft(
    db: AsyncSession,
    draft_id: int,
    *,
    bot_token: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    enabled_override: Optional[bool] = None,
    target_chat_override: Optional[str] = None,
    job_key: str = "p001_event_editorial_pipeline",
    actor: str = "telegram-super-agent",
) -> Dict[str, Any]:
    """Send an approved draft via official Bot API sendMessage with circuit-breaker safety."""
    item, chat_id = await check_delivery_preconditions(
        db,
        draft_id,
        enabled_override=enabled_override,
        target_chat_override=target_chat_override,
    )

    token = (bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    if not token:
        raise PermissionError("TELEGRAM_BOT_TOKEN is not configured")

    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": item.content_body,
        "disable_web_page_preview": False,
    }

    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        resp = await client.post(url, json=payload)

    try:
        data = resp.json()
    except Exception as exc:
        logger.debug("suppressed exception in telegram_bot_adapter.py: %s", exc)
        data = {"ok": False, "description": resp.text[:300]}

    desc_text = redact_secrets(str(data.get("description") or resp.text[:250]))
    desc_lower = desc_text.lower()

    if resp.status_code == 429 or "retry after" in desc_lower or "too many requests" in desc_lower:
        retry_after = int((data.get("parameters") or {}).get("retry_after") or 60)
        await seed_default_jobs(db)
        await update_job_status(db, job_key, "paused", actor=actor)
        await record_audit_event(
            db,
            actor=actor,
            action="telegram_rate_limited_circuit_break",
            resource=f"draft:{draft_id}",
            decision="halt",
            details={"status_code": resp.status_code, "retry_after": retry_after, "description": desc_text},
        )
        await db.commit()
        return {
            "sent": False,
            "status": "rate_limited_paused",
            "retry_after": retry_after,
            "job_paused": job_key,
        }

    if resp.status_code in {401, 403} or "blocked" in desc_lower or "restricted" in desc_lower:
        await seed_default_jobs(db)
        await update_job_status(db, job_key, "paused", actor=actor)
        await set_emergency_halt(
            db,
            True,
            f"Auto-halt on Telegram error ({resp.status_code}): {desc_text[:120]}",
            actor=actor,
        )
        return {
            "sent": False,
            "status": "restriction_halted",
            "status_code": resp.status_code,
            "emergency_halted": True,
        }

    if resp.status_code == 200 and data.get("ok") is True:
        msg_id = str((data.get("result") or {}).get("message_id") or "")
        item.approval_status = "published"
        item.published_message_id = msg_id[:64]
        await record_audit_event(
            db,
            actor=actor,
            action="telegram_send_ok",
            resource=f"draft:{draft_id}",
            decision="allow",
            details={"surface": item.target_surface, "message_id": msg_id},
        )
        await db.commit()
        return {"sent": True, "status": "published", "message_id": msg_id}

    await record_audit_event(
        db,
        actor=actor,
        action="telegram_send_failed",
        resource=f"draft:{draft_id}",
        decision="deny",
        details={"status_code": resp.status_code, "description": desc_text},
    )
    await db.commit()
    return {"sent": False, "status": "failed", "status_code": resp.status_code, "error": desc_text}
