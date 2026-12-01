# -*- coding: utf-8 -*-
"""Bridge: new BitunixFuturesScanner engine -> IBO-TS SmartSignalAlert schema.

Staging only. No live files are modified by importing this module.
"""
import os, sys, time
from typing import Dict, List, Optional, Any

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from models import Candle, SignalDirection
from engine.confluence_analyzer import MultiTimeframeConfluenceAnalyzer
from strategies.scalp_swing_strategy import ScalpSwingStrategy
from strategies.bollinger_tip_strategy import BollingerTipStrategy
from tpsl_table import get_tp_sl

GRADE_BY_SCORE = lambda s: ("💎 DIAMOND (100%)" if s >= 90 else
                           "⭐ EXCELLENT (80%)" if s >= 75 else
                           "🔷 BALANCED (60%)" if s >= 55 else
                           "⚠ SUSPICIOUS (40%)")


def to_candles(raw: List[Dict[str, Any]]) -> List[Candle]:
    """Convert IBO-TS kline dicts to the new engine's Candle dataclass."""
    out = []
    for r in raw:
        try:
            out.append(Candle(
                timestamp=int(r.get("timestamp") or r.get("time") or 0),
                open=float(r["open"]), high=float(r["high"]),
                low=float(r["low"]), close=float(r["close"]),
                base_volume=float(r.get("base_volume") or r.get("volume") or 0),
                quote_volume=float(r.get("quote_volume") or 0),
            ))
        except (KeyError, ValueError, TypeError):
            continue
    return out


class IboTsNewEngineAdapter:
    """Drop-in analysis layer producing IBO-TS-compatible alert dicts."""

    def __init__(self, settings: Optional[Dict[str, Any]] = None):
        self.settings = dict(settings or {})
        scalp_cfg = {
            "scalp_swing_enabled": bool(self.settings.get("scalp_swing_enabled", True)),
            "scalp_smooth": int(self.settings.get("scalp_smooth", 2)),
            "scalp_fast": int(self.settings.get("scalp_fast", 9)),
            "scalp_slow": int(self.settings.get("scalp_slow", 21)),
            "scalp_rsi_len": int(self.settings.get("scalp_rsi_len", 7)),
            "rsi_buy_max": float(self.settings.get("rsi_buy_max", 75.0)),
            "rsi_sell_min": float(self.settings.get("rsi_sell_min", 25.0)),
        }
        self.analyzer = MultiTimeframeConfluenceAnalyzer(scalp_config=scalp_cfg)
        self.scalp = ScalpSwingStrategy({
            "smooth": scalp_cfg["scalp_smooth"], "fast_period": scalp_cfg["scalp_fast"],
            "slow_period": scalp_cfg["scalp_slow"], "rsi_period": scalp_cfg["scalp_rsi_len"],
            "rsi_buy_max": scalp_cfg["rsi_buy_max"], "rsi_sell_min": scalp_cfg["rsi_sell_min"],
        })
        self.bb = BollingerTipStrategy()
        self._seq = 0

    def analyze(self, symbol: str, price: float, pct_change_24h: float,
                candles_by_tf: Dict[str, List[Dict[str, Any]]]) -> Optional[Dict[str, Any]]:
        tf_candles = {tf: to_candles(v) for tf, v in candles_by_tf.items() if v}
        if not tf_candles:
            return None
        conf = self.analyzer.evaluate_market_confluence(symbol, float(price), float(pct_change_24h), tf_candles)

        direction = None
        primary_tf = None
        score = float(conf.confluence_score)
        if conf.dominant_direction in (SignalDirection.BUY, SignalDirection.SELL) and conf.triggering_timeframes:
            direction = conf.dominant_direction.value
            primary_tf = conf.triggering_timeframes[0]
        elif self.settings.get("scalp_swing_enabled", True):
            # BB-tip did not fire, but the new scalp/swing layer may still have
            # a directional call. This is the intended "second scraping TV
            # indicator" fallback of the new engine.
            votes = {}
            per_tf = {}
            for tf, cs in tf_candles.items():
                sig = self.scalp.analyze(symbol, tf, cs)
                if sig and sig.direction in (SignalDirection.BUY, SignalDirection.SELL):
                    per_tf[tf] = sig
                    votes[sig.direction.value] = votes.get(sig.direction.value, 0) + 1
            if votes:
                direction = max(votes, key=votes.get)
                primary_tf = sorted(per_tf)[0]
                score = round(70.0 + (per_tf[primary_tf].confidence * 10.0), 2)

        if direction is None or primary_tf is None:
            return None

        trigger_tfs = list(conf.triggering_timeframes) or [primary_tf]
        synergy = conf.synergy_grade
        if conf.dominant_direction not in (SignalDirection.BUY, SignalDirection.SELL):
            synergy = "SCALP_SWING FALLBACK"

        if self.settings.get("auto_tpsl", True):
            tp_pct, sl_pct = get_tp_sl(primary_tf)
        else:
            tp_pct = float(self.settings.get("tp_pct", 1.0))
            sl_pct = float(self.settings.get("sl_pct", 1.0))

        min_conf = float(self.settings.get("min_confidence", 0.0))
        if score < min_conf:
            return None

        self._seq += 1
        grade = GRADE_BY_SCORE(score)
        if self.settings.get("require_positive_ev", False):
            be = sl_pct / max(tp_pct + sl_pct, 0.01)
            if (score / 100.0) <= be:
                return None

        return {
            "id": self._seq,
            "symbol": symbol,
            "direction": direction,
            "entry_price": float(price),
            "tp_price": round(float(price) * (1 + tp_pct / 100.0 if direction == "BUY" else 1 - tp_pct / 100.0), 8),
            "tp_pct": float(tp_pct),
            "sl_price": round(float(price) * (1 - sl_pct / 100.0 if direction == "BUY" else 1 + sl_pct / 100.0), 8),
            "sl_pct": float(sl_pct),
            "grade": grade,
            "matched_grades": [grade],
            "matched_timeframes": list(trigger_tfs),
            "confidence_score": round(float(score), 2),
            "cycle": 0,
            "strictness_level": 0,
            "reason": "new-engine:" + synergy,
            "timeframe": "+".join(trigger_tfs),
            "source_engine": "bitunix_new_engine_adapter",
            "_raw": {
                "confluence": score,
                "coaligned": trigger_tfs,
                "synergy": synergy,
                "scalp_trend": {tf: d.scalp_trend for tf, d in conf.tf_details.items()},
            },
        }
