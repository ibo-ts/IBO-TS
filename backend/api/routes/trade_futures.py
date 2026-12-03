import logging
"""Futures & Derivatives Trading Execution Full-Option Endpoints."""

from fastapi import APIRouter, HTTPException, Body, Query, Depends
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from core.models import (
    MarketType, ApiResponse, OrderRequest, CancelOrderRequest,
    CancelAllOrdersRequest, BatchOrderRequest, SetLeverageRequest,
    SetMarginModeRequest, ExchangeCredentials, OrderResponse,
    Position, FundingRate
)
from core.exceptions import ExchangeError, MarketNotSupportedError
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription
from exchanges.registry import create_exchange_instance

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/trade/futures", tags=["Futures & Derivatives Trading"],
    dependencies=[
        Depends(get_current_user),
        Depends(require_active_subscription),
    ])


class FetchFuturesOrderQuery(BaseModel):
    exchange: str
    symbol: str
    order_id: str
    credentials: ExchangeCredentials


class FetchPositionsQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    credentials: ExchangeCredentials


class FetchOpenFuturesOrdersQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    credentials: ExchangeCredentials


class FetchFuturesHistoryQuery(BaseModel):
    exchange: str
    symbol: Optional[str] = None
    limit: int = Field(50, ge=1, le=500)
    credentials: ExchangeCredentials


@router.post("/order", response_model=ApiResponse)
async def create_futures_order(order: OrderRequest = Body(...)):
    """
    Places a new Futures/Contract order.
    Supports leverage, margin type, stop-loss trigger price, hedge position side (long/short), reduce-only, and post-only.
    """
    order.market_type = MarketType.FUTURES
    try:
        ex = create_exchange_instance(
            exchange_id=order.exchange,
            credentials=order.credentials
        )
        if not ex.futures_supported:
            raise MarketNotSupportedError(f"Futures trading is not supported on {ex.name}", exchange=ex.id)

        async with ex:
            if order.leverage:
                try:
                    await ex.set_leverage(order.symbol, order.leverage)
                except Exception as exc:
                    logger.debug("suppressed exception in trade_futures.py: %s", exc)
                    pass

            res = await ex.create_order(order)
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Futures {order.side.value.upper()} order placed successfully on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/batch-orders", response_model=ApiResponse)
async def create_futures_batch_orders(req: BatchOrderRequest = Body(...)):
    """Places multiple futures orders simultaneously in a batch."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        if not ex.futures_supported:
            raise MarketNotSupportedError(f"Futures trading is not supported on {ex.name}", exchange=ex.id)

        for o in req.orders:
            o.market_type = MarketType.FUTURES
            o.exchange = req.exchange

        async with ex:
            res_list = await ex.batch_create_orders(req.orders)
            return ApiResponse(
                success=True,
                data=[r.model_dump() for r in res_list],
                message=f"Submitted {len(res_list)} batch futures orders on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel", response_model=ApiResponse)
async def cancel_futures_order(req: CancelOrderRequest = Body(...)):
    """Cancels an existing Futures order by Order ID."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.cancel_order(
                symbol=req.symbol,
                order_id=req.order_id,
                market_type=MarketType.FUTURES,
                params=req.params
            )
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Futures order {req.order_id} canceled successfully on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/cancel-all", response_model=ApiResponse)
async def cancel_all_futures_orders(req: CancelAllOrdersRequest = Body(...)):
    """Cancels all open futures orders for a specific symbol or across the futures market."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            cancelled = await ex.cancel_all_orders(
                symbol=req.symbol,
                market_type=MarketType.FUTURES
            )
            return ApiResponse(
                success=True,
                data=[c.model_dump() for c in cancelled],
                message=f"Canceled {len(cancelled)} open futures orders on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/order-status", response_model=ApiResponse)
async def get_futures_order_status(req: FetchFuturesOrderQuery = Body(...)):
    """Fetches details and fill status of an individual Futures order."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.fetch_order(
                symbol=req.symbol,
                order_id=req.order_id,
                market_type=MarketType.FUTURES
            )
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Futures order {req.order_id} fetched from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/open-orders", response_model=ApiResponse)
async def get_futures_open_orders(req: FetchOpenFuturesOrdersQuery = Body(...)):
    """Fetches all currently open and pending Futures orders."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            orders = await ex.fetch_open_orders(
                symbol=req.symbol,
                market_type=MarketType.FUTURES
            )
            return ApiResponse(
                success=True,
                data=[o.model_dump() for o in orders],
                message=f"Retrieved {len(orders)} open Futures orders from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/order-history", response_model=ApiResponse)
async def get_futures_order_history(req: FetchFuturesHistoryQuery = Body(...)):
    """Fetches historical filled and cancelled Futures orders."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            orders = await ex.fetch_closed_orders(
                symbol=req.symbol,
                limit=req.limit,
                market_type=MarketType.FUTURES
            )
            return ApiResponse(
                success=True,
                data=[o.model_dump() for o in orders],
                message=f"Retrieved {len(orders)} historical Futures orders from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/positions", response_model=ApiResponse)
async def get_futures_positions(req: FetchPositionsQuery = Body(...)):
    """Fetches active futures positions, unrealized PnL, leverage, entry price, and liquidation price."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        if not ex.futures_supported:
            raise MarketNotSupportedError(f"Futures trading is not supported on {ex.name}", exchange=ex.id)

        async with ex:
            positions = await ex.fetch_positions(symbol=req.symbol)
            return ApiResponse(
                success=True,
                data=[p.model_dump() for p in positions],
                message=f"Retrieved {len(positions)} active positions from {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/leverage", response_model=ApiResponse)
async def set_leverage(req: SetLeverageRequest = Body(...)):
    """Sets the leverage multiplier (e.g. 1x, 5x, 10x, 20x, 50x, 100x) for a futures symbol."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.set_leverage(
                symbol=req.symbol,
                leverage=req.leverage,
                margin_type=req.margin_type or "cross"
            )
            return ApiResponse(
                success=True,
                data=res,
                message=f"Leverage set to {req.leverage}x on {ex.name} for {req.symbol}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/margin-mode", response_model=ApiResponse)
async def set_margin_mode(req: SetMarginModeRequest = Body(...)):
    """Switches margin mode between Cross and Isolated margin."""
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.set_margin_type(
                symbol=req.symbol,
                margin_type=req.margin_type
            )
            return ApiResponse(
                success=True,
                data=res,
                message=f"Margin mode set to {req.margin_type.upper()} on {ex.name} for {req.symbol}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/funding-rate", response_model=ApiResponse)
async def get_funding_rate(
    exchange: str = Query(..., description="Exchange identifier"),
    symbol: str = Query(..., description="Futures trading pair, e.g. BTC/USDT")
):
    """Fetches real-time and predicted funding rates for perpetual futures."""
    try:
        ex = create_exchange_instance(exchange)
        async with ex:
            res = await ex.fetch_funding_rate(symbol)
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"Funding rate for {symbol} on {ex.name} retrieved."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
