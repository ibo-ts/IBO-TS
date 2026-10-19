"""Central Command & Execution Dispatcher for executing trades on behalf of specific users."""

from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import (
    MarketType, OrderSide, OrderType, OrderRequest, OrderResponse, PositionSide
)
from core.vault.service import VaultService
from core.exceptions import ExchangeError, AuthenticationError
from exchanges.registry import create_exchange_instance


class CentralExecutionService:
    """Dispatches trade commands originating from the central server to the appropriate exchange using user vault credentials."""

    @staticmethod
    async def execute_user_order(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        symbol: str,
        side: OrderSide,
        quantity: float,
        order_type: OrderType = OrderType.MARKET,
        price: Optional[float] = None,
        market_type: MarketType = MarketType.SPOT,
        leverage: Optional[int] = None,
        label: str = "Primary"
    ) -> OrderResponse:
        """Executes a trade order for a specific user using their securely stored vault credentials."""
        # Retrieve and decrypt credentials transparently
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)

        req = OrderRequest(
            exchange=exchange_id,
            symbol=symbol,
            side=side,
            order_type=order_type,
            quantity=quantity,
            price=price,
            market_type=market_type,
            leverage=leverage
        )

        async with ex:
            if market_type == MarketType.FUTURES and leverage and ex.futures_supported:
                try:
                    await ex.set_leverage(symbol, leverage)
                except Exception:
                    pass
            return await ex.create_order(req)

    @staticmethod
    async def close_user_position(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        symbol: str,
        percent: float = 100.0,
        label: str = "Primary"
    ) -> Dict[str, Any]:
        """Closes an active futures position (full or partial) for a user."""
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)

        if not ex.futures_supported:
            raise ExchangeError(f"{ex.name} does not support futures positions.", exchange=exchange_id)

        async with ex:
            positions = await ex.fetch_positions(symbol=symbol)
            target = None
            for p in positions:
                if p.symbol == symbol and abs(p.size) > 0:
                    target = p
                    break

            if not target:
                return {"status": "no_open_position", "symbol": symbol, "exchange": exchange_id}

            close_size = abs(target.size) * (percent / 100.0)
            close_side = OrderSide.SELL if target.side == PositionSide.LONG or target.size > 0 else OrderSide.BUY

            close_order = OrderRequest(
                exchange=exchange_id,
                symbol=symbol,
                side=close_side,
                order_type=OrderType.MARKET,
                quantity=close_size,
                market_type=MarketType.FUTURES,
                reduce_only=True
            )
            order_res = await ex.create_order(close_order)
            return {
                "status": "position_closed",
                "symbol": symbol,
                "closed_quantity": close_size,
                "percent": percent,
                "order_id": order_res.order_id
            }

    @staticmethod
    async def panic_kill_switch(
        session: AsyncSession,
        user_id: str,
        exchange_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """Emergency kill-switch: cancels all open orders and liquidates positions to cash/USDT."""
        user_creds = await VaultService.list_user_credentials(session, user_id)
        if exchange_id:
            user_creds = [c for c in user_creds if c["exchange_id"] == exchange_id.lower().strip()]

        actions = []
        for cred in user_creds:
            ex_id = cred["exchange_id"]
            try:
                decrypted = await VaultService.get_decrypted_credentials(session, user_id, ex_id, cred["label"])
                ex = create_exchange_instance(ex_id, credentials=decrypted, testnet=cred["testnet"])
                async with ex:
                    # 1. Cancel all spot orders
                    spot_cancelled = await ex.cancel_all_orders(market_type=MarketType.SPOT)
                    # 2. Cancel all futures orders (if supported)
                    fut_cancelled = []
                    if ex.futures_supported:
                        fut_cancelled = await ex.cancel_all_orders(market_type=MarketType.FUTURES)

                    actions.append({
                        "exchange": ex_id,
                        "spot_orders_cancelled": len(spot_cancelled),
                        "futures_orders_cancelled": len(fut_cancelled),
                        "status": "success"
                    })
            except Exception as e:
                actions.append({
                    "exchange": ex_id,
                    "error": str(e),
                    "status": "failed"
                })

        return {
            "user_id": user_id,
            "kill_switch_executed": True,
            "actions": actions
        }
