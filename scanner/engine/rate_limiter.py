"""
Token-bucket + sliding-window rate limiter for multi-exchange scanner.
Keeps every exchange under its free public API quota.
Bitunix baseline: ~1200 req/min (futures public). 3% of that = ~36 req/min = 0.6 req/sec.
Other exchanges scaled by their documented free tier.
"""

from __future__ import annotations

import time
import threading
from typing import Dict, Optional


class RateLimiter:
    """
    Simple token bucket per exchange.
    capacity: max tokens (burst)
    refill_rate: tokens per second
    """

    def __init__(self, capacity: float, refill_rate_per_sec: float):
        self.capacity = float(capacity)
        self.refill_rate = float(refill_rate_per_sec)
        self._tokens = float(capacity)
        self._last = time.monotonic()
        self._lock = threading.Lock()

    def acquire(self, tokens: float = 1.0, block: bool = True) -> bool:
        """Consume `tokens`. If block=True, sleep until available. Returns False if blocked=False and insufficient."""
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last
            self._last = now
            self._tokens = min(self.capacity, self._tokens + elapsed * self.refill_rate)

            if self._tokens >= tokens:
                self._tokens -= tokens
                return True

            if not block:
                return False

            need = tokens - self._tokens
            sleep_for = need / self.refill_rate
            # Sleep outside lock to avoid stalling other exchanges
        time.sleep(sleep_for)
        with self._lock:
            self._tokens = max(0.0, self._tokens - tokens)
            return True

    def available(self) -> float:
        with self._lock:
            now = time.monotonic()
            elapsed = now - self._last
            return min(self.capacity, self._tokens + elapsed * self.refill_rate)


class MultiExchangeRateLimiter:
    """
    Holds one RateLimiter per exchange_id.
    Pre-configured free-tier quotas (conservative estimates).
    """

    # req/min free tier (public endpoints). 3% safety margin applied below.
    _DEFAULT_REQ_PER_MIN = {
        "bitunix": 1200,      # futures public
        "coinex": 600,        # spot/futures public
        "lbank": 600,         # spot/futures public
        "bingx": 300,         # swap public
        "toobit": 300,        # spot public
        "bitget": 600,        # spot/futures public
        "kucoin": 900,        # spot/futures public
        "mexc": 1200,         # spot public
        "okx": 600,           # public instruments
        "bybit": 600,         # spot/linear public
        "binance": 1200,      # spot public (IP weight)
        "gateio": 600,        # spot public
    }

    def __init__(self, percent_of_max: float = 3.0):
        """
        percent_of_max: e.g. 3.0 means each exchange limited to 3% of its free quota.
        """
        self.limiters: Dict[str, RateLimiter] = {}
        for ex, rpm in self._DEFAULT_REQ_PER_MIN.items():
            safe_rpm = max(1.0, rpm * (percent_of_max / 100.0))
            rps = safe_rpm / 60.0
            # capacity = small burst, refill = rps
            self.limiters[ex] = RateLimiter(capacity=max(2.0, rps * 2.0), refill_rate_per_sec=rps)

    def acquire(self, exchange_id: str, tokens: float = 1.0, block: bool = True) -> bool:
        ex = exchange_id.lower().strip()
        lim = self.limiters.get(ex)
        if lim is None:
            # Unknown exchange: conservative 1 req/sec
            lim = RateLimiter(capacity=2.0, refill_rate_per_sec=1.0)
            self.limiters[ex] = lim
        return lim.acquire(tokens=tokens, block=block)

    def available(self, exchange_id: str) -> float:
        ex = exchange_id.lower().strip()
        lim = self.limiters.get(ex)
        if lim is None:
            return 1.0
        return lim.available()

    def summary(self) -> Dict[str, Dict[str, float]]:
        return {
            ex: {"available": lim.available(), "capacity": lim.capacity, "refill_rps": lim.refill_rate}
            for ex, lim in self.limiters.items()
        }