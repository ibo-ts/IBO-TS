"""Database seed — FIXED: Admin password must come from env, not hardcoded."""

import os
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from core.vault.models import User, PricingPlan
from core.auth_utils import hash_password


DEFAULT_PRICING_PLANS = [
    {"code": "1w", "title_fa": "اشتراک ۱ هفته‌ای آزمایشی", "duration_days": 7,
     "base_price_toman": 1950000, "base_price_usdt": 29,
     "bot_addon_price_toman": 950000, "bot_addon_price_usdt": 15,
     "discount_label": "تست استراتژی", "is_popular": False, "is_active": True},
    {"code": "1m", "title_fa": "اشتراک ۱ ماهه حرفه‌ای (VIP)", "duration_days": 30,
     "base_price_toman": 5900000, "base_price_usdt": 89,
     "bot_addon_price_toman": 2500000, "bot_addon_price_usdt": 38,
     "discount_label": "محبوب‌ترین انتخاب", "is_popular": True, "is_active": True},
    {"code": "3m", "title_fa": "اشتراک ۳ ماهه کوانتوم", "duration_days": 90,
     "base_price_toman": 14900000, "base_price_usdt": 225,
     "bot_addon_price_toman": 6000000, "bot_addon_price_usdt": 90,
     "discount_label": "۱۵٪ تخفیف", "is_popular": False, "is_active": True},
    {"code": "6m", "title_fa": "اشتراک ۶ ماهه الماس", "duration_days": 180,
     "base_price_toman": 26900000, "base_price_usdt": 400,
     "bot_addon_price_toman": 10000000, "bot_addon_price_usdt": 150,
     "discount_label": "۲۵٪ تخفیف", "is_popular": False, "is_active": True},
    {"code": "1y", "title_fa": "اشتراک ۱ ساله جامع انحصاری", "duration_days": 365,
     "base_price_toman": 45000000, "base_price_usdt": 680,
     "bot_addon_price_toman": 16000000, "bot_addon_price_usdt": 240,
     "discount_label": "۴۰٪ تخفیف سالانه", "is_popular": False, "is_active": True},
]


async def seed_default_data(session: AsyncSession):
    # Plans
    for plan in DEFAULT_PRICING_PLANS:
        res = await session.execute(select(PricingPlan).where(PricingPlan.code == plan["code"]))
        if not res.scalar_one_or_none():
            session.add(PricingPlan(**plan))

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

    await session.commit()
