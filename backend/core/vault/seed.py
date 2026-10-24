"""Database seed — FIXED: Admin password must come from env, not hardcoded."""

import datetime
import os
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from core.vault.models import User, PricingPlan, Subscription, get_utc_now
from core.auth_utils import hash_password


DEFAULT_PRICING_PLANS = [
    {"code": "1w", "title_fa": "اشتراک هفتگی پایه (افتتاحیه)", "duration_days": 7,
     "base_price_toman": 2686250, "base_price_usdt": 10,
     "bot_addon_price_toman": 4029375, "bot_addon_price_usdt": 15,
     "discount_label": "افتتاحیه — ۷ روزه", "is_popular": False, "is_active": True},
    {"code": "1m", "title_fa": "اشتراک ۱ ماهه طلایی VIP (افتتاحیه)", "duration_days": 30,
     "base_price_toman": 8058750, "base_price_usdt": 30,
     "bot_addon_price_toman": 4029375, "bot_addon_price_usdt": 15,
     "discount_label": "افتتاحیه — محبوب‌ترین", "is_popular": True, "is_active": True},
    {"code": "3m", "title_fa": "اشتراک ۳ ماهه کوانتوم (افتتاحیه)", "duration_days": 90,
     "base_price_toman": 20146875, "base_price_usdt": 75,
     "bot_addon_price_toman": 4029375, "bot_addon_price_usdt": 15,
     "discount_label": "افتتاحیه — ۱۵% تخفیف", "is_popular": False, "is_active": True},
    {"code": "6m", "title_fa": "اشتراک ۶ ماهه الماس دایموند (افتتاحیه)", "duration_days": 180,
     "base_price_toman": 32235000, "base_price_usdt": 120,
     "bot_addon_price_toman": 4029375, "bot_addon_price_usdt": 15,
     "discount_label": "افتتاحیه — ۲۵% تخفیف", "is_popular": False, "is_active": True},
    {"code": "1y", "title_fa": "اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)", "duration_days": 365,
     "base_price_toman": 53725000, "base_price_usdt": 200,
     "bot_addon_price_toman": 4029375, "bot_addon_price_usdt": 15,
     "discount_label": "افتتاحیه — ۴۰% تخفیف طلایی", "is_popular": False, "is_active": True},
]

LEGACY_BASE_PRICES = {29, 89, 225, 400, 680}
]


async def seed_default_data(session: AsyncSession):
    # Plans — insert missing, and migrate legacy launch prices exactly once.
    for plan in DEFAULT_PRICING_PLANS:
        res = await session.execute(select(PricingPlan).where(PricingPlan.code == plan["code"]))
        existing = res.scalar_one_or_none()
        if not existing:
            session.add(PricingPlan(**plan))
        elif existing.base_price_usdt in LEGACY_BASE_PRICES:
            existing.title_fa = plan["title_fa"]
            existing.base_price_toman = plan["base_price_toman"]
            existing.base_price_usdt = plan["base_price_usdt"]
            existing.bot_addon_price_toman = plan["bot_addon_price_toman"]
            existing.bot_addon_price_usdt = plan["bot_addon_price_usdt"]
            existing.discount_label = plan["discount_label"]
            existing.is_popular = plan["is_popular"]
            existing.is_active = plan["is_active"]

    # Admin user — FIXED: password from env only
    admin_email = os.getenv("ADMIN_EMAIL", "admin@ibo-ts.com")
    admin_password = os.getenv("ADMIN_PASSWORD", "")
    if admin_password:
        res = await session.execute(select(User).where(User.email == admin_email))
        if not res.scalar_one_or_none():
            admin = User(
                id="usr_admin_master",
                email=admin_email,
                auth_provider="email_manual",
                full_name="مدیریت سامانه IBO-TS",
                password_hash=hash_password(admin_password),
                role="admin",
                is_verified=True,
                is_active=True,
            )
            session.add(admin)

    # Store reviewer account (Myket/Bazaar review) — env-driven, never hardcoded.
    review_email = os.getenv("REVIEW_EMAIL", "").strip().lower()
    review_password = os.getenv("REVIEW_PASSWORD", "")
    if review_email and review_password:
        res = await session.execute(select(User).where(User.email == review_email))
        reviewer = res.scalar_one_or_none()
        if not reviewer:
            reviewer = User(
                id="usr_store_review",
                email=review_email,
                auth_provider="email_manual",
                full_name="حساب بازبینی استور",
                password_hash=hash_password(review_password),
                role="user",
                is_verified=True,
                is_active=True,
            )
            session.add(reviewer)
            await session.flush()
        res = await session.execute(
            select(Subscription).where(
                Subscription.user_id == reviewer.id,
                Subscription.payment_method == "review",
            )
        )
        review_sub = res.scalars().first()
        now = get_utc_now()
        if review_sub:
            review_sub.payment_status = "active"
            review_sub.expires_at = now + datetime.timedelta(days=400)
        else:
            session.add(Subscription(
                user_id=reviewer.id,
                plan_code="1y",
                plan_title="دسترسی بازبینی استور",
                has_bot_addon=False,
                price_usdt="0",
                price_toman=0,
                payment_method="review",
                tx_hash="store-review-access",
                payment_status="active",
                starts_at=now,
                expires_at=now + datetime.timedelta(days=400),
            ))

    await session.commit()
