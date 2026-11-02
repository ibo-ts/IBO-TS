"""Telegram integration endpoints: bot webhook, Mini App linking, status.

Security:
  - Webhook requests must carry the exact X-Telegram-Bot-Api-Secret-Token value.
  - Account linking requires a valid platform JWT:
      * /link-code     -> deep link t.me/<bot>?start=link_<code> (code TTL 15m)
      * /link-initdata -> direct binding from the Mini App (signed initData)
"""
from __future__ import annotations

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
    Subscription, TelegramLink, TelegramLinkCode, TelegramLoginSession, get_utc_now, ensure_aware,
)

router = APIRouter(prefix="/api/v1/telegram", tags=["Telegram"])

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
    except Exception:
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
    except Exception:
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
    except Exception:  # noqa: BLE001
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


@router.post("/webhook")
async def telegram_webhook(
    request: Request,
    x_telegram_bot_api_secret_token: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> Dict[str, Any]:
    if WEBHOOK_SECRET and not hmac.compare_digest(
            (x_telegram_bot_api_secret_token or ""), WEBHOOK_SECRET):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="forbidden")
    try:
        update = await request.json()
    except Exception:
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
    msg = update.get("message")
    if isinstance(msg, dict) and msg.get("from") and not (msg.get("from") or {}).get("is_bot"):
        text = str(msg.get("text") or "").strip()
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
        except Exception:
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
