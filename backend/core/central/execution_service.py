"""Central Command & Execution Dispatcher for executing trades on behalf of specific users."""

import logging
import math
from typing import Dict, Any, Optional
from sqlalchemy.ext.asyncio import AsyncSession

logger = logging.getLogger(__name__)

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
        requested: Optional[int] = None,
        sl_pct: Optional[float] = None,
        max_margin_loss_pct: float = 45.0,
        hard_cap: int = 20,
    ) -> Optional[int]:
        """Liquidation-safe FUTURES leverage policy:
           Never picks leverage where a normal SL triggers liquidation first.
           When sl_pct is known, bounds leverage <= floor(max_margin_loss_pct / sl_pct)
           (e.g. SL=3% -> <=15x, SL=5% -> <=9x), clamped to exchange max & hard_cap."""
        allowed_max = None
        getter = getattr(exchange_instance, "fetch_max_leverage", None)
        if callable(getter):
            try:
                allowed_max = await getter(symbol)
            except Exception as exc:
                logger.debug("suppressed exception in execution_service.py: %s", exc)
                allowed_max = None

        safe_from_sl = int(hard_cap)
        if sl_pct is not None and float(sl_pct) > 0:
            safe_from_sl = max(1, int(math.floor(float(max_margin_loss_pct) / max(float(sl_pct), 0.5))))

        if requested is None:
            if allowed_max and int(allowed_max) > 1:
                base = min(max(1, int(allowed_max) // 4), int(hard_cap))
            else:
                base = min(10, int(hard_cap))
            return max(1, min(base, safe_from_sl))

        lev = max(1, int(requested))
        if allowed_max and int(allowed_max) >= 1:
            lev = min(lev, int(allowed_max))
        if sl_pct is not None and float(sl_pct) > 0:
            lev = min(lev, safe_from_sl)
        return max(1, lev)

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
        async with ex:
            bal = await ex.fetch_balance(market_type=MarketType.SPOT)
            free_assets: Dict[str, float] = {}
            if hasattr(bal, "balances"):
                if isinstance(bal.balances, list):
                    for b in bal.balances:
                        if hasattr(b, "asset") and hasattr(b, "free"):
                            free_assets[str(b.asset)] = float(b.free or 0)
                elif isinstance(bal.balances, dict):
                    raw_free = bal.balances.get("free", bal.balances)
                    if isinstance(raw_free, dict):
                        for a, v in raw_free.items():
                            try:
                                free_assets[str(a)] = float(v or 0)
                            except Exception as exc:
                                logger.debug("suppressed exception in execution_service.py: %s", exc)
                                pass
            elif isinstance(bal, dict):
                raw_free = bal.get("free", bal)
                if isinstance(raw_free, dict):
                    for a, v in raw_free.items():
                        try:
                            free_assets[str(a)] = float(v or 0)
                        except Exception as exc:
                            logger.debug("suppressed exception in execution_service.py: %s", exc)
                            pass

            for asset, amount in free_assets.items():
                asset = (asset or "").upper()
                try:
                    amt = float(amount or 0)
                except Exception as exc:
                    logger.debug("suppressed exception in execution_service.py: %s", exc)
                    amt = 0.0
                if asset in ("USDT", "USDC", "BUSD") or amt <= 0:
                    continue
                # skip tiny dust (<0.5$ equivalent is unknowable without pricing; use 0.01 coin floor as prudence)
                if asset not in ("IRT", "TOMAN", "RLS", "IRR") and amt < 0.01:
                    results["skipped"].append({"asset": asset, "amount": amt, "reason": "dust"})
                    continue

                # On Iranian exchanges, Toman/Rial converts to USDT via BUY on USDT/IRT (or USDT/RLS)
                if asset in ("IRT", "TOMAN", "RLS", "IRR"):
                    symbol = "USDT/IRT" if asset in ("IRT", "TOMAN") else "USDT/RLS"
                    side = OrderSide.BUY
                else:
                    symbol = f"{asset}USDT"
                    side = OrderSide.SELL

                try:
                    order = await CentralExecutionService.execute_user_order(
                        session=session, user_id=user_id,
                        exchange_id=exchange_id, symbol=symbol,
                        side=side, quantity=amt,
                        order_type=OrderType.MARKET,
                        market_type=MarketType.SPOT,
                        label=label,
                    )
                    results["conversions"].append({
                        "asset": asset, "amount": amt, "order_id": order.order_id
                    })
                except Exception as ce:
                    results["skipped"].append({"asset": asset, "amount": amt, "reason": str(ce)[:200]})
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
        sl_pct: Optional[float] = None,
        label: str = "Primary"
    ) -> OrderResponse:
        """Executes a trade order for a specific user using their securely stored vault credentials."""
        # ── Real execution routing policy ──────────────────────────────────
        # • Iranian exchanges  → SPOT only (spot pairs; SELLs happen only for
        #   closing/USDT-conversion, auto-signals execute as BUY only).
        # • International      → FUTURES with liquidation-safe leverage capped
        #   by stop-loss distance and exchange max limit.
        market_type = CentralExecutionService.resolve_execution_market(exchange_id, market_type)
        # Retrieve and decrypt credentials transparently
        creds = await VaultService.get_decrypted_credentials(session, user_id, exchange_id, label)
        ex = create_exchange_instance(exchange_id, credentials=creds)

        if market_type == MarketType.FUTURES and ex.futures_supported:
            leverage = await CentralExecutionService.resolve_entry_leverage(
                ex, symbol, requested=leverage, sl_pct=sl_pct
            )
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
                except Exception as exc:
                    logger.debug("suppressed exception in execution_service.py: %s", exc)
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
            if target.side == PositionSide.SHORT or (target.side is None and target.size < 0):
                close_side = OrderSide.BUY
            else:
                close_side = OrderSide.SELL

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
                    # 2. Cancel all futures orders (if supported) and liquidate active positions
                    fut_cancelled = []
                    closed_positions = []
                    if ex.futures_supported:
                        fut_cancelled = await ex.cancel_all_orders(market_type=MarketType.FUTURES)
                        try:
                            positions = await ex.fetch_positions()
                            for p in positions:
                                if abs(p.size) > 0:
                                    p_side = OrderSide.BUY if (p.side == PositionSide.SHORT or (p.side is None and p.size < 0)) else OrderSide.SELL
                                    close_req = OrderRequest(
                                        exchange=ex_id,
                                        symbol=p.symbol,
                                        side=p_side,
                                        order_type=OrderType.MARKET,
                                        quantity=abs(p.size),
                                        market_type=MarketType.FUTURES,
                                        reduce_only=True
                                    )
                                    try:
                                        c_res = await ex.create_order(close_req)
                                        closed_positions.append({
                                            "symbol": p.symbol,
                                            "closed_size": abs(p.size),
                                            "side": p_side.value,
                                            "order_id": getattr(c_res, "order_id", None)
                                        })
                                    except Exception as close_err:
                                        closed_positions.append({
                                            "symbol": p.symbol,
                                            "error": str(close_err),
                                            "status": "failed"
                                        })
                        except Exception as pos_err:
                            logger.warning(f"Failed to fetch positions for kill switch on {ex_id}: {pos_err}")
                            closed_positions.append({
                                "error": f"Failed to fetch positions: {pos_err}",
                                "status": "failed"
                            })

                    actions.append({
                        "exchange": ex_id,
                        "spot_orders_cancelled": len(spot_cancelled),
                        "futures_orders_cancelled": len(fut_cancelled),
                        "positions_closed": len(closed_positions),
                        "closed_positions_details": closed_positions,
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
