"""
Bitunix Futures Scanner - Data Models
"""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Dict, Any, Optional
import time


class SignalDirection(str, Enum):
    BUY = "BUY"       # LONG
    SELL = "SELL"     # SHORT
    NEUTRAL = "NONE"  # No signal


@dataclass
class Candle:
    timestamp: int      # Milliseconds epoch
    open: float
    high: float
    low: float
    close: float
    base_volume: float
    quote_volume: float

    @property
    def is_bullish(self) -> bool:
        return self.close >= self.open

    @property
    def is_bearish(self) -> bool:
        return self.close < self.open

    @property
    def body_size(self) -> float:
        return abs(self.close - self.open)

    @property
    def total_range(self) -> float:
        return self.high - self.low


@dataclass
class Ticker:
    symbol: str
    last_price: float
    open_price: float
    mark_price: float
    high_24h: float
    low_24h: float
    base_volume: float
    quote_volume: float
    pct_change_24h: float
    abs_pct_change: float
    exchange: str = "bitunix"

    @property
    def is_positive(self) -> bool:
        return self.pct_change_24h >= 0


@dataclass
class Signal:
    symbol: str
    direction: SignalDirection
    timeframe: str
    price: float
    timestamp: float = field(default_factory=time.time)
    strategy_name: str = "Strategy"
    reason: str = ""
    indicators: Dict[str, Any] = field(default_factory=dict)
    extra_info: Dict[str, Any] = field(default_factory=dict)
    confidence: float = 1.0


@dataclass
class MultiTimeframeSignal:
    symbol: str
    current_price: float
    pct_change_24h: float
    signals: List[Signal] = field(default_factory=list)
    timestamp: float = field(default_factory=time.time)

    @property
    def buy_timeframes(self) -> List[str]:
        return [s.timeframe for s in self.signals if s.direction == SignalDirection.BUY]

    @property
    def sell_timeframes(self) -> List[str]:
        return [s.timeframe for s in self.signals if s.direction == SignalDirection.SELL]

    @property
    def has_signal(self) -> bool:
        return len(self.signals) > 0

    @property
    def primary_direction(self) -> SignalDirection:
        buys = len(self.buy_timeframes)
        sells = len(self.sell_timeframes)
        if buys > sells:
            return SignalDirection.BUY
        elif sells > buys:
            return SignalDirection.SELL
        elif buys > 0:
            return SignalDirection.BUY
        return SignalDirection.NEUTRAL
