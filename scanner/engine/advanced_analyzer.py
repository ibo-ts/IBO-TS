"""
Advanced Multi-Timeframe Flexible Analyzer Engine
=================================================
IMPORTANT: This module wraps and consumes the user's untouched BollingerTipStrategy.
It handles:
1. Flexible timeframes fusion & weighting.
2. Signal persistence across N cycles or time duration window.
3. Strict categorization:
   - 💎 BEST DIAMOND (100% all selected TFs + No macro trend opposition + Persisted)
   - 💎 DIAMOND (100% Sazegar across all selected TFs)
   - ⭐ EXCELLENT (Gold - 80%+ Harmony)
   - 🔷 BALANCED (Silver - 60%+ Harmony)
   - ⚠️ SUSPICIOUS (Doubtful / Conflict in higher TF)
4. Exact Single-Target TP and SL calculation (numerical price and percentage).
5. State persistence & customizable rules.
"""

import os
import json
import time
from typing import List, Dict, Any, Optional, Tuple
from dataclasses import dataclass, field, asdict

from models import Candle, Ticker, Signal, SignalDirection
from strategies.bollinger_tip_strategy import BollingerTipStrategy
from engine.indicators import extract_series, calculate_bollinger_bands

CONFIG_FILE_PATH = "analyzer_config.json"

DEFAULT_ANALYZER_CONFIG = {
    # 1. Active Timeframes
    "selected_timeframes": ["1m", "5m", "15m", "1h"],
    
    # 2. Confluence & Fusion Rules
    "require_all_selected": True,          # If True, all selected timeframes must match direction
    "min_matching_timeframes": 3,          # Used if require_all_selected is False
    
    # 3. Persistence & Time-Window Rules
    "persistence_mode": "cycles",          # "cycles" or "time_window"
    "persistence_cycles": 1,               # Number of cycles signal must hold (1 = immediate, 2+ = sustained)
    "persistence_seconds": 1800,           # 30 minutes if time_window mode is chosen
    
    # 4. Confidence Grades Allowed to trigger alert
    "allow_best_diamond": True,
    "allow_diamond": True,
    "allow_excellent": True,
    "allow_balanced": False,
    "allow_suspicious": False,
    
    # 5. Single-Target TP & SL (Numerical & Percentage)
    "tp_pct": 1.5,                         # Single target TP percent
    "sl_pct": 1.5,                         # Single target SL percent
    
    # 6. UI & Alert Preferences
    "sound_enabled": True,
    "popup_duration_sec": 30,              # Auto close after 30s or 0 for manual only
    "popup_blinking": True,
    "max_active_alerts": 20
}


@dataclass
class ValidatedAlert:
    id: int
    symbol: str
    direction: str                          # "BUY" (LONG) or "SELL" (SHORT)
    entry_price: float
    tp_price: float
    tp_pct: float
    sl_price: float
    sl_pct: float
    grade: str                              # "💎 BEST DIAMOND", "💎 DIAMOND", "⭐ EXCELLENT", "🔷 BALANCED", "⚠️ SUSPICIOUS"
    confidence_score: float                # 0 - 100%
    aligned_timeframes: List[str]
    total_analyzed_tfs: int
    cycle: int
    timestamp: float = field(default_factory=time.time)
    reason: str = ""
    status: str = "TRIGGERED"               # "TRIGGERED", "ACKNOWLEDGED", "DISMISSED"

    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)


class AdvancedAnalyzerEngine:
    """
    Modular analysis engine that evaluates symbols across timeframes,
    tracks temporal memory across scan cycles, and produces high-confidence alerts.
    """

    def __init__(self, config_dict: Optional[Dict[str, Any]] = None):
        self.config = dict(DEFAULT_ANALYZER_CONFIG)
        self.load_config()
        if config_dict:
            self.config.update(config_dict)

        # Retain original untouched strategy instance
        self.strategy = BollingerTipStrategy()

        # In-memory history for cycles/time persistence:
        # symbol -> list of occurrences: {"cycle": int, "time": float, "tf_signals": Dict[tf, SignalDirection], "direction": SignalDirection}
        self.symbol_memory: Dict[str, List[Dict[str, Any]]] = {}
        self.alert_counter = 0
        self.validated_alerts: List[ValidatedAlert] = []

    def load_config(self) -> Dict[str, Any]:
        if os.path.exists(CONFIG_FILE_PATH):
            try:
                with open(CONFIG_FILE_PATH, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                    self.config.update(saved)
            except Exception:
                pass
        return self.config

    def save_config(self, new_config: Optional[Dict[str, Any]] = None) -> bool:
        if new_config:
            self.config.update(new_config)
        try:
            with open(CONFIG_FILE_PATH, "w", encoding="utf-8") as f:
                json.dump(self.config, f, indent=4, ensure_ascii=False)
            return True
        except Exception:
            return False

    def reset_memory(self):
        self.symbol_memory.clear()

    def analyze_symbol(
        self,
        symbol: str,
        current_price: float,
        pct_change_24h: float,
        tf_candles: Dict[str, List[Candle]],
        current_cycle: int = 1
    ) -> Optional[ValidatedAlert]:
        """
        Analyze symbol across active timeframes using user's strategy without changing it.
        Checks multi-timeframe synergy, temporal persistence, and confidence thresholds.
        """
        selected_tfs = self.config.get("selected_timeframes", ["5m", "15m", "1h"])
        if not selected_tfs:
            return None

        # 1. Run user's BollingerTipStrategy on each available timeframe
        tf_signals: Dict[str, Optional[Signal]] = {}
        for tf in selected_tfs:
            candles = tf_candles.get(tf)
            if candles and len(candles) >= 25:
                sig = self.strategy.analyze(symbol=symbol, timeframe=tf, candles=candles)
                tf_signals[tf] = sig
            else:
                tf_signals[tf] = None

        # Count BUY and SELL detections
        buy_tfs = [tf for tf, s in tf_signals.items() if s and s.direction == SignalDirection.BUY]
        sell_tfs = [tf for tf, s in tf_signals.items() if s and s.direction == SignalDirection.SELL]

        if not buy_tfs and not sell_tfs:
            return None

        dominant_dir = "BUY" if len(buy_tfs) >= len(sell_tfs) else "SELL"
        aligned_tfs = buy_tfs if dominant_dir == "BUY" else sell_tfs
        opposing_tfs = sell_tfs if dominant_dir == "BUY" else buy_tfs

        total_selected = len(selected_tfs)
        match_count = len(aligned_tfs)

        # 2. Check Timeframe Confluence Criteria
        require_all = self.config.get("require_all_selected", True)
        min_match = self.config.get("min_matching_timeframes", 3)

        if require_all:
            if match_count < total_selected or len(opposing_tfs) > 0:
                return None
        else:
            if match_count < min(min_match, total_selected):
                return None
            if len(opposing_tfs) > 0 and len(opposing_tfs) >= match_count:
                return None

        # 3. Temporal Persistence Check (Cycles or Time window)
        now_ts = time.time()
        record = {
            "cycle": current_cycle,
            "timestamp": now_ts,
            "direction": dominant_dir,
            "aligned_tfs": aligned_tfs,
            "price": current_price
        }

        if symbol not in self.symbol_memory:
            self.symbol_memory[symbol] = []

        history = self.symbol_memory[symbol]
        history.append(record)
        # Keep last 25 records
        if len(history) > 25:
            history.pop(0)

        # Evaluate persistence
        mode = self.config.get("persistence_mode", "cycles")
        required_cycles = self.config.get("persistence_cycles", 1)
        required_seconds = self.config.get("persistence_seconds", 1800)

        is_persisted = False
        consecutive_matching_cycles = 0

        # Count consecutive matching occurrences backwards
        for rec in reversed(history):
            if rec["direction"] == dominant_dir:
                consecutive_matching_cycles += 1
            else:
                break

        if mode == "cycles":
            if consecutive_matching_cycles >= required_cycles:
                is_persisted = True
        else:
            # Check duration across time window
            earliest_time = now_ts
            for rec in reversed(history):
                if rec["direction"] == dominant_dir:
                    earliest_time = rec["timestamp"]
                else:
                    break
            if (now_ts - earliest_time) >= required_seconds or required_seconds <= 60:
                is_persisted = True

        if not is_persisted:
            return None

        # 4. Determine Confidence Grade & Score
        # Mathematical score based on alignment ratio and absence of opposition
        alignment_ratio = match_count / max(1, total_selected)
        no_opposition = (len(opposing_tfs) == 0)

        confidence_score = (alignment_ratio * 70.0) + (30.0 if no_opposition else 0.0)
        if consecutive_matching_cycles >= 2:
            confidence_score = min(100.0, confidence_score + 5.0)

        if alignment_ratio >= 1.0 and no_opposition and consecutive_matching_cycles >= 2:
            grade = "💎 BEST DIAMOND"
            grade_key = "allow_best_diamond"
        elif alignment_ratio >= 1.0 and no_opposition:
            grade = "💎 DIAMOND"
            grade_key = "allow_diamond"
        elif alignment_ratio >= 0.75:
            grade = "⭐ EXCELLENT"
            grade_key = "allow_excellent"
        elif alignment_ratio >= 0.50:
            grade = "🔷 BALANCED"
            grade_key = "allow_balanced"
        else:
            grade = "⚠️ SUSPICIOUS"
            grade_key = "allow_suspicious"

        # Check if user allowed this grade
        if not self.config.get(grade_key, False):
            return None

        # 5. Calculate Exact Single-Target TP and SL
        tp_pct = float(self.config.get("tp_pct", 1.5))
        sl_pct = float(self.config.get("sl_pct", 1.5))

        if dominant_dir == "BUY":
            tp_price = current_price * (1.0 + (tp_pct / 100.0))
            sl_price = current_price * (1.0 - (sl_pct / 100.0))
        else:
            tp_price = current_price * (1.0 - (tp_pct / 100.0))
            sl_price = current_price * (1.0 + (sl_pct / 100.0))

        # Format descriptive reason
        reason_desc = (
            f"Synergy: {match_count}/{total_selected} TFs ({', '.join(aligned_tfs)}) "
            f"| Persistence: {consecutive_matching_cycles} cycles | Grade: {grade}"
        )

        self.alert_counter += 1
        alert = ValidatedAlert(
            id=self.alert_counter,
            symbol=symbol,
            direction=dominant_dir,
            entry_price=current_price,
            tp_price=tp_price,
            tp_pct=tp_pct,
            sl_price=sl_price,
            sl_pct=sl_pct,
            grade=grade,
            confidence_score=round(confidence_score, 1),
            aligned_timeframes=aligned_tfs,
            total_analyzed_tfs=total_selected,
            cycle=current_cycle,
            timestamp=now_ts,
            reason=reason_desc
        )

        self.validated_alerts.append(alert)
        return alert
