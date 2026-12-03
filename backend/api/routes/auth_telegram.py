import logging
"""Telegram login endpoints — extracted from auth_routes.py (fix: module split).

Contains:
  - Telegram Login Widget payload verification (HMAC of bot token)
  - Telegram Mini App initData verification (delegated to telegram_routes)
  - User/TelegramLink provisioning and deep-link login sessions

The router has NO prefix; it is included by auth_routes.router which already
sets prefix="/api/v1/auth", so route paths here are relative.
"""

import datetime
import hashlib
import hmac
import secrets
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import (
    User,
    TelegramLink,
    TelegramLoginSession,
    get_utc_now,
    ensure_aware,
)
from core.auth_utils import create_access_token

router = APIRouter(tags=["Authentication & Identity"])
logger = logging.getLogger(__name__)



class TelegramAuthRequest(BaseModel):
    """Login with Telegram: classic Login Widget payload OR Mini App initData."""
    id: Optional[int] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    username: Optional[str] = None
    photo_url: Optional[str] = None
    auth_date: Optional[int] = None
    hash: Optional[str] = None
    init_data: Optional[str] = None   # window.Telegram.WebApp.initData (Mini App mode)


class AuthResponse(BaseModel):
    status: str
    token: Optional[str] = None
    user: Optional[dict] = None
    message: str
    dev_otp: Optional[str] = None


def _verify_widget_payload(data: dict) -> Optional[dict]:
    """Classic Login Widget check: HMAC-SHA256(SHA256(bot_token), data_check_string)."""
    from api.routes.telegram_routes import BOT_TOKEN
    if not BOT_TOKEN:
        return None
    try:
        tg_id = int(data.get("id") or 0)
        auth_date = int(data.get("auth_date") or 0)
        received = str(data.get("hash") or "")
        if tg_id <= 0 or auth_date <= 0 or not received:
            return None
        age = datetime.datetime.now(datetime.timezone.utc).timestamp() - auth_date
        if age > 3600 or age < -300:   # replay window + small clock skew
            return None
        fields = {k: str(v) for k, v in data.items()
                  if k not in ("hash", "init_data") and v is not None and v != ""}
        if "id" not in fields:
            return None
        dcs = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
        secret_key = hashlib.sha256(BOT_TOKEN.encode()).digest()
        calc = hmac.new(secret_key, dcs.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received):
            return None
        return {"id": str(tg_id),
                "first_name": data.get("first_name") or "",
                "last_name": data.get("last_name") or "",
                "username": data.get("username") or "",
                "photo_url": data.get("photo_url") or ""}
    except Exception as exc:
        logger.debug("suppressed exception in auth_telegram.py: %s", exc)
        return None


async def _reconcile_telegram_link(db: AsyncSession, user: Optional[User], link: Optional[TelegramLink],
                                   tg: dict) -> User:
    """Find-or-create the User behind a verified Telegram identity and keep the
    TelegramLink row in sync. Handles the IntegrityError race with a re-query."""
    tg_id = str(tg.get("id") or "")
    username = str(tg.get("username") or "")[:64]
    first_name = str(tg.get("first_name") or "").strip()[:128]
    last_name = str(tg.get("last_name") or "").strip()[:128]
    full_name = f"{first_name} {last_name}".strip() or username or f"TG {tg_id}"

    if user is None:
        user = (await db.execute(
            select(User).where(User.id == f"tg_{tg_id}"))).scalar_one_or_none()
    if user is None:
        user = User(id=f"tg_{tg_id}", email=f"tg{tg_id}@telegram.ibo-ts.com",
                    auth_provider="telegram_login", full_name=full_name,
                    password_hash=None, is_verified=True, is_active=True, role="user")
        db.add(user)
    elif user.auth_provider == "telegram_login":
        user.full_name = full_name

    if link is None:
        db.add(TelegramLink(user_id=user.id, chat_id=tg_id,
                            tg_username=username or None,
                            tg_first_name=first_name or None, is_active=True))
    else:
        link.user_id = user.id
        link.tg_username = username or link.tg_username
        link.tg_first_name = first_name or link.tg_first_name
        link.is_active = True

    try:
        await db.commit()
    except IntegrityError:
        await db.rollback()
        user = (await db.execute(
            select(User).where(User.id == f"tg_{tg_id}"))).scalar_one_or_none()
        link = (await db.execute(
            select(TelegramLink).where(TelegramLink.chat_id == tg_id))).scalar_one_or_none()
        if user is None and link is not None:
            user = (await db.execute(
                select(User).where(User.id == link.user_id))).scalar_one_or_none()
        if user is None:
            raise HTTPException(status_code=500,
                                detail="خطا در ورود با تلگرام. لطفاً دوباره تلاش کنید.")
        if link is None:
            db.add(TelegramLink(user_id=user.id, chat_id=tg_id,
                                tg_username=username or None,
                                tg_first_name=first_name or None, is_active=True))
            try:
                await db.commit()
            except IntegrityError:
                await db.rollback()
    return user


async def _send_telegram_welcome(db: AsyncSession, user: User, tg_id: str) -> None:
    """Best-effort welcome DM: subscribes get VIP-channel CTA, others a plain hello."""
    try:
        import asyncio
        import html as _html
        from api.routes.telegram_routes import _send, _app_markup, _subscription_status
        safe_name = _html.escape(user.full_name or "کاربر گرامی")
        sub = await _subscription_status(db, user.id)
        is_sub = bool(sub.get("active"))
        if is_sub:
            welcome_msg = (
                f"👋 سلام <b>{safe_name}</b> عزیز، خوش آمدید!\n\n"
                "✅ احراز هویت حساب شما در <b>IBO-TS</b> با موفقیت انجام شد.\n"
                "💎 اشتراک VIP شما فعال است؛ برای عضویت در کانال خصوصی سیگنال‌ها از دکمه زیر استفاده فرمایید:"
            )
        else:
            welcome_msg = (
                f"👋 سلام <b>{safe_name}</b> عزیز، خوش آمدید!\n\n"
                "✅ ورود شما به سامانه <b>IBO-TS</b> با موفقیت انجام شد.\n"
                "🔒 کانال سیگنال‌ها کاملاً خصوصی بوده و پس از فعال‌سازی اشتراک VIP در دسترس قرار می‌گیرد."
            )
        asyncio.create_task(_send(tg_id, welcome_msg, _app_markup(is_subscribed=is_sub)))
    except Exception as exc:
        logger.debug("suppressed exception in auth_telegram.py: %s", exc)
        pass


async def provision_or_login_telegram_user(db: AsyncSession, tg: dict) -> tuple:
    """Provisions or updates a user from verified Telegram data, binds TelegramLink,
    sends welcome notification, and returns (user, token, photo_url)."""
    tg_id = str(tg.get("id") or "")
    if not tg_id.isdigit():
        raise HTTPException(status_code=401, detail="شناسه تلگرام نامعتبر است.")

    photo_url = str(tg.get("photo_url") or "")
    if not photo_url.startswith("https://"):
        photo_url = ""

    link = (await db.execute(
        select(TelegramLink).where(TelegramLink.chat_id == tg_id))).scalar_one_or_none()
    user = None
    if link:
        user = (await db.execute(
            select(User).where(User.id == link.user_id))).scalar_one_or_none()
        if user and not user.is_active:
            raise HTTPException(status_code=401,
                                detail="حساب کاربری شما غیرفعال شده است. با پشتیبانی تماس بگیرید.")

    user = await _reconcile_telegram_link(db, user, link, tg)
    await _send_telegram_welcome(db, user, tg_id)

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return user, token, photo_url


@router.post("/telegram/request-session")
async def request_telegram_login_session(db: AsyncSession = Depends(get_db)):
    """Creates a short-lived login session for web/app Telegram bot deep-link authentication."""
    from api.routes.telegram_routes import BOT_TOKEN, BOT_USERNAME
    if not BOT_TOKEN:
        raise HTTPException(status_code=503, detail="ورود با تلگرام در حال حاضر در دسترس نیست.")
    bot_name = (BOT_USERNAME or "IBOTradingSignalsBot").replace("@", "")
    sess_token = "tg_sess_" + secrets.token_urlsafe(16)
    expires_at = get_utc_now() + datetime.timedelta(minutes=5)
    sess = TelegramLoginSession(token=sess_token, expires_at=expires_at, status="pending")
    db.add(sess)
    await db.commit()
    deep_link = f"https://t.me/{bot_name}?start=login_{sess_token}"
    tg_link = f"tg://resolve?domain={bot_name}&start=login_{sess_token}"
    return {
        "status": "success",
        "token": sess_token,
        "bot_username": bot_name,
        "deep_link": deep_link,
        "tg_link": tg_link
    }


@router.get("/telegram/check-session")
async def check_telegram_login_session(token: str, db: AsyncSession = Depends(get_db)):
    """Polls status of a Telegram login session."""
    if not token:
        raise HTTPException(status_code=400, detail="توکن الزامی است.")
    sess = (await db.execute(
        select(TelegramLoginSession).where(TelegramLoginSession.token == token))).scalar_one_or_none()
    if not sess:
        return {"status": "not_found"}
    if ensure_aware(sess.expires_at) < get_utc_now():
        sess.status = "expired"
        await db.commit()
        return {"status": "expired"}
    if sess.status == "authenticated" and sess.jwt_token:
        user = (await db.execute(
            select(User).where(User.id == sess.user_id))).scalar_one_or_none()
        return {
            "status": "authenticated",
            "token": sess.jwt_token,
            "user": {
                "id": user.id if user else sess.user_id,
                "email": user.email if user else "",
                "full_name": user.full_name if user else "",
                "role": user.role if user else "user"
            }
        }
    return {"status": "pending"}


@router.post("/telegram", response_model=AuthResponse)
async def telegram_sso_login(req: TelegramAuthRequest, db: AsyncSession = Depends(get_db)):
    """Login with Telegram (Web Login Widget payload or Mini App initData)."""
    from api.routes.telegram_routes import BOT_TOKEN, verify_init_data

    if not BOT_TOKEN:
        raise HTTPException(status_code=503,
                            detail="ورود با تلگرام در حال حاضر در دسترس نیست.")

    if req.init_data:
        tg = verify_init_data(req.init_data, max_age_sec=3600)
        if not tg or not tg.get("id"):
            raise HTTPException(status_code=401,
                                detail="اطلاعات ورود تلگرام نامعتبر یا منقضی شده است.")
    else:
        tg = _verify_widget_payload(req.model_dump())
        if not tg:
            raise HTTPException(status_code=401,
                                detail="امضای تلگرام نامعتبر است. دوباره تلاش کنید.")

    user, token, photo_url = await provision_or_login_telegram_user(db, tg)
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email,
                              "full_name": user.full_name, "role": user.role,
                              "auth_provider": user.auth_provider,
                              "photo_url": photo_url},
                        message="ورود با تلگرام موفقیت‌آمیز بود.")
