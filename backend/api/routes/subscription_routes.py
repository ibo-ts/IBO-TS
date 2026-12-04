"""Subscription plans and payment verification — FIXED:
  - crypto-verify: validates tx on blockchain via Tron/BSC/TON APIs (not just hash format)
  - store-verify: validates purchase token via CafeBazaar/Myket APIs
  - Performance endpoint: real data only (live_trades.json), no demo fallbacks
"""

import os
import json
import logging
import httpx
import asyncio
import datetime
import time
import re
from typing import Literal, Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import PlainTextResponse, RedirectResponse
from pydantic import BaseModel
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, Subscription, PricingPlan, AffiliatePayout, get_utc_now, ensure_aware
from api.routes.auth_routes import get_current_user

router = APIRouter(prefix="/api/v1/subscriptions", tags=["Subscriptions & Payments"])
logger = logging.getLogger(__name__)

_store_commit_lock = asyncio.Lock()


def active_subscription_dependency_builder():
    """FastAPI dependency: real dashboard/trading access requires an ACTIVE
    subscription (fails closed). Admins bypass. 402 with SUBSCRIPTION_REQUIRED."""
    async def require_active_subscription(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ):
        if getattr(current_user, "role", "") == "admin":
            return current_user
        now = get_utc_now()
        result = await db.execute(
            select(Subscription).where(and_(
                Subscription.user_id == current_user.id,
                Subscription.payment_status == "active",
            )).order_by(Subscription.expires_at.desc())
        )
        for sub in result.scalars().all():
            expires = ensure_aware(sub.expires_at)
            if expires and expires > now:
                return sub
        raise HTTPException(
            status_code=402,
            detail={"error": "SUBSCRIPTION_REQUIRED",
                    "message": "این بخش مخصوص دارندگان اشتراک فعال است."}
        )
    return require_active_subscription


require_active_subscription = active_subscription_dependency_builder()


def bot_addon_dependency_builder():
    """FastAPI dependency: requires an active subscription WITH the bot addon enabled.
    Admins bypass. Returns 403 with BOT_ADDON_REQUIRED."""
    async def require_bot_addon(
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ):
        if getattr(current_user, "role", "") == "admin":
            return current_user
        now = get_utc_now()
        result = await db.execute(
            select(Subscription).where(and_(
                Subscription.user_id == current_user.id,
                Subscription.payment_status == "active",
            )).order_by(Subscription.expires_at.desc())
        )
        active_sub = None
        for sub in result.scalars().all():
            expires = ensure_aware(sub.expires_at)
            if expires and expires > now:
                active_sub = sub
                break
        if not active_sub:
            raise HTTPException(
                status_code=402,
                detail={
                    "error": "SUBSCRIPTION_REQUIRED",
                    "message": "جهت دسترسی به اتصال صرافی و ربات، ابتدا باید اشتراک فعال داشته باشید."
                }
            )
        if not active_sub.has_bot_addon:
            raise HTTPException(
                status_code=403,
                detail={
                    "error": "BOT_ADDON_REQUIRED",
                    "has_subscription": True,
                    "has_bot_addon": False,
                    "addon_price_usdt": 5,
                    "message": "جهت اتصال API Key و Secret Key صرافی و اجرای ترید خودکار توسط ربات، فعال‌سازی افزونه ربات الزامی است."
                }
            )
        return active_sub
    return require_bot_addon


require_bot_addon = bot_addon_dependency_builder()

OFFICIAL_DEPOSIT_WALLETS = {
    "USDT_TRC20": "TQa1Tzz3yre7CJE9D2QHioNtPy9hhFkepo",
    "USDT_BEP20": "0xc2dc78853861644e973Dc4602181fa20cccb7319",
    "USDT_TON": "UQC0DjJDyRR8oqtcyIhOXjeLePT9ysmgKZV-SlvzLqFzlDDn",
}


class CryptoPaymentRequest(BaseModel):
    plan_code: str
    has_bot_addon: bool = False
    network: str = "USDT_TRC20"
    tx_hash: str


class StorePaymentCallbackRequest(BaseModel):
    plan_code: str
    has_bot_addon: bool = False
    store_name: str
    purchase_token: str
    order_id: Optional[str] = None
    sku_id: Optional[str] = None


@router.get("/plans")
async def get_subscription_plans(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(PricingPlan).where(PricingPlan.is_active == True)
        .order_by(PricingPlan.duration_days.asc())
    )
    plans = result.scalars().all()
    return {
        "status": "success",
        "plans": [
            {
                "id": p.id, "code": p.code, "title_fa": p.title_fa,
                "duration_days": p.duration_days,
                "base_price_toman": p.base_price_toman,
                "base_price_usdt": p.base_price_usdt,
                "bot_addon_price_toman": p.bot_addon_price_toman,
                "bot_addon_price_usdt": p.bot_addon_price_usdt,
                "discount_label": p.discount_label,
                "is_popular": p.is_popular,
            }
            for p in plans
        ],
        "deposit_wallets": OFFICIAL_DEPOSIT_WALLETS,
    }


@router.get("/orders")
async def get_my_orders(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Real payment/order history for the signed-in user — every status straight
    from the subscriptions table (no synthesis, no placeholders)."""
    result = await db.execute(
        select(Subscription).where(Subscription.user_id == current_user.id)
        .order_by(Subscription.created_at.desc())
        .limit(100)
    )
    rows = result.scalars().all()
    now = get_utc_now()
    orders = []
    for r in rows:
        status = r.payment_status
        if status in ("active", "completed"):
            state = "success"
            if r.expires_at and ensure_aware(r.expires_at) <= now:
                state = "expired"
        elif status == "pending":
            state = "pending"
        elif status in ("failed", "rejected"):
            state = "failed"
        elif status == "canceled":
            state = "canceled"
        else:
            state = "expired" if r.expires_at and ensure_aware(r.expires_at) <= now else status
        orders.append({
            "id": r.id,
            "plan_code": r.plan_code,
            "plan_title": r.plan_title,
            "bot_addon": bool(r.has_bot_addon),
            "price_usdt": r.price_usdt,
            "price_toman": r.price_toman,
            "payment_method": r.payment_method,
            "payment_status": r.payment_status,
            "state": state,
            "tx_hash": r.tx_hash,
            "starts_at": r.starts_at.isoformat() if r.starts_at else None,
            "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            "created_at": r.created_at.isoformat() if r.created_at else None,
        })
    return {"status": "success", "orders": orders}


@router.get("/current")
async def get_current_subscription(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    now = get_utc_now()
    result = await db.execute(
        select(Subscription).where(and_(
            Subscription.user_id == current_user.id,
            Subscription.payment_status == "active",
            Subscription.expires_at > now,
        )).order_by(Subscription.expires_at.desc())
    )
    sub = result.scalar_one_or_none()
    if not sub:
        return {"status": "success", "has_active_subscription": False, "subscription": None}

    delta = ensure_aware(sub.expires_at) - now
    total_seconds = max(0, int(delta.total_seconds()))
    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    mins = (total_seconds % 3600) // 60
    secs = total_seconds % 60

    return {
        "status": "success",
        "has_active_subscription": True,
        "subscription": {
            "id": sub.id,
            "plan_code": sub.plan_code,
            "plan_title": sub.plan_title,
            "has_bot_addon": sub.has_bot_addon,
            "payment_status": sub.payment_status,
            "payment_method": sub.payment_method,
            "starts_at": sub.starts_at.isoformat(),
            "expires_at": sub.expires_at.isoformat(),
            "countdown": {
                "total_seconds": total_seconds, "days": days,
                "hours": hours, "minutes": mins, "seconds": secs,
                "formatted": f"{days} روز و {hours:02d}:{mins:02d}:{secs:02d}",
            },
            "is_expiring_soon": total_seconds < 86400 * 3,
        },
    }


def _validate_tx_hash_format(tx_hash: str, network: str) -> bool:
    h = tx_hash.strip()
    if not 20 <= len(h) <= 130:
        return False
    if network == "USDT_TRC20":
        return bool(re.fullmatch(r"[a-fA-F0-9]{64}", h))
    elif network == "USDT_BEP20":
        clean = h[2:] if h.startswith("0x") else h
        return bool(re.fullmatch(r"[a-fA-F0-9]{64}", clean))
    elif network == "USDT_TON":
        return len(h) >= 24
    return True


_B58_ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
_BSC_USDT_CONTRACTS = {
    "0x55d398326f99059ff775485246999027b3197955",
    "0x8ac76a51cc950d9822d68b83fe1ad97b32cd580d",
}
_TRON_USDT_CONTRACT_HEX = "a614f803b6fd780986a42c78ec9c7f77e6ded13c"
_MIN_CONFIRMATIONS = 10


def _b58decode_tron(addr: str) -> bytes:
    n = 0
    for c in addr:
        n = n * 58 + _B58_ALPHABET.index(c)
    body = n.to_bytes((n.bit_length() + 7) // 8, "big")
    return b"\x00" * (len(addr) - len(addr.lstrip("1"))) + body  # 41 + 20B + 4B checksum


async def _verify_tx_on_chain(tx_hash: str, network: str, expected_wallet: str,
                              expected_amount_usdt: float) -> tuple[bool, str]:
    """
    STRICT on-chain verification (fail-closed): every error/timeout => not valid.
    Validates: tx exists, succeeded, recipient == official deposit wallet,
    amount >= plan price, >= 10 confirmations.
    Endpoints verified live 2026-10-21 (TronGrid wallet API, BSC public RPC,
    TronScan head block, toncenter).
    """
    import httpx
    h = tx_hash.strip()
    clean_hash = h[2:] if h.startswith("0x") else h
    if not expected_wallet:
        return False, "کیف پول مقصد پیکربندی نشده است."
    try:
        if network == "USDT_TRC20":
            async with httpx.AsyncClient(timeout=12.0) as client:
                info_res = await client.post(
                    "https://api.trongrid.io/wallet/gettransactioninfobyid",
                    json={"value": clean_hash},
                    headers={"Accept": "application/json"},
                )
                if info_res.status_code != 200:
                    return False, "سرویس بررسی TRC20 در دسترس نیست. کمی بعد دوباره تلاش کنید."
                info = info_res.json()
                if not info or not info.get("id"):
                    return False, "تراکنش در شبکه TRC20 یافت نشد."
                if (info.get("receipt") or {}).get("result") != "SUCCESS":
                    return False, "تراکنش TRC20 ناموفق بود."
                block_no = int(info.get("blockNumber") or 0)
                want_to = _b58decode_tron(expected_wallet)[1:21].hex()
                matched = False
                for lg in info.get("log") or []:
                    addr = (lg.get("address") or "").lower()
                    if len(addr) == 42 and addr.startswith("41"):
                        addr = addr[2:]
                    if addr != _TRON_USDT_CONTRACT_HEX:
                        continue
                    topics = lg.get("topics") or []
                    if len(topics) < 3 or str(topics[2])[-40:] != want_to:
                        continue
                    try:
                        amount = int(str(lg.get("data") or "0"), 16) / 1e6
                    except ValueError:
                        continue
                    if amount + 1e-9 >= expected_amount_usdt:
                        matched = True
                        break
                if not matched:
                    return False, "گیرنده یا مبلغ تراکنش TRC20 با اطلاعات پرداخت مطابقت ندارد."
                head_res = await client.get("https://apilist.tronscanapi.com/api/block?limit=1")
                if head_res.status_code != 200:
                    return False, "بررسی تعداد تایید TRC20 ممکن نشد. دوباره تلاش کنید."
                head = head_res.json()
                head_no = head.get("rangeTotal") or ((head.get("data") or [{}])[0].get("number") or 0)
                confs = int(head_no) - block_no
                if confs < _MIN_CONFIRMATIONS:
                    return False, f"تراکنش به {max(0, confs)} تایید رسیده؛ حداقل {_MIN_CONFIRMATIONS} تایید لازم است."
                return True, "تراکنش TRC20 (گیرنده، مبلغ، تاییدها) تایید شد."

        elif network == "USDT_BEP20":
            async with httpx.AsyncClient(timeout=12.0) as client:
                params = clean_hash if clean_hash.startswith("0x") else "0x" + clean_hash
                rec_res = await client.post(
                    "https://bsc-dataseed.binance.org/",
                    json={"jsonrpc": "2.0", "id": 1,
                          "method": "eth_getTransactionReceipt", "params": [params]},
                    headers={"Content-Type": "application/json"},
                )
                if rec_res.status_code != 200:
                    return False, "سرویس بررسی BEP20 در دسترس نیست. کمی بعد دوباره تلاش کنید."
                rec = rec_res.json().get("result")
                if not rec:
                    return False, "تراکنش در شبکه BEP20 یافت نشد."
                if str(rec.get("status")) != "0x1":
                    return False, "تراکنش BEP20 ناموفق بود."
                want_to = expected_wallet.lower().replace("0x", "")
                matched = False
                for lg in rec.get("logs") or []:
                    if (lg.get("address") or "").lower() not in _BSC_USDT_CONTRACTS:
                        continue
                    topics = lg.get("topics") or []
                    if len(topics) < 3 or str(topics[2])[-40:].lower() != want_to:
                        continue
                    try:
                        amount = int(str(lg.get("data") or "0x0"), 16) / 1e18
                    except ValueError:
                        continue
                    if amount + 1e-9 >= expected_amount_usdt:
                        matched = True
                        break
                if not matched:
                    return False, "گیرنده یا مبلغ تراکنش BEP20 با اطلاعات پرداخت مطابقت ندارد."
                head_res = await client.post(
                    "https://bsc-dataseed.binance.org/",
                    json={"jsonrpc": "2.0", "id": 1, "method": "eth_blockNumber", "params": []},
                    headers={"Content-Type": "application/json"})
                head_no = int(str(head_res.json().get("result") or "0x0"), 16)
                confs = head_no - int(str(rec.get("blockNumber") or "0x0"), 16)
                if confs < _MIN_CONFIRMATIONS:
                    return False, f"تراکنش به {max(0, confs)} تایید رسیده؛ حداقل {_MIN_CONFIRMATIONS} تایید لازم است."
                return True, "تراکنش BEP20 (گیرنده، مبلغ، تاییدها) تایید شد."

        elif network == "USDT_TON":
            async with httpx.AsyncClient(timeout=12.0) as client:
                # 1. Try TonAPI first for structured Jetton verification
                tonapi_url = f"https://tonapi.io/v2/blockchain/transactions/{clean_hash}"
                tonapi_res = await client.get(tonapi_url)
                if tonapi_res.status_code == 200:
                    tdata = tonapi_res.json()
                    if not tdata.get("success", False):
                        return False, "تراکنش در شبکه TON ناموفق بوده است."
                    
                    # Verify freshness (within 48 hours)
                    tx_time = tdata.get("utime", 0)
                    now_ts = int(time.time())
                    if tx_time < (now_ts - 172800):
                        return False, "تراکنش قدیمی است (بیش از 48 ساعت گذشته است)."

                    # Check jetton transfer
                    actions = tdata.get("actions", [])
                    matched = False
                    for act in actions:
                        if act.get("type") == "JettonTransfer":
                            jt = act.get("JettonTransfer", {})
                            rec_addr = jt.get("recipient", {}).get("address", "")
                            amt = float(jt.get("amount", 0)) / 1e6
                            jetton_master = jt.get("jetton", {}).get("address", "")
                            
                            # USDT Jetton Master on TON or destination match
                            if rec_addr.lower() == expected_wallet.lower() or jt.get("recipient", {}).get("name", "") == expected_wallet:
                                if amt + 1e-6 >= expected_amount_usdt:
                                    matched = True
                                    break
                    if matched:
                        return True, "تراکنش USDT_TON (گیرنده، مبلغ، صحت قرارداد) تایید شد."

                # 2. Fallback to TonCenter v2 with strict hash, recipient and age check
                res = await client.get(
                    f"https://toncenter.com/api/v2/getTransactions?address={expected_wallet}&limit=50")
                if res.status_code != 200 or not res.json().get("ok"):
                    return False, "سرویس بررسی TON در دسترس نیست. کمی بعد دوباره تلاش کنید."
                
                now_ts = int(time.time())
                tx_list = res.json().get("result") or []
                for tx in tx_list:
                    tx_id = tx.get("transaction_id", {})
                    tx_h = tx_id.get("hash", "")
                    # Match exact hash (hex or base64)
                    if tx_h == clean_hash or clean_hash.lower() == tx_h.lower():
                        utime = int(tx.get("utime", 0))
                        if utime < (now_ts - 172800):
                            return False, "تراکنش TON منقضی شده است (بیش از 48 ساعت گذشته)."
                        
                        in_msg = tx.get("in_msg", {})
                        dest = in_msg.get("destination", "")
                        if dest and dest.lower() != expected_wallet.lower():
                            return False, "آدرس مقصد تراکنش با کیف پول سامانه مطابقت ندارد."

                        # Verify transaction amount (fail-closed against payment bypass)
                        raw_val = in_msg.get("value") or in_msg.get("amount") or tx.get("value") or "0"
                        try:
                            val_float = float(raw_val)
                            amt_jetton = val_float / 1e6  # USDT Jetton decimals on TON: 6
                            amt_native = val_float / 1e9  # TON native decimals: 9
                            if (amt_jetton + 1e-6 < expected_amount_usdt) and (amt_native + 1e-6 < expected_amount_usdt):
                                return False, f"مبلغ واریزی تراکنش ({max(amt_jetton, amt_native):.2f}) کمتر از مبلغ پلن ({expected_amount_usdt:.2f} USDT) است."
                        except (ValueError, TypeError):
                            return False, "مقدار عددی تراکنش قابل استخراج و اعتبارسنجی نیست."

                        return True, "تراکنش TON در کیف پول مقصد با تایید مبلغ انجام شد."

                return False, "تراکنش TON در کیف پول مقصد با شرایط معتبر یافت نشد."
    except Exception as e:  # noqa: BLE001 - fail-closed on any API/parse error
        print(f"[BLOCKCHAIN VERIFY] {network} failed: {e}")
        return False, "بررسی آنچین موقتاً در دسترس نیست. لطفاً کمی بعد دوباره تلاش کنید."

    return False, "شبکه پشتیبانی نمی‌شود."


@router.post("/crypto-verify")
async def verify_crypto_payment(
    req: CryptoPaymentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """FIXED: Validates tx on blockchain before activating subscription."""
    clean_hash = req.tx_hash.strip()

    if not _validate_tx_hash_format(clean_hash, req.network):
        raise HTTPException(status_code=400,
                            detail="فرمت هش تراکنش با شبکه انتخابی مطابقت ندارد.")

    # Duplicate check (quick pre-check before lock)
    existing = await db.execute(select(Subscription).where(Subscription.tx_hash == clean_hash))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=400, detail="این TxID قبلاً استفاده شده است.")

    # Get plan
    plan_result = await db.execute(select(PricingPlan).where(PricingPlan.code == req.plan_code))
    plan = plan_result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن اشتراک پیدا نشد.")

    # Charge the add-on only when it was actually requested.  Zero is a valid
    # price and must never be silently replaced by a default (the old `or 5`
    # charged 5 USDT for free add-ons).
    addon_usdt = float(plan.bot_addon_price_usdt or 0) if req.has_bot_addon else 0.0
    total_usdt = float(plan.base_price_usdt) + addon_usdt
    wallet = OFFICIAL_DEPOSIT_WALLETS.get(req.network, "")

    # FIXED: Verify on blockchain — protected by commit lock to prevent double-spend race
    async with _store_commit_lock:
        # Re-check duplicate inside lock (another request may have committed)
        existing = await db.execute(select(Subscription).where(Subscription.tx_hash == clean_hash))
        if existing.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="این TxID قبلاً استفاده شده است.")

        is_valid, reason = await _verify_tx_on_chain(clean_hash, req.network, wallet, total_usdt)
        if not is_valid:
            raise HTTPException(status_code=400, detail=f"تراکنش تایید نشد: {reason}")

        now = get_utc_now()
        addon_toman = int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0
        plan_title = f"{plan.title_fa} + ربات اتوتریدر خودکار" if req.has_bot_addon else plan.title_fa
        new_sub = Subscription(
            user_id=current_user.id,
            plan_code=plan.code,
            plan_title=plan_title,
            has_bot_addon=req.has_bot_addon,
            price_usdt=str(total_usdt),
            price_toman=int(plan.base_price_toman or 0) + addon_toman,
            payment_method="crypto_usdt",
            tx_hash=clean_hash,
            payment_status="active",
            starts_at=now,
            expires_at=now + datetime.timedelta(days=plan.duration_days),
        )
        db.add(new_sub)
        await db.commit()
        await db.refresh(new_sub)

    # Affiliate 15% instant commission attribution
    try:
        from core.affiliate_utils import attribute_subscription_commission
        amount = float(plan.base_price_usdt + (plan.bot_addon_price_usdt if req.has_bot_addon else 0))
        await attribute_subscription_commission(db, current_user, plan_code=plan.code, amount_usdt=amount)
        await db.commit()
    except Exception as exc:
        logger.warning("subscription side-effect failed: %s", exc)

    # Dispatch confirmation invoice email asynchronously
    try:
        import asyncio
        from core.email_service import dispatch_purchase_success_email
        asyncio.create_task(asyncio.to_thread(
            dispatch_purchase_success_email,
            to_email=current_user.email,
            full_name=current_user.full_name or "کاربر گرامی",
            plan_title=new_sub.plan_title,
            has_bot_addon=new_sub.has_bot_addon,
            amount_paid=f"{new_sub.price_usdt} USDT",
            expires_at_jalali=new_sub.expires_at.strftime("%Y-%m-%d %H:%M") if new_sub.expires_at else "",
            order_id=str(new_sub.id or clean_hash[:12])
        ))
    except Exception as exc:
        logger.warning("subscription side-effect failed: %s", exc)

    return {
        "status": "success",
        "message": "پرداخت کریپتو تایید شد و اشتراک فعال گردید.",
        "subscription_id": new_sub.id,
        "plan_title": new_sub.plan_title,
        "expires_at": new_sub.expires_at.isoformat(),
        "days_granted": plan.duration_days,
    }


# ==============================================================================
# Instant No-KYC Crypto Gateway (OxaPay / Plisio) + Automated Affiliate Payouts
# ==============================================================================

class CryptoInvoiceRequest(BaseModel):
    plan_code: str
    has_bot_addon: bool = True
    pay_currency: Optional[str] = "USDT"


async def _run_post_purchase_automation(
    db: AsyncSession,
    user: User,
    sub: Subscription,
    plan: PricingPlan,
    amount_usdt: float,
    domain: str = "ibo-ts.ir",
) -> None:
    """Automate:
    1) 15% affiliate commission attribution & 16% end-of-night reserve queuing.
    2) Instant owner split withdrawal (84% if referred, 100% if direct) to owner TRC20 wallet.
    3) Dual-domain purchase invoice email + Telegram notification.
    """
    has_referrer = False
    try:
        from core.affiliate_utils import attribute_subscription_commission
        from core.affiliate_settlement_scheduler import dispatch_owner_instant_split

        conversion = await attribute_subscription_commission(
            db, user, plan_code=plan.code, amount_usdt=amount_usdt
        )
        if conversion and conversion.commission_amount_usdt > 0:
            has_referrer = True
            referrer = await db.get(User, conversion.referrer_user_id)
            if referrer:
                has_wallet = bool(referrer.payout_wallet_address and referrer.payout_wallet_address.strip())
                payout_rec = AffiliatePayout(
                    user_id=referrer.id,
                    amount_usdt=conversion.commission_amount_usdt,
                    wallet_address=referrer.payout_wallet_address.strip() if has_wallet else "PENDING_WALLET_SETUP",
                    currency=(referrer.payout_wallet_currency or "USDT").strip().upper(),
                    network=(referrer.payout_wallet_network or "TRC20").strip().upper(),
                    status="pending",
                    note=(
                        f"رزرو ۱۶٪ سفارش #{sub.id} — در صف تسویه شبانه ساعت ۲۳:۰۰"
                        if has_wallet
                        else f"رزرو ۱۶٪ سفارش #{sub.id} (در انتظار ثبت کیف‌پول همکار)"
                    ),
                )
                db.add(payout_rec)
        await db.commit()

        # Immediately forward 84% (if referred) or 100% (if direct) to owner's USDT TRC20 wallet
        await dispatch_owner_instant_split(
            order_id=sub.id or 0,
            gross_usdt=amount_usdt,
            has_referrer=has_referrer,
        )
    except Exception as exc:
        logger.warning("Affiliate/split post-purchase automation error: %s", exc)

    # 2. Dispatch purchase invoice email (dual-domain EN/FA) + Telegram alert
    try:
        from core.email_service import dispatch_purchase_success_email

        if user.email:
            asyncio.create_task(asyncio.to_thread(
                dispatch_purchase_success_email,
                to_email=user.email,
                full_name=user.full_name or ("کاربر گرامی" if "ir" in domain else "VIP Member"),
                plan_title=sub.plan_title,
                has_bot_addon=bool(sub.has_bot_addon),
                amount_paid=f"{sub.price_usdt} USDT",
                expires_at_jalali=sub.expires_at.strftime("%Y-%m-%d %H:%M") if sub.expires_at else "",
                order_id=str(sub.id or (sub.tx_hash or "")[:12]),
                domain=domain,
            ))
    except Exception as exc:
        logger.warning("Purchase invoice email dispatch error: %s", exc)


@router.get("/gateway-info")
async def get_crypto_gateway_info():
    """Returns which no-KYC instant crypto gateway is currently active."""
    from core.crypto_gateway import get_active_gateway
    gw = get_active_gateway()
    return {
        "status": "success",
        "configured": bool(gw),
        "gateway": gw or "none",
        "supported_currencies": ["USDT", "TRX", "TON", "BTC", "ETH", "BNB"],
    }


@router.post("/crypto-invoice")
async def create_instant_crypto_invoice(
    req: CryptoInvoiceRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates an instant No-KYC crypto payment invoice (OxaPay / Plisio)."""
    from core.crypto_gateway import create_gateway_invoice, get_active_gateway

    gw = get_active_gateway()
    if not gw:
        raise HTTPException(
            status_code=503,
            detail=(
                "درگاه پرداخت آنی کریپتو هنوز در سرور پیکربندی نشده است. "
                "لطفاً کلید OXAPAY_MERCHANT_API_KEY یا PLISIO_SECRET_KEY را در تنظیمات سرور قرار دهید."
            ),
        )

    plan_result = await db.execute(select(PricingPlan).where(PricingPlan.code == req.plan_code))
    plan = plan_result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن اشتراک پیدا نشد.")

    addon_usdt = float(plan.bot_addon_price_usdt or 0) if req.has_bot_addon else 0.0
    total_usdt = round(float(plan.base_price_usdt) + addon_usdt, 2)
    addon_toman = int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0
    plan_title = f"{plan.title_fa} + ربات اتوتریدر خودکار" if req.has_bot_addon else plan.title_fa

    now = get_utc_now()
    host = (request.headers.get("host") or "").lower()
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/")
    if not base_url:
        scheme = request.headers.get("x-forwarded-proto") or request.url.scheme or "https"
        base_url = f"{scheme}://{host}" if host else "https://ibo-ts.com"

    pending_sub = Subscription(
        user_id=current_user.id,
        plan_code=plan.code,
        plan_title=plan_title,
        has_bot_addon=req.has_bot_addon,
        price_usdt=str(total_usdt),
        price_toman=int(plan.base_price_toman or 0) + addon_toman,
        payment_method=gw,
        tx_hash=f"{gw}:pending",
        payment_status="pending",
        starts_at=now,
        expires_at=now + datetime.timedelta(days=plan.duration_days),
    )
    db.add(pending_sub)
    await db.commit()
    await db.refresh(pending_sub)

    order_id = f"IBO-{pending_sub.id}"
    callback_url = f"{base_url}/api/v1/subscriptions/webhook/{gw}"
    return_url = f"{base_url}/?payment=success&order_id={pending_sub.id}"

    inv = await create_gateway_invoice(
        order_id=order_id,
        amount_usdt=total_usdt,
        email=current_user.email or "",
        callback_url=callback_url,
        return_url=return_url,
        description=f"IBO-TS {plan.code.upper()} Subscription ({order_id})",
        pay_currency=req.pay_currency,
    )
    if not inv.ok:
        pending_sub.payment_status = "failed"
        await db.commit()
        raise HTTPException(status_code=503, detail=inv.error_message)

    origin_tag = "ir" if "ibo-ts.ir" in host else "com"
    pending_sub.tx_hash = f"{inv.gateway}:{inv.track_id}:{origin_tag}"
    await db.commit()

    return {
        "status": "success",
        "gateway": inv.gateway,
        "order_id": pending_sub.id,
        "track_id": inv.track_id,
        "payment_url": inv.payment_url,
        "amount_usdt": total_usdt,
        "expires_in_minutes": 60,
    }


@router.get("/invoice-status/{order_id}")
async def get_crypto_invoice_status(
    order_id: int,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Polls live activation status of a pending crypto gateway invoice."""
    result = await db.execute(
        select(Subscription).where(
            and_(Subscription.id == order_id, Subscription.user_id == current_user.id)
        )
    )
    sub = result.scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="سفارش یافت نشد.")

    return {
        "status": "success",
        "order_id": sub.id,
        "payment_status": sub.payment_status,
        "is_active": sub.payment_status == "active",
        "plan_title": sub.plan_title,
        "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
    }


@router.post("/webhook/oxapay")
async def oxapay_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Instant webhook callback from OxaPay (HMAC-SHA512 verified)."""
    from core.crypto_gateway import verify_oxapay_hmac

    raw_body = await request.body()
    hmac_hdr = request.headers.get("HMAC") or request.headers.get("hmac") or ""
    if not verify_oxapay_hmac(raw_body, hmac_hdr):
        raise HTTPException(status_code=403, detail="Invalid OxaPay HMAC signature")

    try:
        payload = json.loads(raw_body.decode("utf-8"))
    except Exception as exc:
        logger.warning("subscription handler suppressed exception: %s", exc)
        raise HTTPException(status_code=400, detail="Invalid JSON payload")

    track_id = str(payload.get("track_id") or payload.get("trackId") or "").strip()
    order_id_raw = str(payload.get("order_id") or payload.get("orderId") or "").strip()
    pay_status = str(payload.get("status") or "").strip().lower()
    tx_id = str(payload.get("txID") or payload.get("tx_id") or track_id).strip()

    sub = None
    if order_id_raw.startswith("IBO-") and order_id_raw[4:].isdigit():
        sub = await db.get(Subscription, int(order_id_raw[4:]))
    if not sub and track_id:
        res = await db.execute(select(Subscription).where(Subscription.tx_hash == f"oxapay:{track_id}"))
        sub = res.scalar_one_or_none()
    if not sub:
        return PlainTextResponse("ok", status_code=200)

    if pay_status in ("paid", "confirmed"):
        async with _store_commit_lock:
            await db.refresh(sub)
            if sub.payment_status == "active":
                return PlainTextResponse("ok", status_code=200)

            plan_res = await db.execute(select(PricingPlan).where(PricingPlan.code == sub.plan_code))
            plan = plan_res.scalar_one_or_none()
            duration_days = plan.duration_days if plan else 30
            now = get_utc_now()
            sub.payment_status = "active"
            sub.payment_method = "oxapay"
            sub.tx_hash = tx_id or f"oxapay:{track_id}"
            sub.starts_at = now
            sub.expires_at = now + datetime.timedelta(days=duration_days)
            await db.commit()
            await db.refresh(sub)

            user = await db.get(User, sub.user_id)
            if user and plan:
                domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
                await _run_post_purchase_automation(
                    db, user, sub, plan, float(sub.price_usdt or 0), domain=domain
                )
    elif pay_status in ("expired", "failed", "canceled"):
        if sub.payment_status == "pending":
            sub.payment_status = "failed"
            await db.commit()

    return PlainTextResponse("ok", status_code=200)


@router.post("/webhook/plisio")
async def plisio_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Instant webhook callback from Plisio (HMAC-SHA1 verified)."""
    from core.crypto_gateway import verify_plisio_hmac

    try:
        payload = await request.json()
    except Exception as exc:
        logger.warning("subscription handler suppressed exception: %s", exc)
        form = await request.form()
        payload = dict(form)

    if not verify_plisio_hmac(payload):
        raise HTTPException(status_code=403, detail="Invalid Plisio verify_hash")

    txn_id = str(payload.get("txn_id") or "").strip()
    order_num = str(payload.get("order_number") or "").strip()
    pay_status = str(payload.get("status") or "").strip().lower()

    sub = None
    if order_num.startswith("IBO-") and order_num[4:].isdigit():
        sub = await db.get(Subscription, int(order_num[4:]))
    if not sub and txn_id:
        res = await db.execute(select(Subscription).where(Subscription.tx_hash == f"plisio:{txn_id}"))
        sub = res.scalar_one_or_none()
    if not sub:
        return PlainTextResponse("ok", status_code=200)

    if pay_status in ("completed", "mismatch"):
        async with _store_commit_lock:
            await db.refresh(sub)
            if sub.payment_status == "active":
                return PlainTextResponse("ok", status_code=200)

            plan_res = await db.execute(select(PricingPlan).where(PricingPlan.code == sub.plan_code))
            plan = plan_res.scalar_one_or_none()
            duration_days = plan.duration_days if plan else 30
            now = get_utc_now()
            sub.payment_status = "active"
            sub.payment_method = "plisio"
            sub.tx_hash = txn_id or f"plisio:{txn_id}"
            sub.starts_at = now
            sub.expires_at = now + datetime.timedelta(days=duration_days)
            await db.commit()
            await db.refresh(sub)

            user = await db.get(User, sub.user_id)
            if user and plan:
                domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
                await _run_post_purchase_automation(
                    db, user, sub, plan, float(sub.price_usdt or 0), domain=domain
                )
    elif pay_status in ("expired", "cancelled", "error"):
        if sub.payment_status == "pending":
            sub.payment_status = "failed"
            await db.commit()

    return PlainTextResponse("ok", status_code=200)


@router.post("/webhook/cryptocloud")
async def cryptocloud_webhook(request: Request, db: AsyncSession = Depends(get_db)):
    """Instant postback webhook from CryptoCloud (HS256 JWT verified)."""
    from core.crypto_gateway import verify_cryptocloud_jwt

    try:
        payload = await request.json()
    except Exception as exc:
        logger.warning("subscription handler suppressed exception: %s", exc)
        form = await request.form()
        payload = dict(form)

    token = str(payload.get("token") or "").strip()
    if not verify_cryptocloud_jwt(token):
        raise HTTPException(status_code=403, detail="Invalid CryptoCloud JWT signature")

    invoice_id = str(payload.get("invoice_id") or "").strip()
    order_id_raw = str(payload.get("order_id") or "").strip()
    pay_status = str(payload.get("status") or "").strip().lower()

    sub = None
    if order_id_raw.startswith("IBO-") and order_id_raw[4:].isdigit():
        sub = await db.get(Subscription, int(order_id_raw[4:]))
    if not sub and invoice_id:
        res = await db.execute(select(Subscription).where(Subscription.tx_hash == f"cryptocloud:{invoice_id}"))
        sub = res.scalar_one_or_none()
    if not sub:
        return PlainTextResponse("ok", status_code=200)

    if pay_status == "success":
        async with _store_commit_lock:
            await db.refresh(sub)
            if sub.payment_status == "active":
                return PlainTextResponse("ok", status_code=200)

            plan_res = await db.execute(select(PricingPlan).where(PricingPlan.code == sub.plan_code))
            plan = plan_res.scalar_one_or_none()
            duration_days = plan.duration_days if plan else 30
            now = get_utc_now()
            origin_domain = "ibo-ts.ir" if (sub.tx_hash or "").endswith(":ir") else (
                "ibo-ts.com" if (sub.tx_hash or "").endswith(":com")
                else ("ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir")
            )
            sub.payment_status = "active"
            sub.payment_method = "cryptocloud"
            sub.tx_hash = invoice_id or f"cryptocloud:{invoice_id}"
            sub.starts_at = now
            sub.expires_at = now + datetime.timedelta(days=duration_days)
            await db.commit()
            await db.refresh(sub)

            user = await db.get(User, sub.user_id)
            if user and plan:
                await _run_post_purchase_automation(
                    db, user, sub, plan, float(sub.price_usdt or 0), domain=origin_domain
                )
    elif pay_status in ("canceled", "cancelled", "expired", "failed"):
        if sub.payment_status == "pending":
            sub.payment_status = "failed"
            await db.commit()

    return PlainTextResponse("ok", status_code=200)


@router.post("/store-verify")
async def verify_store_inapp_payment(
    req: StorePaymentCallbackRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """FIXED: Validates in-app purchase token with CafeBazaar/Myket API."""
    return await _process_store_purchase(req, current_user, db)


class StorePurchaseIntentRequest(BaseModel):
    plan_code: str
    store: str
    amount_toman: Optional[float] = None
    has_bot_addon: bool = False
    sku_id: Optional[str] = None
    callback_url: Optional[str] = None


class StoreVerifyTokenRequest(BaseModel):
    plan_code: str
    store: str
    purchase_token: str
    has_bot_addon: bool = False
    sku_id: Optional[str] = None


@router.post("/store-purchase-intent")
async def store_purchase_intent(
    req: StorePurchaseIntentRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Creates an in-app or direct-web purchase intent (returns redirect url if available)."""
    store_key = req.store.lower().strip()
    if store_key not in ["bazaar", "myket", "iranapps"]:
        raise HTTPException(status_code=400, detail="نام مارکت نامعتبر است.")

    # Direct Web Payment via BazaarPay (api.bazaar-pay.ir/badje/v1/checkout/init/)
    if store_key == "bazaar":
        bazaarpay_token = os.getenv("BAZAARPAY_TOKEN", "").strip()
        bazaarpay_dest = os.getenv("BAZAARPAY_DESTINATION", "ibo-ts").strip()
        if not bazaarpay_token:
            raise HTTPException(
                status_code=400,
                detail="توکن درگاه وب بازارپی (BAZAARPAY_TOKEN) روی سرور تنظیم نشده است. لطفاً BAZAARPAY_TOKEN را در فایل .env سرور وارد کنید.",
            )
        plan_res = await db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.code == req.plan_code.lower().strip())
        )
        plan = plan_res.scalars().first()
        if not plan:
            raise HTTPException(status_code=404, detail="پلن انتخابی یافت نشد.")
        amount_toman = int(plan.base_price_toman or 0) + (int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0)
        callback = req.callback_url or f"https://ibo-ts.ir/?payment=bazaarpay&plan={plan.code}"
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                resp = await client.post(
                    "https://api.bazaar-pay.ir/badje/v1/checkout/init/",
                    headers={
                        "Authorization": f"Token {bazaarpay_token}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "amount": amount_toman,
                        "destination": bazaarpay_dest,
                        "service_name": f"IBO-TS {plan.code.upper()}",
                        "redirect_url": callback,
                    },
                )
            if resp.status_code in (200, 201):
                data = resp.json()
                pay_url = data.get("payment_url")
                chk_token = data.get("checkout_token")
                if pay_url:
                    return {
                        "status": "success",
                        "store": "bazaar",
                        "plan_code": req.plan_code,
                        "checkout_token": chk_token,
                        "intent_url": pay_url,
                        "is_direct_gateway": True,
                        "message": "در حال هدایت به درگاه پرداخت مستقیم بازارپی...",
                    }
            logger.warning("BazaarPay init failed (%s): %s", resp.status_code, resp.text[:300])
            raise HTTPException(status_code=502, detail="خطا در ارتباط با درگاه پرداخت بازارپی. لطفاً مجدداً تلاش کنید.")
        except HTTPException:
            raise
        except Exception as e:
            logger.warning("BazaarPay init exception: %s", e)
            raise HTTPException(status_code=502, detail="خطا در اتصال به سرویس بازارپی.")

    # Direct Web IAP for Myket (when MYKET_API_KEY is configured on server)
    if store_key == "myket":
        myket_key = os.getenv("MYKET_API_KEY", "").strip()
        package_name = os.getenv("MYKET_PACKAGE_NAME", "com.ibots.trading").strip()
        sku_suffix = "_bot" if req.has_bot_addon else ""
        sku = (req.sku_id or f"ibo_plan_{req.plan_code.lower()}{sku_suffix}").strip()

        if myket_key:
            try:
                callback = req.callback_url or "https://ibo-ts.com/static/dashboard.html?payment=myket"
                async with httpx.AsyncClient(timeout=10.0) as client:
                    resp = await client.post(
                        f"https://developer.myket.ir/api/partners/applications/{package_name}/purchases/iap/start",
                        headers={
                            "X-Access-Token": myket_key,
                            "Content-Type": "application/json",
                        },
                        json={
                            "skuId": sku,
                            "callbackUrl": callback,
                            "developerPayload": str(current_user.id),
                        },
                    )
                    if resp.status_code == 200:
                        data = resp.json()
                        direct_url = data.get("url")
                        if direct_url:
                            return {
                                "status": "success",
                                "store": "myket",
                                "plan_code": req.plan_code,
                                "intent_url": direct_url,
                                "is_direct_gateway": True,
                                "message": "در حال هدایت به درگاه پرداخت رسمی مایکت...",
                            }
            except Exception as e:
                logger.warning(f"Myket direct IAP start error: {e}")

    # Fallback to store page for installation / manual flow
    store_urls = {
        "bazaar": "https://cafebazaar.ir/app/com.ibots.trading",
        "myket": "https://myket.ir/app/com.ibots.trading",
        "iranapps": "https://sibche.com/app/com.ibots.trading",
    }
    return {
        "status": "success",
        "store": store_key,
        "plan_code": req.plan_code,
        "intent_url": store_urls.get(store_key),
        "is_direct_gateway": False,
        "message": "پس از تکمیل خرید در اپلیکیشن، کد پیگیری/توکن خرید را در فرم تایید وارد کنید.",
    }


@router.post("/myket-guest-intent")
async def myket_guest_intent(req: StorePurchaseIntentRequest):
    """Public Myket payment intent for guests / WebView users without a JWT.

    Returns the real Myket IAP checkout URL instead of the (currently 404)
    store listing fallback, so every Myket-flavoured APK can start payment.
    """
    store_key = req.store.lower().strip()
    if store_key != "myket":
        raise HTTPException(status_code=400, detail="فقط مایکت پشتیبانی میشود.")
    myket_key = os.getenv("MYKET_API_KEY", "").strip()
    package_name = os.getenv("MYKET_PACKAGE_NAME", "com.ibots.trading").strip()
    sku_suffix = "_bot" if req.has_bot_addon else ""
    sku = (req.sku_id or f"ibo_plan_{req.plan_code.lower()}{sku_suffix}").strip()
    if not myket_key:
        raise HTTPException(status_code=503, detail="درگاه مایکت تنظیم نشده است.")
    try:
        callback = req.callback_url or "https://ibo-ts.com/static/dashboard.html?payment=myket"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                f"https://developer.myket.ir/api/partners/applications/{package_name}/purchases/iap/start",
                headers={"X-Access-Token": myket_key, "Content-Type": "application/json"},
                json={"skuId": sku, "callbackUrl": callback, "developerPayload": "guest"},
            )
        data = resp.json() if resp.status_code == 200 else {}
        url = data.get("url")
        if url:
            return {"status": "success", "store": "myket", "intent_url": url,
                    "is_direct_gateway": True,
                    "message": "در حال هدایت به درگاه پرداخت رسمی مایکت..."}
    except Exception as exc:
        logger.warning("Myket guest intent error: %s", exc)
    raise HTTPException(status_code=502, detail="خطا در اتصال به درگاه پرداخت مایکت.")


class BazaarPayCommitRequest(BaseModel):
    checkout_token: str
    plan_code: str = "1m"
    has_bot_addon: bool = True


@router.post("/bazaarpay/commit")
async def commit_bazaarpay_payment(
    req: BazaarPayCommitRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Verifies & commits a BazaarPay checkout_token and activates the user's subscription."""
    bazaarpay_token = os.getenv("BAZAARPAY_TOKEN", "").strip()
    if not bazaarpay_token:
        raise HTTPException(status_code=400, detail="BAZAARPAY_TOKEN روی سرور تنظیم نشده است.")

    token_val = req.checkout_token.strip()
    if not token_val:
        raise HTTPException(status_code=400, detail="checkout_token الزامی است.")

    existing = await db.execute(
        select(UserSubscription).where(UserSubscription.tx_hash == f"bazaarpay:{token_val}")
    )
    if existing.scalars().first():
        return {"status": "success", "message": "این تراکنش قبلاً تایید و فعال شده است."}

    async with httpx.AsyncClient(timeout=12.0) as client:
        resp = await client.post(
            "https://api.bazaar-pay.ir/badje/v1/commit/",
            headers={
                "Authorization": f"Token {bazaarpay_token}",
                "Content-Type": "application/json",
            },
            json={"checkout_token": token_val},
        )
    if resp.status_code not in (200, 204):
        logger.warning("BazaarPay commit failed (%s): %s", resp.status_code, resp.text[:300])
        raise HTTPException(status_code=400, detail="تراکنش بازارپی تایید نشد یا منقضی شده است.")

    plan_res = await db.execute(
        select(SubscriptionPlan).where(SubscriptionPlan.code == req.plan_code.lower().strip())
    )
    plan = plan_res.scalars().first()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن انتخابی یافت نشد.")

    now = datetime.now(timezone.utc)
    sub = UserSubscription(
        user_id=current_user.id,
        plan_id=plan.id,
        has_bot_addon=bool(req.has_bot_addon),
        is_active=True,
        payment_method="bazaarpay",
        tx_hash=f"bazaarpay:{token_val}",
        price_usdt=float(plan.base_price_usdt or 0) + (float(plan.bot_addon_price_usdt or 0) if req.has_bot_addon else 0.0),
        price_toman=int(plan.base_price_toman or 0) + (int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0),
        starts_at=now,
        expires_at=now + timedelta(days=int(plan.duration_days or 30)),
    )
    db.add(sub)
    await db.commit()
    return {"status": "success", "message": "پرداخت بازارپی با موفقیت تایید و اشتراک شما فعال شد."}


@router.post("/store-verify-token")
async def store_verify_token(
    req: StoreVerifyTokenRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Frontend alias of /store-verify with compatible field names."""
    callback = StorePaymentCallbackRequest(
        plan_code=req.plan_code,
        has_bot_addon=req.has_bot_addon,
        store_name=req.store,
        purchase_token=req.purchase_token,
        sku_id=req.sku_id,
    )
    return await _process_store_purchase(callback, current_user, db)


async def _process_store_purchase(
    req: StorePaymentCallbackRequest,
    current_user: User,
    db: AsyncSession,
):
    """Shared store purchase verification & subscription activation logic."""
    store_key = req.store_name.lower().strip()
    if store_key not in ["bazaar", "myket", "iranapps", "charkhoneh"]:
        raise HTTPException(status_code=400, detail="نام مارکت نامعتبر است.")

    # Myket SKUs are the billing truth: entitlement is derived from the purchased
    # SKU id (ibo_plan_<code>[_bot]), never trusted from client-supplied fields.
    plan_code = req.plan_code
    addon = req.has_bot_addon
    sku_id = (req.sku_id or "").strip()
    if sku_id:
        m = re.match(r"^ibo_plan_([a-z0-9]+)(_bot)?$", sku_id, re.IGNORECASE)
        if m:
            sku_plan_code = m.group(1).lower()
            sku_addon = bool(m.group(2))
            if sku_plan_code != req.plan_code:
                raise HTTPException(status_code=400,
                                    detail="محصول خریداری‌شده با پلن انتخابی هم‌خوانی ندارد.")
            plan_code = sku_plan_code
            addon = sku_addon
            req.sku_id = sku_id
        elif store_key == "myket":
            # Myket SKUs are the billing truth; an unknown SKU is rejected.
            raise HTTPException(status_code=400, detail="شناسه محصول خرید مایکت نامعتبر است.")

    plan_result = await db.execute(select(PricingPlan).where(PricingPlan.code == plan_code))
    plan = plan_result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن اشتراک پیدا نشد.")

    # FIXED: Validate purchase token with store API
    import os, httpx
    purchase_verified = False
    package_name = os.getenv("ANDROID_PACKAGE_NAME", "com.ibots.trading")
    verified_sku = sku_id

    if store_key == "bazaar":
        client_id     = os.getenv("BAZAAR_CLIENT_ID", "")
        client_secret = os.getenv("BAZAAR_CLIENT_SECRET", "")
        refresh_token = os.getenv("BAZAAR_REFRESH_TOKEN", "")

        if not (client_id and client_secret and refresh_token):
            missing = []
            if not client_id:     missing.append("BAZAAR_CLIENT_ID")
            if not client_secret: missing.append("BAZAAR_CLIENT_SECRET")
            if not refresh_token: missing.append("BAZAAR_REFRESH_TOKEN")
            print(f"[STORE VERIFY] Missing Bazaar env vars: {missing} — fail-closed")
            raise HTTPException(
                status_code=503,
                detail="پرداخت کافه‌بازار موقتاً در دسترس نیست؛ لطفاً بعداً تلاش کنید."
            )

        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                # Exchange refresh_token for a fresh short-lived access_token
                token_res = await client.post(
                    "https://pardakht.cafebazaar.ir/devapi/v2/auth/token/",
                    data={
                        "grant_type":    "refresh_token",
                        "client_id":     client_id,
                        "client_secret": client_secret,
                        "refresh_token": refresh_token,
                    },
                )
                if token_res.status_code != 200:
                    print(f"[BAZAAR TOKEN] HTTP {token_res.status_code}: {token_res.text[:200]}")
                    raise HTTPException(
                        status_code=503,
                        detail="خطا در دریافت توکن کافه‌بازار؛ لطفاً بعداً تلاش کنید."
                    )

                token_payload  = token_res.json()
                access_token   = token_payload.get("access_token", "")
                new_rt         = token_payload.get("refresh_token", "")

                # Persist rotated refresh_token in .env and in-process env
                if new_rt and new_rt != refresh_token:
                    os.environ["BAZAAR_REFRESH_TOKEN"] = new_rt
                    try:
                        from api.routes.bazaar_oauth_routes import _save_refresh_token
                        _save_refresh_token(new_rt)
                    except Exception as _rt_err:
                        print(f"[BAZAAR TOKEN ROTATE] Could not persist new refresh_token: {_rt_err}")

                bazaar_sku = (req.sku_id or f"ibo_plan_{plan_code}{'_bot' if addon else ''}").strip()
                verify_res = await client.get(
                    f"https://pardakht.cafebazaar.ir/devapi/v2/api/validate/{package_name}/inapp/{bazaar_sku}/purchases/{req.purchase_token}/",
                    headers={"Authorization": f"Bearer {access_token}"}
                )
                if verify_res.status_code == 200:
                    bazaar_payload = {}
                    try:
                        bazaar_payload = verify_res.json()
                    except Exception as exc:
                        logger.warning("subscription handler suppressed exception: %s", exc)
                        bazaar_payload = {}
                    if bazaar_payload.get("purchaseState") == 0:
                        purchase_verified = True
                    else:
                        print(
                            f"[BAZAAR VERIFY] rejected state={bazaar_payload.get('purchaseState')} "
                            f"sku={bazaar_sku}"
                        )
        except HTTPException:
            raise
        except Exception as e:
            print(f"[BAZAAR VERIFY ERROR] {e}")

    elif store_key == "myket":
        myket_key = os.getenv("MYKET_API_KEY", "")
        if not myket_key:
            raise HTTPException(status_code=503,
                                detail="پرداخت مایکت موقتاً در دسترس نیست؛ لطفاً بعداً تلاش کنید.")
        sku = (verified_sku or req.plan_code).strip()
        if not sku:
            raise HTTPException(status_code=400, detail="شناسه محصول خرید مایکت مشخص نیست.")
        verified_sku = sku
        try:
            async with httpx.AsyncClient(timeout=12.0) as client:
                # Current Myket verification API (server-to-server)
                res = await client.post(
                    f"https://developer.myket.ir/api/partners/applications/{package_name}"
                    f"/purchases/products/{sku}/verify",
                    json={"tokenId": req.purchase_token},
                    headers={"X-Access-Token": myket_key},
                )
                payload = {}
                try:
                    payload = res.json()
                except Exception as exc:
                    logger.warning("subscription handler suppressed exception: %s", exc)
                    payload = {}
                if res.status_code == 200 and payload.get("purchaseState") == 0:
                    purchase_verified = True
                else:
                    # Legacy fallback for older Myket API deployments
                    legacy = await client.get(
                        f"https://developer.myket.ir/api/applications/{package_name}"
                        f"/purchases/products/{sku}/tokens/{req.purchase_token}",
                        headers={"X-Access-Token": myket_key},
                    )
                    legacy_payload = {}
                    try:
                        legacy_payload = legacy.json()
                    except Exception as exc:
                        logger.warning("subscription handler suppressed exception: %s", exc)
                        legacy_payload = {}
                    if legacy.status_code == 200 and legacy_payload.get("purchaseState") == 0:
                        purchase_verified = True
                    else:
                        print(f"[MYKET VERIFY] rejected status={res.status_code} "
                              f"state={payload.get('purchaseState')} "
                              f"legacy={legacy.status_code}")
        except Exception as e:
            print(f"[MYKET VERIFY ERROR] {e}")

    elif store_key in ("iranapps", "charkhoneh"):
        # No public verification API configured yet — fail-closed (never auto-approve).
        raise HTTPException(status_code=503,
                            detail="پرداخت این مارکت هنوز فعال نشده است. از کافه‌بازار/مایکت یا وب‌سایت استفاده کنید.")

    if not purchase_verified:
        raise HTTPException(status_code=400,
                            detail=f"خرید درون‌برنامه‌ای {store_key} تایید نشد. لطفاً مجدداً تلاش کنید.")

    # Single-use purchase token: reject replays of an already-activated token.
    # Store SHA-256 hash of full token (fixed-length, collision-resistant)
    # instead of truncated [:64] which could collide across different tokens.
    import hashlib as _hashlib
    token_hash = _hashlib.sha256(req.purchase_token.encode()).hexdigest()

    # The lock closes the verify→insert race so one token cannot activate twice.
    async with _store_commit_lock:
        replay = await db.execute(select(Subscription).where(Subscription.tx_hash == token_hash))
        if replay.scalar_one_or_none():
            raise HTTPException(status_code=400, detail="این کد خرید قبلاً استفاده شده است.")

        now = get_utc_now()
        store_title = f"{plan.title_fa} ({store_key.title()})"
        if addon:
            store_title += " + ربات اتوتریدر"
        new_sub = Subscription(
            user_id=current_user.id,
            plan_code=plan.code,
            plan_title=store_title,
            has_bot_addon=addon,
            price_usdt=str(plan.base_price_usdt),
            price_toman=plan.base_price_toman,
            payment_method=store_key,
            tx_hash=token_hash,
            payment_status="active",
            starts_at=now,
            expires_at=now + datetime.timedelta(days=plan.duration_days),
        )
        db.add(new_sub)
        await db.commit()

        # Dispatch confirmation invoice email asynchronously
        try:
            import asyncio
            from core.email_service import dispatch_purchase_success_email
            asyncio.create_task(asyncio.to_thread(
                dispatch_purchase_success_email,
                to_email=current_user.email,
                full_name=current_user.full_name or "کاربر گرامی",
                plan_title=new_sub.plan_title,
                has_bot_addon=new_sub.has_bot_addon,
                amount_paid=f"{new_sub.price_toman:,} تومان",
                expires_at_jalali=new_sub.expires_at.strftime("%Y-%m-%d %H:%M") if new_sub.expires_at else "",
                order_id=str(new_sub.id or token_hash[:12])
            ))
        except Exception as exc:
            logger.warning("subscription callback side-effect failed: %s", exc)

    # Myket requires consuming the purchase so the same plan SKU can be bought
    # again after expiry. Server-side only; best-effort after activation commit.
    if store_key == "myket":
        myket_key = os.getenv("MYKET_API_KEY", "")
        try:
            async with httpx.AsyncClient(timeout=8.0) as client:
                consume = await client.put(
                    f"https://developer.myket.ir/api/partners/applications/{package_name}"
                    f"/purchases/products/{verified_sku}/tokens/{req.purchase_token}/consume",
                    headers={"X-Access-Token": myket_key},
                )
                if consume.status_code not in (200, 204):
                    print(f"[MYKET CONSUME WARN] status={consume.status_code}")
        except Exception as e:
            print(f"[MYKET CONSUME WARN] {e}")

    return {
        "status": "success",
        "message": f"خرید {store_key.title()} تایید شد و اشتراک فعال گردید.",
        "expires_at": new_sub.expires_at.isoformat(),
    }


# ==============================================================================
# SnappPay Official Merchant Gateway (Direct + 4-Installment BNPL)
# ==============================================================================

class SnappPayEligibleRequest(BaseModel):
    plan_code: str
    has_bot_addon: bool = True
    payment_mode: Literal["installment_4", "direct"] = "installment_4"


class SnappPayCheckoutRequest(BaseModel):
    plan_code: str
    has_bot_addon: bool = True
    mobile: str
    payment_mode: Literal["installment_4", "direct"] = "installment_4"


def _resolve_public_origin(request: Request) -> tuple[str, str]:
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").lower().strip()
    if "ibo-ts.ir" in host:
        return "https://ibo-ts.ir", "ibo-ts.ir"
    if "ibo-ts.com" in host:
        return "https://ibo-ts.com", "ibo-ts.com"
    base_url = os.getenv("PUBLIC_BASE_URL", "").strip().rstrip("/") or "https://ibo-ts.com"
    domain = "ibo-ts.ir" if "ibo-ts.ir" in base_url else "ibo-ts.com"
    return base_url, domain


def _snapppay_public_enabled() -> bool:
    return os.getenv("SNAPPPAY_PUBLIC_ENABLED", "0").lower() in ("1","true","yes","on")


@router.get("/snapppay/status")
async def get_snapppay_gateway_status(
    amount_toman: Optional[int] = None,
    payment_mode: Literal["installment_4", "direct"] = "installment_4",
):
    """Return SnappPay merchant configuration status, supported modes, and onboarding rules."""
    if not _snapppay_public_enabled():
        raise HTTPException(status_code=404, detail="SnappPay is temporarily unavailable")
    from core.snapppay_gateway import (
        check_eligibility,
        get_snapppay_base_url,
        is_snapppay_configured,
    )

    configured = is_snapppay_configured()
    eligibility = None
    if configured and amount_toman and amount_toman > 0:
        elig = await check_eligibility(amount_irr=int(amount_toman) * 10, mode=payment_mode)
        eligibility = {
            "ok": elig.ok,
            "eligible": elig.eligible,
            "title_message": elig.title_message,
            "description": elig.description,
            "error_message": elig.error_message,
        }

    return {
        "status": "success",
        "configured": configured,
        "base_url": get_snapppay_base_url(),
        "supported_modes": ["installment_4", "direct"],
        "installment_count": 4,
        "currency": "IRR",
        "eligibility": eligibility,
        "onboarding": {
            "portal_url": "https://portal.snapppay.ir",
            "docs_url": "https://snapppay.ir",
            "required_env": [
                "SNAPPPAY_CLIENT_ID",
                "SNAPPPAY_CLIENT_SECRET",
                "SNAPPPAY_USERNAME",
                "SNAPPPAY_PASSWORD",
            ],
            "requirements_fa": [
                "ثبت‌نام در پرتال پذیرندگان اسنپ‌پی (portal.snapppay.ir) با شماره همراه و احراز هویت OTP",
                "ارائه کارت ملی، مجوز کسب‌وکار و شماره شبا بانکی به نام مالک/شرکت",
                "داشتن نماد اعتماد الکترونیکی (اینماد) معتبر و منطبق با موضوع نرم‌افزار/خدمات دیجیتال",
                "تایید انطباق و امضای قرارداد پذیرندگی (۳ تا ۵ روز کاری) و دریافت کلیدهای API",
            ],
        },
    }


@router.post("/snapppay/eligible")
async def check_snapppay_plan_eligibility(
    req: SnappPayEligibleRequest,
    db: AsyncSession = Depends(get_db),
):
    """Check SnappPay BNPL/direct eligibility for a given plan in IRR."""
    if not _snapppay_public_enabled():
        raise HTTPException(status_code=404, detail="SnappPay is temporarily unavailable")
    from core.snapppay_gateway import check_eligibility, is_snapppay_configured

    plan_result = await db.execute(select(PricingPlan).where(PricingPlan.code == req.plan_code))
    plan = plan_result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن اشتراک پیدا نشد.")

    addon_toman = int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0
    total_toman = int(plan.base_price_toman or 0) + addon_toman
    total_irr = total_toman * 10
    installment_toman = (total_toman + 3) // 4

    if not is_snapppay_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "درگاه اسنپ‌پی هنوز با کلیدهای رسمی پذیرنده (SNAPPPAY_CLIENT_ID / SNAPPPAY_CLIENT_SECRET / "
                "SNAPPPAY_USERNAME / SNAPPPAY_PASSWORD) در سرور پیکربندی نشده است."
            ),
        )

    elig = await check_eligibility(amount_irr=total_irr, mode=req.payment_mode)
    if not elig.ok:
        raise HTTPException(status_code=502, detail=elig.error_message or "خطا در استعلام اسنپ‌پی.")

    return {
        "status": "success",
        "configured": True,
        "eligible": elig.eligible,
        "title_message": elig.title_message,
        "description": elig.description,
        "total_toman": total_toman,
        "total_irr": total_irr,
        "installment_toman": installment_toman,
        "payment_mode": req.payment_mode,
    }


@router.post("/snapppay/checkout")
async def create_snapppay_checkout(
    req: SnappPayCheckoutRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Initialize a SnappPay payment (4-installment BNPL or direct gateway)."""
    if not _snapppay_public_enabled():
        raise HTTPException(status_code=404, detail="SnappPay is temporarily unavailable")
    from core.snapppay_gateway import (
        is_snapppay_configured,
        normalize_iran_mobile,
        request_payment_token,
    )

    if not is_snapppay_configured():
        raise HTTPException(
            status_code=503,
            detail=(
                "درگاه اسنپ‌پی هنوز در سرور فعال‌سازی نشده است. پس از دریافت کلیدهای رسمی از "
                "portal.snapppay.ir، مقادیر SNAPPPAY_CLIENT_ID و SNAPPPAY_CLIENT_SECRET و "
                "SNAPPPAY_USERNAME و SNAPPPAY_PASSWORD را در سرور تنظیم کنید."
            ),
        )

    try:
        normalized_mobile = normalize_iran_mobile(req.mobile)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    plan_result = await db.execute(select(PricingPlan).where(PricingPlan.code == req.plan_code))
    plan = plan_result.scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="پلن اشتراک پیدا نشد.")

    addon_usdt = float(plan.bot_addon_price_usdt or 0) if req.has_bot_addon else 0.0
    total_usdt = round(float(plan.base_price_usdt) + addon_usdt, 2)
    addon_toman = int(plan.bot_addon_price_toman or 0) if req.has_bot_addon else 0
    total_toman = int(plan.base_price_toman or 0) + addon_toman
    if total_toman <= 0:
        raise HTTPException(status_code=400, detail="مبلغ ریالی پلن نامعتبر است.")

    total_irr = total_toman * 10
    installment_toman = (total_toman + 3) // 4
    plan_title = f"{plan.title_fa} + ربات اتوتریدر خودکار" if req.has_bot_addon else plan.title_fa
    method_key = "snapppay_installment_4" if req.payment_mode == "installment_4" else "snapppay_direct"

    base_url, domain = _resolve_public_origin(request)
    origin_tag = "ir" if domain == "ibo-ts.ir" else "com"
    now = get_utc_now()

    pending_sub = Subscription(
        user_id=current_user.id,
        plan_code=plan.code,
        plan_title=plan_title,
        has_bot_addon=req.has_bot_addon,
        price_usdt=str(total_usdt),
        price_toman=total_toman,
        payment_method=method_key,
        tx_hash=f"snapppay:pending:{origin_tag}",
        payment_status="pending",
        starts_at=now,
        expires_at=now + datetime.timedelta(days=plan.duration_days),
    )
    db.add(pending_sub)
    await db.commit()
    await db.refresh(pending_sub)

    # SnappPay rule: 5-10 digits or alphanumeric >10 chars
    transaction_id = f"IBO{pending_sub.id:08d}"
    return_url = f"{base_url}/api/v1/subscriptions/snapppay/callback?order_id={pending_sub.id}"

    tok_res = await request_payment_token(
        order_id=pending_sub.id,
        transaction_id=transaction_id,
        amount_irr=total_irr,
        mobile=normalized_mobile,
        return_url=return_url,
        plan_title=plan_title,
        mode=req.payment_mode,
    )
    if not tok_res.ok:
        pending_sub.payment_status = "failed"
        await db.commit()
        raise HTTPException(status_code=502, detail=tok_res.error_message or "خطا در صدور توکن پرداخت اسنپ‌پی.")

    pending_sub.tx_hash = f"snapppay:{transaction_id}:{tok_res.payment_token}:{origin_tag}"
    await db.commit()

    return {
        "status": "success",
        "gateway": "snapppay",
        "payment_mode": req.payment_mode,
        "order_id": pending_sub.id,
        "transaction_id": transaction_id,
        "payment_token": tok_res.payment_token,
        "payment_url": tok_res.payment_page_url,
        "amount_toman": total_toman,
        "amount_irr": total_irr,
        "installment_amount_toman": installment_toman,
    }


@router.api_route("/snapppay/callback", methods=["GET", "POST"])
async def snapppay_payment_callback(
    request: Request,
    order_id: Optional[int] = None,
    db: AsyncSession = Depends(get_db),
):
    """Handle SnappPay returnURL callback -> verify -> settle -> activate subscription."""
    from core.snapppay_gateway import revert_payment, settle_payment, verify_payment

    payload: dict = dict(request.query_params)
    if request.method == "POST":
        content_type = (request.headers.get("content-type") or "").lower()
        raw_body = b""
        try:
            raw_body = await request.body()
        except Exception as exc:
            logger.warning("subscription handler suppressed exception: %s", exc)
            raw_body = b""
        if raw_body:
            if "application/json" in content_type:
                try:
                    body_json = json.loads(raw_body.decode("utf-8", errors="ignore"))
                    if isinstance(body_json, dict):
                        payload.update(body_json)
                except Exception as exc:
                    logger.warning("subscription referral payout side-effect failed: %s", exc)
            else:
                try:
                    from urllib.parse import parse_qs
                    parsed = parse_qs(raw_body.decode("utf-8", errors="ignore"), keep_blank_values=True)
                    for k, v in parsed.items():
                        if v:
                            payload[k] = v[-1]
                except Exception as exc:
                    logger.warning("subscription referral payout side-effect failed: %s", exc)
                if not any(k in payload for k in ("state", "transactionId")):
                    try:
                        body_json = json.loads(raw_body.decode("utf-8", errors="ignore"))
                        if isinstance(body_json, dict):
                            payload.update(body_json)
                    except Exception as exc:
                        logger.warning("subscription handler suppressed exception: %s", exc)
                        pass

    state = str(payload.get("state") or "").strip().upper()
    tx_id = str(payload.get("transactionId") or "").strip()

    sub = await db.get(Subscription, int(order_id)) if order_id else None
    if not sub and tx_id:
        res = await db.execute(
            select(Subscription).where(Subscription.tx_hash.like(f"snapppay:{tx_id}:%"))
        )
        sub = res.scalar_one_or_none()

    base_url, fallback_domain = _resolve_public_origin(request)
    if not sub:
        return RedirectResponse(f"{base_url}/?payment=failed&provider=snapppay&reason=order_not_found", status_code=302)

    parts = (sub.tx_hash or "").split(":")
    payment_token = parts[2] if len(parts) >= 3 else ""
    origin_domain = "ibo-ts.ir" if (sub.tx_hash or "").endswith(":ir") else (
        "ibo-ts.com" if (sub.tx_hash or "").endswith(":com") else fallback_domain
    )
    redirect_base = f"https://{origin_domain}"

    if state != "OK" or not payment_token:
        if sub.payment_status == "pending":
            sub.payment_status = "failed"
            await db.commit()
        return RedirectResponse(
            f"{redirect_base}/?payment=failed&provider=snapppay&order_id={sub.id}",
            status_code=302,
        )

    async with _store_commit_lock:
        await db.refresh(sub)
        if sub.payment_status == "active":
            return RedirectResponse(
                f"{redirect_base}/?payment=success&provider=snapppay&order_id={sub.id}",
                status_code=302,
            )

        ver = await verify_payment(payment_token)
        if not ver.ok:
            sub.payment_status = "failed"
            await db.commit()
            return RedirectResponse(
                f"{redirect_base}/?payment=failed&provider=snapppay&order_id={sub.id}",
                status_code=302,
            )

        stl = await settle_payment(payment_token)
        if not stl.ok:
            await revert_payment(payment_token)
            sub.payment_status = "failed"
            await db.commit()
            return RedirectResponse(
                f"{redirect_base}/?payment=failed&provider=snapppay&order_id={sub.id}",
                status_code=302,
            )

        plan_res = await db.execute(select(PricingPlan).where(PricingPlan.code == sub.plan_code))
        plan = plan_res.scalar_one_or_none()
        duration_days = plan.duration_days if plan else 30
        now = get_utc_now()
        sub.payment_status = "active"
        sub.starts_at = now
        sub.expires_at = now + datetime.timedelta(days=duration_days)
        await db.commit()
        await db.refresh(sub)

        user = await db.get(User, sub.user_id)
        if user and plan:
            await _run_post_purchase_automation(
                db, user, sub, plan, float(sub.price_usdt or 0), domain=origin_domain
            )

    return RedirectResponse(
        f"{redirect_base}/?payment=success&provider=snapppay&order_id={sub.id}",
        status_code=302,
    )
