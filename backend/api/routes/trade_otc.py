"""OTC & Instant Swap Trading Endpoints for Iranian and OTC Desks."""

from fastapi import APIRouter, HTTPException, Body, Depends
from typing import Optional, Dict, Any
from core.models import (
    ApiResponse, OTCQuoteRequest, OTCQuoteResponse, OTCOrderRequest,
    OrderResponse
)
from core.exceptions import ExchangeError
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_active_subscription
from exchanges.registry import create_exchange_instance

router = APIRouter(prefix="/api/v1/trade/otc", tags=["OTC & Instant Swap Trading (Iranian Exchanges)"])


@router.post("/quote", response_model=ApiResponse)
async def get_instant_quote(req: OTCQuoteRequest = Body(...)):
    """
    Fetches guaranteed instant price quote in Toman (IRT) or crypto.
    Critical for Iranian OTC exchanges (AbanTether, Bit24, Bitbarg, OKExchange, Rastin).
    Publicly accessible for real-time price discovery without authentication.
    """
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            quote = await ex.get_otc_quote(
                symbol=req.symbol,
                side=req.side,
                amount=req.amount
            )
            return ApiResponse(
                success=True,
                data=quote.model_dump(),
                message=f"OTC quote generated for {req.symbol} on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.post(
    "/order",
    response_model=ApiResponse,
    dependencies=[
        Depends(get_current_user),
        Depends(require_active_subscription),
    ]
)
async def execute_instant_order(req: OTCOrderRequest = Body(...)):
    """
    Executes an instant OTC swap at the current market/quoted price.
    """
    try:
        ex = create_exchange_instance(
            exchange_id=req.exchange,
            credentials=req.credentials
        )
        async with ex:
            res = await ex.create_otc_order(
                symbol=req.symbol,
                side=req.side,
                amount=req.amount,
                quote_price=req.quote_price
            )
            return ApiResponse(
                success=True,
                data=res.model_dump(),
                message=f"OTC swap executed successfully on {ex.name}."
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
