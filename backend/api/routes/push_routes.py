"""Push notifications subscription & user notification preferences endpoint."""

import os
from typing import Optional
from fastapi import APIRouter, Depends, Header, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import PushSubscription, User, UserNotificationSettings, Subscription, TelegramLink, get_utc_now
from core.auth_utils import verify_access_token
from api.routes.auth_routes import get_current_user

router = APIRouter(prefix="/api/v1/notifications", tags=["Push Notifications & Signal Preferences"])


class PushSubscriptionRequest(BaseModel):
    endpoint: str
    p256dh: Optional[str] = None
    auth: Optional[str] = None


class NotificationSettingsRequest(BaseModel):
    tg_channel_enabled: Optional[bool] = True
    tg_bot_enabled: Optional[bool] = True
    push_enabled: Optional[bool] = True
    min_confidence: Optional[int] = Field(default=70, ge=50, le=95)
    market_filter: Optional[str] = "all"  # all | futures | spot
    sound_alerts: Optional[bool] = True


@router.get("/vapid-public-key")
async def get_vapid_public_key():
    """Returns the VAPID public key for browser PushManager subscription."""
    return {
        "status": "success",
        "public_key": os.getenv("VAPID_PUBLIC_KEY", "")
    }


@router.post("/subscribe")
async def register_push_subscription(
    req: PushSubscriptionRequest,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    """Registers a browser Web Push or FCM token for instant trading signal alerts."""
    user_id = None
    if authorization and authorization.startswith("Bearer "):
        tok = authorization.split(" ", 1)[1]
        payload = verify_access_token(tok)
        if payload:
            user_id = payload.get("sub")

    stmt = select(PushSubscription).where(PushSubscription.endpoint == req.endpoint)
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()

    if not existing:
        sub = PushSubscription(
            endpoint=req.endpoint,
            p256dh=req.p256dh,
            auth=req.auth,
            user_id=user_id,
        )
        db.add(sub)
    elif user_id and existing.user_id != user_id:
        existing.user_id = user_id

    await db.commit()

    return {
        "status": "success",
        "message": "دستگاه شما با موفقیت برای دریافت پوش‌نوتیفیکیشن سیگنال‌های زنده ثبت شد."
    }


@router.get("/settings")
async def get_notification_settings(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Fetches user notification preferences, Telegram linkage, and VIP private channel access."""
    # Check active subscription
    now = get_utc_now()
    sub_res = await db.execute(
        select(Subscription).where(and_(
            Subscription.user_id == current_user.id,
            Subscription.payment_status == "active",
            Subscription.expires_at > now,
        )).order_by(Subscription.expires_at.desc())
    )
    sub = sub_res.scalars().first()
    has_sub = sub is not None

    # Check Telegram Link
    tg_res = await db.execute(
        select(TelegramLink).where(and_(
            TelegramLink.user_id == current_user.id,
            TelegramLink.is_active.is_(True),
        ))
    )
    tg_link = tg_res.scalars().first()

    # VIP Private Channel access policy: invite link only provided to active subscribers
    from api.routes.telegram_routes import _channel_link
    channel_link = _channel_link() if has_sub else None

    # Fetch or initialize settings
    sett_res = await db.execute(
        select(UserNotificationSettings).where(UserNotificationSettings.user_id == current_user.id)
    )
    settings = sett_res.scalars().first()
    if not settings:
        settings = UserNotificationSettings(
            user_id=current_user.id,
            tg_channel_enabled=True,
            tg_bot_enabled=True,
            push_enabled=True,
            min_confidence=70,
            market_filter="all",
            sound_alerts=True,
        )
        db.add(settings)
        await db.commit()

    return {
        "status": "success",
        "has_active_subscription": has_sub,
        "channel_invite_link": channel_link,
        "channel_is_private": True,
        "telegram_connected": tg_link is not None,
        "telegram_username": tg_link.tg_username if tg_link else None,
        "settings": {
            "tg_channel_enabled": bool(settings.tg_channel_enabled),
            "tg_bot_enabled": bool(settings.tg_bot_enabled),
            "push_enabled": bool(settings.push_enabled),
            "min_confidence": int(settings.min_confidence or 70),
            "market_filter": str(settings.market_filter or "all"),
            "sound_alerts": bool(settings.sound_alerts),
        }
    }


@router.post("/settings")
async def update_notification_settings(
    req: NotificationSettingsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Updates user notification preferences (Telegram channel, bot, push, filters)."""
    sett_res = await db.execute(
        select(UserNotificationSettings).where(UserNotificationSettings.user_id == current_user.id)
    )
    settings = sett_res.scalars().first()
    if not settings:
        settings = UserNotificationSettings(user_id=current_user.id)
        db.add(settings)

    if req.tg_channel_enabled is not None:
        settings.tg_channel_enabled = req.tg_channel_enabled
    if req.tg_bot_enabled is not None:
        settings.tg_bot_enabled = req.tg_bot_enabled
    if req.push_enabled is not None:
        settings.push_enabled = req.push_enabled
    if req.min_confidence is not None:
        settings.min_confidence = req.min_confidence
    if req.market_filter is not None:
        settings.market_filter = req.market_filter.lower().strip()
    if req.sound_alerts is not None:
        settings.sound_alerts = req.sound_alerts

    await db.commit()

    return {
        "status": "success",
        "message": "تنظیمات اطلاع‌رسانی و ارسال سیگنال‌ها با موفقیت ذخیره شد.",
        "settings": {
            "tg_channel_enabled": settings.tg_channel_enabled,
            "tg_bot_enabled": settings.tg_bot_enabled,
            "push_enabled": settings.push_enabled,
            "min_confidence": settings.min_confidence,
            "market_filter": settings.market_filter,
            "sound_alerts": settings.sound_alerts,
        }
    }
