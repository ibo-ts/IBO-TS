"""
Adaptive 5-minute gate ("white-list / black-list script").

Starts automatically with the bot and re-evaluates EVERYTHING (live + shadow journal, all
timeframes, since the very first trade) every 5 minutes. The decision is anchored on the
last 5 minutes for "who is hot right now", and on lifetime PnL for "who is losing".

Rules (re-evaluated from scratch on every run - nothing is permanent):
  * BLOCKED  : timeframe has >= MIN_SAMPLES closed trades and lifetime PnL < +1.0 %
  * WARMUP   : fewer than MIN_SAMPLES trades -> allowed (not enough evidence to judge)
  * ALLOWED  : otherwise
  * RELAXED  : among ALLOWED timeframes, the ones with the most TP hits in the last 5 minutes
               get a wider entry range: the minimum confidence is lowered by 10 / 6 / 3 points
               for rank 1 / 2 / 3 (needs at least one TP hit in the window).

A blocked timeframe still produces *shadow* (paper, no real order) trades, so its PnL keeps
updating and it can be released at a later run. Without this a blocked timeframe could never
recover.
"""
import json
import logging
import os
import threading
import time
from datetime import datetime
from typing import Any, Callable, Dict, List

ROOT = os.path.dirname(os.path.abspath(__file__))
STATE_FILE = os.path.join(ROOT, "adaptive_state.json")
logger = logging.getLogger("AdaptiveGate")


class AdaptiveGate:
    def __init__(self, interval_sec: int = 300, window_sec: int = 300, min_samples: int = 5,
                 pnl_floor_pct: float = 1.0, relax_steps=(10.0, 6.0, 3.0)):
        self.interval = interval_sec
        self.window = window_sec
        self.min_samples = min_samples
        self.pnl_floor = pnl_floor_pct
        self.relax_steps = relax_steps
        self.state: Dict[str, Any] = {"updated": None, "next_run": None, "timeframes": {}, "runs": 0}
        self._lock = threading.Lock()
        self._stop = threading.Event()
        self._thread = None

    # ------------------------------------------------------------------ queries
    def is_blocked(self, tf: str) -> bool:
        with self._lock:
            return self.state["timeframes"].get(tf, {}).get("status") == "BLOCKED"

    def relax_for(self, tf: str) -> float:
        with self._lock:
            return float(self.state["timeframes"].get(tf, {}).get("relax", 0.0))

    def snapshot(self) -> Dict[str, Any]:
        with self._lock:
            return json.loads(json.dumps(self.state))

    # --------------------------------------------------------------------- core
    def run_once(self, trades: List[Dict[str, Any]], now: float = None) -> Dict[str, Any]:
        now = now or time.time()
        per: Dict[str, Dict[str, Any]] = {}
        for t in trades:
            if t.get("status") not in ("CLOSED_TP", "CLOSED_SL"):
                continue
            tf = t.get("timeframe")
            d = per.setdefault(tf, {"n": 0, "tp": 0, "sl": 0, "pnl": 0.0,
                                    "n_recent": 0, "tp_recent": 0, "pnl_recent": 0.0})
            tp = t["status"] == "CLOSED_TP"
            pnl = float(t.get("pnl_pct", 0.0))
            d["n"] += 1
            d["tp" if tp else "sl"] += 1
            d["pnl"] += pnl
            try:
                age = now - datetime.fromisoformat(t["exit_time"]).timestamp()
            except Exception:
                age = 1e12
            if age <= self.window:
                d["n_recent"] += 1
                d["pnl_recent"] += pnl
                d["tp_recent"] += 1 if tp else 0

        for d in per.values():
            if d["n"] < self.min_samples:
                d["status"] = "WARMUP"
            elif d["pnl"] < self.pnl_floor:
                d["status"] = "BLOCKED"
            else:
                d["status"] = "ALLOWED"
            d["relax"] = 0.0
            d["pnl"] = round(d["pnl"], 3)
            d["pnl_recent"] = round(d["pnl_recent"], 3)

        hot = sorted((tf for tf, d in per.items() if d["status"] == "ALLOWED" and d["tp_recent"] >= 1),
                     key=lambda tf: (per[tf]["tp_recent"], per[tf]["pnl_recent"]), reverse=True)
        for rank, tf in enumerate(hot[:len(self.relax_steps)]):
            per[tf]["relax"] = self.relax_steps[rank]
            per[tf]["status"] = "ALLOWED_RELAXED"

        with self._lock:
            self.state = {
                "updated": datetime.fromtimestamp(now).isoformat(timespec="seconds"),
                "next_run": datetime.fromtimestamp(now + self.interval).isoformat(timespec="seconds"),
                "runs": self.state.get("runs", 0) + 1,
                "window_sec": self.window,
                "blocked": sorted(tf for tf, d in per.items() if d["status"] == "BLOCKED"),
                "relaxed": hot[:len(self.relax_steps)],
                "timeframes": per,
            }
            snap = json.loads(json.dumps(self.state))
        try:
            with open(STATE_FILE, "w", encoding="utf-8") as f:
                json.dump(snap, f, indent=2)
        except Exception:
            pass
        logger.info("AdaptiveGate run #%s | blocked=%s relaxed=%s", snap["runs"], snap["blocked"], snap["relaxed"])
        return snap

    # ------------------------------------------------------------------- thread
    def start(self, get_trades: Callable[[], List[Dict[str, Any]]]):
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()

        def loop():
            while not self._stop.is_set():
                try:
                    self.run_once(get_trades())
                except Exception as e:      # never let the gate thread die
                    logger.error("AdaptiveGate error: %s", e)
                self._stop.wait(self.interval)

        self._thread = threading.Thread(target=loop, daemon=True, name="adaptive-gate")
        self._thread.start()

    def stop(self):
        self._stop.set()
