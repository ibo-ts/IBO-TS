"""
Bitunix Futures Public API Client - Concurrent & High-Throughput
================================================================
Provides multi-threaded concurrent market data fetching for tickers and klines,
automatically scaled based on the host machine's hardware capabilities.
"""

import os
import time
import logging
from typing import List, Optional, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from config import (
    TICKERS_ENDPOINT,
    KLINE_ENDPOINT,
    DEFAULT_HEADERS,
    DEFAULT_REQUEST_TIMEOUT,
    REQUEST_DELAY_SECONDS,
    MAX_RETRIES,
    KLINE_DEFAULT_LIMIT
)
from models import Ticker, Candle

logger = logging.getLogger("BitunixClient")


class BitunixClient:
    """
    High-performance, multi-threaded client for Bitunix Futures Public REST API.
    """

    def __init__(
        self,
        request_delay: float = 0.0,
        timeout: int = DEFAULT_REQUEST_TIMEOUT,
        max_workers: Optional[int] = None
    ):
        self.request_delay = request_delay
        self.timeout = timeout
        
        # Dynamically scale thread pool according to CPU cores & hardware
        cpu_count = os.cpu_count() or 4
        # Standard hardware thread scaling: 4 cores -> 16-24 threads, 8 cores -> 32-48 threads, 16 cores -> 64 threads
        self.max_workers = max_workers or min(64, max(16, cpu_count * 4))
        
        self.session = self._create_session()
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)

    def _create_session(self) -> requests.Session:
        """
        Create a resilient requests session with high-capacity connection pooling.
        """
        session = requests.Session()
        session.headers.update(DEFAULT_HEADERS)
        retry_strategy = Retry(
            total=MAX_RETRIES,
            backoff_factor=0.2,
            status_forcelist=[429, 500, 502, 503, 504],
            allowed_methods=["GET"]
        )
        # Sized for high concurrency
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=self.max_workers * 2,
            pool_maxsize=self.max_workers * 4
        )
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def get_futures_tickers(self, sort_by_volatility: bool = True) -> List[Ticker]:
        """
        Fetch all futures tickers from Bitunix and rank them by 24h volatility (Gainers & Losers).
        """
        try:
            response = self.session.get(TICKERS_ENDPOINT, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") != 0 or not data.get("data"):
                logger.warning(f"Unexpected ticker response code: {data.get('code')}, msg: {data.get('msg')}")
                return []
            
            raw_tickers = data.get("data", [])
            ticker_objects: List[Ticker] = []
            
            for item in raw_tickers:
                try:
                    symbol = item.get("symbol", "")
                    if not symbol:
                        continue
                    
                    last_price = float(item.get("lastPrice", 0) or item.get("last", 0) or 0)
                    open_price = float(item.get("open", 0) or 0)
                    mark_price = float(item.get("markPrice", 0) or last_price)
                    high_24h = float(item.get("high", 0) or 0)
                    low_24h = float(item.get("low", 0) or 0)
                    base_vol = float(item.get("baseVol", 0) or 0)
                    quote_vol = float(item.get("quoteVol", 0) or 0)
                    
                    if open_price > 0:
                        pct_change = ((last_price - open_price) / open_price) * 100.0
                    else:
                        pct_change = 0.0
                    
                    abs_pct = abs(pct_change)
                    
                    ticker_objects.append(Ticker(
                        symbol=symbol,
                        last_price=last_price,
                        open_price=open_price,
                        mark_price=mark_price,
                        high_24h=high_24h,
                        low_24h=low_24h,
                        base_volume=base_vol,
                        quote_volume=quote_vol,
                        pct_change_24h=pct_change,
                        abs_pct_change=abs_pct
                    ))
                except (ValueError, TypeError) as e:
                    logger.debug(f"Error parsing ticker {item}: {e}")
                    continue
            
            if sort_by_volatility:
                ticker_objects.sort(key=lambda x: x.abs_pct_change, reverse=True)
            
            return ticker_objects

        except Exception as e:
            logger.error(f"Failed to fetch futures tickers from Bitunix: {e}")
            return []

    def get_klines(self, symbol: str, interval: str, limit: int = KLINE_DEFAULT_LIMIT) -> List[Candle]:
        """
        Fetch historical candlestick (kline) data for a given symbol and timeframe.
        Returns a list of Candle objects sorted chronologically (oldest at index 0, newest at index -1).
        """
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        
        if self.request_delay > 0:
            time.sleep(self.request_delay)
            
        try:
            response = self.session.get(KLINE_ENDPOINT, params=params, timeout=self.timeout)
            response.raise_for_status()
            data = response.json()
            
            if data.get("code") != 0 or not data.get("data"):
                return []
            
            raw_klines = data.get("data", [])
            candles: List[Candle] = []
            
            for k in raw_klines:
                try:
                    candles.append(Candle(
                        timestamp=int(k.get("time", 0)),
                        open=float(k.get("open", 0)),
                        high=float(k.get("high", 0)),
                        low=float(k.get("low", 0)),
                        close=float(k.get("close", 0)),
                        base_volume=float(k.get("baseVol", 0) or 0),
                        quote_volume=float(k.get("quoteVol", 0) or 0)
                    ))
                except (ValueError, TypeError):
                    continue
            
            # Bitunix returns newest first -> reverse to get oldest first
            candles.reverse()
            return candles

        except Exception as e:
            logger.debug(f"Failed to fetch klines for {symbol} ({interval}): {e}")
            return []

    def get_klines_multi_tf_concurrent(
        self,
        symbol: str,
        intervals: List[str],
        limit: int = 35
    ) -> Dict[str, List[Candle]]:
        """
        Fetch multiple timeframes for a single symbol concurrently in parallel.
        """
        results: Dict[str, List[Candle]] = {}
        futures = {
            self.thread_pool.submit(self.get_klines, symbol, tf, limit): tf
            for tf in intervals
        }
        for fut in as_completed(futures):
            tf = futures[fut]
            try:
                candles = fut.result()
                if candles and len(candles) >= 25:
                    results[tf] = candles
            except Exception:
                pass
        return results

    def get_batch_market_klines_concurrent(
        self,
        symbols: List[str],
        intervals: List[str],
        limit: int = 35
    ) -> Dict[str, Dict[str, List[Candle]]]:
        """
        Fetch multiple timeframes across multiple symbols in parallel using thread pool.
        Returns: {symbol: {tf: [Candle, ...]}}
        """
        results: Dict[str, Dict[str, List[Candle]]] = {s: {} for s in symbols}
        futures = {}
        for sym in symbols:
            for tf in intervals:
                fut = self.thread_pool.submit(self.get_klines, sym, tf, limit)
                futures[fut] = (sym, tf)

        for fut in as_completed(futures):
            sym, tf = futures[fut]
            try:
                candles = fut.result()
                if candles and len(candles) >= 25:
                    results[sym][tf] = candles
            except Exception:
                pass
        return results

    def close(self):
        """Close the thread pool and HTTP session."""
        try:
            self.thread_pool.shutdown(wait=False)
        except Exception:
            pass
        self.session.close()
