"""
Bitunix & Multi-Exchange Futures Public API Client
==================================================
High-throughput multi-threaded client providing real-time futures tickers and klines
across all international exchanges (Bitunix, Binance, Bybit, BingX, Gate.io, HTX, Toobit, LBank).
Provides 100% backward compatibility for all legacy BitunixClient callers and test suites.
"""

from __future__ import annotations

import os
import sys
import logging
from typing import List, Optional, Dict, Any
from concurrent.futures import as_completed, TimeoutError

current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    from scanner.api.multi_exchange_futures_client import MultiExchangeFuturesClient
except ImportError:
    from api.multi_exchange_futures_client import MultiExchangeFuturesClient

from models import Ticker, Candle

logger = logging.getLogger("BitunixClient")


class BitunixClient(MultiExchangeFuturesClient):
    """
    Institutional multi-exchange client powering IBO-TS futures scanner across all 8 international exchanges.
    Backward-compatible with original BitunixClient interface.
    """

    @staticmethod
    def _handle_http_error(error, client) -> None:
        response = getattr(error, "response", None)
        status = getattr(response, "status_code", None)
        if status in (403, 429):
            client._register_block("bitunix", status)

    def get_klines_multi_tf_concurrent(
        self,
        symbol: str,
        intervals: List[str],
        limit: int = 35,
        exchange: str = "bitunix",
    ) -> Dict[str, List[Candle]]:
        """
        Fetch multiple timeframes for a single symbol concurrently in parallel.
        Maintains backward compatibility with test patches mocking get_klines with 3 args.
        """
        results: Dict[str, List[Candle]] = {}
        futures = {}
        for tf in intervals:
            if exchange == "bitunix":
                fut = self.thread_pool.submit(self.get_klines, symbol, tf, limit)
            else:
                fut = self.thread_pool.submit(self.get_klines, symbol, tf, limit, exchange)
            futures[fut] = tf
        try:
            for fut in as_completed(futures, timeout=15.0):
                tf = futures[fut]
                try:
                    candles = fut.result()
                    if candles and len(candles) >= 20:
                        results[tf] = candles
                except Exception:
                    pass
        except TimeoutError:
            for fut in futures:
                if not fut.done():
                    fut.cancel()
            logger.debug(f"Kline fetch timeout for {symbol} on {exchange}")
        except Exception:
            pass
        return results

    def get_batch_market_klines_concurrent(
        self,
        symbols: List[str],
        intervals: List[str],
        limit: int = 35,
        exchange: str = "bitunix",
    ) -> Dict[str, Dict[str, List[Candle]]]:
        """
        Fetch multiple timeframes across multiple symbols in parallel using thread pool.
        Returns: {symbol: {tf: [Candle, ...]}}
        """
        results: Dict[str, Dict[str, List[Candle]]] = {s: {} for s in symbols}
        futures = {}
        for sym in symbols:
            for tf in intervals:
                if exchange == "bitunix":
                    fut = self.thread_pool.submit(self.get_klines, sym, tf, limit)
                else:
                    fut = self.thread_pool.submit(self.get_klines, sym, tf, limit, exchange)
                futures[fut] = (sym, tf)

        for fut in as_completed(futures):
            sym, tf = futures[fut]
            try:
                candles = fut.result()
                if candles and len(candles) >= 20:
                    results[sym][tf] = candles
            except Exception:
                pass
        return results
