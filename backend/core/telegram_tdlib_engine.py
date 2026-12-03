from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""Owner-Authorized Telegram User Client Engine (TDLib / MTProto via Telethon).

Provides real programmatic capabilities under 100% owner Telegram account control:
- Creating an official staging/test broadcast channel and promoting the IBO-TS Bot as admin.
- Reading real native channel analytics (subscribers, broadcast stats where eligible).
- Reading recent posts from authorized/subscribed public or owned channels for verified events.

Hard safety & privacy invariants (P001 Sections 3 & 6):
- Never accepts phone numbers, OTP codes, or 2FA passwords via HTTP APIs or logs.
- Enforces TELEGRAM_SESSION_FILE outside the Git repository and fails closed unless authorized.
- Never scrapes group member lists, sends unsolicited bulk DMs, or evades FloodWait.
"""
logger = logging.getLogger(__name__)

import os
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from core.telegram_account_control import get_or_init_owner_control_state
from core.telegram_control_plane import get_emergency_state, record_audit_event, redact_secrets

REPO_ROOT = Path(__file__).resolve().parent.parent.parent


def _resolve_session_and_creds() -> tuple[int, str, Path]:
    api_id_raw = os.getenv("TELEGRAM_API_ID", "").strip()
    api_hash = os.getenv("TELEGRAM_API_HASH", "").strip()
    session_raw = os.getenv("TELEGRAM_SESSION_FILE", "").strip()
    if not api_id_raw or not api_hash or not session_raw:
        raise PermissionError(
            "TELEGRAM_API_ID, TELEGRAM_API_HASH, and TELEGRAM_SESSION_FILE must be configured in backend/.env"
        )
    try:
        api_id = int(api_id_raw)
    except ValueError as exc:
        raise PermissionError("TELEGRAM_API_ID must be a numeric integer") from exc

    session_path = Path(session_raw).expanduser().resolve()
    if REPO_ROOT in session_path.parents or session_path == REPO_ROOT:
        raise PermissionError("TELEGRAM_SESSION_FILE must be stored strictly outside the Git repository")
    return api_id, api_hash, session_path


def _default_client_factory(session_path: Path, api_id: int, api_hash: str) -> Any:
    try:
        from telethon import TelegramClient  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Telethon package is not installed in backend/.venv") from exc
    return TelegramClient(str(session_path), api_id, api_hash)


async def _ensure_tdlib_policy(db: AsyncSession, *, require_unhalted: bool = True) -> Any:
    policy = await get_or_init_owner_control_state(db)
    if require_unhalted:
        emerg = await get_emergency_state(db)
        if emerg.outbound_halted:
            raise PermissionError(f"Global kill switch halted TDLib action: {emerg.reason}")
    if policy.surface_mode != "dual_bot_and_tdlib":
        raise PermissionError("Owner policy surface_mode must be 'dual_bot_and_tdlib'")
    return policy


async def create_owner_channel(
    db: AsyncSession,
    *,
    title: str,
    about: str = "IBO-TS Official Staging & Verification Channel",
    promote_bot_username: Optional[str] = None,
    save_as_test_channel: bool = True,
    actor: str = "owner",
    client_factory: Optional[Callable[[Path, int, str], Any]] = None,
) -> Dict[str, Any]:
    """Create a real Telegram broadcast channel as the owner account and promote the official bot."""
    policy = await _ensure_tdlib_policy(db, require_unhalted=True)
    api_id, api_hash, session_path = _resolve_session_and_creds()
    if not session_path.is_file():
        raise PermissionError("Owner TDLib session file not found; run local interactive setup first")

    factory = client_factory or _default_client_factory
    client = factory(session_path, api_id, api_hash)

    from telethon.tl.functions.channels import (  # type: ignore
        CreateChannelRequest,
        EditAdminRequest,
        InviteToChannelRequest,
    )
    from telethon.tl.types import ChatAdminRights  # type: ignore

    clean_title = redact_secrets(title).strip()[:120]
    clean_about = redact_secrets(about).strip()[:255]
    if len(clean_title) < 2:
        raise ValueError("Channel title must be at least 2 characters")

    bot_user = (promote_bot_username or os.getenv("TELEGRAM_BOT_USERNAME", "")).strip().lstrip("@")
    bot_promoted = False

    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise PermissionError("Owner TDLib session is not authorized; run terminal setup first")

        res = await client(
            CreateChannelRequest(
                title=clean_title,
                about=clean_about,
                broadcast=True,
                megagroup=False,
            )
        )
        chats = getattr(res, "chats", None) or []
        if not chats:
            raise RuntimeError("Telegram did not return the created channel entity")
        channel = chats[0]
        raw_id = int(channel.id)
        bot_api_chat_id = f"-100{abs(raw_id)}" if not str(raw_id).startswith("-100") else str(raw_id)

        if bot_user:
            try:
                bot_entity = await client.get_input_entity(bot_user)
                try:
                    await client(InviteToChannelRequest(channel=channel, users=[bot_entity]))
                except Exception as exc:
                    logger.debug("suppressed exception in telegram_tdlib_engine.py: %s", exc)
                    pass
                rights = ChatAdminRights(
                    post_messages=True,
                    edit_messages=True,
                    delete_messages=True,
                    invite_users=True,
                    manage_call=False,
                )
                await client(EditAdminRequest(channel=channel, user_id=bot_entity, admin_rights=rights, rank="IBO-TS Bot"))
                bot_promoted = True
            except Exception as exc:
                await record_audit_event(
                    db,
                    actor=actor,
                    action="tdlib_bot_promote_warning",
                    resource=bot_api_chat_id,
                    decision="info",
                    details={"error": redact_secrets(str(exc))},
                )
    finally:
        await client.disconnect()

    if save_as_test_channel:
        policy.test_channel_id = bot_api_chat_id
    else:
        policy.prod_channel_id = bot_api_chat_id

    await record_audit_event(
        db,
        actor=actor,
        action="tdlib_channel_created",
        resource=bot_api_chat_id,
        decision="allow",
        details={
            "title": clean_title,
            "save_as_test_channel": save_as_test_channel,
            "bot_promoted": bot_promoted,
        },
    )
    await db.commit()
    return {
        "created": True,
        "chat_id": bot_api_chat_id,
        "title": clean_title,
        "bot_promoted": bot_promoted,
        "saved_field": "test_channel_id" if save_as_test_channel else "prod_channel_id",
    }


async def fetch_owner_channel_stats(
    db: AsyncSession,
    *,
    channel_ref: Optional[str] = None,
    actor: str = "owner",
    client_factory: Optional[Callable[[Path, int, str], Any]] = None,
) -> Dict[str, Any]:
    """Fetch real native Telegram channel counts and broadcast stats via authorized owner TDLib session."""
    policy = await _ensure_tdlib_policy(db, require_unhalted=False)
    if not policy.allow_tdlib_channel_analytics:
        raise PermissionError("Owner policy has allow_tdlib_channel_analytics disabled")

    target_ref = (channel_ref or policy.prod_channel_id or policy.test_channel_id or "").strip()
    if not target_ref:
        raise ValueError("No target channel reference provided or configured")

    api_id, api_hash, session_path = _resolve_session_and_creds()
    if not session_path.is_file():
        raise PermissionError("Owner TDLib session file not found; run local interactive setup first")

    factory = client_factory or _default_client_factory
    client = factory(session_path, api_id, api_hash)

    from telethon.tl.functions.channels import GetFullChannelRequest  # type: ignore

    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise PermissionError("Owner TDLib session is not authorized")
        entity = await client.get_entity(int(target_ref) if target_ref.lstrip("-").isdigit() else target_ref)
        full = await client(GetFullChannelRequest(channel=entity))
        full_chat = getattr(full, "full_chat", None)
        participants_count = getattr(full_chat, "participants_count", None)
        admins_count = getattr(full_chat, "admins_count", None)

        broadcast_stats_available = False
        stats_note = None
        try:
            stats = await client.get_stats(entity)
            followers = getattr(getattr(stats, "followers", None), "current", None)
            views_per_post = getattr(getattr(stats, "views_per_post", None), "current", None)
            shares_per_post = getattr(getattr(stats, "shares_per_post", None), "current", None)
            broadcast_stats_available = True
            extra_stats = {
                "followers": followers,
                "views_per_post": views_per_post,
                "shares_per_post": shares_per_post,
            }
        except Exception as exc:
            extra_stats = {}
            stats_note = redact_secrets(str(exc))[:200]
    finally:
        await client.disconnect()

    await record_audit_event(
        db,
        actor=actor,
        action="tdlib_channel_stats_read",
        resource=str(target_ref)[:120],
        decision="allow",
        details={"participants_count": participants_count, "broadcast_stats_available": broadcast_stats_available},
    )
    await db.commit()
    return {
        "channel_ref": str(target_ref),
        "title": getattr(entity, "title", None),
        "participants_count": participants_count,
        "admins_count": admins_count,
        "broadcast_stats_available": broadcast_stats_available,
        "broadcast_stats": extra_stats,
        "stats_note": stats_note,
    }


async def read_owner_channel_messages(
    db: AsyncSession,
    *,
    channel_ref: str,
    limit: int = 10,
    actor: str = "owner",
    client_factory: Optional[Callable[[Path, int, str], Any]] = None,
) -> Dict[str, Any]:
    """Read recent messages from an authorized/subscribed channel (no member scraping)."""
    policy = await _ensure_tdlib_policy(db, require_unhalted=False)
    if not policy.allow_tdlib_market_channel_read:
        raise PermissionError("Owner policy has allow_tdlib_market_channel_read disabled")

    clean_ref = (channel_ref or "").strip()
    if not clean_ref:
        raise ValueError("channel_ref is required")

    api_id, api_hash, session_path = _resolve_session_and_creds()
    if not session_path.is_file():
        raise PermissionError("Owner TDLib session file not found; run local interactive setup first")

    factory = client_factory or _default_client_factory
    client = factory(session_path, api_id, api_hash)
    capped_limit = max(1, min(30, int(limit)))

    items: List[Dict[str, Any]] = []
    await client.connect()
    try:
        if not await client.is_user_authorized():
            raise PermissionError("Owner TDLib session is not authorized")
        entity = await client.get_entity(int(clean_ref) if clean_ref.lstrip("-").isdigit() else clean_ref)
        messages = await client.get_messages(entity, limit=capped_limit)
        for msg in messages:
            items.append(
                {
                    "id": getattr(msg, "id", None),
                    "date": msg.date.isoformat() if getattr(msg, "date", None) else None,
                    "text": redact_secrets(getattr(msg, "message", "") or "")[:1000],
                    "views": getattr(msg, "views", None),
                    "forwards": getattr(msg, "forwards", None),
                }
            )
    finally:
        await client.disconnect()

    await record_audit_event(
        db,
        actor=actor,
        action="tdlib_channel_messages_read",
        resource=clean_ref[:120],
        decision="allow",
        details={"count": len(items)},
    )
    await db.commit()
    return {"channel_ref": clean_ref, "count": len(items), "messages": items}

