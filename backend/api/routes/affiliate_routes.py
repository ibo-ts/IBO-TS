"""Affiliate & Crypto Payout Router for IBO-TS.

Provides endpoints for:
  - User affiliate profile, stats, links, and payout logs (/me)
  - Payout crypto wallet configuration (/wallet)
  - Public affiliate terms and commission rates (/public-info)
  - Referral click tracking and cookie attribution (/track)
"""

import re
import secrets
import string
from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, Request, Response, status, Query
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, AffiliateReferral, AffiliatePayout, get_utc_now
from core.affiliate_utils import assign_referral_code_if_needed, generate_referral_code
from api.routes.auth_routes import get_current_user

router = APIRouter(prefix="/api/v1/affiliate", tags=["Affiliate & Crypto Payouts"])


# ==============================================================================
# SCHEMAS
# ==============================================================================

class UpdateWalletRequest(BaseModel):
    wallet_address: str = Field(..., min_length=16, max_length=255, description="Crypto wallet address for receiving commissions")
    currency: Optional[str] = Field("USDT", description="USDT | TON | TRX | BTC | ETH")
    network: Optional[str] = Field("TRC20", description="TRC20 | TON | BEP20 | ERC20")


class PayoutLogItem(BaseModel):
    id: int
    amount_usdt: float
    wallet_address: str
    currency: str
    network: str
    tx_hash: Optional[str] = None
    status: str
    created_at: str


class ReferralLogItem(BaseModel):
    id: int
    referral_code: str
    status: str
    level: int = 1
    plan_code: Optional[str] = None
    order_amount_usdt: float = 0.0
    commission_amount_usdt: float = 0.0
    created_at: str
    converted_at: Optional[str] = None


class MlmLevelBreakdown(BaseModel):
    level: int
    commission_rate_pct: int
    team_size: int = 0
    earnings_usdt: float = 0.0


class WalletInfo(BaseModel):
    address: Optional[str] = None
    currency: str = "USDT"
    network: str = "TRC20"
    updated_at: Optional[str] = None
    is_configured: bool = False


class AffiliateMeResponse(BaseModel):
    status: str = "success"
    referral_code: str
    invite_link: str
    invite_link_com: str
    invite_link_ir: str
    commission_rate_pct: int = 15
    wallet: WalletInfo
    total_clicks: int = 0
    total_referrals: int = 0
    total_conversions: int = 0
    total_earnings_usdt: float = 0.0
    total_paid_usdt: float = 0.0
    pending_earnings_usdt: float = 0.0
    referrals: List[ReferralLogItem] = []
    payouts: List[PayoutLogItem] = []
    mlm_levels: List[MlmLevelBreakdown] = []


# ==============================================================================
# UTILITIES
# ==============================================================================

def generate_referral_code() -> str:
    """Generate unambiguous 8-character referral code: 'IBO-' + 4 uppercase chars/digits."""
    alphabet = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"
    suffix = "".join(secrets.choice(alphabet) for _ in range(4))
    return f"IBO-{suffix}"


async def get_or_create_user_referral_code(db: AsyncSession, user: User) -> str:
    """Ensures user has a unique referral code; generates and commits one if not present."""
    if user.referral_code and user.referral_code.strip():
        return user.referral_code.strip().upper()

    for _ in range(10):
        candidate = generate_referral_code()
        existing = await db.execute(select(User).where(User.referral_code == candidate))
        if existing.scalar_one_or_none() is None:
            user.referral_code = candidate
            await db.commit()
            await db.refresh(user)
            return candidate

    fallback = f"IBO-{secrets.token_hex(2).upper()}"
    user.referral_code = fallback
    await db.commit()
    await db.refresh(user)
    return fallback


def validate_crypto_address(address: str, network: str) -> tuple[bool, str]:
    """Strictly validates cryptocurrency wallet address format by network."""
    addr = address.strip()
    net = (network or "TRC20").strip().upper()

    if not (16 <= len(addr) <= 255):
        return False, "طول آدرس کیف‌پول نامعتبر است (حداقل 16 و حداکثر 255 کاراکتر)."

    if not re.match(r"^[A-Za-z0-9_:\-]+$", addr):
        return False, "آدرس کیف‌پول شامل کاراکترهای غیرمجاز است."

    if net == "TRC20":
        if not addr.startswith("T") or len(addr) != 34:
            return False, "آدرس شبکه TRC20 باید با حرف T شروع شده و دقیقاً 34 کاراکتر باشد."
    elif net in ("BEP20", "ERC20"):
        if not (addr.startswith("0x") or addr.startswith("0X")) or len(addr) != 42:
            return False, f"آدرس شبکه {net} باید با 0x شروع شده و دقیقاً 42 کاراکتر هگزادسیمال باشد."
    elif net == "TON":
        if not (addr.startswith("EQ") or addr.startswith("UQ") or addr.startswith("0:")):
            return False, "آدرس شبکه TON باید با پیشوندهای رسمی EQ، UQ یا 0: شروع شود."

    return True, ""


# ==============================================================================
# ENDPOINTS
# ==============================================================================

@router.get("/public-info")
async def get_affiliate_public_info():
    """Public endpoint returning terms, commission percentage, and supported payout networks."""
    from core.affiliate_utils import MLM_COMMISSION_SCHEDULE_PCT
    return {
        "status": "success",
        "commission_rate_pct": 15,
        "mlm_levels": [
            {"level": lvl, "commission_rate_pct": pct}
            for lvl, pct in sorted(MLM_COMMISSION_SCHEDULE_PCT.items())
        ],
        "payout_asset": "USDT / Crypto",
        "supported_currencies": ["USDT", "TON", "TRX", "BTC", "ETH"],
        "supported_networks": ["TRC20", "TON", "BEP20", "ERC20"],
        "subscription_required": False,
        "requirement_summary": "برای همکاری در فروش نیاز به خرید هیچ‌گونه اشتراکی ندارید و تنها با یک ثبت‌نام ساده فعال می‌شود.",
        "requirement_summary_en": "No subscription purchase required; 100% free with just a simple login.",
        "headline_fa": "همکاری در فروش و دریافت 15% پورسانت آنی به کیف پول کریپتو",
        "headline_en": "15% Instant Crypto Affiliate Commission",
        "payout_frequency": "Instant / On-Demand to connected crypto wallet",
    }


@router.get("/track")
async def track_referral_click(
    ref: str = Query(..., description="Referral code to track"),
    request: Request = None,
    response: Response = None,
    db: AsyncSession = Depends(get_db)
):
    """Tracks a referral visit/click, sets attribution cookie, and verifies referrer validity."""
    clean_code = ref.strip().upper()
    result = await db.execute(select(User).where(func.upper(User.referral_code) == clean_code))
    referrer = result.scalar_one_or_none()

    if not referrer:
        return {
            "status": "error",
            "valid": False,
            "message": "کد معرف نامعتبر است یا کاربری با این کد یافت نشد."
        }

    # Record click event
    ip = request.client.host if request and request.client else None
    ua = request.headers.get("user-agent", "")[:250] if request else None

    click_record = AffiliateReferral(
        referrer_user_id=referrer.id,
        referral_code=clean_code,
        status="clicked",
        commission_rate_pct=15,
        ip_address=ip,
        user_agent=ua,
    )
    db.add(click_record)
    await db.commit()

    # Set attribution cookie (30 days)
    if response:
        response.set_cookie(
            key="ibo_ref",
            value=clean_code,
            max_age=86400 * 30,
            path="/",
            samesite="lax",
            httponly=False
        )

    return {
        "status": "success",
        "valid": True,
        "ref": clean_code,
        "referrer_name": referrer.full_name or "IBO Trader",
    }


@router.get("/me", response_model=AffiliateMeResponse)
async def get_my_affiliate_dashboard(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Authenticated endpoint returning referral code, invite links, payout wallet, metrics and logs."""
    code = await assign_referral_code_if_needed(db, current_user)
    await db.commit()
    await db.refresh(current_user)

    invite_com = f"https://ibo-ts.com/?ref={code}"
    invite_ir = f"https://ibo-ts.ir/?ref={code}"

    # Wallet info
    wallet = WalletInfo(
        address=current_user.payout_wallet_address,
        currency=current_user.payout_wallet_currency or "USDT",
        network=current_user.payout_wallet_network or "TRC20",
        updated_at=current_user.payout_wallet_updated_at.isoformat() if current_user.payout_wallet_updated_at else None,
        is_configured=bool(current_user.payout_wallet_address and current_user.payout_wallet_address.strip())
    )

    # Referral metrics
    clicks_res = await db.execute(
        select(func.count(AffiliateReferral.id)).where(
            and_(
                AffiliateReferral.referrer_user_id == current_user.id,
                AffiliateReferral.status == "clicked"
            )
        )
    )
    total_clicks = clicks_res.scalar() or 0

    referrals_res = await db.execute(
        select(func.count(AffiliateReferral.id)).where(
            and_(
                AffiliateReferral.referrer_user_id == current_user.id,
                AffiliateReferral.status.in_(["registered", "converted"])
            )
        )
    )
    total_referrals = referrals_res.scalar() or 0

    conversions_res = await db.execute(
        select(func.count(AffiliateReferral.id)).where(
            and_(
                AffiliateReferral.referrer_user_id == current_user.id,
                AffiliateReferral.status == "converted"
            )
        )
    )
    total_conversions = conversions_res.scalar() or 0

    earnings_res = await db.execute(
        select(func.coalesce(func.sum(AffiliateReferral.commission_amount_usdt), 0.0)).where(
            AffiliateReferral.referrer_user_id == current_user.id
        )
    )
    total_earnings_usdt = float(earnings_res.scalar() or 0.0)

    # Payouts metrics
    paid_res = await db.execute(
        select(func.coalesce(func.sum(AffiliatePayout.amount_usdt), 0.0)).where(
            and_(
                AffiliatePayout.user_id == current_user.id,
                AffiliatePayout.status == "completed"
            )
        )
    )
    total_paid_usdt = float(paid_res.scalar() or 0.0)
    pending_earnings_usdt = max(0.0, total_earnings_usdt - total_paid_usdt)

    # Fetch recent referrals
    recent_refs_res = await db.execute(
        select(AffiliateReferral).where(
            and_(
                AffiliateReferral.referrer_user_id == current_user.id,
                AffiliateReferral.status.in_(["registered", "converted"])
            )
        ).order_by(desc(AffiliateReferral.created_at)).limit(50)
    )
    referral_items = [
        ReferralLogItem(
            id=r.id,
            referral_code=r.referral_code,
            status=r.status,
            level=r.level or 1,
            plan_code=r.plan_code,
            order_amount_usdt=float(r.order_amount_usdt or 0.0),
            commission_amount_usdt=float(r.commission_amount_usdt or 0.0),
            created_at=r.created_at.isoformat() if r.created_at else "",
            converted_at=r.converted_at.isoformat() if r.converted_at else None
        )
        for r in recent_refs_res.scalars().all()
    ]

    # MLM per-level breakdown: how many distinct downline members and how much
    # was earned at each depth (1 = direct invites, 2 = their invites, 3 = next tier).
    from core.affiliate_utils import MLM_COMMISSION_SCHEDULE_PCT

    level_rows_res = await db.execute(
        select(
            AffiliateReferral.level,
            func.count(func.distinct(AffiliateReferral.referred_user_id)),
            func.coalesce(func.sum(AffiliateReferral.commission_amount_usdt), 0.0)
        ).where(
            AffiliateReferral.referrer_user_id == current_user.id
        ).group_by(AffiliateReferral.level)
    )
    level_data = {row[0]: (row[1], float(row[2] or 0.0)) for row in level_rows_res.all()}

    mlm_levels = [
        MlmLevelBreakdown(
            level=lvl,
            commission_rate_pct=pct,
            team_size=level_data.get(lvl, (0, 0.0))[0],
            earnings_usdt=round(level_data.get(lvl, (0, 0.0))[1], 2)
        )
        for lvl, pct in sorted(MLM_COMMISSION_SCHEDULE_PCT.items())
    ]

    # Fetch recent payouts
    recent_payouts_res = await db.execute(
        select(AffiliatePayout).where(
            AffiliatePayout.user_id == current_user.id
        ).order_by(desc(AffiliatePayout.created_at)).limit(50)
    )
    payout_items = [
        PayoutLogItem(
            id=p.id,
            amount_usdt=float(p.amount_usdt or 0.0),
            wallet_address=p.wallet_address,
            currency=p.currency,
            network=p.network,
            tx_hash=p.tx_hash,
            status=p.status,
            created_at=p.created_at.isoformat() if p.created_at else ""
        )
        for p in recent_payouts_res.scalars().all()
    ]

    return AffiliateMeResponse(
        status="success",
        referral_code=code,
        invite_link=invite_com,
        invite_link_com=invite_com,
        invite_link_ir=invite_ir,
        commission_rate_pct=15,
        wallet=wallet,
        total_clicks=total_clicks,
        total_referrals=total_referrals,
        total_conversions=total_conversions,
        total_earnings_usdt=round(total_earnings_usdt, 2),
        total_paid_usdt=round(total_paid_usdt, 2),
        pending_earnings_usdt=round(pending_earnings_usdt, 2),
        referrals=referral_items,
        payouts=payout_items,
        mlm_levels=mlm_levels
    )


@router.post("/wallet")
async def update_payout_wallet(
    req: UpdateWalletRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Authenticated endpoint to add or edit commission payout wallet with format validation."""
    clean_address = req.wallet_address.strip()
    clean_currency = (req.currency or "USDT").strip().upper()
    clean_network = (req.network or "TRC20").strip().upper()

    # Validate wallet format
    is_valid, err_msg = validate_crypto_address(clean_address, clean_network)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=err_msg
        )

    # Save to user profile
    current_user.payout_wallet_address = clean_address
    current_user.payout_wallet_currency = clean_currency
    current_user.payout_wallet_network = clean_network
    current_user.payout_wallet_updated_at = get_utc_now()

    await db.commit()
    await db.refresh(current_user)

    return {
        "status": "success",
        "message": "آدرس کیف‌پول دریافت پورسانت با موفقیت ثبت و به‌روزرسانی شد.",
        "wallet": {
            "address": current_user.payout_wallet_address,
            "currency": current_user.payout_wallet_currency,
            "network": current_user.payout_wallet_network,
            "updated_at": current_user.payout_wallet_updated_at.isoformat(),
            "is_configured": True
        }
    }
