"""Push notifications subscription endpoint for browser PWA and mobile apps."""

import os
from fastapi import APIRouter, Depends, Header
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import PushSubscription
from core.auth_utils import verify_access_token

router = APIRouter(prefix="/api/v1/notifications", tags=["Push Notifications"])


class PushSubscriptionRequest(BaseModel):
    endpoint: str
    p256dh: Optional[str] = None
    auth: Optional[str] = None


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

