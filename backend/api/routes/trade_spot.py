"""Spot Trading Execution and Full-Option Order Management Endpoints."""

from fastapi import APIRouter, HTTPException, Body, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from core.models import (
    MarketType, ApiResponse, OrderRequest, CancelOrderRequest,
    CancelAllOrdersRequest, BatchOrderRequest, ExchangeCredentials,
    OrderResponse, UserTrade
)
from core.exceptions import ExchangeError
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription
from api.middleware.rate_limiter import rate_limit
from fastapi import Request
from exchanges.registry import create_exchange_instance

router = APIRouter(prefix="/api/v1/trade/spot", tags=["Spot Trading"],
    dependencies=[
        Depends(get_current_user),
        Depends(require_active_subscription),
    ])


class FetchOrderQuery(BaseModel):
    exchange: str
    symbol: str
    order_id: str
    credentials: ExchangeCredentials


class FetchOpenOrdersQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    credentials: ExchangeCredentials


class FetchOrderHistoryQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    limit: int = Field(50, ge=1, le=500)
    credentials: ExchangeCredentials


class FetchMyTradesQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    limit: int = Field(50, ge=1, le=500)
    credentials: ExchangeCredentials


@router.post("/order", response_model=ApiResponse)
@rate_limit("api_trading", "10/minute")
async def create_spot_order(order: OrderRequest = Body(...), request: Request = None):
    """Places a new Spot order (Market or Limit, Buy or Sell, Post-Only, Time-In-Force) on the specified exchange."""
    order.market_type = MarketType.SPOT
    try:
        ex = create_exchange_instance(
            exchange_id=order.exchange,
            credentials=order.credentials
        )
        async with ex:
            res = await ex.create_order(order)
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Spot {order.side.value.upper()} order placed successfully on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch-orders", response_model=ApiResponse)
async def create_spot_batch_orders(req: BatchOrderRequest = Body(...)):
    """Places multiple spot orders simultaneously in a batch."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        for o in req.orders:
            o.market_type = MarketType.SPOT
            o.exchange = req.exchange

        async with ex:
            res_list = await ex.batch_create_orders(req.orders)
            return ApiResponse(
                success=True,
                data=[r.model_dump() for r in res_list],
                message=f"Submitted {len(res_list)} batch spot orders on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel", response_model=ApiResponse)
async def cancel_spot_order(req: CancelOrderRequest = Body(...)):
    """Cancels an existing Spot order by Order ID."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.cancel_order(
                symbol=req.symbol,
                order_id=req.order_id,
                market_type=MarketType.SPOT,
                params=req.params
            )
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Spot order {req.order_id} canceled successfully on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel-all", response_model=ApiResponse)
async def cancel_all_spot_orders(req: CancelAllOrdersRequest = Body(...)):
    """Cancels all active open spot orders for a specific symbol or across the exchange."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            cancelled = await ex.cancel_all_orders(
                symbol=req.symbol,
                market_type=MarketType.SPOT
            )
            return ApiResponse(
                success=True,
                data=[c.model_dump() for c in cancelled],
                message=f"Canceled {len(cancelled)} open spot orders on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/order-status", response_model=ApiResponse)
async def get_spot_order_status(req: FetchOrderQuery = Body(...)):
    """Fetches details and fill status of an individual Spot order."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.fetch_order(
                symbol=req.symbol,
                order_id=req.order_id,
                market_type=MarketType.SPOT
            )
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Spot order {req.order_id} fetched from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/open-orders", response_model=ApiResponse)
async def get_spot_open_orders(req: FetchOpenOrdersQuery = Body(...)):
    """Fetches all currently open and pending Spot orders."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            orders = await ex.fetch_open_orders(
                symbol=req.symbol,
                market_type=MarketType.SPOT
            )
            return ApiResponse(
                success=True,
                data=[o.model_dump() for o in orders],
                message=f"Retrieved {len(orders)} open Spot orders from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/order-history", response_model=ApiResponse)
async def get_spot_order_history(req: FetchOrderHistoryQuery = Body(...)):
    """Fetches historical filled and cancelled Spot orders."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            orders = await ex.fetch_closed_orders(
                symbol=req.symbol,
                limit=req.limit,
                market_type=MarketType.SPOT
            )
            return ApiResponse(
                success=True,
                data=[o.model_dump() for o in orders],
                message=f"Retrieved {len(orders)} historical Spot orders from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/my-trades", response_model=ApiResponse)
async def get_spot_my_trades(req: FetchMyTradesQuery = Body(...)):
    """Fetches user fill execution history and fee deductions."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            trades = await ex.fetch_my_trades(
                symbol=req.symbol,
                limit=req.limit,
                market_type=MarketType.SPOT
            )
            return ApiResponse(
                success=True,
                data=[t.model_dump() for t in trades],
                message=f"Retrieved {len(trades)} executed Spot trades from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
