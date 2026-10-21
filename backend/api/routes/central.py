"""Central Server Relay & Inter-Service Command Gateway Endpoints."""

from fastapi import APIRouter, HTTPException, Depends, Body, Path, Query
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import (
    ApiResponse, MarketType, OrderSide, OrderType
)
from core.vault.database import get_db
from core.vault.models import User
from api.routes.auth_routes import get_current_user
from core.central.portfolio_service import PortfolioService
from core.central.execution_service import CentralExecutionService
from core.exceptions import ExchangeError

router = APIRouter(prefix="/api/v1/central", tags=["Central Service & Portfolio Relay"])


async def _require_admin(current_user: User = Depends(get_current_user)) -> User:
    """These endpoints move other users' real funds — admin-only (zero callers in app)."""
    if (current_user.role or "user") != "admin":
        raise HTTPException(status_code=403, detail="admin access required")
    return current_user


# --- Schemas ---
class CentralOrderCommand(BaseModel):
    user_id: str = Field(..., description="Target user identifier registered in vault")
    exchange_id: str = Field(..., description="Target exchange identifier (e.g. binance, nobitex, bybit)")
    symbol: str = Field(..., description="Trading pair, e.g. BTC/USDT or BTC/IRT")
    side: OrderSide = Field(..., description="buy or sell")
    quantity: float = Field(..., gt=0, description="Order quantity")
    order_type: OrderType = Field(default=OrderType.MARKET, description="market, limit, stop_loss")
    price: Optional[float] = Field(None, description="Price for limit orders")
    market_type: MarketType = Field(default=MarketType.SPOT, description="spot or futures")
    leverage: Optional[int] = Field(None, ge=1, le=125, description="Futures leverage")
    label: str = Field("Primary", description="Account label in vault")


class ClosePositionCommand(BaseModel):
    user_id: str
    exchange_id: str
    symbol: str
    percent: float = Field(100.0, ge=1.0, le=100.0, description="Percentage of position to close (1-100%)")
    label: str = "Primary"


class KillSwitchCommand(BaseModel):
    user_id: str
    exchange_id: Optional[str] = Field(None, description="Specific exchange or omit for all user's exchanges")


@router.post("/user-order", response_model=ApiResponse)
async def execute_order_for_user(
    cmd: CentralOrderCommand = Body(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(_require_admin)
):
    """
    Executes a trade on behalf of a specific user.
    Automatically retrieves and decrypts the user's stored API credentials from the vault.
    """
    try:
        res = await CentralExecutionService.execute_user_order(
            session=db,
            user_id=cmd.user_id,
            exchange_id=cmd.exchange_id,
            symbol=cmd.symbol,
            side=cmd.side,
            quantity=cmd.quantity,
            order_type=cmd.order_type,
            price=cmd.price,
            market_type=cmd.market_type,
            leverage=cmd.leverage,
            label=cmd.label
        )
        return ApiResponse(
            success=True,
            data=res.model_dump(),
            message=f"Order executed successfully on {cmd.exchange_id} for user '{cmd.user_id}'."
        )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/close-position", response_model=ApiResponse)
async def close_position_for_user(
    cmd: ClosePositionCommand = Body(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(_require_admin)
):
    """Closes an active futures position (full or partial) for a user on an exchange."""
    try:
        res = await CentralExecutionService.close_user_position(
            session=db,
            user_id=cmd.user_id,
            exchange_id=cmd.exchange_id,
            symbol=cmd.symbol,
            percent=cmd.percent,
            label=cmd.label
        )
        return ApiResponse(
            success=True,
            data=res,
            message=f"Position close request processed for user '{cmd.user_id}'."
        )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/kill-switch", response_model=ApiResponse)
async def panic_kill_switch(
    cmd: KillSwitchCommand = Body(...),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(_require_admin)
):
    """Emergency kill-switch: mass cancels all open orders across user's connected exchanges."""
    try:
        res = await CentralExecutionService.panic_kill_switch(
            session=db,
            user_id=cmd.user_id,
            exchange_id=cmd.exchange_id
        )
        return ApiResponse(
            success=True,
            data=res,
            message=f"Emergency kill-switch executed for user '{cmd.user_id}'."
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/portfolio/{user_id}", response_model=ApiResponse)
async def get_user_portfolio(
    user_id: str = Path(..., description="Target user identifier"),
    exchange_id: Optional[str] = Query(None, description="Optional specific exchange filter"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(_require_admin)
):
    """
    Calculates and returns complete real-time portfolio status for a user.
    Includes Net Asset Value (NAV in USDT and IRT), all balances, active positions, and unrealized PnL.
    """
    try:
        summary = await PortfolioService.get_user_portfolio_summary(
            session=db,
            user_id=user_id,
            exchange_id=exchange_id
        )
        return ApiResponse(
            success=True,
            data=summary,
            message=f"Portfolio summary calculated for user '{user_id}'."
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
