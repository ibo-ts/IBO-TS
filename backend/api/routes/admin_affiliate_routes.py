import logging
"""Admin Affiliate CMS Router for IBO-TS.

Provides endpoints for:
  - System-wide flexible affiliate settings (commission rates, tiers, min payout, cookies)
  - Financial accounting & ledger of affiliate earnings, pending balances, and payouts
  - Professional search engine & directory of affiliate accounts
  - Payout lifecycle management (Approve, Complete with TXID, Reject, Manual Payout)
"""

import json
import os
import re
from pathlib import Path
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import select, func, and_, or_, desc
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, AffiliateReferral, AffiliatePayout, get_utc_now
from api.routes.auth_routes import get_current_user
from api.routes.admin_routes import require_admin_user
from api.routes.affiliate_routes import validate_crypto_address

router = APIRouter(prefix="/api/v1/admin/affiliate", tags=["Admin Affiliate CMS"])
logger = logging.getLogger(__name__)


SETTINGS_FILE = Path(__file__).resolve().parent.parent.parent.parent / "data" / "affiliate_settings.json"

DEFAULT_SETTINGS: Dict[str, Any] = {
    "default_commission_rate_pct": 15,
    "multi_tier_enabled": True,
    "tiers": [
        {"name": "Standard / برنزی", "min_conversions": 0, "rate_pct": 15},
        {"name": "Silver / نقره‌ای", "min_conversions": 5, "rate_pct": 20},
        {"name": "Gold / طلایی", "min_conversions": 20, "rate_pct": 25},
        {"name": "Diamond / الماسی", "min_conversions": 50, "rate_pct": 30},
    ],
    "min_payout_amount_usdt": 20.0,
    "cookie_attribution_days": 30,
    "auto_approve_payouts": False,
    "supported_currencies": ["USDT", "TON", "TRX", "BTC", "ETH"],
    "supported_networks": ["TRC20", "TON", "BEP20", "ERC20"],
    "payout_instruction_fa": "تسویه‌ها در روزهای زوج به‌صورت آنی به آدرس کیف‌پول ثبت‌شده واریز می‌گردد.",
    "payout_instruction_en": "Commissions are settled on demand directly to your registered cryptocurrency wallet.",
    "terms_custom_fa": "همکاری در فروش کاملاً رایگان است و نیازی به خرید اشتراک ندارد. پورسانت به صورت آنی پس از پرداخت موفق ارجاع‌شونده ثبت می‌شود.",
    "terms_custom_en": "Affiliate program is 100% free with no subscription required. Commissions are credited upon successful conversion.",
    "updated_at": None,
    "updated_by": None,
}


def _load_settings() -> Dict[str, Any]:
    try:
        if SETTINGS_FILE.exists():
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                res = dict(DEFAULT_SETTINGS)
                res.update(data)
                return res
    except Exception as exc:
        logger.debug("suppressed exception in admin_affiliate_routes.py: %s", exc)
        pass
    return dict(DEFAULT_SETTINGS)


def _save_settings(settings: Dict[str, Any], admin_email: str) -> None:
    SETTINGS_FILE.parent.mkdir(parents=True, exist_ok=True)
    settings["updated_at"] = datetime.now(timezone.utc).isoformat()
    settings["updated_by"] = admin_email
    with open(SETTINGS_FILE, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


# ==============================================================================
# SCHEMAS
# ==============================================================================

class TierItem(BaseModel):
    name: str = Field(..., max_length=100)
    min_conversions: int = Field(..., ge=0)
    rate_pct: int = Field(..., ge=1, le=100)


class UpdateAffiliateSettingsRequest(BaseModel):
    default_commission_rate_pct: int = Field(..., ge=1, le=100)
    multi_tier_enabled: bool = True
    tiers: List[TierItem] = []
    min_payout_amount_usdt: float = Field(..., ge=1.0, le=10000.0)
    cookie_attribution_days: int = Field(..., ge=1, le=365)
    auto_approve_payouts: bool = False
    supported_currencies: List[str] = ["USDT", "TON", "TRX", "BTC", "ETH"]
    supported_networks: List[str] = ["TRC20", "TON", "BEP20", "ERC20"]
    payout_instruction_fa: Optional[str] = None
    payout_instruction_en: Optional[str] = None
    terms_custom_fa: Optional[str] = None
    terms_custom_en: Optional[str] = None


class PayoutActionRequest(BaseModel):
    action: str = Field(..., description="complete | reject | approve")
    tx_hash: Optional[str] = Field(None, max_length=255)
    note: Optional[str] = Field(None, max_length=500)


class CreateManualPayoutRequest(BaseModel):
    user_id: str
    amount_usdt: float = Field(..., gt=0.0)
    wallet_address: Optional[str] = None
    currency: Optional[str] = "USDT"
    network: Optional[str] = "TRC20"
    tx_hash: Optional[str] = None
    note: Optional[str] = None


# ==============================================================================
# 1. SETTINGS ENDPOINTS
# ==============================================================================

@router.get("/settings")
async def get_affiliate_settings(
    admin: User = Depends(require_admin_user)
):
    """Retrieves full flexible affiliate CMS configuration."""
    return {
        "status": "success",
        "settings": _load_settings()
    }


@router.put("/settings")
async def update_affiliate_settings(
    req: UpdateAffiliateSettingsRequest,
    admin: User = Depends(require_admin_user)
):
    """Updates system-wide affiliate settings with validation."""
    current = _load_settings()
    current.update({
        "default_commission_rate_pct": req.default_commission_rate_pct,
        "multi_tier_enabled": req.multi_tier_enabled,
        "tiers": [t.model_dump() for t in req.tiers],
        "min_payout_amount_usdt": req.min_payout_amount_usdt,
        "cookie_attribution_days": req.cookie_attribution_days,
        "auto_approve_payouts": req.auto_approve_payouts,
        "supported_currencies": req.supported_currencies,
        "supported_networks": req.supported_networks,
        "payout_instruction_fa": req.payout_instruction_fa,
        "payout_instruction_en": req.payout_instruction_en,
        "terms_custom_fa": req.terms_custom_fa,
        "terms_custom_en": req.terms_custom_en,
    })
    _save_settings(current, admin.email)
    return {
        "status": "success",
        "message": "تنظیمات سامانه همکاری در فروش با موفقیت ذخیره و اعمال شد.",
        "settings": current
    }


# ==============================================================================
# 2. ACCOUNTING & FINANCIAL LEDGER ENDPOINTS
# ==============================================================================

@router.get("/accounting")
async def get_affiliate_accounting_summary(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Returns high-level affiliate ledger metrics, pending payout queues, and financial summary."""
    # Gross referred subscription revenue
    gross_revenue_res = await db.execute(
        select(func.coalesce(func.sum(AffiliateReferral.order_amount_usdt), 0.0)).where(
            AffiliateReferral.status == "converted"
        )
    )
    total_revenue_usdt = float(gross_revenue_res.scalar() or 0.0)

    # Total commissions earned by affiliates
    total_commission_res = await db.execute(
        select(func.coalesce(func.sum(AffiliateReferral.commission_amount_usdt), 0.0)).where(
            AffiliateReferral.status == "converted"
        )
    )
    total_commission_generated_usdt = float(total_commission_res.scalar() or 0.0)

    # Total payouts completed
    completed_payouts_res = await db.execute(
        select(func.coalesce(func.sum(AffiliatePayout.amount_usdt), 0.0)).where(
            AffiliatePayout.status == "completed"
        )
    )
    total_commission_paid_usdt = float(completed_payouts_res.scalar() or 0.0)

    # Pending payouts in queue
    pending_payouts_sum_res = await db.execute(
        select(func.coalesce(func.sum(AffiliatePayout.amount_usdt), 0.0)).where(
            AffiliatePayout.status == "pending"
        )
    )
    total_in_payout_queue_usdt = float(pending_payouts_sum_res.scalar() or 0.0)

    # Total pending balance (earned minus paid)
    total_unsettled_balance_usdt = max(0.0, total_commission_generated_usdt - total_commission_paid_usdt)

    # Counts
    active_affiliates_count = await db.scalar(
        select(func.count(func.distinct(AffiliateReferral.referrer_user_id)))
    ) or 0

    total_clicks = await db.scalar(
        select(func.count(AffiliateReferral.id)).where(AffiliateReferral.status == "clicked")
    ) or 0

    total_referrals = await db.scalar(
        select(func.count(AffiliateReferral.id)).where(AffiliateReferral.status.in_(["registered", "converted"]))
    ) or 0

    total_conversions = await db.scalar(
        select(func.count(AffiliateReferral.id)).where(AffiliateReferral.status == "converted")
    ) or 0

    # Recent Payouts Queue (pending + completed, newest first)
    payouts_stmt = select(AffiliatePayout, User).join(
        User, AffiliatePayout.user_id == User.id
    ).order_by(
        desc(AffiliatePayout.created_at)
    ).limit(100)
    payouts_result = await db.execute(payouts_stmt)
    payout_records = []
    for payout, user in payouts_result.all():
        payout_records.append({
            "id": payout.id,
            "user_id": user.id,
            "user_email": user.email,
            "user_name": user.full_name or user.email.split("@")[0],
            "referral_code": user.referral_code,
            "amount_usdt": round(float(payout.amount_usdt or 0.0), 2),
            "wallet_address": payout.wallet_address,
            "currency": payout.currency,
            "network": payout.network,
            "tx_hash": payout.tx_hash,
            "status": payout.status,
            "note": payout.note,
            "created_at": payout.created_at.isoformat() if payout.created_at else "",
        })

    return {
        "status": "success",
        "ledger": {
            "total_revenue_usdt": round(total_revenue_usdt, 2),
            "total_commission_generated_usdt": round(total_commission_generated_usdt, 2),
            "total_commission_paid_usdt": round(total_commission_paid_usdt, 2),
            "total_unsettled_balance_usdt": round(total_unsettled_balance_usdt, 2),
            "total_in_payout_queue_usdt": round(total_in_payout_queue_usdt, 2),
            "active_affiliates_count": active_affiliates_count,
            "total_clicks": total_clicks,
            "total_referrals": total_referrals,
            "total_conversions": total_conversions,
            "average_conversion_rate": round((total_conversions / max(1, total_clicks)) * 100, 1),
        },
        "payouts": payout_records
    }


# ==============================================================================
# 3. PAYOUT ACTION & MANUAL SETTLEMENT
# ==============================================================================

@router.post("/payouts/{payout_id}/action")
async def update_payout_status(
    payout_id: int,
    req: PayoutActionRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Admin endpoint to approve, complete (with TXID), or reject an affiliate payout."""
    stmt = select(AffiliatePayout).where(AffiliatePayout.id == payout_id)
    res = await db.execute(stmt)
    payout = res.scalar_one_or_none()
    if not payout:
        raise HTTPException(status_code=404, detail="رکورد تسویه‌حساب یافت نشد.")

    action = req.action.lower().strip()
    if action in ("instant_payout", "auto_settle"):
        from core.crypto_gateway import execute_instant_payout

        if not payout.wallet_address or payout.wallet_address == "PENDING_WALLET_SETUP":
            raise HTTPException(status_code=400, detail="آدرس کیف‌پول همکار هنوز ثبت نشده است.")
        payout_res = await execute_instant_payout(
            amount_usdt=payout.amount_usdt,
            address=payout.wallet_address,
            network=payout.network or "TRC20",
            currency=payout.currency or "USDT",
            description=f"IBO-TS Admin Instant Payout #{payout.id}",
        )
        if not payout_res.ok:
            raise HTTPException(status_code=503, detail=payout_res.message)
        payout.status = "completed"
        payout.tx_hash = payout_res.tx_hash or payout_res.track_id
        payout.note = payout_res.message
    elif action == "complete":
        payout.status = "completed"
        if req.tx_hash:
            payout.tx_hash = req.tx_hash.strip()
        if req.note:
            payout.note = req.note.strip()
    elif action == "reject":
        payout.status = "rejected"
        if req.note:
            payout.note = req.note.strip()
    elif action == "approve":
        payout.status = "pending"
        if req.note:
            payout.note = req.note.strip()
    else:
        raise HTTPException(
            status_code=400,
            detail="عملیات درخواستی نامعتبر است (complete | reject | approve | instant_payout).",
        )

    await db.commit()
    await db.refresh(payout)
    return {
        "status": "success",
        "message": f"وضعیت تسویه‌حساب #{payout.id} با موفقیت به '{payout.status}' تغییر یافت.",
        "payout": {
            "id": payout.id,
            "status": payout.status,
            "tx_hash": payout.tx_hash,
            "note": payout.note
        }
    }


@router.post("/run-daily-settlement")
async def trigger_daily_affiliate_settlement(
    auto_execute: bool = True,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Generates the 24h affiliate payout list and optionally executes Trybit withdrawals."""
    from core.affiliate_settlement_scheduler import run_daily_affiliate_settlement
    return await run_daily_affiliate_settlement(db, auto_execute=auto_execute)


@router.post("/payouts/create")
async def create_manual_payout(
    req: CreateManualPayoutRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually creates a payout record for an affiliate and executes/records the settlement."""
    target_user = await db.get(User, req.user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر یافت نشد.")

    dest_wallet = req.wallet_address or target_user.payout_wallet_address
    if not dest_wallet:
        raise HTTPException(status_code=400, detail="آدرس کیف‌پول مشخص نشده و در حساب کاربر نیز ثبت نگردیده است.")

    dest_network = req.network or target_user.payout_wallet_network or "TRC20"
    dest_currency = req.currency or target_user.payout_wallet_currency or "USDT"

    # Validate wallet format
    is_valid, err_msg = validate_crypto_address(dest_wallet, dest_network)
    if not is_valid:
        raise HTTPException(status_code=400, detail=err_msg)

    status_val = "completed" if req.tx_hash else "pending"
    payout = AffiliatePayout(
        user_id=target_user.id,
        amount_usdt=round(req.amount_usdt, 2),
        wallet_address=dest_wallet.strip(),
        currency=dest_currency.strip().upper(),
        network=dest_network.strip().upper(),
        tx_hash=req.tx_hash.strip() if req.tx_hash else None,
        status=status_val,
        note=req.note.strip() if req.note else f"تسویه‌حساب دستی توسط مدیر سامانه ({admin.email})"
    )
    db.add(payout)
    await db.commit()
    await db.refresh(payout)

    return {
        "status": "success",
        "message": f"تسویه‌حساب دستی به مبلغ {payout.amount_usdt} USDT برای {target_user.email} با موفقیت ثبت شد.",
        "payout_id": payout.id,
        "payout_status": payout.status
    }


# ==============================================================================
# 4. PROFESSIONAL AFFILIATE SEARCHER & DIRECTORY
# ==============================================================================

@router.get("/users")
async def search_affiliate_users(
    q: Optional[str] = Query(None, description="Search by email, name, referral code, or wallet"),
    filter_status: Optional[str] = Query("all", description="all | has_referrals | converted | has_wallet | pending_balance"),
    sort_by: Optional[str] = Query("earnings_desc", description="earnings_desc | conversions_desc | pending_desc | newest"),
    page: int = Query(1, ge=1),
    limit: int = Query(25, ge=1, le=100),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Professional Affiliate Searcher: real-time multi-field search and financial aggregates per partner."""
    settings = _load_settings()
    tiers = settings.get("tiers", [])

    # Base query for users who have referral code or affiliate activity
    stmt = select(User)
    conditions = []

    if q and q.strip():
        term = f"%{q.strip().lower()}%"
        conditions.append(
            or_(
                func.lower(User.email).like(term),
                func.lower(User.full_name).like(term),
                func.lower(User.referral_code).like(term),
                func.lower(User.payout_wallet_address).like(term),
                func.lower(User.id).like(term),
            )
        )

    if filter_status == "has_wallet":
        conditions.append(and_(User.payout_wallet_address.isnot(None), User.payout_wallet_address != ""))

    if conditions:
        stmt = stmt.where(and_(*conditions))

    # Fetch users
    result = await db.execute(stmt.order_by(desc(User.created_at)))
    all_matched_users = result.scalars().all()

    # Enrich users with real-time affiliate aggregates
    enriched = []
    for u in all_matched_users:
        uid = u.id

        # Clicks
        clicks_cnt = await db.scalar(
            select(func.count(AffiliateReferral.id)).where(
                and_(AffiliateReferral.referrer_user_id == uid, AffiliateReferral.status == "clicked")
            )
        ) or 0

        # Referrals (registered + converted)
        referrals_cnt = await db.scalar(
            select(func.count(AffiliateReferral.id)).where(
                and_(AffiliateReferral.referrer_user_id == uid, AffiliateReferral.status.in_(["registered", "converted"]))
            )
        ) or 0

        # Conversions
        conversions_cnt = await db.scalar(
            select(func.count(AffiliateReferral.id)).where(
                and_(AffiliateReferral.referrer_user_id == uid, AffiliateReferral.status == "converted")
            )
        ) or 0

        # Total earnings
        earnings_sum = await db.scalar(
            select(func.coalesce(func.sum(AffiliateReferral.commission_amount_usdt), 0.0)).where(
                AffiliateReferral.referrer_user_id == uid
            )
        ) or 0.0

        # Total paid
        paid_sum = await db.scalar(
            select(func.coalesce(func.sum(AffiliatePayout.amount_usdt), 0.0)).where(
                and_(AffiliatePayout.user_id == uid, AffiliatePayout.status == "completed")
            )
        ) or 0.0

        pending_bal = max(0.0, float(earnings_sum) - float(paid_sum))

        # Filter post-aggregation
        if filter_status == "has_referrals" and referrals_cnt == 0:
            continue
        if filter_status == "converted" and conversions_cnt == 0:
            continue
        if filter_status == "pending_balance" and pending_bal <= 0:
            continue

        # Determine Tier
        tier_label = "Standard (15%)"
        rate_pct = settings.get("default_commission_rate_pct", 15)
        if tiers:
            for t in sorted(tiers, key=lambda x: x.get("min_conversions", 0), reverse=True):
                if conversions_cnt >= t.get("min_conversions", 0):
                    tier_label = f"{t.get('name')} ({t.get('rate_pct')}%)"
                    rate_pct = t.get("rate_pct")
                    break

        enriched.append({
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name or u.email.split("@")[0],
            "referral_code": u.referral_code or "—",
            "is_active": u.is_active,
            "role": u.role,
            "created_at": u.created_at.isoformat() if u.created_at else "",
            "wallet": {
                "address": u.payout_wallet_address,
                "currency": u.payout_wallet_currency or "USDT",
                "network": u.payout_wallet_network or "TRC20",
                "is_configured": bool(u.payout_wallet_address and u.payout_wallet_address.strip()),
                "updated_at": u.payout_wallet_updated_at.isoformat() if u.payout_wallet_updated_at else None,
            },
            "stats": {
                "clicks": clicks_cnt,
                "referrals": referrals_cnt,
                "conversions": conversions_cnt,
                "total_earnings_usdt": round(float(earnings_sum), 2),
                "total_paid_usdt": round(float(paid_sum), 2),
                "pending_balance_usdt": round(pending_bal, 2),
                "conversion_rate": round((conversions_cnt / max(1, clicks_cnt)) * 100, 1),
                "tier_label": tier_label,
                "commission_rate_pct": rate_pct,
            }
        })

    # Sort
    if sort_by == "earnings_desc":
        enriched.sort(key=lambda x: x["stats"]["total_earnings_usdt"], reverse=True)
    elif sort_by == "conversions_desc":
        enriched.sort(key=lambda x: x["stats"]["conversions"], reverse=True)
    elif sort_by == "pending_desc":
        enriched.sort(key=lambda x: x["stats"]["pending_balance_usdt"], reverse=True)
    elif sort_by == "newest":
        enriched.sort(key=lambda x: x["created_at"], reverse=True)

    total_records = len(enriched)
    start_idx = (page - 1) * limit
    paged_items = enriched[start_idx:start_idx + limit]

    return {
        "status": "success",
        "total_records": total_records,
        "page": page,
        "limit": limit,
        "total_pages": (total_records + limit - 1) // limit if limit > 0 else 1,
        "users": paged_items
    }


# ==============================================================================
# 5. SINGLE USER DOSSIER
# ==============================================================================

@router.get("/users/{user_id}")
async def get_affiliate_user_dossier(
    user_id: str,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db)
):
    """Retrieves full detailed dossier for an affiliate: referred users, orders, and payout history."""
    target_user = await db.get(User, user_id)
    if not target_user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر یافت نشد.")

    # All referrals
    refs_stmt = select(AffiliateReferral).where(
        AffiliateReferral.referrer_user_id == user_id
    ).order_by(desc(AffiliateReferral.created_at))
    refs_res = await db.execute(refs_stmt)
    referral_rows = refs_res.scalars().all()

    # All payouts
    payouts_stmt = select(AffiliatePayout).where(
        AffiliatePayout.user_id == user_id
    ).order_by(desc(AffiliatePayout.created_at))
    payouts_res = await db.execute(payouts_stmt)
    payout_rows = payouts_res.scalars().all()

    total_earnings = sum(float(r.commission_amount_usdt or 0.0) for r in referral_rows)
    total_paid = sum(float(p.amount_usdt or 0.0) for p in payout_rows if p.status == "completed")
    pending_balance = max(0.0, total_earnings - total_paid)

    return {
        "status": "success",
        "user": {
            "id": target_user.id,
            "email": target_user.email,
            "full_name": target_user.full_name,
            "referral_code": target_user.referral_code,
            "wallet_address": target_user.payout_wallet_address,
            "wallet_currency": target_user.payout_wallet_currency or "USDT",
            "wallet_network": target_user.payout_wallet_network or "TRC20",
            "created_at": target_user.created_at.isoformat() if target_user.created_at else "",
            "is_active": target_user.is_active,
        },
        "summary": {
            "total_earnings_usdt": round(total_earnings, 2),
            "total_paid_usdt": round(total_paid, 2),
            "pending_balance_usdt": round(pending_balance, 2),
            "referrals_count": len(referral_rows),
            "conversions_count": sum(1 for r in referral_rows if r.status == "converted"),
        },
        "referrals": [
            {
                "id": r.id,
                "referred_user_id": r.referred_user_id,
                "status": r.status,
                "plan_code": r.plan_code,
                "order_amount_usdt": float(r.order_amount_usdt or 0.0),
                "commission_amount_usdt": float(r.commission_amount_usdt or 0.0),
                "created_at": r.created_at.isoformat() if r.created_at else "",
                "converted_at": r.converted_at.isoformat() if r.converted_at else None,
            }
            for r in referral_rows
        ],
        "payouts": [
            {
                "id": p.id,
                "amount_usdt": float(p.amount_usdt or 0.0),
                "wallet_address": p.wallet_address,
                "currency": p.currency,
                "network": p.network,
                "tx_hash": p.tx_hash,
                "status": p.status,
                "note": p.note,
                "created_at": p.created_at.isoformat() if p.created_at else "",
            }
            for p in payout_rows
        ]
    }
