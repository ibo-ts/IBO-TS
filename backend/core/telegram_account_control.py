from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Owner-Controlled Telegram Dual-Surface Governance (Stage C - P001 Sections 3 & 6).

Unifies official Bot API governance and optional owner-authorized TDLib/MTProto
user-session capabilities under strict owner policy and zero secret leakage:
- Bot tokens, api_id/api_hash, phone numbers, login codes, and 2FA passwords are
  NEVER returned to the UI, stored in audit logs, or accepted via HTTP chat routes.
- Interactive TDLib/MTProto session binding runs exclusively via owner terminal CLI.
- Anti-spam invariants (no unsolicited bulk DM, no member scraping, no evasion)
  are permanently locked and cannot be overridden by any configuration update.
"""
logger = logging.getLogger(__name__)

import os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, Optional

import httpx
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.telegram_control_plane import get_emergency_state, record_audit_event, redact_secrets
from core.vault.models import TelegramOwnerControlState, get_utc_now

VALID_SURFACE_MODES = {"bot_only", "dual_bot_and_tdlib"}

IMMUTABLE_SAFETY_GUARDS = {
    "block_unsolicited_bulk_dm": True,
    "block_member_scraping": True,
    "block_rate_limit_evasion": True,
    "block_account_or_proxy_rotation": True,
    "require_terminal_only_otp_2fa": True,
}


async def get_or_init_owner_control_state(db: AsyncSession) -> TelegramOwnerControlState:
    """Fetch singleton owner Telegram policy, initializing safely in bot_only fail-closed mode."""
    row = (
        await db.execute(select(TelegramOwnerControlState).where(TelegramOwnerControlState.id == 1))
    ).scalar_one_or_none()
    if row is None:
        row = TelegramOwnerControlState(
            id=1,
            surface_mode="bot_only",
            allow_channel_broadcast=False,
            allow_vip_invite_links=False,
            allow_tdlib_channel_analytics=False,
            allow_tdlib_market_channel_read=False,
            allow_pnl_trigger=False,
            test_channel_id=os.getenv("TELEGRAM_TEST_CHANNEL_ID", "").strip() or None,
            prod_channel_id=os.getenv("TELEGRAM_CHANNEL_ID", "").strip() or None,
            max_posts_per_day=6,
            updated_by="system",
        )
        db.add(row)
        await db.flush()
    return row


def inspect_env_surface_readiness() -> Dict[str, Any]:
    """Check whether Bot API & TDLib session credentials exist in environment (values never returned)."""
    bot_token_present = bool(os.getenv("TELEGRAM_BOT_TOKEN", "").strip())
    api_id_present = bool(os.getenv("TELEGRAM_API_ID", "").strip())
    api_hash_present = bool(os.getenv("TELEGRAM_API_HASH", "").strip())
    session_path_raw = os.getenv("TELEGRAM_SESSION_FILE", "").strip()
    session_file_exists = bool(session_path_raw and Path(session_path_raw).expanduser().is_file())

    return {
        "bot_api": {
            "token_configured": bot_token_present,
            "bot_username": os.getenv("TELEGRAM_BOT_USERNAME", "").strip() or None,
            "automation_env_enabled": os.getenv("TELEGRAM_AUTOMATION_ENABLED", "false").strip().lower() in {"1", "true", "yes"},
            "test_channel_configured": bool(os.getenv("TELEGRAM_TEST_CHANNEL_ID", "").strip()),
            "prod_channel_configured": bool(os.getenv("TELEGRAM_CHANNEL_ID", "").strip()),
        },
        "tdlib_owner_session": {
            "api_id_configured": api_id_present,
            "api_hash_configured": api_hash_present,
            "session_path_configured": bool(session_path_raw),
            "session_file_present": session_file_exists,
            "ready": api_id_present and api_hash_present and session_file_exists,
            "login_flow": "owner_local_interactive_terminal_only",
            "setup_command": "python tools/deploy/telegram_owner_session_setup.py",
        },
    }


async def get_owner_control_overview(db: AsyncSession) -> Dict[str, Any]:
    """Return owner capability policy, surface readiness, emergency status, and immutable bans."""
    policy = await get_or_init_owner_control_state(db)
    emerg = await get_emergency_state(db)
    readiness = inspect_env_surface_readiness()
    return {
        "surface_mode": policy.surface_mode,
        "permissions": {
            "allow_channel_broadcast": policy.allow_channel_broadcast,
            "allow_vip_invite_links": policy.allow_vip_invite_links,
            "allow_tdlib_channel_analytics": policy.allow_tdlib_channel_analytics,
            "allow_tdlib_market_channel_read": policy.allow_tdlib_market_channel_read,
            "allow_pnl_trigger": policy.allow_pnl_trigger,
        },
        "targets": {
            "test_channel_id": policy.test_channel_id or "",
            "prod_channel_id": policy.prod_channel_id or "",
            "max_posts_per_day": policy.max_posts_per_day,
        },
        "emergency_halted": emerg.outbound_halted,
        "emergency_reason": emerg.reason,
        "readiness": readiness,
        "immutable_safety_guards": dict(IMMUTABLE_SAFETY_GUARDS),
        "updated_by": policy.updated_by,
    }


async def update_owner_control_policy(
    db: AsyncSession,
    *,
    actor: str,
    surface_mode: Optional[str] = None,
    allow_channel_broadcast: Optional[bool] = None,
    allow_vip_invite_links: Optional[bool] = None,
    allow_tdlib_channel_analytics: Optional[bool] = None,
    allow_tdlib_market_channel_read: Optional[bool] = None,
    allow_pnl_trigger: Optional[bool] = None,
    test_channel_id: Optional[str] = None,
    prod_channel_id: Optional[str] = None,
    max_posts_per_day: Optional[int] = None,
) -> TelegramOwnerControlState:
    """Update owner-approved Telegram permissions while keeping immutable anti-spam bans locked."""
    policy = await get_or_init_owner_control_state(db)
    if surface_mode is not None:
        norm_mode = surface_mode.strip().lower()
        if norm_mode not in VALID_SURFACE_MODES:
            raise ValueError(f"Unsupported surface_mode: {surface_mode}")
        policy.surface_mode = norm_mode

    if allow_channel_broadcast is not None:
        policy.allow_channel_broadcast = bool(allow_channel_broadcast)
    if allow_vip_invite_links is not None:
        policy.allow_vip_invite_links = bool(allow_vip_invite_links)
    if allow_tdlib_channel_analytics is not None:
        policy.allow_tdlib_channel_analytics = bool(allow_tdlib_channel_analytics)
    if allow_tdlib_market_channel_read is not None:
        policy.allow_tdlib_market_channel_read = bool(allow_tdlib_market_channel_read)
    if allow_pnl_trigger is not None:
        policy.allow_pnl_trigger = bool(allow_pnl_trigger)
    if test_channel_id is not None:
        policy.test_channel_id = redact_secrets(test_channel_id.strip())[:64] or None
    if prod_channel_id is not None:
        policy.prod_channel_id = redact_secrets(prod_channel_id.strip())[:64] or None
    if max_posts_per_day is not None:
        policy.max_posts_per_day = max(1, min(50, int(max_posts_per_day)))

    policy.updated_by = str(actor)[:80]
    policy.updated_at = get_utc_now()
    await record_audit_event(
        db,
        actor=actor,
        action="owner_telegram_policy_updated",
        resource="telegram_owner_control_state",
        decision="allow",
        details={
            "surface_mode": policy.surface_mode,
            "allow_channel_broadcast": policy.allow_channel_broadcast,
            "allow_vip_invite_links": policy.allow_vip_invite_links,
            "allow_tdlib_channel_analytics": policy.allow_tdlib_channel_analytics,
            "max_posts_per_day": policy.max_posts_per_day,
        },
    )
    await db.commit()
    return policy


async def create_vip_invite_link(
    db: AsyncSession,
    *,
    name: str,
    member_limit: int = 1,
    expire_minutes: int = 60,
    surface: str = "test_channel",
    bot_token: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
    actor: str = "admin",
) -> Dict[str, Any]:
    """Create a bounded VIP invite link via official Bot API createChatInviteLink."""
    policy = await get_or_init_owner_control_state(db)
    emerg = await get_emergency_state(db)
    if emerg.outbound_halted:
        raise PermissionError(f"Global kill switch halted invite creation: {emerg.reason}")
    if not policy.allow_vip_invite_links:
        raise PermissionError("Owner policy has allow_vip_invite_links disabled")

    chat_id = (
        (policy.prod_channel_id or os.getenv("TELEGRAM_CHANNEL_ID", "").strip())
        if surface == "public_channel"
        else (policy.test_channel_id or os.getenv("TELEGRAM_TEST_CHANNEL_ID", "").strip())
    ) or ""
    if not chat_id:
        raise PermissionError(f"No channel_id configured for surface '{surface}'")

    token = (bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    if not token:
        raise PermissionError("TELEGRAM_BOT_TOKEN is not configured")

    expire_ts = int((datetime.now(timezone.utc) + timedelta(minutes=max(5, min(43200, expire_minutes)))).timestamp())
    payload = {
        "chat_id": chat_id,
        "name": redact_secrets(name)[:32],
        "member_limit": max(1, min(100, int(member_limit))),
        "expire_date": expire_ts,
        "creates_join_request": False,
    }
    url = f"https://api.telegram.org/bot{token}/createChatInviteLink"
    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        resp = await client.post(url, json=payload)

    try:
        data = resp.json()
    except Exception as exc:
        logger.debug("suppressed exception in telegram_account_control.py: %s", exc)
        data = {"ok": False, "description": resp.text[:250]}

    if resp.status_code == 200 and data.get("ok") is True:
        invite_url = str((data.get("result") or {}).get("invite_link") or "")
        await record_audit_event(
            db,
            actor=actor,
            action="vip_invite_link_created",
            resource=surface,
            decision="allow",
            details={"member_limit": payload["member_limit"], "name": payload["name"]},
        )
        await db.commit()
        return {"created": True, "invite_link": invite_url, "member_limit": payload["member_limit"], "surface": surface}

    err_desc = redact_secrets(str(data.get("description") or resp.text[:200]))
    await record_audit_event(
        db,
        actor=actor,
        action="vip_invite_link_failed",
        resource=surface,
        decision="deny",
        details={"status_code": resp.status_code, "error": err_desc},
    )
    await db.commit()
    return {"created": False, "status_code": resp.status_code, "error": err_desc}


async def fetch_live_bot_channel_info(
    db: AsyncSession,
    *,
    surface: str = "public_channel",
    bot_token: Optional[str] = None,
    transport: Optional[httpx.AsyncBaseTransport] = None,
) -> Dict[str, Any]:
    """Inspect real channel metadata, member count, and bot admin rights via official Bot API."""
    policy = await get_or_init_owner_control_state(db)
    chat_id = (
        (policy.prod_channel_id or os.getenv("TELEGRAM_CHANNEL_ID", "").strip())
        if surface == "public_channel"
        else (policy.test_channel_id or os.getenv("TELEGRAM_TEST_CHANNEL_ID", "").strip())
    ) or ""
    token = (bot_token if bot_token is not None else os.getenv("TELEGRAM_BOT_TOKEN", "")).strip()
    if not token or not chat_id:
        return {
            "configured": False,
            "surface": surface,
            "chat_id": chat_id or None,
            "error": "Missing TELEGRAM_BOT_TOKEN or target channel_id",
        }

    async with httpx.AsyncClient(transport=transport, timeout=10.0) as client:
        me_resp = await client.get(f"https://api.telegram.org/bot{token}/getMe")
        ch_resp = await client.get(f"https://api.telegram.org/bot{token}/getChat", params={"chat_id": chat_id})
        mc_resp = await client.get(f"https://api.telegram.org/bot{token}/getChatMemberCount", params={"chat_id": chat_id})

        me_data = me_resp.json() if me_resp.status_code == 200 else {}
        bot_id = (me_data.get("result") or {}).get("id")
        bot_username = (me_data.get("result") or {}).get("username")
        cm_data: Dict[str, Any] = {}
        if bot_id:
            cm_resp = await client.get(
                f"https://api.telegram.org/bot{token}/getChatMember",
                params={"chat_id": chat_id, "user_id": bot_id},
            )
            cm_data = cm_resp.json() if cm_resp.status_code == 200 else {}

    ch_data = ch_resp.json() if ch_resp.headers.get("content-type", "").startswith("application/json") else {}
    mc_data = mc_resp.json() if mc_resp.headers.get("content-type", "").startswith("application/json") else {}
    ch_res = ch_data.get("result") or {}
    cm_res = cm_data.get("result") or {}

    return {
        "configured": True,
        "surface": surface,
        "chat_id": chat_id,
        "ok": bool(ch_data.get("ok")),
        "title": ch_res.get("title"),
        "type": ch_res.get("type"),
        "username": ch_res.get("username"),
        "member_count": mc_data.get("result") if mc_data.get("ok") else None,
        "bot_username": bot_username,
        "bot_status": cm_res.get("status"),
        "can_post_messages": bool(cm_res.get("can_post_messages")),
        "can_invite_users": bool(cm_res.get("can_invite_users")),
    }
