"""
IBO-TS Multi-Exchange Futures Public API Client
================================================
Concurrent, resilient market data fetching across all international exchanges in IBO-TS:
1. Bitunix
2. Binance (USD-M Futures)
3. Bybit (USDT Linear Perpetual)
4. BingX (Swap Futures)
5. Gate.io (USDT Futures)
6. HTX / Huobi (Linear Swap Futures)
7. Toobit (Futures)
8. LBank (Futures / Perpetual)
9. CoinEx (Futures / fallback)

Zero API keys required (free public endpoints).
Strictly excludes Iranian spot exchanges per system specification.
Concatenates symbols in sequential exchange order without deduplication
to maximize market opportunities and trade opening capacity.
"""

from __future__ import annotations

import os
import sys
import time
import logging
import threading
from typing import List, Optional, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed
import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

# Ensure models can be imported
current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

from models import Ticker, Candle

logger = logging.getLogger("MultiExchangeFuturesClient")

DEFAULT_TIMEOUT = 8
DEFAULT_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
    "Accept": "application/json",
}

# The ordered list of international exchanges in the 18-exchange architecture
INTERNATIONAL_EXCHANGES = [
    "bitunix",
    "binance",
    "bybit",
    "bingx",
    "gateio",
    "htx",
    "toobit",
    "lbank",
]


class MultiExchangeFuturesClient:
    """
    Unified, concurrent multi-exchange futures public API client.
    Fetches real-time tickers and multi-timeframe candles across all
    international exchanges without deduplication.
    """

    def __init__(
        self,
        request_delay: float = 0.0,
        timeout: int = DEFAULT_TIMEOUT,
        max_workers: Optional[int] = None,
    ):
        self.request_delay = request_delay
        self.timeout = timeout
        cpu_count = os.cpu_count() or 4
        self.max_workers = max_workers or min(64, max(16, cpu_count * 4))

        self.session = self._create_session()
        self.thread_pool = ThreadPoolExecutor(max_workers=self.max_workers)

        # Per-exchange throttling & cooldown tracker
        self._cooldowns: Dict[str, float] = {}
        self._consecutive_blocks: Dict[str, int] = {}
        self._throttle_locks: Dict[str, threading.Lock] = {
            ex: threading.Lock() for ex in INTERNATIONAL_EXCHANGES
        }
        self._next_request_at: Dict[str, float] = {
            ex: 0.0 for ex in INTERNATIONAL_EXCHANGES
        }
        self.min_intervals: Dict[str, float] = {
            "bitunix": float(os.environ.get("BITUNIX_MIN_INTERVAL", "0.08")),
            "binance": 0.02,
            "bybit": 0.03,
            "bingx": 0.03,
            "gateio": 0.03,
            "htx": 0.04,
            "toobit": 0.04,
            "lbank": 0.04,
        }

    def _create_session(self) -> requests.Session:
        session = requests.Session()
        session.headers.update(DEFAULT_HEADERS)
        retry_strategy = Retry(
            total=2,
            backoff_factor=0.3,
            backoff_max=5,
            status_forcelist=[500, 502, 503, 504],
            allowed_methods=["GET"],
            respect_retry_after_header=False,
        )
        adapter = HTTPAdapter(
            max_retries=retry_strategy,
            pool_connections=self.max_workers * 2,
            pool_maxsize=self.max_workers * 4,
        )
        session.mount("https://", adapter)
        session.mount("http://", adapter)
        return session

    def api_blocked(self, exchange: Optional[str] = None) -> bool:
        now = time.monotonic()
        if exchange:
            return now < self._cooldowns.get(exchange.lower(), 0.0)
        # If no exchange specified, blocked only if bitunix is blocked (backward compatibility)
        return now < self._cooldowns.get("bitunix", 0.0)

    def cooldown_remaining(self, exchange: Optional[str] = None) -> float:
        now = time.monotonic()
        ex = exchange.lower() if exchange else "bitunix"
        return max(0.0, self._cooldowns.get(ex, 0.0) - now)

    def _throttle(self, exchange: str) -> None:
        lock = self._throttle_locks.get(exchange)
        if not lock:
            return
        min_int = self.min_intervals.get(exchange, 0.05)
        with lock:
            now = time.monotonic()
            start_at = max(now, self._next_request_at.get(exchange, 0.0))
            self._next_request_at[exchange] = start_at + min_int
            delay = start_at - now
        if delay > 0:
            time.sleep(delay)

    def _register_block(self, exchange: str, status_code: int) -> None:
        now = time.monotonic()
        count = self._consecutive_blocks.get(exchange, 0) + 1
        self._consecutive_blocks[exchange] = count
        delay = float(min(30 * (2 ** min(count - 1, 4)), 300))
        self._cooldowns[exchange] = now + delay
        logger.warning(f"[{exchange}] API {status_code} — cooldown for {delay:.0f}s (probe #{count})")

    def _register_success(self, exchange: str) -> None:
        self._consecutive_blocks[exchange] = 0

    # -------------------------------------------------------------------------
    # TICKERS DISCOVERY: Concatenated across all exchanges without deduplication
    # -------------------------------------------------------------------------
    def get_futures_tickers(
        self,
        sort_by_volatility: bool = True,
        exchanges: Optional[List[str]] = None,
    ) -> List[Ticker]:
        """
        Fetches all futures tickers from all international exchanges in IBO-TS.
        Returns a single concatenated list:
        [Bitunix tickers...] + [Binance tickers...] + [Bybit tickers...] + ...
        Symbols are NOT deduplicated per user instruction.
        """
        target_exchanges = exchanges or INTERNATIONAL_EXCHANGES
        results_by_exchange: Dict[str, List[Ticker]] = {ex: [] for ex in target_exchanges}

        def _fetch_one(ex: str):
            try:
                if ex == "bitunix":
                    return ex, self._fetch_bitunix_tickers(sort_by_volatility)
                elif ex == "binance":
                    return ex, self._fetch_binance_tickers(sort_by_volatility)
                elif ex == "bybit":
                    return ex, self._fetch_bybit_tickers(sort_by_volatility)
                elif ex == "bingx":
                    return ex, self._fetch_bingx_tickers(sort_by_volatility)
                elif ex == "gateio":
                    return ex, self._fetch_gateio_tickers(sort_by_volatility)
                elif ex == "htx":
                    return ex, self._fetch_htx_tickers(sort_by_volatility)
                elif ex == "toobit":
                    return ex, self._fetch_toobit_tickers(sort_by_volatility)
                elif ex == "lbank":
                    return ex, self._fetch_lbank_tickers(sort_by_volatility)
            except Exception as e:
                logger.error(f"Error fetching tickers for {ex}: {e}")
            return ex, []

        futures = [self.thread_pool.submit(_fetch_one, ex) for ex in target_exchanges]
        for fut in as_completed(futures):
            try:
                ex, tickers = fut.result()
                results_by_exchange[ex] = tickers
            except Exception as e:
                logger.debug(f"Ticker thread exception: {e}")

        # Concatenate strictly in ordered sequence without deduplication:
        # A + B + C + D + E + F + G + H = Total Aggregated Master List
        total_list: List[Ticker] = []
        for ex in target_exchanges:
            tickers = results_by_exchange.get(ex, [])
            total_list.extend(tickers)

        return total_list

    # --- Individual Exchange Ticker Fetchers ---

    def _fetch_bitunix_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("bitunix"):
            return []
        try:
            self._throttle("bitunix")
            url = "https://fapi.bitunix.com/api/v1/futures/market/tickers"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("bitunix")
            if data.get("code") != 0 or not data.get("data"):
                return []
            out = []
            for item in data.get("data", []):
                sym = item.get("symbol", "")
                if not sym:
                    continue
                last_price = float(item.get("lastPrice", 0) or item.get("last", 0) or 0)
                open_price = float(item.get("open", 0) or 0)
                mark_price = float(item.get("markPrice", 0) or last_price)
                high_24h = float(item.get("high", 0) or 0)
                low_24h = float(item.get("low", 0) or 0)
                base_vol = float(item.get("baseVol", 0) or 0)
                quote_vol = float(item.get("quoteVol", 0) or 0)
                pct_change = ((last_price - open_price) / open_price * 100.0) if open_price > 0 else 0.0
                out.append(Ticker(
                    symbol=sym.upper(),
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=mark_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="bitunix",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except requests.exceptions.HTTPError as e:
            if e.response is not None and e.response.status_code in (403, 429):
                self._register_block("bitunix", e.response.status_code)
            return []
        except Exception:
            return []

    def _fetch_binance_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("binance"):
            return []
        try:
            self._throttle("binance")
            url = "https://fapi.binance.com/fapi/v1/ticker/24hr"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("binance")
            out = []
            for item in data:
                sym = item.get("symbol", "")
                if not sym:
                    continue
                last_price = float(item.get("lastPrice", 0) or 0)
                open_price = float(item.get("openPrice", 0) or 0)
                high_24h = float(item.get("highPrice", 0) or 0)
                low_24h = float(item.get("lowPrice", 0) or 0)
                base_vol = float(item.get("volume", 0) or 0)
                quote_vol = float(item.get("quoteVolume", 0) or 0)
                pct_change = float(item.get("priceChangePercent", 0) or 0)
                out.append(Ticker(
                    symbol=sym.upper(),
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=last_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="binance",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_bybit_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("bybit"):
            return []
        try:
            self._throttle("bybit")
            url = "https://api.bybit.com/v5/market/tickers?category=linear"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("bybit")
            items = data.get("result", {}).get("list", [])
            out = []
            for item in items:
                sym = item.get("symbol", "")
                if not sym:
                    continue
                last_price = float(item.get("lastPrice", 0) or 0)
                open_price = float(item.get("prevPrice24h", 0) or 0)
                mark_price = float(item.get("markPrice", 0) or last_price)
                high_24h = float(item.get("highPrice24h", 0) or 0)
                low_24h = float(item.get("lowPrice24h", 0) or 0)
                base_vol = float(item.get("volume24h", 0) or 0)
                quote_vol = float(item.get("turnover24h", 0) or 0)
                pct_change = float(item.get("price24hPcnt", 0) or 0) * 100.0
                out.append(Ticker(
                    symbol=sym.upper(),
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=mark_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="bybit",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_bingx_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("bingx"):
            return []
        try:
            self._throttle("bingx")
            url = "https://open-api.bingx.com/openApi/swap/v2/quote/ticker"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("bingx")
            items = data.get("data", [])
            out = []
            for item in items:
                raw_sym = item.get("symbol", "")
                if not raw_sym:
                    continue
                sym = raw_sym.replace("-", "").upper()
                last_price = float(item.get("lastPrice", 0) or 0)
                open_price = float(item.get("openPrice", 0) or 0)
                high_24h = float(item.get("highPrice", 0) or 0)
                low_24h = float(item.get("lowPrice", 0) or 0)
                base_vol = float(item.get("volume", 0) or 0)
                quote_vol = float(item.get("quoteVolume", 0) or 0)
                pct_change = float(item.get("priceChangePercent", 0) or 0)
                out.append(Ticker(
                    symbol=sym,
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=last_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="bingx",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_gateio_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("gateio"):
            return []
        try:
            self._throttle("gateio")
            url = "https://api.gateio.ws/api/v4/futures/usdt/tickers"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("gateio")
            out = []
            for item in data:
                raw_sym = item.get("contract", "")
                if not raw_sym:
                    continue
                sym = raw_sym.replace("_", "").upper()
                last_price = float(item.get("last", 0) or 0)
                pct_change = float(item.get("change_percentage", 0) or 0)
                open_price = (last_price / (1.0 + pct_change / 100.0)) if pct_change != -100 else last_price
                mark_price = float(item.get("mark_price", 0) or last_price)
                high_24h = float(item.get("high_24h", 0) or 0)
                low_24h = float(item.get("low_24h", 0) or 0)
                base_vol = float(item.get("volume_24h_base", 0) or 0)
                quote_vol = float(item.get("volume_24h_quote", 0) or 0)
                out.append(Ticker(
                    symbol=sym,
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=mark_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="gateio",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_htx_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("htx"):
            return []
        try:
            self._throttle("htx")
            url = "https://api.hbdm.com/linear-swap-ex/market/detail/batch_merged"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("htx")
            items = data.get("ticks", [])
            out = []
            for item in items:
                raw_sym = item.get("contract_code", "")
                if not raw_sym:
                    continue
                sym = raw_sym.replace("-", "").upper()
                last_price = float(item.get("close", 0) or 0)
                open_price = float(item.get("open", 0) or 0)
                high_24h = float(item.get("high", 0) or 0)
                low_24h = float(item.get("low", 0) or 0)
                base_vol = float(item.get("vol", 0) or 0)
                quote_vol = float(item.get("trade_turnover", 0) or 0)
                pct_change = ((last_price - open_price) / open_price * 100.0) if open_price > 0 else 0.0
                out.append(Ticker(
                    symbol=sym,
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=last_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="htx",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_toobit_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("toobit"):
            return []
        try:
            self._throttle("toobit")
            url = "https://api.toobit.com/quote/v1/ticker/24hr"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("toobit")
            out = []
            for item in data:
                sym = item.get("s", "")
                if not sym or not sym.endswith("USDT"):
                    continue
                last_price = float(item.get("c", 0) or 0)
                open_price = float(item.get("o", 0) or 0)
                high_24h = float(item.get("h", 0) or 0)
                low_24h = float(item.get("l", 0) or 0)
                base_vol = float(item.get("v", 0) or 0)
                quote_vol = float(item.get("qv", 0) or 0)
                pct_change = float(item.get("pcp", 0) or 0) * 100.0
                out.append(Ticker(
                    symbol=sym.upper(),
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=last_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="toobit",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    def _fetch_lbank_tickers(self, sort_by_volatility: bool) -> List[Ticker]:
        if self.api_blocked("lbank"):
            return []
        try:
            self._throttle("lbank")
            url = "https://api.lbank.info/v2/ticker/24hr.do?symbol=all"
            resp = self.session.get(url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()
            self._register_success("lbank")
            items = data.get("data", [])
            out = []
            for item in items:
                raw_sym = item.get("symbol", "")
                if not raw_sym or not raw_sym.endswith("_usdt"):
                    continue
                sym = raw_sym.replace("_", "").upper()
                t = item.get("ticker", {})
                last_price = float(t.get("latest", 0) or 0)
                if last_price <= 0:
                    continue
                pct_change = float(t.get("change", 0) or 0)
                open_price = (last_price / (1.0 + pct_change / 100.0)) if pct_change != -100 else last_price
                high_24h = float(t.get("high", 0) or 0)
                low_24h = float(t.get("low", 0) or 0)
                base_vol = float(t.get("vol", 0) or 0)
                quote_vol = float(t.get("turnover", 0) or 0)
                out.append(Ticker(
                    symbol=sym,
                    last_price=last_price,
                    open_price=open_price,
                    mark_price=last_price,
                    high_24h=high_24h,
                    low_24h=low_24h,
                    base_volume=base_vol,
                    quote_volume=quote_vol,
                    pct_change_24h=pct_change,
                    abs_pct_change=abs(pct_change),
                    exchange="lbank",
                ))
            if sort_by_volatility:
                out.sort(key=lambda x: x.abs_pct_change, reverse=True)
            return out
        except Exception:
            return []

    # -------------------------------------------------------------------------
    # KLINES (CANDLESTICKS) FETCHING: Routed by originating exchange
    # -------------------------------------------------------------------------
    def get_klines(
        self,
        symbol: str,
        interval: str,
        limit: int = 35,
        exchange: str = "bitunix",
        *args,
        **kwargs,
    ) -> List[Candle]:
        """
        Fetch historical candlestick data for a given symbol, timeframe, and exchange.
        Always returns chronologically sorted Candle objects (oldest at index 0, newest at -1).
        """
        ex = exchange.lower()
        clean_sym = symbol.replace("/", "").replace("-", "").replace("_", "").upper()
        try:
            if ex == "bitunix":
                return self._get_bitunix_klines(clean_sym, interval, limit)
            elif ex == "binance":
                return self._get_binance_klines(clean_sym, interval, limit)
            elif ex == "bybit":
                return self._get_bybit_klines(clean_sym, interval, limit)
            elif ex == "bingx":
                return self._get_bingx_klines(clean_sym, interval, limit)
            elif ex == "gateio":
                return self._get_gateio_klines(clean_sym, interval, limit)
            elif ex == "htx":
                return self._get_htx_klines(clean_sym, interval, limit)
            elif ex == "toobit":
                return self._get_toobit_klines(clean_sym, interval, limit)
            elif ex == "lbank":
                return self._get_lbank_klines(clean_sym, interval, limit)
            else:
                return self._get_bitunix_klines(clean_sym, interval, limit)
        except Exception as e:
            logger.debug(f"Failed to fetch klines for {symbol} ({interval}) on {ex}: {e}")
            return []

    def _get_bitunix_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("bitunix")
        url = "https://fapi.bitunix.com/api/v1/futures/market/kline"
        resp = self.session.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        self._register_success("bitunix")
        raw = data.get("data", [])
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k.get("time", 0)),
                    open=float(k.get("open", 0)),
                    high=float(k.get("high", 0)),
                    low=float(k.get("low", 0)),
                    close=float(k.get("close", 0)),
                    base_volume=float(k.get("baseVol", 0) or 0),
                    quote_volume=float(k.get("quoteVol", 0) or 0),
                ))
            except (ValueError, TypeError):
                continue
        candles.reverse()
        return candles

    def _get_binance_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("binance")
        url = "https://fapi.binance.com/fapi/v1/klines"
        resp = self.session.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        raw = resp.json()
        self._register_success("binance")
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k[0]),
                    open=float(k[1]),
                    high=float(k[2]),
                    low=float(k[3]),
                    close=float(k[4]),
                    base_volume=float(k[5] or 0),
                    quote_volume=float(k[7] or 0),
                ))
            except (ValueError, TypeError, IndexError):
                continue
        return candles

    def _get_bybit_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("bybit")
        by_tf = {
            "1m": "1", "3m": "3", "5m": "5", "15m": "15", "30m": "30",
            "1h": "60", "2h": "120", "4h": "240", "6h": "360", "8h": "480",
            "12h": "720", "1d": "D"
        }.get(interval, "15")
        url = "https://api.bybit.com/v5/market/kline"
        resp = self.session.get(url, params={"category": "linear", "symbol": symbol, "interval": by_tf, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        self._register_success("bybit")
        raw = data.get("result", {}).get("list", [])
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k[0]),
                    open=float(k[1]),
                    high=float(k[2]),
                    low=float(k[3]),
                    close=float(k[4]),
                    base_volume=float(k[5] or 0),
                    quote_volume=float(k[6] or 0),
                ))
            except (ValueError, TypeError, IndexError):
                continue
        candles.reverse()
        return candles

    def _get_bingx_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("bingx")
        bsym = symbol if "-" in symbol else (symbol[:-4] + "-USDT" if symbol.endswith("USDT") else symbol)
        url = "https://open-api.bingx.com/openApi/swap/v3/quote/klines"
        resp = self.session.get(url, params={"symbol": bsym, "interval": interval, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        self._register_success("bingx")
        raw = data.get("data", [])
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k.get("time", 0)),
                    open=float(k.get("open", 0)),
                    high=float(k.get("high", 0)),
                    low=float(k.get("low", 0)),
                    close=float(k.get("close", 0)),
                    base_volume=float(k.get("volume", 0) or 0),
                    quote_volume=0.0,
                ))
            except (ValueError, TypeError):
                continue
        return candles

    def _get_gateio_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("gateio")
        gsym = symbol if "_" in symbol else (symbol[:-4] + "_USDT" if symbol.endswith("USDT") else symbol)
        url = "https://api.gateio.ws/api/v4/futures/usdt/candlesticks"
        resp = self.session.get(url, params={"contract": gsym, "interval": interval, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        raw = resp.json()
        self._register_success("gateio")
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k.get("t", 0)) * 1000,
                    open=float(k.get("o", 0)),
                    high=float(k.get("h", 0)),
                    low=float(k.get("l", 0)),
                    close=float(k.get("c", 0)),
                    base_volume=float(k.get("v", 0) or 0),
                    quote_volume=float(k.get("sum", 0) or 0),
                ))
            except (ValueError, TypeError):
                continue
        return candles

    def _get_htx_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("htx")
        hsym = symbol if "-" in symbol else (symbol[:-4] + "-USDT" if symbol.endswith("USDT") else symbol)
        htf = {
            "1m": "1min", "3m": "5min", "5m": "5min", "15m": "15min", "30m": "30min",
            "1h": "60min", "2h": "60min", "4h": "4hour", "6h": "4hour", "8h": "4hour",
            "12h": "4hour", "1d": "1day"
        }.get(interval, "15min")
        url = "https://api.hbdm.com/linear-swap-ex/market/history/kline"
        resp = self.session.get(url, params={"contract_code": hsym, "period": htf, "size": limit}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        self._register_success("htx")
        raw = data.get("data", [])
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k.get("id", 0)) * 1000,
                    open=float(k.get("open", 0)),
                    high=float(k.get("high", 0)),
                    low=float(k.get("low", 0)),
                    close=float(k.get("close", 0)),
                    base_volume=float(k.get("vol", 0) or 0),
                    quote_volume=float(k.get("trade_turnover", 0) or 0),
                ))
            except (ValueError, TypeError):
                continue
        candles.reverse()
        return candles

    def _get_toobit_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("toobit")
        url = "https://api.toobit.com/quote/v1/klines"
        resp = self.session.get(url, params={"symbol": symbol, "interval": interval, "limit": limit}, timeout=self.timeout)
        resp.raise_for_status()
        raw = resp.json()
        self._register_success("toobit")
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k[0]),
                    open=float(k[1]),
                    high=float(k[2]),
                    low=float(k[3]),
                    close=float(k[4]),
                    base_volume=float(k[5] or 0),
                    quote_volume=float(k[7] or 0),
                ))
            except (ValueError, TypeError, IndexError):
                continue
        return candles

    def _get_lbank_klines(self, symbol: str, interval: str, limit: int) -> List[Candle]:
        self._throttle("lbank")
        lsym = (symbol[:-4] + "_usdt" if symbol.endswith("USDT") else symbol).lower()
        ltf = {
            "1m": "minute1", "3m": "minute5", "5m": "minute5", "15m": "minute15", "30m": "minute30",
            "1h": "hour1", "2h": "hour2", "4h": "hour4", "6h": "hour4", "8h": "hour8",
            "12h": "hour8", "1d": "day1"
        }.get(interval, "minute15")
        sec_per_tf = {
            "1m": 60, "3m": 180, "5m": 300, "15m": 900, "30m": 1800,
            "1h": 3600, "2h": 7200, "4h": 14400, "6h": 21600, "8h": 28800,
            "12h": 43200, "1d": 86400
        }.get(interval, 900)
        start_time = int(time.time()) - (limit * sec_per_tf)
        url = "https://api.lbank.info/v2/kline.do"
        resp = self.session.get(url, params={"symbol": lsym, "size": limit, "type": ltf, "time": start_time}, timeout=self.timeout)
        resp.raise_for_status()
        data = resp.json()
        self._register_success("lbank")
        raw = data.get("data", [])
        candles = []
        for k in raw:
            try:
                candles.append(Candle(
                    timestamp=int(k[0]) * 1000,
                    open=float(k[1]),
                    high=float(k[2]),
                    low=float(k[3]),
                    close=float(k[4]),
                    base_volume=float(k[5] or 0),
                    quote_volume=0.0,
                ))
            except (ValueError, TypeError, IndexError):
                continue
        return candles

    # -------------------------------------------------------------------------
    # MULTI-TIMEFRAME CONCURRENT KLINE FETCHING
    # -------------------------------------------------------------------------
    def get_klines_multi_tf_concurrent(
        self,
        symbol: str,
        intervals: List[str],
        limit: int = 35,
        exchange: str = "bitunix",
    ) -> Dict[str, List[Candle]]:
        """
        Fetch multiple timeframes for a single symbol concurrently in parallel
        from the specified originating exchange.
        """
        results: Dict[str, List[Candle]] = {}
        futures = {
            self.thread_pool.submit(self.get_klines, symbol, tf, limit, exchange): tf
            for tf in intervals
        }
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

    def close(self):
        try:
            self.thread_pool.shutdown(wait=False)
        except Exception:
            pass
        self.session.close()
