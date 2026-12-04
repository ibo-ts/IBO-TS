import logging
"""Bot Connector and Webhook Relay Endpoints for External Trading Bots."""

import os
from fastapi import APIRouter, HTTPException, Body, Depends
from core.vault.database import get_db
from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, Union
from sqlalchemy.ext.asyncio import AsyncSession
from core.config import settings
from core.models import (
    MarketType, OrderSide, OrderType, ApiResponse, OrderRequest,
    ExchangeCredentials, PositionSide
)
from core.exceptions import ExchangeError
from core.vault.service import VaultService
from exchanges.registry import create_exchange_instance
from api.routes.auth_routes import get_current_user
from api.routes.subscription_routes import require_bot_addon, require_active_subscription
from core.vault.models import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/bot", tags=["Bot & Webhook Connector"])


class BotSignalPayload(BaseModel):
    """
    Standard TradingView / Telegram / Bot Webhook payload.
    Sending this JSON automatically executes orders on any configured exchange.
    """
    exchange: str = Field(..., description="Target exchange identifier (e.g. binance, bybit, nobitex)")
    symbol: str = Field(..., description="Trading pair, e.g. BTC/USDT or BTC/IRT")
    action: str = Field(..., description="Trade action: 'buy', 'sell', 'close'")
    quantity: float = Field(..., gt=0, description="Order quantity")
    market_type: MarketType = Field(default=MarketType.SPOT, description="'spot' or 'futures'")
    order_type: OrderType = Field(default=OrderType.MARKET, description="'market' or 'limit'")
    price: Optional[float] = Field(None, description="Price (required if order_type is limit)")
    leverage: Optional[int] = Field(None, ge=1, le=125, description="Leverage for futures")
    stop_price: Optional[float] = Field(None, description="Stop loss trigger price")
    reduce_only: bool = Field(False, description="Reduce-only position flag")
    credentials: Optional[ExchangeCredentials] = Field(None, description="API credentials")
    secret_token: Optional[str] = Field(None, description="Optional security verification token")


@router.post("/webhook", response_model=ApiResponse)
async def handle_bot_webhook(
    signal: BotSignalPayload = Body(...),
    current_user: User = Depends(get_current_user),
    _bot_ok = Depends(require_bot_addon),
    db: AsyncSession = Depends(get_db),
):
    """
    Universal Automated Trading Webhook:
    Receives JSON signals from TradingView alerts, custom Python/Node bots, or webhooks,
    translates them into standardized exchange requests, and executes them instantly.

    SECURITY: gated behind JWT + active subscription with bot addon (admins bypass).
    The webhook secret is MANDATORY and per-request arbitrary credentials are rejected —
    only vault-stored credentials scoped to the authenticated caller may be used.
    """
    webhook_secret = (os.getenv("BOT_WEBHOOK_SECRET") or "").strip()
    if not webhook_secret:
        raise HTTPException(status_code=503, detail="BOT_WEBHOOK_SECRET not configured")
    if not signal.secret_token or signal.secret_token != webhook_secret:
        raise HTTPException(status_code=401, detail="Invalid webhook secret")

    # Reject per-request arbitrary credentials: require vault-stored credentials
    # scoped to the authenticated caller.
    if signal.credentials is not None:
        raise HTTPException(
            status_code=400,
            detail="Per-request credentials are not allowed on the webhook endpoint; "
                   "use vault-stored credentials scoped to your account.",
        )

    try:
        try:
            creds = await VaultService.get_decrypted_credentials(
                session=db, user_id=current_user.id, exchange_id=signal.exchange
            )
        except Exception as exc:
            logger.warning("bot_webhook credential lookup failed for %s/%s: %s", current_user.id, signal.exchange, exc)
            creds = None
        if not creds:
            raise HTTPException(
                status_code=400,
                detail=f"No vault-stored credentials for exchange '{signal.exchange}' "
                       f"for the authenticated user.",
            )
        signal.credentials = creds

        ex = create_exchange_instance(
            exchange_id=signal.exchange,
            credentials=signal.credentials
        )

        action_lower = signal.action.lower()
        if action_lower in ["buy", "long"]:
            side = OrderSide.BUY
        elif action_lower in ["sell", "short"]:
            side = OrderSide.SELL
        elif action_lower in ["close", "exit"]:
            side = OrderSide.SELL  # Default fallback
            signal.reduce_only = True
        else:
            raise HTTPException(status_code=400, detail=f"Invalid action: {signal.action}. Must be buy, sell, or close.")

        async with ex:
            if action_lower in ["close", "exit"] and signal.market_type == MarketType.FUTURES:
                try:
                    positions = await ex.fetch_positions(symbol=signal.symbol)
                    for p in positions:
                        if p.symbol == signal.symbol and abs(p.size) > 0:
                            if p.side == PositionSide.SHORT or (p.side is None and p.size < 0):
                                side = OrderSide.BUY
                            else:
                                side = OrderSide.SELL
                            break
                except Exception as exc:
                    logger.warning("bot_webhook close-position lookup failed for %s: %s", signal.symbol, exc)

            order_req = OrderRequest(
                exchange=signal.exchange,
                symbol=signal.symbol,
                side=side,
                order_type=signal.order_type,
                quantity=signal.quantity,
                price=signal.price,
                market_type=signal.market_type,
                leverage=signal.leverage,
                stop_price=signal.stop_price,
                reduce_only=signal.reduce_only,
                credentials=signal.credentials
            )

            if signal.market_type == MarketType.FUTURES and signal.leverage:
                try:
                    await ex.set_leverage(signal.symbol, signal.leverage)
                except Exception as exc:
                    logger.warning("bot_webhook set_leverage failed for %s on %s: %s", signal.symbol, signal.exchange, exc)

            order_resp = await ex.create_order(order_req)
            return ApiResponse(
                success=True,
                data=order_resp.model_dump(),
                message=f"Bot signal executed successfully on {ex.name}: {side.value.upper()} {signal.quantity} {signal.symbol}"
            )
    except ExchangeError as e:
        raise HTTPException(status_code=e.status_code or 400, detail=e.to_dict())
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/spec", response_model=ApiResponse)
async def get_bot_connector_spec(
    current_user: User = Depends(get_current_user),
    _sub_ok = Depends(require_active_subscription),
):
    """
    Returns full machine-readable connection specification for bot integration.
    """
    spec = {
        "engine_version": "1.0.0",
        "description": "Multi-Exchange Spot & Futures Trading Engine API Gateway",
        "supported_exchanges_count": 18,
        "auth_policy": {
            "bot_spec": "Bearer JWT + active subscription required",
            "bot_webhook": "Bearer JWT + active subscription with bot addon + BOT_WEBHOOK_SECRET required; per-request credentials rejected; vault credentials only",
            "standard_trade_endpoints": "Bearer JWT and endpoint-specific authZ/validation; never send raw exchange secrets in webhook payloads",
        },
        "standard_endpoints": {
            "market_ticker": {
                "method": "GET",
                "path": "/api/v1/market/ticker",
                "params": ["exchange", "symbol", "market_type"],
                "auth": "public_or_endpoint_policy"
            },
            "market_orderbook": {
                "method": "GET",
                "path": "/api/v1/market/orderbook",
                "params": ["exchange", "symbol", "market_type", "limit"],
                "auth": "public_or_endpoint_policy"
            },
            "account_balances": {
                "method": "POST",
                "path": "/api/v1/account/balances",
                "body": {"exchange": "str", "market_type": "str"},
                "auth": "bearer_jwt+endpoint_policy",
                "notes": "Use vault-scoped credentials; raw credentials not accepted by bot webhook."
            },
            "spot_create_order": {
                "method": "POST",
                "path": "/api/v1/trade/spot/order",
                "body": {"exchange": "str", "symbol": "str", "side": "buy|sell", "order_type": "limit|market", "quantity": "float", "price": "float"},
                "auth": "bearer_jwt+endpoint_policy"
            },
            "spot_cancel_order": {
                "method": "POST",
                "path": "/api/v1/trade/spot/cancel",
                "body": {"exchange": "str", "symbol": "str", "order_id": "str"},
                "auth": "bearer_jwt+endpoint_policy"
            },
            "futures_create_order": {
                "method": "POST",
                "path": "/api/v1/trade/futures/order",
                "body": {"exchange": "str", "symbol": "str", "side": "buy|sell", "order_type": "limit|market", "quantity": "float", "price": "float", "leverage": "int"},
                "auth": "bearer_jwt+endpoint_policy"
            },
            "futures_cancel_order": {
                "method": "POST",
                "path": "/api/v1/trade/futures/cancel",
                "body": {"exchange": "str", "symbol": "str", "order_id": "str"},
                "auth": "bearer_jwt+endpoint_policy"
            },
            "futures_positions": {
                "method": "POST",
                "path": "/api/v1/trade/futures/positions",
                "body": {"exchange": "str", "symbol": "str?"},
                "auth": "bearer_jwt+endpoint_policy"
            },
            "bot_webhook": {
                "method": "POST",
                "path": "/api/v1/bot/webhook",
                "body": {"exchange": "str", "symbol": "str", "action": "buy|sell|close", "quantity": "float", "market_type": "spot|futures", "secret_token": "str"},
                "auth": "bearer_jwt+active_subscription+bot_addon+BOT_WEBHOOK_SECRET",
                "notes": "Per-request credentials rejected; uses vault-stored credentials for authenticated user."
            }
        }
    }
    return ApiResponse(success=True, data=spec, message="Bot connector specification retrieved.")
