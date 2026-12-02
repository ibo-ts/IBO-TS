"""Affiliate utilities for code generation, referral linking, and commission attribution."""

import secrets
from typing import Optional
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from core.vault.models import User, AffiliateReferral, get_utc_now


def generate_referral_code() -> str:
    """Generate 8-character unique format: 'IBO-' + 4 chars (e.g. IBO-K7W2)."""
    letters = "ABCDEFGHJKLMNPQRSTUVWXYZ"
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    suffix = secrets.choice(letters) + "".join(secrets.choice(alphabet) for _ in range(3))
    return f"IBO-{suffix}"


async def assign_referral_code_if_needed(db: AsyncSession, user: User) -> str:
    """Ensures user has a unique referral_code."""
    if user.referral_code and user.referral_code.strip():
        return user.referral_code.strip().upper()

    for _ in range(15):
        candidate = generate_referral_code()
        existing = await db.execute(select(User).where(User.referral_code == candidate))
        if existing.scalar_one_or_none() is None:
            user.referral_code = candidate
            return candidate

    fallback = f"IBO-{secrets.token_hex(2).upper()}"
    user.referral_code = fallback
    return fallback


async def link_referred_user(
    db: AsyncSession,
    new_user: User,
    referral_code_input: Optional[str] = None
) -> Optional[AffiliateReferral]:
    """Links new_user to the inviter if a valid referral code is provided."""
    if not referral_code_input:
        return None
    code = referral_code_input.strip().upper()
    if not code:
        return None

    # Find referrer
    res = await db.execute(select(User).where(func.upper(User.referral_code) == code))
    referrer = res.scalar_one_or_none()
    if not referrer or referrer.id == new_user.id:
        return None

    new_user.referred_by_code = referrer.referral_code

    # Check if referral already recorded
    existing_ref = await db.execute(
        select(AffiliateReferral).where(
            AffiliateReferral.referred_user_id == new_user.id
        )
    )
    if existing_ref.scalar_one_or_none() is None:
        ref_record = AffiliateReferral(
            referrer_user_id=referrer.id,
            referred_user_id=new_user.id,
            referral_code=referrer.referral_code,
            status="registered",
            commission_rate_pct=15,
            created_at=get_utc_now()
        )
        db.add(ref_record)
        return ref_record
    return None


async def attribute_subscription_commission(
    db: AsyncSession,
    user: User,
    plan_code: str,
    amount_usdt: float
) -> Optional[AffiliateReferral]:
    """When a referred user buys a subscription, grant 15% instant commission to inviter."""
    if not user.referred_by_code:
        return None

    res = await db.execute(select(User).where(func.upper(User.referral_code) == user.referred_by_code.upper()))
    referrer = res.scalar_one_or_none()
    if not referrer or referrer.id == user.id:
        return None

    commission_pct = 15
    commission_usdt = round(float(amount_usdt) * (commission_pct / 100.0), 2)

    conversion_record = AffiliateReferral(
        referrer_user_id=referrer.id,
        referred_user_id=user.id,
        referral_code=referrer.referral_code,
        status="converted",
        commission_rate_pct=commission_pct,
        plan_code=plan_code,
        order_amount_usdt=float(amount_usdt),
        commission_amount_usdt=commission_usdt,
        created_at=get_utc_now(),
        converted_at=get_utc_now()
    )
    db.add(conversion_record)
    return conversion_record
