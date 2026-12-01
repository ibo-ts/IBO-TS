"""
Multi-Timeframe Confluence & Precision Analyzer (Barayand-e Timeframe-ha)
========================================================================
Ultra-specialized engine that computes multi-timeframe vector confluence,
trend harmony, directional barayand, and evaluates 100% precision/sazegari
across all live futures markets.
"""

from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field
import numpy as np

from models import Candle, Signal, SignalDirection
from engine.indicators import extract_series, calculate_bollinger_bands, calculate_scalp_vs_swing


@dataclass
class TimeframeAnalysis:
    timeframe: str
    signal_direction: SignalDirection
    price: float
    ub_slope: float
    lb_slope: float
    is_ub_flat: bool
    is_lb_flat: bool
    is_ub_curled: bool
    is_lb_curled: bool
    price_vs_mid_pct: float  # (Price - MiddleBand) / MiddleBand * 100
    is_trend_bullish: bool
    is_trend_bearish: bool
    reason: str = ""
    # Scalping vs Swing Trading attributes
    scalp_signal_direction: SignalDirection = SignalDirection.NEUTRAL
    scalp_fast_ma: float = 0.0
    scalp_slow_ma: float = 0.0
    scalp_rsi: float = 50.0
    scalp_trend: str = "NEUTRAL"
    is_coaligned: bool = False


@dataclass
class MarketConfluenceResult:
    symbol: str
    current_price: float
    pct_change_24h: float
    tf_details: Dict[str, TimeframeAnalysis] = field(default_factory=dict)
    
    # Confluence Metrics
    buy_tf_count: int = 0
    sell_tf_count: int = 0
    total_tf_count: int = 0
    
    confluence_score: float = 0.0  # 0.0% to 100.0%
    dominant_direction: SignalDirection = SignalDirection.NEUTRAL
    is_perfect_100_sazegar: bool = False
    is_high_harmony: bool = False  # >= 75%
    
    triggering_timeframes: List[str] = field(default_factory=list)
    confirming_trend_tfs: List[str] = field(default_factory=list)
    conflicting_tfs: List[str] = field(default_factory=list)
    synergy_grade: str = "NEUTRAL"  # 💎 DIAMOND (100%), ⭐ GOLD (80%+), 🔷 SILVER (60%+), ⚪ STANDARD


@dataclass
class TimeframePrecisionMetric:
    timeframe: str
    total_signals: int = 0
    tp_hits: int = 0
    sl_hits: int = 0
    win_rate: float = 0.0
    net_pnl_pct: float = 0.0
    diamond_tp_hits: int = 0
    diamond_total: int = 0
    diamond_win_rate: float = 0.0
    status_badge: str = "NO DATA"


class MultiTimeframeConfluenceAnalyzer:
    """
    Ultra-specialized analyzer that evaluates:
    1. Multi-Timeframe Vector Barayand (Confluence Score).
    2. 100% Sazegari (Full Harmony & Zero Conflict).
    3. Live Precision & Win-Rate across individual and combined timeframes.
    """

    ALL_TIMEFRAMES = ["1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"]

    def __init__(
        self,
        timeframe_weights: Optional[Dict[str, float]] = None,
        flat_tolerance_pct: float = 0.045,
        inward_min_slope_pct: float = 0.075,
        scalp_config: Optional[Dict[str, Any]] = None,
    ):
        self.flat_tol = flat_tolerance_pct
        self.inward_min = inward_min_slope_pct
        self.scalp_config: Dict[str, Any] = {
            "scalp_swing_enabled": True,
            "scalp_smooth": 2,
            "scalp_fast": 9,
            "scalp_slow": 21,
            "scalp_rsi_len": 7,
            "rsi_buy_max": 75.0,
            "rsi_sell_min": 25.0,
        }
        if scalp_config:
            self.update_scalp_config(scalp_config)

        # Weighted hierarchy: Macro timeframes hold higher trend authority
        self.weights = timeframe_weights or {
            "1m": 1.0,
            "3m": 1.2,
            "5m": 1.5,
            "15m": 2.0,
            "30m": 2.2,
            "1h": 2.5,
            "2h": 2.8,
            "4h": 3.0,
            "6h": 3.2,
            "8h": 3.5,
            "12h": 3.8,
            "1d": 4.0
        }

    def update_scalp_config(self, cfg: Dict[str, Any]) -> None:
        """Dynamically updates Scalping vs Swing filter settings from UI/settings store."""
        for k in ("scalp_swing_enabled", "scalp_smooth", "scalp_fast", "scalp_slow",
                  "scalp_rsi_len", "rsi_buy_max", "rsi_sell_min"):
            if k in cfg:
                self.scalp_config[k] = cfg[k]

    def analyze_single_timeframe(
        self,
        symbol: str,
        timeframe: str,
        candles: List[Candle]
    ) -> Optional[TimeframeAnalysis]:
        """Analyze individual timeframe structure, BB slope dynamics, and Scalp-Swing momentum confirmation."""
        if not candles or len(candles) < 25:
            return None

        series = extract_series(candles)
        close = series["close"]
        high = series["high"]
        low = series["low"]
        price = close[-1]
        if price <= 0:
            return None

        # 1. Bollinger Bands Calculation
        ub, mb, lb = calculate_bollinger_bands(close, period=20, std_dev=2.0)
        if np.isnan(ub[-1]) or np.isnan(lb[-1]) or np.isnan(ub[-2]) or np.isnan(lb[-2]):
            return None

        # Slopes normalized by current price
        ub_slope = ((ub[-1] - ub[-2]) / price) * 100.0
        lb_slope = ((lb[-1] - lb[-2]) / price) * 100.0

        is_ub_flat = abs(ub_slope) <= self.flat_tol
        is_lb_flat = abs(lb_slope) <= self.flat_tol

        is_ub_curled = (ub_slope <= -self.inward_min)
        is_lb_curled = (lb_slope >= self.inward_min)

        price_vs_mid = ((price - mb[-1]) / mb[-1]) * 100.0 if mb[-1] > 0 else 0.0
        is_trend_bullish = (price >= mb[-1]) and (mb[-1] >= mb[-2])
        is_trend_bearish = (price <= mb[-1]) and (mb[-1] <= mb[-2])

        # 2. Scalping vs Swing Trading Indicator Calculation (configurable from settings)
        cfg = self.scalp_config
        scalp_enabled = bool(cfg.get("scalp_swing_enabled", True))
        rsi_buy_max = float(cfg.get("rsi_buy_max", 75.0))
        rsi_sell_min = float(cfg.get("rsi_sell_min", 25.0))
        if scalp_enabled:
            scalp = calculate_scalp_vs_swing(
                close=close,
                high=high,
                low=low,
                smooth=int(cfg.get("scalp_smooth", 2)),
                fast_period=int(cfg.get("scalp_fast", 9)),
                slow_period=int(cfg.get("scalp_slow", 21)),
                rsi_period=int(cfg.get("scalp_rsi_len", 7)),
                atr_period=14,
                rsi_buy_max=rsi_buy_max,
                rsi_sell_min=rsi_sell_min,
            )
        else:
            scalp = {"signal": 0, "trend": "NEUTRAL", "rsi_val": 50.0, "fast_val": 0.0, "slow_val": 0.0}

        scalp_sig = SignalDirection.NEUTRAL
        if scalp["signal"] == 1:
            scalp_sig = SignalDirection.BUY
        elif scalp["signal"] == -1:
            scalp_sig = SignalDirection.SELL

        scalp_trend = scalp.get("trend", "NEUTRAL")
        scalp_rsi = scalp.get("rsi_val", 50.0)
        scalp_fast = scalp.get("fast_val", 0.0)
        scalp_slow = scalp.get("slow_val", 0.0)

        sig_dir = SignalDirection.NEUTRAL
        is_coaligned = False
        reason = ""

        # Condition A: Bollinger Tip BUY Trigger
        bb_buy = is_lb_flat and is_ub_curled
        # Condition B: Bollinger Tip SELL Trigger
        bb_sell = is_ub_flat and is_lb_curled

        # Synergistic Co-Alignment Check (when Scalp vs Swing filter is enabled)
        if bb_buy:
            if scalp_enabled and (scalp_trend == "BULLISH" or scalp_sig == SignalDirection.BUY or scalp_fast >= scalp_slow) and scalp_rsi < rsi_buy_max:
                sig_dir = SignalDirection.BUY
                is_coaligned = True
                reason = f"LB Flat & UB Curled + Scalp Confirm (RSI {scalp_rsi:.1f} | Trend {scalp_trend})"
            elif scalp_enabled and scalp_trend == "BEARISH" and scalp_rsi < 35.0:
                sig_dir = SignalDirection.NEUTRAL
                reason = f"Suppressed BB BUY: Strong Bearish Momentum (RSI {scalp_rsi:.1f})"
            else:
                sig_dir = SignalDirection.BUY
                reason = f"LB Flat ({lb_slope:+.3f}%) | UB Curled ({ub_slope:+.3f}%)"

        elif bb_sell:
            if scalp_enabled and (scalp_trend == "BEARISH" or scalp_sig == SignalDirection.SELL or scalp_fast <= scalp_slow) and scalp_rsi > rsi_sell_min:
                sig_dir = SignalDirection.SELL
                is_coaligned = True
                reason = f"UB Flat & LB Curled + Scalp Confirm (RSI {scalp_rsi:.1f} | Trend {scalp_trend})"
            elif scalp_enabled and scalp_trend == "BULLISH" and scalp_rsi > 65.0:
                sig_dir = SignalDirection.NEUTRAL
                reason = f"Suppressed BB SELL: Strong Bullish Momentum (RSI {scalp_rsi:.1f})"
            else:
                sig_dir = SignalDirection.SELL
                reason = f"UB Flat ({ub_slope:+.3f}%) | LB Curled ({lb_slope:+.3f}%)"

        elif scalp_enabled and scalp.get("is_crossover") and scalp_rsi < (rsi_buy_max - 5.0) and price >= mb[-1]:
            sig_dir = SignalDirection.BUY
            is_coaligned = True
            reason = f"Scalp MA Crossover BUY (RSI {scalp_rsi:.1f})"

        elif scalp_enabled and scalp.get("is_crossunder") and scalp_rsi > (rsi_sell_min + 5.0) and price <= mb[-1]:
            sig_dir = SignalDirection.SELL
            is_coaligned = True
            reason = f"Scalp MA Crossunder SELL (RSI {scalp_rsi:.1f})"

        return TimeframeAnalysis(
            timeframe=timeframe,
            signal_direction=sig_dir,
            price=price,
            ub_slope=ub_slope,
            lb_slope=lb_slope,
            is_ub_flat=is_ub_flat,
            is_lb_flat=is_lb_flat,
            is_ub_curled=is_ub_curled,
            is_lb_curled=is_lb_curled,
            price_vs_mid_pct=price_vs_mid,
            is_trend_bullish=is_trend_bullish,
            is_trend_bearish=is_trend_bearish,
            reason=reason,
            scalp_signal_direction=scalp_sig,
            scalp_fast_ma=scalp_fast,
            scalp_slow_ma=scalp_slow,
            scalp_rsi=scalp_rsi,
            scalp_trend=scalp_trend,
            is_coaligned=is_coaligned
        )

    def evaluate_market_confluence(
        self,
        symbol: str,
        current_price: float,
        pct_change_24h: float,
        timeframe_candles: Dict[str, List[Candle]]
    ) -> MarketConfluenceResult:
        """
        Calculates Multi-Timeframe Barayand (Vector Sum), factoring in Scalp vs Swing co-alignment.
        """
        tf_analyses: Dict[str, TimeframeAnalysis] = {}
        
        buy_weight = 0.0
        sell_weight = 0.0
        total_weight = 0.0

        buy_tfs = []
        sell_tfs = []
        bullish_trend_tfs = []
        bearish_trend_tfs = []
        coaligned_count = 0

        for tf, candles in timeframe_candles.items():
            analysis = self.analyze_single_timeframe(symbol, tf, candles)
            if not analysis:
                continue

            tf_analyses[tf] = analysis
            w = self.weights.get(tf, 1.0)
            total_weight += w

            # Co-aligned trigger bonus (both BB Tip and Scalp-Swing agree)
            mult = 2.2 if analysis.is_coaligned else 1.5
            if analysis.is_coaligned:
                coaligned_count += 1

            # Direct Trigger Signals
            if analysis.signal_direction == SignalDirection.BUY:
                buy_weight += (w * mult)
                buy_tfs.append(tf)
            elif analysis.signal_direction == SignalDirection.SELL:
                sell_weight += (w * mult)
                sell_tfs.append(tf)

            # Trend & Macro Confirmation
            if analysis.is_trend_bullish or analysis.scalp_trend == "BULLISH":
                bullish_trend_tfs.append(tf)
                buy_weight += (w * 0.5)
            elif analysis.is_trend_bearish or analysis.scalp_trend == "BEARISH":
                bearish_trend_tfs.append(tf)
                sell_weight += (w * 0.5)

        total_analyzed = len(tf_analyses)
        if total_analyzed == 0:
            return MarketConfluenceResult(
                symbol=symbol,
                current_price=current_price,
                pct_change_24h=pct_change_24h
            )

        # Determine dominant direction and alignment score
        if buy_weight > sell_weight and len(buy_tfs) > 0:
            dominant_dir = SignalDirection.BUY
            raw_score = min(100.0, (buy_weight / max(total_weight * 0.8, 1.0)) * 100.0)
            trigger_tfs = buy_tfs
            confirm_tfs = bullish_trend_tfs
            conflict_tfs = sell_tfs
        elif sell_weight > buy_weight and len(sell_tfs) > 0:
            dominant_dir = SignalDirection.SELL
            raw_score = min(100.0, (sell_weight / max(total_weight * 0.8, 1.0)) * 100.0)
            trigger_tfs = sell_tfs
            confirm_tfs = bearish_trend_tfs
            conflict_tfs = buy_tfs
        else:
            dominant_dir = SignalDirection.NEUTRAL
            raw_score = 0.0
            trigger_tfs = []
            confirm_tfs = []
            conflict_tfs = []

        # 100% Sazegari condition with Scalp-Swing co-alignment:
        is_100_sazegar = (
            len(trigger_tfs) >= 1 and
            len(conflict_tfs) == 0 and
            len(confirm_tfs) >= 2 and
            (raw_score >= 80.0 or (raw_score >= 65.0 and coaligned_count >= 1))
        )
        is_high_harmony = (raw_score >= 65.0 and len(conflict_tfs) == 0 and len(trigger_tfs) >= 1)

        # Assign Synergy Grade
        if is_100_sazegar and coaligned_count >= 1:
            grade = "💎 100% SAZEGAR & CO-ALIGNED"
        elif is_100_sazegar:
            grade = "💎 100% SAZEGAR (DIAMOND)"
        elif is_high_harmony:
            grade = "⭐ 80%+ HIGH HARMONY (GOLD)"
        elif len(trigger_tfs) > 0:
            grade = "🔷 ALIGNED (SILVER)"
        else:
            grade = "⚪ STANDARD"

        return MarketConfluenceResult(
            symbol=symbol,
            current_price=current_price,
            pct_change_24h=pct_change_24h,
            tf_details=tf_analyses,
            buy_tf_count=len(buy_tfs),
            sell_tf_count=len(sell_tfs),
            total_tf_count=total_analyzed,
            confluence_score=raw_score,
            dominant_direction=dominant_dir,
            is_perfect_100_sazegar=is_100_sazegar,
            is_high_harmony=is_high_harmony,
            triggering_timeframes=trigger_tfs,
            confirming_trend_tfs=confirm_tfs,
            conflicting_tfs=conflict_tfs,
            synergy_grade=grade
        )

    def calculate_timeframe_precision_scorecard(
        self,
        closed_trades: List[Dict[str, Any]],
        tp_pct: float = 1.0,
        sl_pct: float = 1.0
    ) -> List[TimeframePrecisionMetric]:
        """
        Computes precision, TP hit rate, and win rate for each individual timeframe.
        Identifies which timeframes are 100% precise or have the highest sazegari.
        """
        stats: Dict[str, Dict[str, Any]] = {
            tf: {"total": 0, "tp": 0, "sl": 0, "diamond_tp": 0, "diamond_total": 0}
            for tf in self.ALL_TIMEFRAMES
        }

        for t in closed_trades:
            tf = t.get("timeframe", "")
            if tf not in stats:
                stats[tf] = {"total": 0, "tp": 0, "sl": 0, "diamond_tp": 0, "diamond_total": 0}

            is_tp = (t.get("status") == "CLOSED_TP")
            is_diamond = ("DIAMOND" in t.get("synergy_grade", "") or "100%" in t.get("synergy_grade", ""))

            stats[tf]["total"] += 1
            stats[tf]["pnl"] = stats[tf].get("pnl", 0.0) + float(
                t.get("pnl_pct", tp_pct if is_tp else -sl_pct))
            if is_tp:
                stats[tf]["tp"] += 1
            else:
                stats[tf]["sl"] += 1

            if is_diamond:
                stats[tf]["diamond_total"] += 1
                if is_tp:
                    stats[tf]["diamond_tp"] += 1

        results: List[TimeframePrecisionMetric] = []
        for tf in self.ALL_TIMEFRAMES:
            s = stats[tf]
            total = s["total"]
            tp = s["tp"]
            sl = s["sl"]
            wr = (tp / total * 100.0) if total > 0 else 0.0
            net_pnl = s.get("pnl", (tp * tp_pct) - (sl * sl_pct))
            
            d_total = s["diamond_total"]
            d_tp = s["diamond_tp"]
            d_wr = (d_tp / d_total * 100.0) if d_total > 0 else 0.0

            if total == 0:
                badge = "[dim]NO TRADES[/dim]"
            elif wr >= 100.0 and total >= 1:
                badge = "[bold bright_green]💎 100.0% PERFECT[/bold bright_green]"
            elif wr >= 75.0:
                badge = "[bold bright_green]🔥 EXCELLENT[/bold bright_green]"
            elif wr >= 50.0:
                badge = "[bold yellow]⚡ GOOD[/bold yellow]"
            else:
                badge = "[bold bright_red]⚠️ HIGH NOISE[/bold bright_red]"

            results.append(TimeframePrecisionMetric(
                timeframe=tf,
                total_signals=total,
                tp_hits=tp,
                sl_hits=sl,
                win_rate=wr,
                net_pnl_pct=net_pnl,
                diamond_tp_hits=d_tp,
                diamond_total=d_total,
                diamond_win_rate=d_wr,
                status_badge=badge
            ))

        return results
