"""Push notifications subscription endpoint for browser PWA and mobile apps."""

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import PushSubscription
from api.routes.auth_routes import get_current_user, User

router = APIRouter(prefix="/api/v1/notifications", tags=["Push Notifications"])


class PushSubscriptionRequest(BaseModel):
    endpoint: str
    p256dh: Optional[str] = None
    auth: Optional[str] = None


@router.post("/subscribe")
async def register_push_subscription(
    req: PushSubscriptionRequest,
    db: AsyncSession = Depends(get_db)
):
    """Registers a browser Web Push or FCM token for instant trading signal alerts."""
    stmt = select(PushSubscription).where(PushSubscription.endpoint == req.endpoint)
    res = await db.execute(stmt)
    existing = res.scalar_one_or_none()

    if not existing:
        sub = PushSubscription(
            endpoint=req.endpoint,
            p256dh=req.p256dh,
            auth=req.auth
        )
        db.add(sub)
        await db.commit()

    return {
        "status": "success",
        "message": "دستگاه شما با موفقیت برای دریافت پوش‌نوتیفیکیشن سیگنال‌های زنده ثبت شد."
    }
