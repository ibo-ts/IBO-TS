"""
Bollinger Bands Asymmetric Tip Strategy (User Custom Strategy)
================================================================

Exact algorithmic implementation based on the user's chart strategy:

Logic:
------
1. Calculates standard Bollinger Bands (Default: Period=20, StdDev=2.0).
2. Analyzes the tip of the bands at the latest candle (candle t vs candle t-1):
   - Slope_UB = (UB[t] - UB[t-1]) / Price * 100 (%)
   - Slope_LB = (LB[t] - LB[t-1]) / Price * 100 (%)

Conditions:
-----------
🟢 BUY / LONG:
   - Lower Band (LB) is Flat / Horizontal: |Slope_LB| <= flat_tolerance_pct
   - Upper Band (UB) curls / breaks inward (downward): Slope_UB <= -inward_min_slope_pct
   - Meaning: Lower band continues horizontally unaffected, while Upper band's tip bends down into the channel.

🔴 SELL / SHORT:
   - Upper Band (UB) is Flat / Horizontal: |Slope_UB| <= flat_tolerance_pct
   - Lower Band (LB) curls / breaks inward (upward): Slope_LB >= +inward_min_slope_pct
   - Meaning: Upper band continues horizontally unaffected, while Lower band's tip bends up into the channel.
"""

from typing import List, Optional, Dict, Any
import numpy as np

from models import Candle, Signal, SignalDirection
from engine.base_strategy import BaseStrategy, register_strategy


@register_strategy("bollinger_tip_strategy")
@register_strategy("user_strategy")
class BollingerTipStrategy(BaseStrategy):
    """
    High-precision strategy based on asymmetric Bollinger Band tip curvature
    where one band is strictly flat/horizontal and the opposing band curls inward.
    """

    def __init__(self, parameters: Optional[Dict[str, Any]] = None):
        default_params = {
            "period": 20,
            "std_dev": 2.0,
            "flat_tolerance_pct": 0.045,      # Max slope % to consider a band flat/horizontal
            "inward_min_slope_pct": 0.075,     # Min slope % to consider a band bending inward
            "require_curvature_inflection": False  # If True, checks if the band was expanding/flat before bending
        }
        if parameters:
            default_params.update(parameters)
            
        super().__init__(
            name="Bollinger Tip Inward Break Strategy",
            description="Detects asymmetric flat vs inward curled Bollinger Band tips at the latest candle",
            parameters=default_params
        )

    def analyze(self, symbol: str, timeframe: str, candles: List[Candle]) -> Optional[Signal]:
        """
        Analyze the tip of the Bollinger Bands on the latest candle.
        """
        period = self.parameters["period"]
        std_dev = self.parameters["std_dev"]
        flat_tol = self.parameters["flat_tolerance_pct"]
        inward_min = self.parameters["inward_min_slope_pct"]
        require_inflection = self.parameters["require_curvature_inflection"]

        min_candles = period + 5
        if len(candles) < min_candles:
            return None

        series = self.get_series(candles)
        close = series["close"]
        price = close[-1]

        if price <= 0:
            return None

        # 1. Calculate Bollinger Bands
        ub, mb, lb = self.bollinger(close, period=period, std=std_dev)

        if np.isnan(ub[-1]) or np.isnan(lb[-1]) or np.isnan(ub[-2]) or np.isnan(lb[-2]):
            return None

        # 2. Calculate Normalized Slope % at the tip (candle -1 vs candle -2)
        ub_slope_now = ((ub[-1] - ub[-2]) / price) * 100.0
        lb_slope_now = ((lb[-1] - lb[-2]) / price) * 100.0

        # Optional: Previous candle slope for inflection verification
        ub_slope_prev = ((ub[-2] - ub[-3]) / price) * 100.0 if len(ub) >= 3 else 0.0
        lb_slope_prev = ((lb[-2] - lb[-3]) / price) * 100.0 if len(lb) >= 3 else 0.0

        # 3. Check Flatness of each band
        lb_is_flat = abs(lb_slope_now) <= flat_tol
        ub_is_flat = abs(ub_slope_now) <= flat_tol

        # 4. Check Inward Bending
        # Upper band bends inward (downwards towards center): slope is negative
        ub_inward_bend = (ub_slope_now <= -inward_min)
        if require_inflection:
            ub_inward_bend = ub_inward_bend and (ub_slope_prev >= -flat_tol)

        # Lower band bends inward (upwards towards center): slope is positive
        lb_inward_bend = (lb_slope_now >= inward_min)
        if require_inflection:
            lb_inward_bend = lb_inward_bend and (lb_slope_prev <= flat_tol)

        # -------------------------------------------------------------
        # 🟢 BUY CONDITION: Lower Band is FLAT & Upper Band curls INWARD
        # -------------------------------------------------------------
        if lb_is_flat and ub_inward_bend:
            confidence = min(1.0, 0.70 + (abs(ub_slope_now) / inward_min) * 0.15)
            reason = (
                f"LB Flat (Slope: {lb_slope_now:+.4f}%) | "
                f"UB Curled Inward (Slope: {ub_slope_now:+.4f}%)"
            )
            return Signal(
                symbol=symbol,
                direction=SignalDirection.BUY,
                timeframe=timeframe,
                price=price,
                strategy_name=self.name,
                reason=reason,
                indicators={
                    "ub": float(ub[-1]),
                    "mb": float(mb[-1]),
                    "lb": float(lb[-1]),
                    "ub_slope_pct": float(ub_slope_now),
                    "lb_slope_pct": float(lb_slope_now)
                },
                confidence=confidence
            )

        # -------------------------------------------------------------
        # 🔴 SELL CONDITION: Upper Band is FLAT & Lower Band curls INWARD
        # -------------------------------------------------------------
        if ub_is_flat and lb_inward_bend:
            confidence = min(1.0, 0.70 + (abs(lb_slope_now) / inward_min) * 0.15)
            reason = (
                f"UB Flat (Slope: {ub_slope_now:+.4f}%) | "
                f"LB Curled Inward (Slope: {lb_slope_now:+.4f}%)"
            )
            return Signal(
                symbol=symbol,
                direction=SignalDirection.SELL,
                timeframe=timeframe,
                price=price,
                strategy_name=self.name,
                reason=reason,
                indicators={
                    "ub": float(ub[-1]),
                    "mb": float(mb[-1]),
                    "lb": float(lb[-1]),
                    "ub_slope_pct": float(ub_slope_now),
                    "lb_slope_pct": float(lb_slope_now)
                },
                confidence=confidence
            )

        return None
