from __future__ import annotations
import logging
"""Telegram signal notifier.

Watches the scanner journal (detected_signals.json) and pushes every NEW signal to:
  1) the configured Telegram channel (public broadcast), and
  2) every linked Telegram chat whose platform account has an ACTIVE subscription.

Design notes:
  - Read-only against the scanner journal; never writes it.
  - Persistent "seen" state lives next to the vault DB so restarts don't re-send.
  - First ever run marks existing journal entries as seen (no backfill spam).
  - All failures are contained: the loop never dies; chat blocks deactivate links.
"""

import asyncio
import html
import json
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy import and_, select

from core.vault.database import async_session
from core.vault.models import Subscription, TelegramLink, get_utc_now
logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_SCANNER_DIR = REPO_ROOT / "scanner_data" if (REPO_ROOT / "scanner_data").is_dir() else REPO_ROOT / "scanner"

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
CHANNEL_ID = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
ENABLED = os.getenv("TELEGRAM_ENABLED", "0").lower() in ("1", "true", "yes")
SCANNER_DIR = Path(os.getenv("SCANNER_DATA_DIR", "").strip() or str(DEFAULT_SCANNER_DIR))
JOURNAL_PATH = SCANNER_DIR / "detected_signals.json"
DATA_DIR = Path(os.getenv("DATA_DIR", "").strip() or str(DEFAULT_DATA_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_PATH = Path(os.getenv("TELEGRAM_STATE_FILE", "").strip() or str(DATA_DIR / "telegram_state.json"))
POLL_SECONDS = max(5, int(os.getenv("TELEGRAM_POLL_SECONDS", "15")))
SITE_URL = os.getenv("TELEGRAM_SITE_URL", "https://ibo-ts.com")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
MAX_SEEN = 500


CHANNEL_FILE = Path(os.getenv("TELEGRAM_CHANNEL_FILE", "").strip() or str(DATA_DIR / "telegram_channel.json"))


def channel_id() -> str:
    if CHANNEL_ID:
        return CHANNEL_ID
    try:
        return str(json.loads(CHANNEL_FILE.read_text(encoding="utf-8")).get("chat_id") or "")
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        return ""


def log(msg: str) -> None:
    print(f"[telegram] {msg}", flush=True)


def _load_state() -> Dict[str, Any]:
    try:
        return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        return {}


def _save_state(state: Dict[str, Any]) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(STATE_PATH) + ".tmp"
        Path(tmp).write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, STATE_PATH)
    except Exception as exc:  # noqa: BLE001
        log(f"state save failed: {exc}")


def _signal_key(sig: Dict[str, Any]) -> str:
    ts = sig.get("timestamp") or sig.get("entry_time") or 0
    try:
        ts = int(float(ts))
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        ts = 0
    return f"{sig.get('id', '')}:{ts}"


def _read_journal(limit: int = 40) -> List[Dict[str, Any]]:
    if not JOURNAL_PATH.exists():
        return []
    out: List[Dict[str, Any]] = []
    try:
        from core.central.signal_bus import read_tail_lines
        for ln in read_tail_lines(JOURNAL_PATH, limit=limit):
            try:
                item = json.loads(ln)
            except Exception as exc:
                logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
                continue
            if isinstance(item, dict):
                out.append(item)
    except Exception as exc:  # noqa: BLE001
        log(f"journal read failed: {exc}")
    return out


def _num(v: Any, digits: int = 6) -> str:
    try:
        f = float(v)
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        return "-"
    if abs(f) >= 100:
        return f"{f:,.2f}"
    return f"{f:.{digits}g}" if f else "0"


def format_signal(sig: Dict[str, Any]) -> str:
    direction = str(sig.get("direction", "BUY")).upper()
    long_short = "لانگ" if direction == "BUY" else "شورت"
    emoji = "🟢" if direction == "BUY" else "🔴"
    symbol = html.escape(str(sig.get("symbol", "?")))
    grade = html.escape(str(sig.get("grade", "")).strip())
    tfs = sig.get("matched_timeframes") or []
    tfs_txt = " + ".join(str(t) for t in tfs[:3])
    try:
        conf = float(sig.get("confidence_score") or 0)
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        conf = 0.0
    tp_pct = sig.get("tp_pct")
    sl_pct = sig.get("sl_pct")
    try:
        tp_pct_s = f" ({float(tp_pct):+.2f}%)"
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        tp_pct_s = ""
    try:
        sl_pct_s = f" ({float(sl_pct):+.2f}%)"
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        sl_pct_s = ""
    t = sig.get("time_str") or ""
    if not t:
        try:
            t = datetime.fromtimestamp(float(sig.get("timestamp") or time.time())).strftime("%H:%M:%S")
        except Exception as exc:
            logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
            t = ""
    return (
        f"💎 <b>IBO-TS</b> | سیگنال جدید\n"
        f"📊 <b>{symbol}</b> · {emoji} {direction} ({long_short})\n"
        f"💰 ورود: <code>{_num(sig.get('entry_price'))}</code>\n"
        f"🎯 حد سود: <code>{_num(sig.get('tp_price'))}</code>{tp_pct_s}\n"
        f"🛑 حد ضرر: <code>{_num(sig.get('sl_price'))}</code>{sl_pct_s}\n"
        f"⭐ گرید: {grade}\n"
        f"📈 اعتماد: {conf:.1f}%{' · ' + html.escape(tfs_txt) if tfs_txt else ''}\n"
        f"⏱ {t} UTC\n"
        f'🔗 <a href="{SITE_URL}">ibo-ts.com</a>'
    )


async def _tg(client: httpx.AsyncClient, method: str, payload: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    """Calls a Bot API method once; retries once on 429 using retry_after."""
    for attempt in range(2):
        try:
            r = await client.post(f"{API}/{method}", json=payload)
            data = r.json()
            if data.get("ok"):
                return data.get("result")
            if data.get("error_code") == 429 and attempt == 0:
                wait = int((data.get("parameters") or {}).get("retry_after", 2))
                await asyncio.sleep(min(wait, 30))
                continue
            if data.get("error_code") == 403:
                return {"_blocked": True}
            log(f"{method} failed: {str(data)[:180]}")
            return None
        except Exception as exc:  # noqa: BLE001
            log(f"{method} error: {exc}")
            if attempt == 0:
                await asyncio.sleep(1)
    return None


def _clean_base_symbol(sym: str) -> str:
    s = (sym or "").strip().upper()
    for q in ("USDT", "USDC", "USD", "BUSD", "EUR", "TRY"):
        if s.endswith(q) and len(s) > len(q):
            s = s[:-len(q)]
            break
    import re
    return re.sub(r"[^A-Z0-9]", "", s).lower()


def _resolve_symbol_logo(sig: Dict[str, Any]) -> str:
    """Resolves the official, authentic logo URL for the crypto symbol.
    Strictly uses real market logos (local verified repository or CoinCap/CryptoIcons CDN).
    Zero synthetic or AI-generated placeholders.
    """
    raw = str(sig.get("coin_logo_url") or sig.get("symbol_logo") or "").strip()
    if raw.startswith("http://") or raw.startswith("https://"):
        return raw

    sym = str(sig.get("symbol") or "").strip()
    base = _clean_base_symbol(sym)
    if not base:
        return ""

    # 1. Check local verified symbol asset repository on disk
    base_dir = Path(__file__).resolve().parent.parent
    local_file = base_dir / "static" / "assets" / "symbols" / f"{base}.png"
    if local_file.exists():
        return f"{SITE_URL.rstrip('/')}/static/assets/symbols/{base}.png"

    # 2. CoinCap Official Assets CDN (High-res genuine crypto icons)
    return f"https://assets.coincap.io/assets/icons/{base}@2x.png"


async def _send_signal(client: httpx.AsyncClient, chat_id: Any, text: str,
                       sig: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    logo = _resolve_symbol_logo(sig)
    if logo and len(text) <= 1024:
        res = await _tg(client, "sendPhoto",
                        {"chat_id": chat_id, "photo": logo, "caption": text,
                         "parse_mode": "HTML"})
        if res and not res.get("_blocked"):
            return res
        # If first URL delivery failed, fallback to CoinCap CDN directly
        base = _clean_base_symbol(sig.get("symbol", ""))
        if base:
            coincap_fallback = f"https://assets.coincap.io/assets/icons/{base}@2x.png"
            if coincap_fallback != logo:
                res2 = await _tg(client, "sendPhoto",
                                 {"chat_id": chat_id, "photo": coincap_fallback, "caption": text,
                                  "parse_mode": "HTML"})
                if res2 and not res2.get("_blocked"):
                    return res2

    return await _tg(client, "sendMessage",
                     {"chat_id": chat_id, "text": text, "parse_mode": "HTML",
                      "disable_web_page_preview": True})


async def _active_subscriber_chats(sig: Optional[Dict[str, Any]] = None) -> List[str]:
    now = get_utc_now()
    async with async_session() as db:
        try:
            from core.vault.models import UserNotificationSettings
            stmt = (
                select(
                    TelegramLink.chat_id,
                    UserNotificationSettings.tg_bot_enabled,
                    UserNotificationSettings.min_confidence,
                    UserNotificationSettings.market_filter,
                )
                .join(Subscription, Subscription.user_id == TelegramLink.user_id)
                .outerjoin(UserNotificationSettings, UserNotificationSettings.user_id == TelegramLink.user_id)
                .where(and_(
                    TelegramLink.is_active.is_(True),
                    Subscription.payment_status == "active",
                    Subscription.expires_at > now,
                ))
                .distinct()
            )
            res = await db.execute(stmt)
            rows = res.all()
            valid_chats = []
            conf = float(sig.get("confidence_score") or 0.0) if sig else 100.0
            sig_mtype = str(sig.get("market_type") or "futures").lower() if sig else "futures"

            for row in rows:
                chat_id, bot_enabled, min_conf, mfilter = row
                # Check user toggle: Telegram Bot Direct Alerts
                if bot_enabled is False:
                    continue
                # Check user minimum confidence filter
                if min_conf is not None and conf < float(min_conf):
                    continue
                # Check user market filter (all | futures | spot)
                if mfilter and mfilter != "all" and mfilter != sig_mtype:
                    continue
                valid_chats.append(chat_id)
            return valid_chats
        except Exception as exc:
            logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
            # Fallback to base active subscription query
            res = await db.execute(
                select(TelegramLink.chat_id).join(
                    Subscription, Subscription.user_id == TelegramLink.user_id
                ).where(and_(
                    TelegramLink.is_active.is_(True),
                    Subscription.payment_status == "active",
                    Subscription.expires_at > now,
                )).distinct()
            )
            return [row[0] for row in res.all()]


async def _mark_blocked(chat_id: str) -> None:
    async with async_session() as db:
        res = await db.execute(select(TelegramLink).where(TelegramLink.chat_id == str(chat_id)))
        link = res.scalar_one_or_none()
        if link:
            link.is_active = False
            await db.commit()
            log(f"deactivated blocked chat {chat_id}")


async def _control_plane_allows_signal_broadcast() -> bool:
    """Honor Unified Control Plane emergency halt and job pause/disable state."""
    try:
        from core.vault.models import TelegramAutomationJob, TelegramEmergencyState

        async with async_session() as db:
            emerg = (
                await db.execute(select(TelegramEmergencyState).where(TelegramEmergencyState.id == 1))
            ).scalar_one_or_none()
            if emerg is not None and emerg.outbound_halted and emerg.updated_by != "system":
                return False
            job = (
                await db.execute(
                    select(TelegramAutomationJob).where(TelegramAutomationJob.job_key == "telegram_signal_notifier")
                )
            ).scalar_one_or_none()
            if job is not None and job.status != "enabled":
                return False
    except Exception as exc:
        logger.debug("suppressed exception in telegram_notifier.py: %s", exc)
        return True
    return True


async def _tick(client: httpx.AsyncClient, state: Dict[str, Any], first_run: bool) -> None:
    seen: List[str] = list(state.get("seen") or [])
    seen_set = set(seen)
    signals = _read_journal()
    fresh = [s for s in signals if _signal_key(s) not in seen_set]
    if not fresh:
        return
    if not first_run and not await _control_plane_allows_signal_broadcast():
        log("signal broadcast paused/halted by Telegram Control Plane")
        return
    def _commit(key: str) -> None:
        """Per-signal checkpoint — persist 'seen' immediately after each delivery."""
        seen.append(key)
        state["seen"] = seen[-MAX_SEEN:]
        state["updated_at"] = datetime.now(timezone.utc).isoformat()
        _save_state(state)

    if first_run:
        log(f"bootstrap: marking {len(fresh)} existing signals as seen (no backfill)")
        for sig in fresh:
            _commit(_signal_key(sig))
        return

    for sig in fresh:
        key = _signal_key(sig)
        try:
            text = format_signal(sig)
            cid = channel_id()
            if cid:
                res = await _send_signal(client, cid, text, sig)
                if res:
                    log(f"channel <- {sig.get('symbol')} {sig.get('direction')}")
            chats = await _active_subscriber_chats(sig)
            for chat_id in chats:
                res = await _send_signal(client, chat_id, text, sig)
                if res and res.get("_blocked"):
                    await _mark_blocked(chat_id)
                await asyncio.sleep(0.05)
            if chats:
                log(f"{sig.get('symbol')}: sent to {len(chats)} active subscriber(s)")

            # Dispatch Web Push notifications to PWA and browsers
            try:
                from core.push_service import broadcast_signal_push
                push_res = await broadcast_signal_push(sig)
                if push_res.get('sent', 0) > 0:
                    log(f"{sig.get('symbol')}: WebPush dispatched to {push_res.get('sent')} device(s)")
            except Exception as pe:
                log(f"WebPush dispatch warning for {key}: {pe}")
        except Exception as exc:  # noqa: BLE001 - one bad signal must not spin forever
            log(f"delivery failed for {key}: {exc}")
        _commit(key)


async def run_forever() -> None:
    if not ENABLED or not BOT_TOKEN:
        log("disabled (TELEGRAM_ENABLED/TELEGRAM_BOT_TOKEN missing)")
        return
    state = _load_state()
    first_run = not (state.get("seen") or [])
    log(f"started · channel={'yes' if channel_id() else 'no'} · poll={POLL_SECONDS}s · "
        f"seen={len(state.get('seen') or [])}")
    async with httpx.AsyncClient(timeout=12.0) as client:
        while True:
            try:
                await _tick(client, state, first_run)
                first_run = False
            except Exception as exc:  # noqa: BLE001
                log(f"tick failed: {exc}")
            await asyncio.sleep(POLL_SECONDS)
