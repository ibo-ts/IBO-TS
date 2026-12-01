"""
Scalping vs Swing Trading Strategy (Fast/Slow MA + RSI Momentum + ATR)
======================================================================
Based on the high-performance '( ͡° ʖ̯ ͡°) Scalping vs Swing Trading' study.
Generates buy/sell signals on smoothed MA crossovers and RSI momentum filters.
"""

from typing import List, Optional, Dict, Any
import numpy as np

from models import Candle, Signal, SignalDirection
from engine.base_strategy import BaseStrategy, register_strategy
from engine.indicators import extract_series, calculate_scalp_vs_swing


@register_strategy("scalp_swing_strategy")
class ScalpSwingStrategy(BaseStrategy):
    """
    Scalping vs Swing Trading strategy with Smoothed Moving Averages and RSI Momentum.
    """

    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        default_params = {
            "smooth": 2,
            "fast_period": 9,
            "slow_period": 21,
            "rsi_period": 7,
            "atr_period": 14,
            "sl_atr_mult": 1.5,
            "tp_atr_mult": 2.5,
            "rsi_buy_max": 75.0,
            "rsi_sell_min": 25.0
        }
        if parameters:
            default_params.update(parameters)

        super().__init__(
            name="Scalping vs Swing Trading Strategy",
            description="Smoothed Fast/Slow MA crossover with RSI momentum boundaries and ATR levels",
            parameters=default_params
        )

    def analyze(self, symbol: str, timeframe: str, candles: List[Candle]) -> Optional[Signal]:
        if not candles or len(candles) < 25:
            return None

        series = extract_series(candles)
        close = series["close"]
        high = series["high"]
        low = series["low"]

        res = calculate_scalp_vs_swing(
            close=close,
            high=high,
            low=low,
            smooth=self.parameters["smooth"],
            fast_period=self.parameters["fast_period"],
            slow_period=self.parameters["slow_period"],
            rsi_period=self.parameters["rsi_period"],
            atr_period=self.parameters["atr_period"],
            sl_atr_mult=self.parameters["sl_atr_mult"],
            tp_atr_mult=self.parameters["tp_atr_mult"],
            rsi_buy_max=self.parameters["rsi_buy_max"],
            rsi_sell_min=self.parameters["rsi_sell_min"]
        )

        sig_val = res.get("signal", 0)
        if sig_val == 0:
            return None

        direction = SignalDirection.BUY if sig_val == 1 else SignalDirection.SELL
        price = float(close[-1])
        atr_val = res.get("atr_val", price * 0.005)

        if direction == SignalDirection.BUY:
            sl = price - (self.parameters["sl_atr_mult"] * atr_val)
            tp = price + (self.parameters["tp_atr_mult"] * atr_val)
        else:
            sl = price + (self.parameters["sl_atr_mult"] * atr_val)
            tp = price - (self.parameters["tp_atr_mult"] * atr_val)

        confidence = 0.80 if res.get("is_crossover") or res.get("is_crossunder") else 0.70

        return Signal(
            symbol=symbol,
            direction=direction,
            timeframe=timeframe,
            price=price,
            confidence=confidence,
            reason=f"Scalp-Swing {direction.value} | Fast: {res['fast_val']} Slow: {res['slow_val']} RSI: {res['rsi_val']}",
            strategy_name=self.name,
            indicators={
                "fast_ma": res["fast_val"],
                "slow_ma": res["slow_val"],
                "rsi": res["rsi_val"],
                "atr": res["atr_val"],
                "trend": res["trend"],
                "suggested_sl": round(sl, 6),
                "suggested_tp": round(tp, 6),
            }
        )
