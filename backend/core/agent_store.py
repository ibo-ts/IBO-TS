# -*- coding: utf-8 -*-
"""Durable state + Telegram I/O for the super-agents.

State lives in Postgres (tables super_agent_state / super_agent_chat) so it
survives redeploys and account migrations - the old JSON file under data/
was wiped on every Railway deploy, which is what made every agent re-send
its whole startup report each time.
"""
from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.models import SuperAgentState, SuperAgentChat

MIN_INTERVAL_SEC = 300  # an admin can never set an agent faster than 5 min


def _now() -> datetime:
    return datetime.now(timezone.utc)


def _token() -> str:
    return os.getenv("TELEGRAM_BOT_TOKEN", "").strip()


def admin_chat_id() -> str:
    return os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip() or "8952731444"


async def tg_call(method: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    tok = _token()
    if not tok:
        return None
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(f"https://api.telegram.org/bot{tok}/{method}", json=payload)
        data = r.json()
        return data if data.get("ok") else None
    except Exception:
        return None


async def tg_send(text: str, reply_markup: Optional[Dict[str, Any]] = None,
                  chat_id: Optional[str] = None) -> Optional[int]:
    """Send an HTML message to the admin; return Telegram's message_id."""
    payload: Dict[str, Any] = {
        "chat_id": chat_id or admin_chat_id(),
        "text": text[:4000],
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    if reply_markup:
        payload["reply_markup"] = reply_markup
    data = await tg_call("sendMessage", payload)
    if data:
        return int((data.get("result") or {}).get("message_id") or 0) or None
    return None


# ---------------- state -----------------

async def get_state(db: AsyncSession, key: str) -> SuperAgentState:
    row = (await db.execute(select(SuperAgentState).where(SuperAgentState.agent_key == key))).scalar_one_or_none()
    if row is None:
        row = SuperAgentState(agent_key=key)
        db.add(row)
        await db.flush()
    return row


async def all_states(db: AsyncSession) -> Dict[str, SuperAgentState]:
    rows = (await db.execute(select(SuperAgentState))).scalars().all()
    return {r.agent_key: r for r in rows}


def rules_of(row: SuperAgentState, default: List[str]) -> List[str]:
    if row.rules_override:
        try:
            v = json.loads(row.rules_override)
            if isinstance(v, list):
                return [str(x) for x in v]
        except Exception:
            pass
    return list(default)


def interval_of(row: SuperAgentState, default: int) -> int:
    return max(MIN_INTERVAL_SEC, int(row.interval_sec)) if row.interval_sec else default


def task_of(row: SuperAgentState, default: str) -> str:
    return row.task_override or default


# ---------------- chat log -----------------

async def log_chat(db: AsyncSession, key: str, role: str, content: str,
                   kind: str = "chat", tg_message_id: Optional[int] = None) -> None:
    db.add(SuperAgentChat(agent_key=key, role=role, kind=kind, content=content[:6000],
                          tg_message_id=str(tg_message_id) if tg_message_id else None))
    await db.flush()


async def agent_for_message(db: AsyncSession, tg_message_id: int) -> Optional[str]:
    row = (await db.execute(
        select(SuperAgentChat).where(SuperAgentChat.tg_message_id == str(tg_message_id))
        .order_by(desc(SuperAgentChat.id)).limit(1)
    )).scalar_one_or_none()
    return row.agent_key if row else None


async def history(db: AsyncSession, key: str, limit: int = 10) -> List[SuperAgentChat]:
    rows = (await db.execute(
        select(SuperAgentChat).where(SuperAgentChat.agent_key == key)
        .order_by(desc(SuperAgentChat.id)).limit(limit)
    )).scalars().all()
    return list(reversed(rows))
