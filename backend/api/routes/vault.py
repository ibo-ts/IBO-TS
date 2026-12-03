import logging
"""Encrypted Credential Vault — FIXED: All endpoints now require authentication."""

from fastapi import APIRouter, HTTPException, Depends, Body, Path, Query, Request, Request
from pydantic import BaseModel, Field
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import ApiResponse, MarketType
from core.vault.database import get_db
from core.vault.service import VaultService
from core.vault.models import User
from core.exceptions import ExchangeError
from exchanges.registry import create_exchange_instance
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription, require_bot_addon
from api.middleware.rate_limiter import rate_limit

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/vault", tags=["Multi-Tenant Credential Vault"])


class VaultBalanceRequest(BaseModel):
    exchange_id: str = Field(..., description="e.g. binance, nobitex, bybit")
    label: str = "Primary"


class SaveCredentialRequest(BaseModel):
    exchange_id: str = Field(..., description="e.g. binance, nobitex, bybit")
    api_key: str
    secret_key: str
    passphrase: Optional[str] = None
    label: str = "Primary"
    testnet: bool = False
    additional_headers: Optional[Dict[str, str]] = Field(default_factory=dict)


class UserSyncRequest(BaseModel):
    user_id: Optional[str] = Field(None, description="Defaults to the token owner; admin-only override")
    auth_provider: str = "email_manual"
    full_name: Optional[str] = None


@router.post("/users", response_model=ApiResponse)
async def sync_user_profile(
    req: UserSyncRequest = Body(...),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Create-or-update user record (Google SSO / Email sync). Each caller may
    only sync their own profile, unless the caller is an admin."""
    target_id = req.user_id or current_user.id
    if target_id != current_user.id and current_user.role != "admin":
        raise HTTPException(status_code=403, detail="اجازه همگام‌سازی سایر کاربران را ندارید.")
    user = await VaultService.get_or_create_user(
        session=db, user_id=target_id,
        email=current_user.email,
        auth_provider=req.auth_provider,
        full_name=req.full_name or current_user.full_name,
    )
    return ApiResponse(
        success=True,
        data={"user_id": user.id, "email": user.email,
              "auth_provider": user.auth_provider, "full_name": user.full_name},
        message="پروفایل کاربر با موفقیت همگام‌سازی شد.",
    )


@router.post("/credentials", response_model=ApiResponse)
@rate_limit("api_vault", "20/minute")
async def save_exchange_credentials(
    request: Request,
    req: SaveCredentialRequest = Body(...),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_bot_addon),   # Bot addon required for connecting exchange API keys
    db: AsyncSession = Depends(get_db)
):
    try:
        res = await VaultService.save_or_replace_credential(
            session=db, user_id=current_user.id,
            exchange_id=req.exchange_id, api_key=req.api_key,
            secret_key=req.secret_key, passphrase=req.passphrase,
            label=req.label, testnet=req.testnet,
            additional_headers=req.additional_headers
        )
        return ApiResponse(success=True, data=res,
                           message=f"اطلاعات اتصال {req.exchange_id} ذخیره شد.")
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/credentials", response_model=ApiResponse)
async def list_my_credentials(
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),   # FIXED: user can only see own creds
    db: AsyncSession = Depends(get_db)
):
    try:
        creds = await VaultService.list_user_credentials(session=db, user_id=current_user.id)
        return ApiResponse(success=True, data=creds,
                           message=f"{len(creds)} اتصال صرافی پیدا شد.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.delete("/credentials/{exchange_id}", response_model=ApiResponse)
async def delete_exchange_credentials(
    exchange_id: str = Path(...),
    label: str = Query("Primary"),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),   # FIXED: auth required
    db: AsyncSession = Depends(get_db)
):
    try:
        success = await VaultService.delete_credential(
            session=db, user_id=current_user.id,
            exchange_id=exchange_id, label=label
        )
        return ApiResponse(success=success,
                           data={"deleted": success, "exchange_id": exchange_id},
                           message="اطلاعات اتصال حذف شد." if success else "اتصال پیدا نشد.")
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/credentials/{exchange_id}/verify", response_model=ApiResponse)
async def verify_exchange_credentials(
    exchange_id: str = Path(...),
    label: str = Query("Primary"),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_bot_addon),   # Bot addon required to verify exchange credentials
    db: AsyncSession = Depends(get_db)
):
    try:
        res = await VaultService.test_and_verify_credential(
            session=db, user_id=current_user.id,
            exchange_id=exchange_id, label=label
        )
        return ApiResponse(success=True, data=res,
                           message=f"اتصال به {exchange_id} تایید شد.")
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/balance", response_model=ApiResponse)
async def get_vault_exchange_balance(
    req: VaultBalanceRequest = Body(...),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_bot_addon),   # Bot addon required to read live exchange balance
    db: AsyncSession = Depends(get_db)
):
    """Fetches real-time asset balance in USDT for user's configured exchange."""
    try:
        from core.market_service import get_live_usdt_toman_rate

        creds = await VaultService.get_decrypted_credentials(
            session=db,
            user_id=current_user.id,
            exchange_id=req.exchange_id,
            label=req.label
        )
        ex = create_exchange_instance(req.exchange_id, credentials=creds)
        market_type = MarketType.FUTURES if ex.futures_supported else MarketType.SPOT

        async with ex:
            balances = await ex.fetch_balance(market_type=market_type)

            rate_info = await get_live_usdt_toman_rate()
            usdt_irt_rate = float(rate_info.get("usdt_toman", 65000)) or 65000.0

            total_usdt = 0.0
            asset_list = []
            for b in balances.balances:
                if b.total > 0:
                    asset_list.append({
                        "asset": b.asset,
                        "free": b.free,
                        "locked": b.locked,
                        "total": b.total
                    })
                    sym = b.asset.upper()
                    if sym in ["USDT", "USDC", "BUSD", "FDUSD"]:
                        total_usdt += b.total
                    elif sym in ["IRT", "TOMAN"]:
                        total_usdt += b.total / usdt_irt_rate
                    elif sym in ["RLS", "RIAL", "IRR"]:
                        total_usdt += (b.total / 10.0) / usdt_irt_rate
                    else:
                        # Value crypto holdings in USDT using live ticker
                        try:
                            ticker = await ex.fetch_ticker(f"{sym}/USDT")
                            if ticker and ticker.last_price:
                                total_usdt += b.total * float(ticker.last_price)
                        except Exception as exc:
                            try:
                                ticker = await ex.fetch_ticker(f"{sym}/IRT")
                                if ticker and ticker.last_price:
                                    total_usdt += (b.total * float(ticker.last_price)) / usdt_irt_rate
                            except Exception as exc2:
                                logger.debug("vault balance valuation skipped for %s on %s: %s / %s", sym, req.exchange_id, exc, exc2)

            return ApiResponse(
                success=True,
                data={
                    "exchange": req.exchange_id,
                    "market_type": "futures" if market_type == MarketType.FUTURES else "spot",
                    "total_usdt": round(total_usdt, 2),
                    "assets": asset_list
                },
                message=f"مانده حساب {ex.name} با موفقیت دریافت شد."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

