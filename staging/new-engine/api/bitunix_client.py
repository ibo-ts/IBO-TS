"""
Bitunix Futures Public API Client - Concurrent & High-Throughput
================================================================
Provides multi-threaded concurrent market data fetching for tickers and klines,
automatically scaled based on the host machine's hardware capabilities.
"""

import os
import time
import threading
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
        self.max_workers = max_workers or min(64, max(8, cpu_count * 4))
        
        self.session = self._create_session()
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)
        self._kline_cache: Dict[str, Tuple[float, List[Candle]]] = {}
        self._tickers_cache: Tuple[float, List[Ticker]] = (0.0, [])
        self._cache_lock = threading.Lock()

    def _create_session(self) -> requests.Session:
        """
        Create a resilient requests session with high-capacity connection pooling.
        """
        session = requests.Session()
        session.headers.update(DEFAULT_HEADERS)
        retry_strategy = Retry(
            total=2,
            backoff_factor=0.3,
            status_forcelist=[500, 502, 503, 504],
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
        Uses short 2.5s cache and backs off cleanly on transient 403/429/10006 responses.
        """
        now = time.time()
        with self._cache_lock:
            ts, cached = self._tickers_cache
            if cached and now - ts < 2.5:
                return list(cached)

        data = None
        for attempt in range(3):
            try:
                response = self.session.get(TICKERS_ENDPOINT, timeout=self.timeout)
                if response.status_code in (403, 429):
                    time.sleep(0.6 * (attempt + 1))
                    continue
                response.raise_for_status()
                data = response.json()
                if data.get("code") == 10006:
                    time.sleep(0.5 * (attempt + 1))
                    data = None
                    continue
                break
            except Exception as e:
                if attempt == 2:
                    logger.error(f"Failed to fetch futures tickers from Bitunix: {e}")
                time.sleep(0.4 * (attempt + 1))

        if not data or data.get("code") != 0 or not data.get("data"):
            if data is not None:
                logger.warning(f"Unexpected ticker response code: {data.get('code')}, msg: {data.get('msg')}")
            # Fallback to stale cache (up to 60s) on transient 403/429 so scanner never stalls
            with self._cache_lock:
                ts, cached = self._tickers_cache
                if cached and (time.time() - ts) < 60.0:
                    return list(cached)
            return []

        try:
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

            with self._cache_lock:
                self._tickers_cache = (time.time(), list(ticker_objects))
            return ticker_objects

        except Exception as e:
            logger.error(f"Failed to parse futures tickers from Bitunix: {e}")
            return []

    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = KLINE_DEFAULT_LIMIT,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
    ) -> List[Candle]:
        """
        Fetch historical candlestick (kline) data for a given symbol and timeframe.
        Returns a list of Candle objects sorted chronologically (oldest at index 0, newest at index -1).
        start_time / end_time are optional epoch-milliseconds (used by the history resolver).
        """
        # 1. Check in-memory cache if no historical timestamp range
        cache_key = f"{symbol}_{interval}_{limit}"
        now = time.time()
        if start_time is None and end_time is None:
            with self._cache_lock:
                if cache_key in self._kline_cache:
                    cached_ts, cached_candles = self._kline_cache[cache_key]
                    if now - cached_ts < 8.0:  # 8s TTL
                        return cached_candles

        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        if start_time is not None:
            params["startTime"] = int(start_time)
        if end_time is not None:
            params["endTime"] = int(end_time)
        
        for attempt in range(3):
            if self.request_delay > 0:
                time.sleep(self.request_delay)
                
            try:
                response = self.session.get(KLINE_ENDPOINT, params=params, timeout=self.timeout)
                if response.status_code == 429:
                    time.sleep(0.35 * (attempt + 1))
                    continue
                response.raise_for_status()
                data = response.json()
                
                # Handle Bitunix custom rate limit error 10006
                if data.get("code") == 10006:
                    time.sleep(0.35 * (attempt + 1))
                    continue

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
                
                candles.sort(key=lambda c: c.timestamp)
                if candles and start_time is None and end_time is None:
                    with self._cache_lock:
                        if len(self._kline_cache) > 1500:
                            cutoff = now - 30.0
                            self._kline_cache = {k: v for k, v in self._kline_cache.items() if v[0] >= cutoff}
                        self._kline_cache[cache_key] = (now, candles)
                return candles

            except Exception as e:
                logger.debug(f"Failed to fetch klines for {symbol} ({interval}) attempt {attempt}: {e}")
                time.sleep(0.2)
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
        limit: int = 35,
        batch_timeout: float = 15.0
    ) -> Dict[str, Dict[str, List[Candle]]]:
        """
        Fetch multiple timeframes across multiple symbols in parallel using thread pool,
        with a hard batch_timeout so a stalled socket never freezes the scan loop.
        Returns: {symbol: {tf: [Candle, ...]}}
        """
        results: Dict[str, Dict[str, List[Candle]]] = {s: {} for s in symbols}
        futures = {}
        for sym in symbols:
            for tf in intervals:
                fut = self.thread_pool.submit(self.get_klines, sym, tf, limit)
                futures[fut] = (sym, tf)

        try:
            for fut in as_completed(futures, timeout=batch_timeout):
                sym, tf = futures[fut]
                try:
                    candles = fut.result()
                    if candles and len(candles) >= 25:
                        results[sym][tf] = candles
                except Exception:
                    pass
        except TimeoutError:
            logger.warning("Batch klines timed out after %.1fs; returning partial results (%d symbols)", batch_timeout, len(symbols))
            for fut in futures:
                if not fut.done():
                    fut.cancel()
        return results

    def close(self):
        """Close the thread pool and HTTP session."""
        try:
            self.thread_pool.shutdown(wait=False)
        except Exception:
            pass
        self.session.close()
