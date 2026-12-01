"""
Base Strategy Interface and Strategy Registry
Provides a modular and standardized foundation for any trading strategy.
"""

from abc import ABC, abstractmethod
from typing import List, Dict, Any, Optional, Type
import numpy as np

from models import Candle, Signal, SignalDirection, MultiTimeframeSignal
from engine.indicators import (
    extract_series,
    calculate_sma,
    calculate_ema,
    calculate_rsi,
    calculate_macd,
    calculate_bollinger_bands,
    calculate_atr
)


class BaseStrategy(ABC):
    """
    Abstract Base Class for all trading strategies.
    To create a new strategy, subclass BaseStrategy and implement the `analyze` method.
    """

    def __init__(self, name: str, description: str = "", parameters: Optional[Dict[str, Any]] = None):
        self.name = name
        self.description = description
        self.parameters = parameters or {}

    @abstractmethod
    def analyze(self, symbol: str, timeframe: str, candles: List[Candle]) -> Optional[Signal]:
        """
        Analyze candlestick data for a given symbol and timeframe.
        
        Args:
            symbol: e.g. "BTCUSDT"
            timeframe: e.g. "5m", "15m", "1h"
            candles: List of historical Candle objects sorted from oldest (0) to newest (-1)
            
        Returns:
            Signal object if a signal condition is met, else None.
        """
        pass

    def evaluate_multi_timeframe(
        self,
        symbol: str,
        current_price: float,
        pct_change_24h: float,
        timeframe_candles_map: Dict[str, List[Candle]]
    ) -> MultiTimeframeSignal:
        """
        Evaluates the strategy across multiple timeframes for a symbol independently.
        Aggregates all triggering signals into a MultiTimeframeSignal.
        """
        mtf_signal = MultiTimeframeSignal(
            symbol=symbol,
            current_price=current_price,
            pct_change_24h=pct_change_24h,
            signals=[]
        )
        
        for tf, candles in timeframe_candles_map.items():
            if not candles or len(candles) < 10:
                continue
            sig = self.analyze(symbol=symbol, timeframe=tf, candles=candles)
            if sig and sig.direction != SignalDirection.NEUTRAL:
                mtf_signal.signals.append(sig)
                
        return mtf_signal

    # Built-in Indicator Helpers for Convenience
    @staticmethod
    def get_series(candles: List[Candle]) -> Dict[str, np.ndarray]:
        return extract_series(candles)

    @staticmethod
    def rsi(close: np.ndarray, period: int = 14) -> np.ndarray:
        return calculate_rsi(close, period)

    @staticmethod
    def ema(data: np.ndarray, period: int) -> np.ndarray:
        return calculate_ema(data, period)

    @staticmethod
    def sma(data: np.ndarray, period: int) -> np.ndarray:
        return calculate_sma(data, period)

    @staticmethod
    def macd(close: np.ndarray, fast: int = 12, slow: int = 26, signal: int = 9):
        return calculate_macd(close, fast, slow, signal)

    @staticmethod
    def bollinger(close: np.ndarray, period: int = 20, std: float = 2.0):
        return calculate_bollinger_bands(close, period, std)

    @staticmethod
    def atr(high: np.ndarray, low: np.ndarray, close: np.ndarray, period: int = 14) -> np.ndarray:
        return calculate_atr(high, low, close, period)


# Strategy Registry for dynamic strategy loading and switching
STRATEGY_REGISTRY: Dict[str, Type[BaseStrategy]] = {}


def register_strategy(name: str):
    """Decorator to register a strategy class in the registry."""
    def decorator(cls: Type[BaseStrategy]):
        STRATEGY_REGISTRY[name] = cls
        return cls
    return decorator


def get_registered_strategy(name: str, **kwargs) -> Optional[BaseStrategy]:
    """Instantiate a strategy by name from registry."""
    cls = STRATEGY_REGISTRY.get(name)
    if cls:
        return cls(**kwargs)
    return None
