"""Encrypted Credential Vault — FIXED: All endpoints now require authentication."""

from fastapi import APIRouter, HTTPException, Depends, Body, Path, Query
from pydantic import BaseModel, Field
from typing import Optional, Dict
from sqlalchemy.ext.asyncio import AsyncSession
import datetime

from core.models import ApiResponse, MarketType
from core.vault.database import get_db
from core.vault.service import VaultService
from core.vault.models import User
from core.exceptions import ExchangeError
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription
from exchanges.registry import create_exchange_instance

router = APIRouter(prefix="/api/v1/vault", tags=["Multi-Tenant Credential Vault"])


class SaveCredentialRequest(BaseModel):
    exchange_id: str = Field(..., description="e.g. binance, nobitex, bybit")
    api_key: str
    secret_key: str
    passphrase: Optional[str] = None
    label: str = "Primary"
    testnet: bool = False
    additional_headers: Optional[Dict[str, str]] = Field(default_factory=dict)


class VaultBalanceRequest(BaseModel):
    exchange_id: str = Field(..., description="e.g. binance, nobitex, bybit")
    label: str = "Primary"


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
async def save_exchange_credentials(
    req: SaveCredentialRequest = Body(...),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),   # FIXED: auth required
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
    _sub_ok = Depends(require_active_subscription),   # FIXED: auth required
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
async def get_vault_balance(
    req: VaultBalanceRequest = Body(...),
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),
    db: AsyncSession = Depends(get_db)
):
    """Read-only balance of the user's SAVED credentials.

    Policy: international exchanges are read on FUTURES, Iranian exchanges on
    SPOT (they have no futures market). Every asset is valued in USDT so the
    dashboard can show one bold, unambiguous total after Test & Save.
    """
    try:
        from core.central.execution_service import CentralExecutionService

        exchange_id = (req.exchange_id or "").lower().strip()
        market_type = CentralExecutionService.resolve_execution_market(exchange_id, None)
        creds = await VaultService.get_decrypted_credentials(
            session=db, user_id=current_user.id,
            exchange_id=exchange_id, label=req.label
        )
        ex = create_exchange_instance(exchange_id, credentials=creds)
        if market_type == MarketType.FUTURES and not getattr(ex, "futures_supported", False):
            market_type = MarketType.SPOT

        total_usdt = 0.0
        assets = []
        async with ex:
            bal = await ex.fetch_balance(market_type=market_type)
            rows = getattr(bal, "balances", None) or []
            if isinstance(rows, dict):
                free_map = rows.get("free", {}) if isinstance(rows.get("free"), dict) else rows
                iterable = [
                    {"asset": k, "free": v, "locked": 0, "total": v}
                    for k, v in free_map.items()
                ]
            else:
                iterable = [
                    {
                        "asset": getattr(r, "asset", ""),
                        "free": getattr(r, "free", 0),
                        "locked": getattr(r, "locked", 0),
                        "total": getattr(r, "total", 0),
                    }
                    for r in rows
                ]

            for row in iterable:
                asset = str(row.get("asset") or "").upper()
                try:
                    total_amt = float(row.get("total") or 0)
                    free_amt = float(row.get("free") or 0)
                    locked_amt = float(row.get("locked") or 0)
                except Exception:
                    continue
                if not asset or total_amt <= 0:
                    continue

                usdt_value = None
                price = None
                try:
                    if asset == "USDT":
                        usdt_value = total_amt
                        price = 1.0
                    elif asset in ("IRT", "RIAL", "TOMAN", "RLS", "TMN"):
                        ticker = await ex.fetch_ticker("USDT/IRT", MarketType.SPOT)
                        price = float(ticker.last_price or 0)
                        if price > 0:
                            usdt_value = total_amt / price
                    else:
                        ticker = await ex.fetch_ticker(f"{asset}/USDT", MarketType.SPOT)
                        price = float(ticker.last_price or 0)
                        if price > 0:
                            usdt_value = total_amt * price
                except Exception:
                    usdt_value = None

                if usdt_value is not None and usdt_value > 0:
                    total_usdt += usdt_value
                assets.append({
                    "asset": asset,
                    "free": round(free_amt, 8),
                    "locked": round(locked_amt, 8),
                    "total": round(total_amt, 8),
                    "price_usdt": round(price, 8) if price else None,
                    "value_usdt": round(usdt_value, 4) if usdt_value is not None else None,
                })

        assets.sort(key=lambda a: (a.get("value_usdt") or 0), reverse=True)
        return ApiResponse(
            success=True,
            data={
                "exchange": exchange_id,
                "market_type": market_type.value,
                "total_usdt": round(total_usdt, 2),
                "assets": assets,
                "as_of_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            },
            message="مانده حساب با موفقیت دریافت شد.",
        )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
