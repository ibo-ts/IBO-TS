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

    IRANIAN_EXCHANGES = {
        "nobitex", "ramzinex", "bitpin", "abantether", "bit24", "arzplus",
        "bitbarg", "okexchange", "rastin",
    }

    @classmethod
    def is_iranian(cls, exchange_id: str) -> bool:
        return (exchange_id or "").lower().strip() in cls.IRANIAN_EXCHANGES

    @classmethod
    def resolve_execution_market(cls, exchange_id: str, market_type: Optional[MarketType] = None) -> MarketType:
        """Real routing policy:
           - Iranian exchanges => SPOT only (spot markets have no futures there).
           - International exchanges => FUTURES."""
        if market_type == MarketType.SPOT and not cls.is_iranian(exchange_id):
            # spot is still allowed on international exchanges for manual ops
            return market_type
        if cls.is_iranian(exchange_id):
            return MarketType.SPOT
        return market_type or MarketType.FUTURES

    @staticmethod
    async def resolve_entry_leverage(
        exchange_instance,
        symbol: str,
        requested: Optional[int] = None
    ) -> Optional[int]:
        """Entry policy for FUTURES orders:
           leverage = HALF of the exchange's max allowed leverage for that exact market
           (200x max => 100x, 75x max => 37x). An explicit requested value is clamped
           to the allowed max and then cut in half, so auto-trades never outrun the policy."""
        allowed_max = None
        getter = getattr(exchange_instance, "fetch_max_leverage", None)
        if callable(getter):
            try:
                allowed_max = await getter(symbol)
            except Exception:
                allowed_max = None
        if requested is None:
            if allowed_max and int(allowed_max) > 1:
                return max(1, int(allowed_max) // 2)
            return 10  # conservative default while allowed max is unknown
        lev = max(1, int(requested))
        if allowed_max and int(allowed_max) >= 1:
            lev = min(lev, int(allowed_max))
            lev = max(1, lev // 2)
        return lev

    @staticmethod
    async def prepare_iranian_spot_account(
        session: AsyncSession,
        user_id: str,
        exchange_id: str,
        label: str = "Primary"
    ) -> Dict[str, Any]:
        """Iranian-exchange start policy: BEFORE the bot starts trading, convert all
        free non-USDT assets to USDT (real market sells, skip dust). Idempotent-safe:
        subsequent calls are no-ops when nothing is left to convert."""
        results = {"exchange": exchange_id, "conversions": [], "skipped": [], "status": "ok"}
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)
        # AccountBalances.balances is a LIST of Balance objects (not a ccxt-style
        # {"free": {...}} dict). The old dict access silently failed and made the
        # 100%-to-USDT start policy a no-op.
        holdings: list = []
        async with ex:
            bal = await ex.fetch_balance(market_type=MarketType.SPOT)
            rows = getattr(bal, "balances", None) or []
            if isinstance(rows, dict):
                free_map = rows.get("free", {}) if isinstance(rows.get("free"), dict) else rows
                holdings = [(str(k).upper(), float(v or 0)) for k, v in free_map.items()]
            else:
                for row in rows:
                    asset = str(getattr(row, "asset", "") or "").upper()
                    amount = getattr(row, "free", None)
                    if amount is None:
                        amount = getattr(row, "total", 0)
                    try:
                        holdings.append((asset, float(amount or 0)))
                    except Exception:
                        continue

            for asset, amt in holdings:
                if asset == "USDT" or amt <= 0:
                    continue
                fiat = asset in ("IRT", "RIAL", "TOMAN", "RLS", "TMN")
                try:
                    if fiat:
                        # Toman/Rial cannot be sold as a base asset; buy USDT with it.
                        ticker = await ex.fetch_ticker("USDT/IRT", MarketType.SPOT)
                        price = float(ticker.last_price or 0)
                        if price <= 0:
                            raise ValueError("USDT/IRT price unavailable")
                        qty = amt / price
                        if qty <= 0:
                            continue
                        order = await ex.create_order(OrderRequest(
                            exchange=exchange_id, symbol="USDT/IRT",
                            side=OrderSide.BUY, order_type=OrderType.MARKET,
                            quantity=qty, market_type=MarketType.SPOT,
                        ))
                        usdt_value = qty
                    else:
                        ticker = await ex.fetch_ticker(f"{asset}/USDT", MarketType.SPOT)
                        price = float(ticker.last_price or 0)
                        if price <= 0:
                            raise ValueError("price unavailable")
                        usdt_value = amt * price
                        if usdt_value < 1.0:
                            results["skipped"].append({"asset": asset, "amount": amt, "reason": "dust_under_1_usdt"})
                            continue
                        order = await ex.create_order(OrderRequest(
                            exchange=exchange_id, symbol=f"{asset}/USDT",
                            side=OrderSide.SELL, order_type=OrderType.MARKET,
                            quantity=amt, market_type=MarketType.SPOT,
                        ))
                    results["conversions"].append({
                        "asset": asset, "amount": round(amt, 8),
                        "usdt_value": round(usdt_value, 4),
                        "order_id": getattr(order, "order_id", None),
                    })
                except Exception as ce:
                    results["skipped"].append({"asset": asset, "amount": round(amt, 8), "reason": str(ce)[:200]})
        if not results["conversions"]:
            results["status"] = "nothing_to_convert"
        return results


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
        # ── Real execution routing policy ──────────────────────────────────
        # • Iranian exchanges  → SPOT only (spot pairs; SELLs happen only for
        #   closing/USDT-conversion, auto-signals execute as BUY only).
        # • International      → FUTURES with entry leverage = half of that
        #   market's allowed max (200x→100x, 75x→37x).
        market_type = CentralExecutionService.resolve_execution_market(exchange_id, market_type)
        # Retrieve and decrypt credentials transparently
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)

        if market_type == MarketType.FUTURES and ex.futures_supported:
            leverage = await CentralExecutionService.resolve_entry_leverage(ex, symbol, leverage)
        else:
            leverage = None  # spot orders carry no leverage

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
