"""Admin Panel endpoints: Edit subscription prices, inspect active bots, and manage support tickets."""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from typing import List, Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, PricingPlan, SupportMessage, Subscription, UserTradingSettings
from api.routes.auth_routes import get_current_user

router = APIRouter(prefix="/api/v1/admin", tags=["Admin Panel"])


async def require_admin_user(current_user: User = Depends(get_current_user)) -> User:
    """Restricts access exclusively to administrators."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="دسترسی غیرمجاز: این بخش منحصراً متعلق به پنل مدیریت سامانه می‌باشد."
        )
    return current_user


class UpdatePlanPriceRequest(BaseModel):
    base_price_toman: int = Field(..., ge=0, le=100_000_000)
    base_price_usdt: int = Field(..., ge=0, le=1_000_000)
    bot_addon_price_toman: int = Field(..., ge=0, le=100_000_000)
    bot_addon_price_usdt: int = Field(..., ge=0, le=1_000_000)
    discount_label: Optional[str] = Field(None, max_length=128)
    is_popular: Optional[bool] = False
    is_active: Optional[bool] = True


class ReplySupportMessageRequest(BaseModel):
    ticket_id: int
    reply_text: str


@router.get("/stats")
async def get_admin_dashboard_stats(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves high-level platform statistics for the administrator."""
    # Count users
    users_count = await db.scalar(select(func.count(User.id)))
    # Count active subscriptions
    active_subs_count = await db.scalar(
        select(func.count(Subscription.id)).where(Subscription.payment_status == "active")
    )
    # Count active auto-bots
    active_bots_count = await db.scalar(
        select(func.count(UserTradingSettings.id)).where(UserTradingSettings.bot_enabled == True)
    )
    # Count unread support tickets
    unread_tickets_count = await db.scalar(
        select(func.count(SupportMessage.id)).where(SupportMessage.status == "unread")
    )

    return {
        "status": "success",
        "stats": {
            "total_users": users_count or 0,
            "active_subscriptions": active_subs_count or 0,
            "active_auto_bots": active_bots_count or 0,
            "unread_support_tickets": unread_tickets_count or 0
        }
    }


@router.get("/plans")
async def get_editable_plans(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Lists all pricing plans for editing in the admin panel."""
    stmt = select(PricingPlan).order_by(PricingPlan.duration_days.asc())
    result = await db.execute(stmt)
    plans = result.scalars().all()
    return {
        "status": "success",
        "plans": [
            {
                "id": p.id,
                "code": p.code,
                "title_fa": p.title_fa,
                "duration_days": p.duration_days,
                "base_price_toman": p.base_price_toman,
                "base_price_usdt": p.base_price_usdt,
                "bot_addon_price_toman": p.bot_addon_price_toman,
                "bot_addon_price_usdt": p.bot_addon_price_usdt,
                "discount_label": p.discount_label,
                "is_popular": p.is_popular,
                "is_active": p.is_active
            }
            for p in plans
        ]
    }


@router.put("/plans/{plan_id}")
async def update_plan_pricing(
    plan_id: int,
    req: UpdatePlanPriceRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Updates pricing and addon parameters for a specific subscription plan."""
    stmt = select(PricingPlan).where(PricingPlan.id == plan_id)
    result = await db.execute(stmt)
    plan = result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="طرح اشتراک مورد نظر یافت نشد.")

    plan.base_price_toman = req.base_price_toman
    plan.base_price_usdt = req.base_price_usdt
    plan.bot_addon_price_toman = req.bot_addon_price_toman
    plan.bot_addon_price_usdt = req.bot_addon_price_usdt
    if req.discount_label is not None:
        plan.discount_label = req.discount_label
    if req.is_popular is not None:
        plan.is_popular = req.is_popular
    if req.is_active is not None:
        plan.is_active = req.is_active

    await db.commit()
    await db.refresh(plan)

    return {
        "status": "success",
        "message": f"قیمت‌های طرح «{plan.title_fa}» با موفقیت به‌روزرسانی شد.",
        "plan": {
            "id": plan.id,
            "code": plan.code,
            "title_fa": plan.title_fa,
            "base_price_toman": plan.base_price_toman,
            "base_price_usdt": plan.base_price_usdt,
            "bot_addon_price_toman": plan.bot_addon_price_toman,
            "bot_addon_price_usdt": plan.bot_addon_price_usdt
        }
    }


@router.get("/support-messages")
async def get_support_inbox(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """WebView & ticket manager for messages sent to support@ibo-ts.com."""
    stmt = select(SupportMessage).order_by(SupportMessage.created_at.desc()).limit(100)
    result = await db.execute(stmt)
    messages = result.scalars().all()

    return {
        "status": "success",
        "inbox_address": "support@ibo-ts.com",
        "total_messages": len(messages),
        "messages": [
            {
                "id": m.id,
                "sender_email": m.sender_email,
                "sender_name": m.sender_name,
                "subject": m.subject,
                "message": m.message,
                "status": m.status,
                "reply_text": m.reply_text,
                "created_at": m.created_at.isoformat()
            }
            for m in messages
        ]
    }


@router.post("/support-reply")
async def reply_support_ticket(
    req: ReplySupportMessageRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Sends a reply to a user support inquiry and marks the ticket replied."""
    stmt = select(SupportMessage).where(SupportMessage.id == req.ticket_id)
    result = await db.execute(stmt)
    msg = result.scalar_one_or_none()
    if not msg:
        raise HTTPException(status_code=404, detail="تیکت پشتیبانی یافت نشد.")

    msg.reply_text = req.reply_text
    msg.status = "replied"
    await db.commit()

    import asyncio
    from core.auth_utils import send_support_reply_email
    await asyncio.to_thread(send_support_reply_email, msg.sender_email, msg.subject or "پشتیبانی", req.reply_text)

    return {
        "status": "success",
        "message": f"پاسخ پشتیبانی برای کاربر ({msg.sender_email}) با موفقیت ثبت و ارسال شد."
    }


@router.get("/analytics/summary")
async def get_admin_analytics_summary(
    days: int = 7,
    admin: User = Depends(require_admin_user),
):
    """Unified dual-domain Cloudflare + GA4 + Search Console summary for Super-Agent & CMS."""
    from core.super_agent_analytics import get_dual_domain_analytics_summary
    return await get_dual_domain_analytics_summary(days=days)


@router.get("/analytics/growth-plan")
async def get_admin_analytics_growth_plan(
    days: int = 7,
    admin: User = Depends(require_admin_user),
):
    """Live data-driven SEO/GEO/AEO & ad-targeting recommendations from GA4 + GSC + Cloudflare."""
    from core.seo_geo_optimizer import generate_live_analytics_growth_plan
    return await generate_live_analytics_growth_plan(days=days)


class GoogleOAuthExchangeRequest(BaseModel):
    code: str


@router.post("/analytics/oauth-exchange")
async def exchange_admin_google_oauth(
    req: GoogleOAuthExchangeRequest,
    admin: User = Depends(require_admin_user),
):
    """Exchanges a 1-time Google OAuth2 authorization code for a refresh token."""
    from core.super_agent_analytics import exchange_google_oauth_code
    return await exchange_google_oauth_code(req.code)

