import logging
"""Portfolio calculation and aggregation engine for Central Server / Inter-Service Integration."""

import asyncio
from typing import Dict, List, Optional, Any
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import MarketType, AccountBalances, Position
from core.vault.service import VaultService
from core.vault.models import UserExchangeCredential
from exchanges.registry import create_exchange_instance
logger = logging.getLogger(__name__)


class PortfolioService:
    """Calculates real-time Net Asset Value (NAV), balances, and open positions for a specific user."""

    @staticmethod
    async def get_user_portfolio_summary(
        session: AsyncSession,
        user_id: str,
        exchange_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Aggregates complete user portfolio across specified exchange or all configured exchanges.
        Calculates total equity, asset distribution, unrealized PnL, and active positions.
        """
        user_creds = await VaultService.list_user_credentials(session, user_id)
        if not user_creds:
            return {
                "user_id": user_id,
                "total_equity_usdt": 0.0,
                "total_equity_irt": 0.0,
                "exchanges_connected": 0,
                "positions_count": 0,
                "balances": [],
                "positions": [],
                "message": "No exchange credentials configured for this user."
            }

        # Filter by specific exchange if requested
        if exchange_id:
            target_key = exchange_id.lower().strip()
            user_creds = [c for c in user_creds if c["exchange_id"] == target_key]

        total_usdt = 0.0
        total_irt = 0.0
        all_balances = []
        all_positions = []
        unrealized_pnl_total = 0.0

        # Reference USDT/IRT rate estimate from live orderbook
        try:
            from core.market_service import get_live_usdt_toman_rate
            rate_info = await get_live_usdt_toman_rate()
            usdt_irt_rate = float(rate_info.get("usdt_toman", 65000)) or 65000.0
        except Exception as exc:
            logger.debug("suppressed exception in portfolio_service.py: %s", exc)
            usdt_irt_rate = 65000.0

        for cred in user_creds:
            ex_id = cred["exchange_id"]
            label = cred["label"]
            try:
                decrypted = await VaultService.get_decrypted_credentials(session, user_id, ex_id, label)
                ex = create_exchange_instance(ex_id, credentials=decrypted, testnet=cred["testnet"])

                async with ex:
                    # 1. Fetch Balances
                    bal_res = await ex.fetch_balance()
                    for b in bal_res.balances:
                        if b.total > 0:
                            all_balances.append({
                                "exchange": ex_id,
                                "asset": b.asset,
                                "free": b.free,
                                "locked": b.locked,
                                "total": b.total
                            })
                            # Standard valuation estimation
                            if b.asset.upper() in ["USDT", "USDC", "BUSD"]:
                                total_usdt += b.total
                                total_irt += b.total * usdt_irt_rate
                            elif b.asset.upper() in ["IRT", "TOMAN"]:
                                total_irt += b.total
                                total_usdt += b.total / usdt_irt_rate
                            elif b.asset.upper() in ["RLS", "RIAL"]:
                                total_irt += b.total / 10.0
                                total_usdt += (b.total / 10.0) / usdt_irt_rate
                            else:
                                # Value spot crypto holdings (BTC, ETH, etc.) in USDT & IRT
                                try:
                                    ticker = await ex.fetch_ticker(f"{b.asset.upper()}/USDT")
                                    if ticker and ticker.last_price:
                                        asset_val = b.total * float(ticker.last_price)
                                        total_usdt += asset_val
                                        total_irt += asset_val * usdt_irt_rate
                                except Exception as exc:
                                    logger.debug("suppressed exception in portfolio_service.py: %s", exc)
                                    try:
                                        ticker = await ex.fetch_ticker(f"{b.asset.upper()}/IRT")
                                        if ticker and ticker.last_price:
                                            asset_irt = b.total * float(ticker.last_price)
                                            total_irt += asset_irt
                                            total_usdt += asset_irt / usdt_irt_rate
                                    except Exception as exc:
                                        logger.debug("suppressed exception in portfolio_service.py: %s", exc)
                                        pass

                    # 2. Fetch Futures Positions (if supported)
                    if ex.futures_supported:
                        try:
                            positions = await ex.fetch_positions()
                            for p in positions:
                                if abs(p.size) > 0:
                                    all_positions.append(p.model_dump())
                                    unrealized_pnl_total += p.unrealized_pnl
                        except Exception as exc:
                            logger.debug("suppressed exception in portfolio_service.py: %s", exc)
                            pass
            except Exception as e:
                # Log or skip exchange error without crashing the overall portfolio
                all_balances.append({
                    "exchange": ex_id,
                    "error": str(e)
                })

        return {
            "user_id": user_id,
            "total_equity_usdt": round(total_usdt + unrealized_pnl_total, 2),
            "total_equity_irt": round(total_irt + (unrealized_pnl_total * usdt_irt_rate), 0),
            "unrealized_pnl_usdt": round(unrealized_pnl_total, 2),
            "exchanges_connected": len(user_creds),
            "positions_count": len(all_positions),
            "balances": all_balances,
            "positions": all_positions,
            "timestamp": int(asyncio.get_event_loop().time() * 1000)
        }
