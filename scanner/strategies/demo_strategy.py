"""
Demo Strategy for Testing the Scanner Architecture
Implements a clean EMA Trend Crossover + RSI Momentum filter.
"""

from typing import List, Optional, Dict, Any
import numpy as np
from models import Candle, Signal, SignalDirection
from engine.base_strategy import BaseStrategy, register_strategy


@register_strategy("demo_trend_breakout")
class DemoTrendBreakoutStrategy(BaseStrategy):
    """
    Demo Trend & Momentum Breakout Strategy.
    Used to verify and demonstrate live scanning, multi-timeframe evaluation,
    and signal box rendering across Bitunix futures markets.
    """

    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        default_params = {
            "fast_ema": 9,
            "slow_ema": 21,
            "rsi_period": 14,
            "rsi_buy_min": 52.0,
            "rsi_sell_max": 48.0,
        }
        if parameters:
            default_params.update(parameters)
        super().__init__(
            name="Demo Trend Breakout",
            description="EMA 9/21 cross with RSI Momentum filter",
            parameters=default_params
        )

    def analyze(self, symbol: str, timeframe: str, candles: List[Candle]) -> Optional[Signal]:
        """
        Analyze candlestick data.
        """
        min_required = max(self.parameters["slow_ema"], self.parameters["rsi_period"]) + 10
        if len(candles) < min_required:
            return None

        series = self.get_series(candles)
        close = series["close"]
        current_price = close[-1]

        # Indicators
        fast_ema = self.ema(close, self.parameters["fast_ema"])
        slow_ema = self.ema(close, self.parameters["slow_ema"])
        rsi = self.rsi(close, self.parameters["rsi_period"])

        if np.isnan(fast_ema[-1]) or np.isnan(slow_ema[-1]) or np.isnan(rsi[-1]):
            return None

        curr_fast, prev_fast = fast_ema[-1], fast_ema[-2]
        curr_slow, prev_slow = slow_ema[-1], slow_ema[-2]
        curr_rsi = rsi[-1]

        # Long / BUY Condition: Fast EMA crosses or is above Slow EMA and RSI is bullish
        is_bullish_cross = (prev_fast <= prev_slow and curr_fast > curr_slow) or (curr_fast > curr_slow and curr_rsi > self.parameters["rsi_buy_min"] and close[-1] > close[-2])
        
        # Short / SELL Condition: Fast EMA crosses or is below Slow EMA and RSI is bearish
        is_bearish_cross = (prev_fast >= prev_slow and curr_fast < curr_slow) or (curr_fast < curr_slow and curr_rsi < self.parameters["rsi_sell_max"] and close[-1] < close[-2])

        if is_bullish_cross and curr_rsi >= self.parameters["rsi_buy_min"]:
            return Signal(
                symbol=symbol,
                direction=SignalDirection.BUY,
                timeframe=timeframe,
                price=current_price,
                strategy_name=self.name,
                reason=f"Fast EMA({curr_fast:.4f}) > Slow EMA({curr_slow:.4f}) | RSI: {curr_rsi:.1f}",
                indicators={"ema_fast": curr_fast, "ema_slow": curr_slow, "rsi": curr_rsi},
                confidence=0.85
            )
        elif is_bearish_cross and curr_rsi <= self.parameters["rsi_sell_max"]:
            return Signal(
                symbol=symbol,
                direction=SignalDirection.SELL,
                timeframe=timeframe,
                price=current_price,
                strategy_name=self.name,
                reason=f"Fast EMA({curr_fast:.4f}) < Slow EMA({curr_slow:.4f}) | RSI: {curr_rsi:.1f}",
                indicators={"ema_fast": curr_fast, "ema_slow": curr_slow, "rsi": curr_rsi},
                confidence=0.85
            )

        return None
