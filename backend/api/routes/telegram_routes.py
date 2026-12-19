from __future__ import annotations
import logging
"""Telegram integration endpoints: bot webhook, Mini App linking, status.

Security:
  - Webhook requests must carry the exact X-Telegram-Bot-Api-Secret-Token value.
  - Account linking requires a valid platform JWT:
      * /link-code     -> deep link t.me/<bot>?start=link_<code> (code TTL 15m)
      * /link-initdata -> direct binding from the Mini App (signed initData)
"""

import asyncio
import hashlib
import hmac
import json
import os
import secrets
from pathlib import Path
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
from urllib.parse import parse_qsl
import html as _html

import httpx
from fastapi import APIRouter, Depends, Header, HTTPException, Request, status
from sqlalchemy import and_, delete, select
from sqlalchemy.ext.asyncio import AsyncSession

from api.routes.auth_routes import User, get_current_user
from core.vault.database import get_db
from core.vault.models import (
    Subscription, TelegramLink, TelegramLinkCode, TelegramLoginSession, SupportMessage, EmailOtp, TelegramAiSession, TelegramAiMessage, TelegramAdminUiState, get_utc_now, ensure_aware,
)

router = APIRouter(prefix="/api/v1/telegram", tags=["Telegram"])
logger = logging.getLogger(__name__)


BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
BOT_USERNAME = os.getenv("TELEGRAM_BOT_USERNAME", "IBOTradingSignalsBot").lstrip("@")
WEBHOOK_SECRET = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip()
MINI_APP_URL = os.getenv("TELEGRAM_MINIAPP_URL", "https://ibo-ts.com/").rstrip("/") + "/"
SITE_URL = os.getenv("TELEGRAM_SITE_URL", "https://ibo-ts.com")
API = f"https://api.telegram.org/bot{BOT_TOKEN}"
LINK_TTL = 900
BASE_DIR = Path(__file__).resolve().parent.parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR", "/app/data" if Path("/app/data").exists() else (BASE_DIR.parent / "data")))
CHANNEL_FILE = Path(os.getenv("TELEGRAM_CHANNEL_FILE", DATA_DIR / "telegram_channel.json"))


def _log(msg: str) -> None:
    print(f"[telegram:api] {msg}", flush=True)


async def _send(chat_id: Any, text: str, reply_markup: Optional[Dict[str, Any]] = None) -> None:
    if not BOT_TOKEN:
        return
    payload: Dict[str, Any] = {"chat_id": chat_id, "text": text,
                               "parse_mode": "HTML", "disable_web_page_preview": True}
    if reply_markup:
        payload["reply_markup"] = reply_markup
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            await client.post(f"{API}/sendMessage", json=payload)
    except Exception as exc:  # noqa: BLE001
        _log(f"send failed: {exc}")


def _channel_link() -> str:
    env_link = os.getenv("TELEGRAM_CHANNEL_INVITE_LINK", "").strip()
    if env_link:
        return env_link
    try:
        if CHANNEL_FILE.exists():
            data = json.loads(CHANNEL_FILE.read_text(encoding="utf-8"))
            if data.get("invite_link"):
                return data["invite_link"]
            if data.get("username"):
                return f"https://t.me/{data['username'].lstrip('@')}"
    except Exception as exc:
        logger.debug("suppressed exception in telegram_routes.py: %s", exc)
        pass
    return "https://t.me/+9xRSYcpT8RQzNzFk"


def _app_markup(is_subscribed: bool = False) -> Dict[str, Any]:
    kb = [
        [
            {"text": "📱 ورود به مینی‌اپ IBO-TS", "web_app": {"url": MINI_APP_URL}},
            {"text": "🌐 سایت رسمی", "url": SITE_URL},
        ]
    ]
    clink = _channel_link()
    if is_subscribed and clink:
        kb.append([{"text": "📢 ورود به کانال خصوصی VIP تلگرام", "url": clink}])
    else:
        kb.append([{"text": "💎 فعال‌سازی اشتراک VIP (دسترسی به سیگنال‌ها)", "url": f"{SITE_URL}/#pricing"}])
    return {"inline_keyboard": kb}


def _parse_user(raw: Optional[str]) -> Dict[str, Any]:
    try:
        obj = json.loads(raw or "{}")
        return obj if isinstance(obj, dict) else {}
    except Exception as exc:
        logger.debug("suppressed exception in telegram_routes.py: %s", exc)
        return {}


def verify_init_data(init_data: str, max_age_sec: int = 3600) -> Optional[Dict[str, Any]]:
    """Validates Telegram WebApp initData (HMAC-SHA256 with bot token)."""
    if not init_data or not BOT_TOKEN:
        return None
    try:
        pairs = dict(parse_qsl(init_data, keep_blank_values=True))
        received = pairs.pop("hash", "")
        if not received:
            return None
        check_string = "\n".join(f"{k}={pairs[k]}" for k in sorted(pairs))
        secret_key = hmac.new(b"WebAppData", BOT_TOKEN.encode(), hashlib.sha256).digest()
        calc = hmac.new(secret_key, check_string.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received):
            return None
        auth_date = int(pairs.get("auth_date") or 0)
        if auth_date and (datetime.now(timezone.utc).timestamp() - auth_date) > max_age_sec:
            return None
        return _parse_user(pairs.get("user"))
    except Exception as exc:  # noqa: BLE001
        logger.debug("telegram initData verification failed: %s", exc)
        return None


async def _subscription_status(db: AsyncSession, user_id: str) -> Dict[str, Any]:
    res = await db.execute(
        select(Subscription).where(and_(
            Subscription.user_id == user_id,
            Subscription.payment_status == "active",
            Subscription.expires_at > get_utc_now(),
        )).order_by(Subscription.expires_at.desc())
    )
    sub = res.scalars().first()
    if not sub:
        return {"active": False}
    return {
        "active": True,
        "plan_code": sub.plan_code,
        "plan_title": sub.plan_title,
        "expires_at": sub.expires_at.isoformat(),
        "has_bot_addon": bool(sub.has_bot_addon),
    }


async def _upsert_link(db: AsyncSession, user_id: str, tg_user: Dict[str, Any]) -> TelegramLink:
    """Creates/updates the link; retry once on unique-constraint race (two parallel webhooks)."""
    from sqlalchemy.exc import IntegrityError
    try:
        return await _upsert_link_once(db, user_id, tg_user)
    except IntegrityError:
        await db.rollback()
        return await _upsert_link_once(db, user_id, tg_user)


async def _upsert_link_once(db: AsyncSession, user_id: str, tg_user: Dict[str, Any]) -> TelegramLink:
    chat_id = str(tg_user.get("id") or "")
    if not chat_id:
        raise HTTPException(status_code=400, detail="invalid telegram user")
    chat_id = str(tg_user.get("id"))
    await db.execute(delete(TelegramLink).where(
        and_(TelegramLink.chat_id == chat_id, TelegramLink.user_id != user_id)))
    res = await db.execute(select(TelegramLink).where(TelegramLink.chat_id == chat_id))
    link = res.scalar_one_or_none()
    if link:
        link.user_id = user_id
        link.tg_username = tg_user.get("username")
        link.tg_first_name = tg_user.get("first_name")
        link.is_active = True
    else:
        link = TelegramLink(
            user_id=user_id, chat_id=chat_id,
            tg_username=tg_user.get("username"),
            tg_first_name=tg_user.get("first_name"), is_active=True,
        )
        db.add(link)
    await db.commit()
    return link


async def _handle_start(db: AsyncSession, msg: Dict[str, Any], payload: str) -> None:
    chat_id = (msg.get("chat") or {}).get("id")
    tg_user = msg.get("from") or {}
    if not chat_id:
        return
    if (msg.get("chat") or {}).get("type") != "private":
        return
    if payload.startswith("login_"):
        sess_token = payload[6:].strip()
        res = await db.execute(
            select(TelegramLoginSession).where(TelegramLoginSession.token == sess_token)
        )
        sess = res.scalar_one_or_none()
        if not sess or ensure_aware(sess.expires_at) < get_utc_now():
            await _send(
                chat_id,
                "⌛️ نشست ورود منقضی شده است.\nلطفاً در صفحه ورود سایت دوباره دکمه «ورود با حساب تلگرام» را بزنید.",
                _app_markup(is_subscribed=False)
            )
            return
        if sess.status == "authenticated":
            await _send(
                chat_id,
                "✅ این نشست ورود قبلاً تایید شده است. می‌توانید به سایت یا اپلیکیشن بازگردید.",
                _app_markup(is_subscribed=False)
            )
            return

        from api.routes.auth_routes import provision_or_login_telegram_user
        user, jwt_token, _ = await provision_or_login_telegram_user(db, tg_user)
        sess.status = "authenticated"
        sess.user_id = user.id
        sess.jwt_token = jwt_token
        await db.commit()

        sub = await _subscription_status(db, user.id)
        is_sub = bool(sub.get("active"))
        safe_name = _html.escape(user.full_name or "کاربر گرامی")
        await _send(
            chat_id,
            f"✅ ورود شما با موفقیت تایید شد!\n\n"
            f"👋 سلام <b>{safe_name}</b> عزیز، خوش آمدید.\n"
            "احراز هویت حساب تلگرام شما انجام شد و ارتباط با وبسایت برقرار گردید. اکنون می‌توانید به پنجره مرورگر یا اپلیکیشن بازگردید.",
            _app_markup(is_subscribed=is_sub)
        )
        return

    if payload == "login":
        await _send(
            chat_id,
            "👋 برای ورود به سیستم IBO-TS، لطفاً در صفحه ورود سایت یا اپلیکیشن روی دکمه «ورود با حساب تلگرام» کلیک کنید تا ارتباط امن و مستقیم برقرار شود.",
            _app_markup(is_subscribed=False)
        )
        return

    if payload.startswith("link_"):
        code = payload[5:].strip()
        res = await db.execute(select(TelegramLinkCode).where(TelegramLinkCode.code == code))
        row = res.scalar_one_or_none()
        if not row or ensure_aware(row.expires_at) < get_utc_now():
            await _send(chat_id, "⌛️ کد اتصال منقضی شده است. از داخل مینیاپ دوباره «اتصال تلگرام» را بزنید.")
            return
        await _upsert_link(db, row.user_id, tg_user)
        await db.execute(delete(TelegramLinkCode).where(TelegramLinkCode.code == code))
        await db.commit()
        sub = await _subscription_status(db, row.user_id)
        if sub.get("active"):
            until = sub.get("expires_at", "")[:10]
            await _send(chat_id,
                        f"✅ اتصال حساب انجام شد.\n"
                        f"📦 پلن: <b>{sub.get('plan_title', '')}</b>\n"
                        f"🗓 اعتبار تا: <b>{until}</b>\n\n"
                        "از این پس سیگنالهای زنده در کانال خصوصی VIP برای شما ارسال میشود.",
                        _app_markup(is_subscribed=True))
        else:
            await _send(chat_id,
                        "✅ اتصال انجام شد، اما اشتراک فعالی پیدا نشد.\n"
                        "🔒 کانال سیگنال‌ها خصوصی بوده و ویژه مشترکین VIP است. برای دریافت دسترسی ابتدا اشتراک تهیه فرمایید.",
                        _app_markup(is_subscribed=False))
        return
    # Plain /start (or any non-link payload) from an already-connected account:
    # welcome back + real subscription status instead of the generic onboarding text.
    existing = await db.execute(
        select(TelegramLink).where(TelegramLink.chat_id == str(chat_id))
    )
    link_row = existing.scalar_one_or_none()
    if link_row:
        sub = await _subscription_status(db, link_row.user_id)
        if sub.get("active"):
            await _send(
                chat_id,
                "✅ حساب تلگرامِ شما از قبل به IBO-TS متصل است.\n"
                f"📦 پلن: <b>{sub.get('plan_title', '')}</b>\n"
                f"🗓 اعتبار تا: <b>{str(sub.get('expires_at', ''))[:10]}</b>\n\n"
                "از این پس سیگنالهای زنده برای شما فعال است.\n"
                "/signals — آخرین سیگنالها\n"
                "/status — وضعیت اشتراک",
                _app_markup(is_subscribed=True),
            )
        else:
            await _send(
                chat_id,
                "✅ حساب تلگرامِ شما متصل است، اما اشتراک فعالی پیدا نشد.\n"
                "🔒 کانال سیگنال‌ها خصوصی بوده و پس از فعال‌سازی اشتراک VIP در دسترس قرار می‌گیرد:\n"
                "/vip — فعال‌سازی اشتراک",
                _app_markup(is_subscribed=False),
            )
        return
    await _send(
        chat_id,
        "👋 به ربات رسمی <b>IBO-TS</b> خوش آمدید.\n\n"
        "🔹 سیگنالهای زنده فقط برای مشترکین فعال ارسال میشود.\n"
        "🔹 برای اتصال حساب، مینیاپ را باز کرده و «اتصال تلگرام» را بزنید.\n\n"
        "دستورها:\n"
        "/status — وضعیت اشتراک\n"
        "/signals — آخرین سیگنالها\n"
        "/vip — خرید اشتراک\n"
        "/support — پشتیبانی",
        _app_markup(),
    )


async def _handle_status(db: AsyncSession, msg: Dict[str, Any]) -> None:
    chat_id = (msg.get("chat") or {}).get("id")
    res = await db.execute(select(TelegramLink).where(TelegramLink.chat_id == str(chat_id)))
    link = res.scalar_one_or_none()
    if not link or not link.is_active:
        await _send(chat_id, "🔗 حساب شما متصل نیست.\nبرای اتصال، مینیاپ IBO-TS را باز کنید.", _app_markup())
        return
    sub = await _subscription_status(db, link.user_id)
    if sub.get("active"):
        await _send(chat_id,
                    f"✅ اتصال: فعال\n📦 پلن: <b>{sub.get('plan_title')}</b>\n"
                    f"🗓 اعتبار تا: <b>{sub['expires_at'][:10]}</b>",
                    _app_markup())
    else:
        await _send(chat_id, "⚠️ اشتراک فعالی ندارید. برای دریافت سیگنالها اشتراک تهیه کنید.", _app_markup())


async def _handle_signals(db: AsyncSession, msg: Dict[str, Any]) -> None:
    from core.telegram_notifier import _read_journal, format_signal

    chat_id = (msg.get("chat") or {}).get("id")
    res = await db.execute(select(TelegramLink).where(TelegramLink.chat_id == str(chat_id)))
    link = res.scalar_one_or_none()
    if not link or not link.is_active:
        await _send(chat_id, "🔒 برای دیدن سیگنالها ابتدا حساب و اشتراک را متصل کنید.", _app_markup())
        return
    sub = await _subscription_status(db, link.user_id)
    if not sub.get("active"):
        await _send(chat_id, "🔒 اشتراک فعالی ندارید.", _app_markup())
        return
    signals = _read_journal(limit=6)[-3:]
    if not signals:
        await _send(chat_id, "📭 هنوز سیگنال جدیدی ثبت نشده است.")
        return
    for sig in reversed(signals):
        await _send(chat_id, format_signal(sig))


async def _discover_channel(chat: Dict[str, Any]) -> None:
    """Persists a channel where the bot just became admin (auto-config)."""
    cid = str(chat.get("id") or "")
    if not cid:
        return
    info = {
        "chat_id": cid,
        "title": chat.get("title") or "",
        "username": chat.get("username") or "",
        "invite_link": chat.get("invite_link") or os.getenv("TELEGRAM_CHANNEL_INVITE_LINK", "https://t.me/+9xRSYcpT8RQzNzFk"),
        "discovered_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        CHANNEL_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = str(CHANNEL_FILE) + ".tmp"
        Path(tmp).write_text(json.dumps(info, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, CHANNEL_FILE)
    except Exception as exc:  # noqa: BLE001
        _log(f"channel file write failed: {exc}")
    _log(f"CHANNEL_DISCOVERED id={cid} title={info['title']} username=@{info['username']}")
    welcome = (
        "🔔 <b>کانال رسمی IBO-TS راه‌اندازی شد</b>\n\n"
        "از این پس سیگنال‌های زنده معاملاتی به‌صورت خودکار همین‌جا ارسال می‌شود.\n"
        f"🔗 {SITE_URL}"
    )
    msg_id = None
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            r = await client.post(f"{API}/sendMessage", json={
                "chat_id": cid, "text": welcome, "parse_mode": "HTML",
                "disable_web_page_preview": True,
            })
            d = r.json()
            msg_id = (d.get("result") or {}).get("message_id")
            _log(f"channel welcome: {'ok' if d.get('ok') else d.get('description')}")
            if msg_id:
                r2 = await client.post(f"{API}/pinChatMessage", json={
                    "chat_id": cid, "message_id": msg_id, "disable_notification": True,
                })
                _log(f"channel pin: {'ok' if r2.json().get('ok') else (r2.json().get('description') or '')}")
    except Exception as exc:  # noqa: BLE001
        _log(f"channel welcome failed: {exc}")



ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "8952731444").strip()
AI_SESSION_PAGE_SIZE = 6

def _admin_navbar_markup() -> Dict[str, Any]:
    return {
        "keyboard": [
            [{"text": "🆕 New Session"}, {"text": "🕘 History Session"}],
            [{"text": "🤖 مدیریت سوپر-ایجنت‌ها"}, {"text": "📊 گزارش وضعیت سرور"}],
            [{"text": "📬 صندوق تیکت‌ها و پیام‌ها"}, {"text": "🔑 آخرین کدهای تأیید 6 رقمی"}],
            [{"text": "✉️ ارسال ایمیل رسمی"}, {"text": "🌐 وضعیت ایمیل/کلودفلر"}],
            [{"text": "🏠 Main Menu"}]
        ],
        "resize_keyboard": True,
        "is_persistent": True
    }

def _admin_session_markup() -> Dict[str, Any]:
    return {
        "keyboard": [
            [{"text": "💬 Continue Session"}, {"text": "🕘 History Session"}],
            [{"text": "🆕 New Session"}, {"text": "🏠 Main Menu"}],
            [{"text": "⬅️ Back"}, {"text": "❌ Cancel"}]
        ],
        "resize_keyboard": True,
        "is_persistent": True
    }

def _admin_history_markup() -> Dict[str, Any]:
    return {
        "keyboard": [
            [{"text": "⬅️ Previous Page"}, {"text": "➡️ Next Page"}],
            [{"text": "🆕 New Session"}, {"text": "🏠 Main Menu"}],
            [{"text": "⬅️ Back"}, {"text": "❌ Cancel"}]
        ],
        "resize_keyboard": True,
        "is_persistent": True
    }

async def _get_or_create_admin_ui_state(db: AsyncSession, admin_chat_id: str) -> TelegramAdminUiState:
    st = (await db.execute(select(TelegramAdminUiState).where(TelegramAdminUiState.admin_chat_id == str(admin_chat_id)))).scalar_one_or_none()
    if st is None:
        st = TelegramAdminUiState(admin_chat_id=str(admin_chat_id), mode="menu", history_page=0)
        db.add(st)
        await db.commit()
        await db.refresh(st)
    return st

async def _set_admin_ui_state(db: AsyncSession, admin_chat_id: str, *, mode: Optional[str]=None, active_session_id: Any = ..., history_page: Optional[int]=None) -> TelegramAdminUiState:
    st = await _get_or_create_admin_ui_state(db, admin_chat_id)
    if mode is not None:
        st.mode = mode
    if active_session_id is not ...:
        st.active_session_id = active_session_id
    if history_page is not None:
        st.history_page = max(0, int(history_page))
    st.updated_at = get_utc_now()
    await db.commit()
    await db.refresh(st)
    return st

def _new_session_title(text: str) -> str:
    base = " ".join((text or "").strip().split())
    base = base[:48] if base else "جلسه جدید"
    return f"{base} | {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')}"

async def _create_ai_session(db: AsyncSession, admin_chat_id: str, first_user_text: str = "") -> TelegramAiSession:
    sid = secrets.token_hex(16)
    sess = TelegramAiSession(id=sid, admin_chat_id=str(admin_chat_id), title=_new_session_title(first_user_text or "New Session"), status="active")
    db.add(sess)
    await db.commit()
    await db.refresh(sess)
    return sess

async def _list_ai_sessions(db: AsyncSession, admin_chat_id: str, page: int) -> tuple[list[TelegramAiSession], int, int]:
    q = select(TelegramAiSession).where(TelegramAiSession.admin_chat_id == str(admin_chat_id)).order_by(TelegramAiSession.updated_at.desc())
    rows = (await db.execute(q)).scalars().all()
    total = len(rows)
    pages = max(1, (total + AI_SESSION_PAGE_SIZE - 1) // AI_SESSION_PAGE_SIZE)
    p = max(0, min(page, pages - 1))
    start = p * AI_SESSION_PAGE_SIZE
    return rows[start:start+AI_SESSION_PAGE_SIZE], p, pages

async def _load_ai_messages(db: AsyncSession, session_id: str, limit: int = 30) -> list[TelegramAiMessage]:
    rows = (await db.execute(select(TelegramAiMessage).where(TelegramAiMessage.session_id == session_id).order_by(TelegramAiMessage.id.desc()).limit(limit))).scalars().all()
    return list(reversed(rows))

async def _append_ai_message(db: AsyncSession, session_id: str, role: str, content: str) -> None:
    db.add(TelegramAiMessage(session_id=session_id, role=role, content=(content or "")[:8000]))
    sess = (await db.execute(select(TelegramAiSession).where(TelegramAiSession.id == session_id))).scalar_one_or_none()
    if sess:
        sess.updated_at = get_utc_now()
        sess.last_message_at = get_utc_now()
        if role == "user" and (sess.title.startswith("New Session") or sess.title.startswith("جلسه جدید")):
            sess.title = _new_session_title(content)
    await db.commit()

async def _call_openai_chat(messages: list[dict[str,str]]) -> tuple[bool, str]:
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1").rstrip("/")
    model = os.getenv("OPENAI_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
    if not api_key:
        # fallback to existing auto_switcher infra when available
        try:
            from core.ai_switcher import auto_switcher
            # build a prompt from messages
            sys = next((m["content"] for m in messages if m["role"]=="system"), "")
            user = "\n\n".join([f"{m['role']}: {m['content']}" for m in messages if m["role"]!="system"][-12:])
            res = await auto_switcher.execute_completion(prompt=user, system_prompt=sys, max_tokens=700, timeout=20.0)
            if res.get("ok") and res.get("text"):
                return True, str(res["text"]).strip()
            err = "; ".join(res.get("errors") or [])[:180]
            return False, f"اتصال OpenAI تنظیم نشده است (`OPENAI_API_KEY` موجود نیست) و fallback هوش مصنوعی داخلی هم در دسترس نبود. خطا: {err or 'نامشخص'}"
        except Exception as e:
            return False, f"اتصال OpenAI تنظیم نشده است (`OPENAI_API_KEY` موجود نیست) و اتصال fallback داخلی هم شکست خورد: {type(e).__name__}"
    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(
                f"{base_url}/chat/completions",
                headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
                json={"model": model, "messages": messages[-20:], "temperature": 0.4, "max_tokens": 900},
            )
        if resp.status_code >= 400:
            return False, f"پاسخ OpenAI ناموفق بود (HTTP {resp.status_code})."
        data = resp.json()
        text = (((data.get("choices") or [{}])[0].get("message") or {}).get("content") or "").strip()
        if not text:
            return False, "OpenAI پاسخ خالی برگرداند."
        return True, text
    except Exception as e:
        return False, f"خطا در اتصال به OpenAI: {type(e).__name__}"

async def _render_history_page(db: AsyncSession, admin_chat_id: str, page: int) -> tuple[str, Dict[str,Any], int]:
    rows, p, pages = await _list_ai_sessions(db, admin_chat_id, page)
    if not rows:
        return ("🕘 هنوز جلسه‌ای ذخیره نشده است.\nاز «🆕 New Session» یک جلسه جدید شروع کنید.", _admin_navbar_markup(), 0)
    lines = [f"🕘 <b>History Session</b> (صفحه {p+1}/{pages})", "برای باز کردن جلسه، شماره را بفرستید (مثلاً <code>1</code>).", ""]
    for i, s in enumerate(rows, start=1):
        title = _html.escape((s.title or 'جلسه')[:70])
        when = str(s.updated_at or s.created_at)[:19]
        lines.append(f"{i}. <b>{title}</b>\n   🆔 <code>{s.id[:8]}</code> | 🕒 {when}")
    lines.append("\nدستورها: شماره جلسه برای باز کردن، یا دکمه‌های پایین.")
    return ("\n".join(lines), _admin_history_markup(), p)


async def _handle_admin_message(db: AsyncSession, msg: Dict[str, Any], text: str) -> bool:
    chat_id = str((msg.get("chat") or {}).get("id") or "")
    if chat_id != ADMIN_CHAT_ID:
        return False

    clean_text = text.strip()
    cmd, _, payload = clean_text.partition(" ")
    cmd = cmd.split("@")[0].lower()

    # --- AI session controls (New Session / History Session) ---
    if clean_text in ("🏠 Main Menu", "/menu", "/start_admin"):
        await _set_admin_ui_state(db, chat_id, mode="menu", active_session_id=None)
        await _send(chat_id, "🎛 <b>منوی اصلی مدیریت IBO-TS</b>\nیکی از گزینه‌ها را انتخاب کنید.", _admin_navbar_markup())
        return True
    if clean_text in ("❌ Cancel", "/cancel"):
        await _set_admin_ui_state(db, chat_id, mode="menu", active_session_id=None)
        await _send(chat_id, "عملیات لغو شد. به منوی اصلی برگشتید.", _admin_navbar_markup())
        return True
    if clean_text in ("⬅️ Back", "/back"):
        st = await _get_or_create_admin_ui_state(db, chat_id)
        if st.mode in ("ai_chat", "history") or str(st.mode).startswith("agent_chat:"):
            await _set_admin_ui_state(db, chat_id, mode="menu")
            await _send(chat_id, "به منوی اصلی برگشتید.", _admin_navbar_markup())
        else:
            await _send(chat_id, "در منوی اصلی هستید.", _admin_navbar_markup())
        return True
    # --- Super-agent management & conversation (replies, /chat mode, /ask, edits) ---
    try:
        from core import agent_admin_bot
        _ui = await _get_or_create_admin_ui_state(db, chat_id)
        _reply_mid = (msg.get("reply_to_message") or {}).get("message_id")
        _res = await agent_admin_bot.handle_admin_text(db, clean_text, _reply_mid, str(_ui.mode or "menu"))
        if _res is not None:
            if _res.new_mode is not None:
                await _set_admin_ui_state(db, chat_id, mode=_res.new_mode, active_session_id=None)
            if not _res.passthrough:
                return True
    except Exception as exc:  # noqa: BLE001
        _log(f"agent admin handler error: {type(exc).__name__}: {exc}")
        await _send(chat_id, "⚠️ مدیریت ایجنت‌ها این بار خطا داد؛ دوباره امتحان کن یا /agents_help.", _admin_navbar_markup())
        return True

    if clean_text in ("🆕 New Session", "/newsession"):
        sess = await _create_ai_session(db, chat_id)
        await _set_admin_ui_state(db, chat_id, mode="ai_chat", active_session_id=sess.id)
        await _send(chat_id,
            "🆕 <b>جلسه جدید هوش مصنوعی ساخته شد.</b>\n"
            f"🆔 <code>{sess.id[:8]}</code>\n"
            "پیام خود را بفرستید تا پاسخ واقعی از مدل متصل دریافت شود.\n"
            "برای خروج: Main Menu / Cancel",
            _admin_session_markup())
        return True
    if clean_text in ("🕘 History Session", "/history"):
        st = await _set_admin_ui_state(db, chat_id, mode="history", history_page=0)
        text_out, markup, p = await _render_history_page(db, chat_id, st.history_page or 0)
        await _set_admin_ui_state(db, chat_id, mode="history", history_page=p)
        await _send(chat_id, text_out, markup)
        return True
    if clean_text in ("⬅️ Previous Page", "➡️ Next Page"):
        st = await _get_or_create_admin_ui_state(db, chat_id)
        page = (st.history_page or 0) + (-1 if "Previous" in clean_text or "⬅️ Previous" in clean_text else 1)
        text_out, markup, p = await _render_history_page(db, chat_id, page)
        await _set_admin_ui_state(db, chat_id, mode="history", history_page=p)
        await _send(chat_id, text_out, markup)
        return True
    if clean_text in ("💬 Continue Session", "/continue"):
        st = await _get_or_create_admin_ui_state(db, chat_id)
        if st.active_session_id:
            sess = (await db.execute(select(TelegramAiSession).where(TelegramAiSession.id == st.active_session_id))).scalar_one_or_none()
            if sess:
                await _set_admin_ui_state(db, chat_id, mode="ai_chat", active_session_id=sess.id)
                msgs = await _load_ai_messages(db, sess.id, limit=8)
                tail = "\n".join([f"{'👤' if m.role=='user' else '🤖'} {_html.escape((m.content or '')[:180])}" for m in msgs[-6:]]) or "(بدون پیام)"
                await _send(chat_id, f"💬 <b>ادامه جلسه</b>\nعنوان: <b>{_html.escape(sess.title[:80])}</b>\n\n{tail}\n\nپیام جدید را بفرستید.", _admin_session_markup())
                return True
        await _send(chat_id, "جلسه فعالی پیدا نشد. از History Session یکی را انتخاب کنید یا New Session بزنید.", _admin_navbar_markup())
        return True

    # history selection by number
    st = await _get_or_create_admin_ui_state(db, chat_id)
    if st.mode == "history" and clean_text.isdigit():
        page_rows, p, _pages = await _list_ai_sessions(db, chat_id, st.history_page or 0)
        idx = int(clean_text) - 1
        if 0 <= idx < len(page_rows):
            sess = page_rows[idx]
            await _set_admin_ui_state(db, chat_id, mode="ai_chat", active_session_id=sess.id)
            msgs = await _load_ai_messages(db, sess.id, limit=10)
            tail = "\n".join([f"{'👤' if m.role=='user' else '🤖'} {_html.escape((m.content or '')[:220])}" for m in msgs[-8:]]) or "(هنوز پیامی ثبت نشده)"
            await _send(chat_id, f"🕘 <b>جلسه باز شد</b>\nعنوان: <b>{_html.escape(sess.title[:90])}</b>\n🆔 <code>{sess.id[:8]}</code>\n\n{tail}\n\nبرای ادامه پیام بفرستید.", _admin_session_markup())
            return True
        await _send(chat_id, "شماره جلسه نامعتبر است. دوباره شماره را از لیست انتخاب کنید.", _admin_history_markup())
        return True

    # active AI chat message (admin-only, real model call)
    if st.mode == "ai_chat" and st.active_session_id and clean_text and not clean_text.startswith("/"):
        # avoid hijacking known button labels handled above
        sess = (await db.execute(select(TelegramAiSession).where(TelegramAiSession.id == st.active_session_id))).scalar_one_or_none()
        if not sess:
            await _set_admin_ui_state(db, chat_id, mode="menu", active_session_id=None)
            await _send(chat_id, "جلسه پیدا نشد. یک New Session بسازید.", _admin_navbar_markup())
            return True
        await _append_ai_message(db, sess.id, "user", clean_text)
        history_msgs = await _load_ai_messages(db, sess.id, limit=20)
        llm_messages = [{"role":"system","content":"You are IBO-TS admin assistant. Reply clearly and safely. Never reveal secrets/tokens/keys. If asked for trading/financial destructive action, refuse and suggest safe admin review."}]
        for m in history_msgs:
            if m.role in ("user","assistant"):
                llm_messages.append({"role": m.role, "content": m.content})
        ok, answer = await _call_openai_chat(llm_messages)
        if ok:
            await _append_ai_message(db, sess.id, "assistant", answer)
            await _send(chat_id, f"🤖 {_html.escape(answer[:3800])}", _admin_session_markup())
        else:
            await _send(chat_id, f"⚠️ {_html.escape(answer[:1000])}", _admin_session_markup())
        return True

    if clean_text in ("📬 صندوق تیکت‌ها و پیام‌ها", "/tickets"):
        res = await db.execute(select(SupportMessage).order_by(SupportMessage.id.desc()).limit(5))
        tickets = res.scalars().all()
        if not tickets:
            await _send(chat_id, "📬 هیچ پیام یا تیکت پشتیبانی جدیدی در سامانه یافت نشد.", _admin_navbar_markup())
            return True
        lines = ["📬 <b>آخرین پیام‌ها و تیکت‌های پشتیبانی کاربران:</b>\n"]
        for t in tickets:
            status_icon = "🟢 پاسخ داده شد" if t.status == "replied" else "🔴 در انتظار پاسخ"
            lines.append(
                f"📌 <b>تیکت #{t.id}</b> | {status_icon}\n"
                f"👤 <b>فرستنده:</b> {_html.escape(t.sender_name or 'کاربر')}\n"
                f"📧 <b>ایمیل:</b> <code>{_html.escape(t.sender_email)}</code>\n"
                f"📝 <b>موضوع:</b> {_html.escape(t.subject)}\n"
                f"💬 <b>پیام:</b> {_html.escape(t.message[:120])}...\n"
                f"✍️ <i>پاسخ با دستور:</i> <code>/reply {t.id} متن پاسخ</code>\n"
            )
        await _send(chat_id, "\n".join(lines), _admin_navbar_markup())
        return True

    elif clean_text in ("🔑 آخرین کدهای تأیید 6 رقمی", "/otps"):
        res = await db.execute(select(EmailOtp).order_by(EmailOtp.id.desc()).limit(5))
        otps = res.scalars().all()
        if not otps:
            await _send(chat_id, "🔑 هیچ کد تأیید اخیری در پایگاه داده ثبت نشده است.", _admin_navbar_markup())
            return True
        lines = ["🔑 <b>آخرین کدهای تأیید 6 رقمی صادر شده:</b>\n"]
        for o in otps:
            st = "تأییدشده" if o.is_verified else "در انتظار مصرف"
            lines.append(
                f"📧 <b>ایمیل:</b> <code>{_html.escape(o.email)}</code>\n"
                f"🔢 <b>کد:</b> <code>{o.code}</code> | وضعیت: {st}\n"
                f"⏰ <b>تاریخ:</b> {str(o.created_at)[:19]}\n"
            )
        await _send(chat_id, "\n".join(lines), _admin_navbar_markup())
        return True

    elif clean_text in ("✉️ ارسال ایمیل رسمی", "/sendmail_help"):
        guide = (
            "✉️ <b>ارسال ایمیل رسمی با دامنه ibo-ts.com</b>\n\n"
            "شما می‌توانید بدون خروج از تلگرام، مستقیماً به هر کاربری ایمیل رسمی ارسال فرمایید:\n\n"
            "فرمت دستور:\n"
            "<code>/sendmail user@example.com | موضوع ایمیل | متن پیام رسمی</code>\n\n"
            "نمونه:\n"
            "<code>/sendmail user@gmail.com | پاسخ درخواست VIP | حساب کاربری شما با موفقیت به پلن حرفه‌ای ارتقا یافت.</code>"
        )
        await _send(chat_id, guide, _admin_navbar_markup())
        return True

    elif cmd == "/sendmail":
        parts = [p.strip() for p in payload.split("|")]
        if len(parts) < 3 or "@" not in parts[0]:
            await _send(
                chat_id,
                "⚠️ فرمت ارسال نامعتبر است.\nلطفاً به این صورت ارسال فرمایید:\n<code>/sendmail user@example.com | موضوع | متن</code>",
                _admin_navbar_markup()
            )
            return True
        target_email, subject, body = parts[0], parts[1], parts[2]
        from core.email_service import send_system_email
        html_body = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;padding:20px;background:#f8fafc;border-radius:10px;">
          <h3 style="color:#4f46e5;">پیام رسمی از سامانه IBO-TS</h3>
          <p style="white-space:pre-wrap;">{_html.escape(body)}</p>
          <hr style="border:none;border-top:1px solid #e2e8f0;margin:16px 0;">
          <p style="font-size:12px;color:#64748b;">تیم مدیریت و پشتیبانی IBO-TS · <a href="https://ibo-ts.com">ibo-ts.com</a></p>
        </div>"""
        sent = await asyncio.to_thread(send_system_email, target_email, subject, body, html_body, from_address="info@ibo-ts.com")
        if sent:
            await _send(chat_id, f"✅ ایمیل رسمی با موفقیت به <code>{target_email}</code> ارسال گردید.", _admin_navbar_markup())
        else:
            await _send(chat_id, f"⚠️ ارسال ایمیل به <code>{target_email}</code> با خطا مواجه شد یا سرور SMTP تنظیم نشده است.", _admin_navbar_markup())
        return True

    elif cmd == "/reply":
        parts = payload.strip().split(" ", 1)
        if len(parts) < 2 or not parts[0].isdigit():
            await _send(chat_id, "⚠️ فرمت معتبر: <code>/reply شماره_تیکت متن_پاسخ</code>", _admin_navbar_markup())
            return True
        ticket_id = int(parts[0])
        reply_body = parts[1].strip()
        res = await db.execute(select(SupportMessage).where(SupportMessage.id == ticket_id))
        ticket = res.scalar_one_or_none()
        if not ticket:
            await _send(chat_id, f"❌ تیکتی با شماره #{ticket_id} یافت نشد.", _admin_navbar_markup())
            return True
        ticket.status = "replied"
        ticket.reply_text = reply_body
        await db.commit()

        from core.auth_utils import send_support_reply_email
        await asyncio.to_thread(send_support_reply_email, ticket.sender_email, ticket.subject, reply_body)
        await _send(
            chat_id,
            f"✅ پاسخ تیکت #{ticket_id} با موفقیت در سیستم ثبت و به ایمیل <code>{ticket.sender_email}</code> ارسال شد.",
            _admin_navbar_markup()
        )
        return True

    elif clean_text in ("🌐 وضعیت ایمیل/کلودفلر", "🌐 وضعیت هاست ایمیل و کلودفلر", "/email_status"):
        smtp_configured = bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER"))
        resend_ir = "set" if os.getenv("RESEND_API_KEY_IR") else "missing"
        resend_com = "set" if os.getenv("RESEND_API_KEY_COM") else "missing"
        status_text = (
            "🌐 <b>وضعیت ایمیل / دامنه</b>\n\n"
            f"• SMTP: {'فعال' if smtp_configured else 'تنظیم نشده/ناقص'}\n"
            f"• RESEND_API_KEY_IR: {resend_ir}\n"
            f"• RESEND_API_KEY_COM: {resend_com}\n"
            "• دامنه ایران: ibo-ts.ir (FA/RTL)\n"
            "• دامنه بین‌الملل: ibo-ts.com (EN/LTR)\n"
            "• مقصد Forward ثبت‌شده در کد: iran.coin0916@gmail.com\n\n"
            "برای وضعیت واقعی لحظه‌ای Cloudflare/Resend، بررسی داشبورد/لاگ لازم است (این پیام فقط وضعیت تنظیمات محیط را نشان می‌دهد)."
        )
        await _send(chat_id, status_text, _admin_navbar_markup())
        return True

    elif clean_text in ("📊 گزارش وضعیت سرور", "/stats"):
        from api.routes.auth_routes import User
        from sqlalchemy import func
        user_cnt = (await db.execute(select(func.count()).select_from(User))).scalar() or 0
        sub_cnt = (await db.execute(select(func.count()).select_from(Subscription).where(Subscription.payment_status == 'active'))).scalar() or 0
        stats_text = (
            "📊 <b>گزارش وضعیت لحظه‌ای سامانه IBO-TS</b>\n\n"
            f"👥 <b>تعداد کل کاربران ثبت‌شده:</b> {user_cnt}\n"
            f"💎 <b>تعداد اشتراک‌های فعال:</b> {sub_cnt}\n"
            f"🤖 <b>ربات سیگنال‌دهی تلگرام:</b> فعال\n"
            f"🛡 <b>دروازه امنیتی دی‌ان‌اس:</b> کلودفلر فعال\n"
            f"⏰ <b>زمان هماهنگ سرور UTC:</b> {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')}"
        )
        await _send(chat_id, stats_text, _admin_navbar_markup())
        return True

    elif clean_text in ("🎧 تست پیام‌رسان هوشمند", "/test_messenger"):
        await _send(
            chat_id,
            "✅ <b>پیام‌رسان هوشمند مدیریت کاملاً آنلاین و فعال است.</b>\n"
            "تمام کدهای 6 رقمی و پیام‌های ارسالی کاربران به صورت آنی در این پنجره نمایش داده خواهند شد.",
            _admin_navbar_markup()
        )
        return True

    elif cmd in ("/admin", "/menu") or (cmd == "/start" and not payload):
        await _set_admin_ui_state(db, chat_id, mode="menu")
        await _send(
            chat_id,
            "🎛 <b>منوی مدیریت IBO-TS</b>\n\n"
            "از دکمه‌ها استفاده کنید:\n"
            "• 🆕 New Session: شروع گفت‌وگوی واقعی AI\n"
            "• 🕘 History Session: دیدن/ادامه جلسه‌های قبلی\n"
            "• سایر دکمه‌ها: وضعیت سیستم، تیکت، OTP، ایمیل.",
            _admin_navbar_markup()
        )
        return True

    return False

@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    active_secret = os.getenv("TELEGRAM_WEBHOOK_SECRET", "").strip() or WEBHOOK_SECRET
    app_env = os.getenv("APP_ENV", "production").lower()
    if active_secret:
        if not hmac.compare_digest((x_telegram_bot_api_secret_token or ""), active_secret):
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    elif app_env in ("production", "prod"):
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="TELEGRAM_WEBHOOK_SECRET is mandatory in production environment"
        )
    try:
        update = await request.json()
    except Exception as exc:
        logger.debug("suppressed exception in telegram_routes.py: %s", exc)
        return {"ok": True}
    cm = update.get("my_chat_member")
    if isinstance(cm, dict):
        chat = cm.get("chat") or {}
        new_member = cm.get("new_chat_member") or {}
        if chat.get("type") == "channel" and \
                new_member.get("status") in ("administrator", "creator"):
            try:
                await _discover_channel(chat)
            except Exception as exc:  # noqa: BLE001
                _log(f"channel discovery error: {exc}")
    cq = update.get("callback_query")
    if isinstance(cq, dict):
        cq_chat = str((((cq.get("message") or {}).get("chat")) or {}).get("id") or "")
        if cq_chat == ADMIN_CHAT_ID:
            try:
                from core import agent_admin_bot
                new_mode = await agent_admin_bot.handle_callback(db, cq)
                if new_mode:
                    await _set_admin_ui_state(db, cq_chat, mode=new_mode, active_session_id=None)
            except Exception as exc:  # noqa: BLE001
                _log(f"agent callback error: {type(exc).__name__}: {exc}")
        return {"ok": True}
    msg = update.get("message")
    if isinstance(msg, dict) and msg.get("from") and not (msg.get("from") or {}).get("is_bot"):
        chat_id = str((msg.get("chat") or {}).get("id") or "")
        voice = msg.get("voice") or msg.get("audio")
        if voice and chat_id == ADMIN_CHAT_ID:
            await _send(chat_id, "ℹ️ پیام صوتی دریافت شد. پردازش صوتی ارکستراتور غیرفعال است.", _admin_navbar_markup())
            return {"ok": True}

        text = str(msg.get("text") or "").strip()
        if await _handle_admin_message(db, msg, text):
            return {"ok": True}
        cmd, _, payload = text.partition(" ")
        cmd = cmd.split("@")[0].lower()
        try:
            if cmd == "/start":
                await _handle_start(db, msg, payload.strip())
            elif cmd == "/status":
                await _handle_status(db, msg)
            elif cmd == "/signals":
                await _handle_signals(db, msg)
            elif cmd in ("/vip", "/subscribe"):
                await _send(msg.get("chat", {}).get("id"),
                            "💎 خرید اشتراک از طریق سایت:\n" f"{SITE_URL}/#pricing", _app_markup())
            elif cmd == "/app":
                await _send(msg.get("chat", {}).get("id"), "📱 مینیاپ IBO-TS:", _app_markup())
            elif cmd == "/support":
                await _send(msg.get("chat", {}).get("id"),
                            f"🎧 پشتیبانی: {SITE_URL}\n(بخش تیکت پشتیبانی داخل مینیاپ)", _app_markup())
        except Exception as exc:  # noqa: BLE001
            _log(f"webhook handler error: {exc}")
    return {"ok": True}


@router.post("/link-code")
async def create_link_code(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    code = secrets.token_hex(4)
    db.add(TelegramLinkCode(
        code=code, user_id=user.id,
        expires_at=get_utc_now() + timedelta(seconds=LINK_TTL),
    ))
    await db.commit()
    return {
        "status": "success",
        "code": code,
        "deep_link": f"https://t.me/{BOT_USERNAME}?start=link_{code}",
        "expires_in": LINK_TTL,
    }


@router.post("/link-initdata")
async def link_initdata(
    request: Request,
    init_data: Optional[str] = Header(None, alias="X-Telegram-Init-Data"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    raw = init_data or ""
    if not raw:
        try:
            body = await request.json()
            raw = str(body.get("initData") or "")
        except Exception as exc:
            logger.debug("suppressed exception in telegram_routes.py: %s", exc)
            raw = ""
    tg_user = verify_init_data(raw) or {}
    if not tg_user.get("id"):
        raise HTTPException(status_code=400, detail="initData نامعتبر یا منقضی است.")
    await _upsert_link(db, user.id, tg_user)
    sub = await _subscription_status(db, user.id)
    return {"status": "success", "linked": True, "subscription": sub}


@router.post("/unlink")
async def telegram_unlink(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    res = await db.execute(select(TelegramLink).where(TelegramLink.user_id == user.id))
    for link in res.scalars().all():
        link.is_active = False
    await db.commit()
    return {"status": "success", "linked": False}


@router.get("/me")
async def telegram_me(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    res = await db.execute(
        select(TelegramLink).where(and_(
            TelegramLink.user_id == user.id, TelegramLink.is_active.is_(True)))
    )
    link = res.scalars().first()
    sub = await _subscription_status(db, user.id)
    return {
        "status": "success",
        "linked": link is not None,
        "tg_username": link.tg_username if link else None,
        "subscription": sub,
        "bot_username": BOT_USERNAME,
        "mini_app_url": MINI_APP_URL,
    }


@router.get("/health")
async def telegram_health() -> Dict[str, Any]:
    return {
        "status": "success",
        "enabled": bool(BOT_TOKEN or BOT_USERNAME),
        "bot_username": BOT_USERNAME,
        "webhook_secret_set": bool(WEBHOOK_SECRET),
    }


@router.get("/channel-access")
async def telegram_channel_access(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    """Provides the VIP private Telegram channel link ONLY to active subscribers."""
    sub = await _subscription_status(db, user.id)
    if not sub.get("active"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="کانال تلگرام به‌صورت کاملاً خصوصی (Private) بوده و دسترسی به آن مختص مشترکین VIP است.",
        )
    return {
        "status": "success",
        "has_access": True,
        "is_private": True,
        "channel_title": "IBO-TS",
        "invite_link": _channel_link(),
        "subscription": sub,
    }
