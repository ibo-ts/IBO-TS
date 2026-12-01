"""
Confidence calibration + history resolver.

Problem this solves
-------------------
The engine's raw "confluence score" (0-100) is NOT a probability. A score of 100 does not
mean "100% of these trades win". This module measures what actually happened to every
historical signal and learns   raw score  ->  empirical win probability.

Steps
  1. Load every historical record (live_trades.json, optional legacy detected_signals.json,
     and any trade that was still OPEN when the bot stopped).
  2. For records that never finished (OPEN) - go back to the entry time, replay the
     candles that followed and find out whether TP or SL was touched first.
  3. Fit a monotone (isotonic / PAV) mapping score -> win rate with shrinkage toward the
     overall base rate, plus a per-timeframe win rate.
  4. Save calibration_model.json. The engine then gates entries on calibrated confidence.

Conservative rules: a candle that touches BOTH TP and SL is "AMBIGUOUS" and is excluded
from statistics (never counted as a win); the candle containing the entry is skipped.
"""
import bisect
import json
import math
import os
import time
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional, Tuple

from .tpsl_table import break_even_win_rate

ROOT = os.path.dirname(os.path.abspath(__file__))
TRADES_FILE = os.path.join(ROOT, "live_trades.json")
LEGACY_SIGNALS_FILE = os.path.join(ROOT, "detected_signals.json")
HISTORY_FILE = os.path.join(ROOT, "calibration_history.json")
MODEL_FILE = os.path.join(ROOT, "calibration_model.json")

MIN_READY_SAMPLES = 30
INTERVAL_MS = {"1m": 60_000, "5m": 300_000, "15m": 900_000, "1h": 3_600_000}


# --------------------------------------------------------------------------- helpers
def _ts_ms(iso: str) -> int:
    return int(datetime.fromisoformat(iso).timestamp() * 1000)


def wilson_lower(wins: int, n: int, z: float = 1.28) -> float:
    """~80% one-sided Wilson lower bound for a win rate (what you can *safely* claim)."""
    if n == 0:
        return 0.0
    p = wins / n
    denom = 1 + z * z / n
    centre = p + z * z / (2 * n)
    margin = z * math.sqrt((p * (1 - p) + z * z / (4 * n)) / n)
    return max(0.0, (centre - margin) / denom)


def pick_interval(age_hours: float) -> str:
    if age_hours <= 40:
        return "1m"
    if age_hours <= 200:
        return "5m"
    if age_hours <= 800:
        return "15m"
    return "1h"


# ----------------------------------------------------------------------------- loading
def load_trade_records(include_legacy: bool = False) -> List[Dict[str, Any]]:
    recs: List[Dict[str, Any]] = []
    if os.path.exists(TRADES_FILE):
        try:
            with open(TRADES_FILE, "r", encoding="utf-8") as f:
                items = json.load(f)
            for t in items:
                r = dict(t)
                r.setdefault("source", "live_trade")
                recs.append(r)
        except Exception:
            pass
    if include_legacy and os.path.exists(LEGACY_SIGNALS_FILE):
        n = 0
        with open(LEGACY_SIGNALS_FILE, encoding="utf-8") as f:
            for line in f:
                try:
                    row = json.loads(line)
                except Exception:
                    continue
                for s in row.get("signals", []):
                    n += 1
                    recs.append({
                        "id": f"legacy{n}", "symbol": row["symbol"], "direction": s["direction"],
                        "timeframe": s["timeframe"], "entry_price": s.get("price") or row.get("price"),
                        "entry_time": row["timestamp"], "confluence_score": None,
                        "status": "OPEN", "source": "legacy_signal",
                    })
    return recs


# ---------------------------------------------------------------------------- resolver
def fetch_range(client, symbol: str, interval: str, start_ms: int, end_ms: int,
                max_pages: int = 15) -> list:
    """Page BACKWARDS from end_ms until start_ms (works whichever side the API trims)."""
    out: Dict[int, Any] = {}
    cur_end = end_ms
    for _ in range(max_pages):
        c = client.get_klines(symbol, interval, limit=200, start_time=start_ms, end_time=cur_end)
        if not c:
            break
        for k in c:
            out[k.timestamp] = k
        oldest = min(k.timestamp for k in c)
        if oldest <= start_ms or oldest - 1 >= cur_end:
            break
        cur_end = oldest - 1
    return sorted(out.values(), key=lambda k: k.timestamp)


def simulate(direction: str, entry_price: float, entry_ms: int, tp_pct: float, sl_pct: float,
             candles: list) -> Tuple[str, Optional[int]]:
    """Return (CLOSED_TP | CLOSED_SL | AMBIGUOUS | OPEN, exit_ts_ms)."""
    long = direction == "BUY"
    tp = entry_price * (1 + tp_pct / 100) if long else entry_price * (1 - tp_pct / 100)
    sl = entry_price * (1 - sl_pct / 100) if long else entry_price * (1 + sl_pct / 100)
    for c in candles:
        if c.timestamp < entry_ms:           # skip the candle that contains the entry
            continue
        hit_tp = c.high >= tp if long else c.low <= tp
        hit_sl = c.low <= sl if long else c.high >= sl
        if hit_tp and hit_sl:
            return "AMBIGUOUS", c.timestamp
        if hit_tp:
            return "CLOSED_TP", c.timestamp
        if hit_sl:
            return "CLOSED_SL", c.timestamp
    return "OPEN", None


def resolve_records(client, records: List[Dict[str, Any]],
                    tp_sl_fn: Callable[[str], Tuple[float, float]],
                    only_open: bool = True, progress: Optional[Callable[[str], None]] = None
                    ) -> List[Dict[str, Any]]:
    """Replay candles after each record's entry time and decide TP/SL. Mutates + returns records."""
    now_ms = int(time.time() * 1000)
    todo = [r for r in records if (r.get("status") in (None, "OPEN") or not only_open)
            and r.get("entry_price") and r.get("entry_time")]
    by_symbol: Dict[str, List[Dict[str, Any]]] = {}
    for r in todo:
        by_symbol.setdefault(r["symbol"], []).append(r)

    for i, (sym, rs) in enumerate(by_symbol.items(), 1):
        if progress:
            progress(f"[{i}/{len(by_symbol)}] {sym}: {len(rs)} record(s)")
        start_ms = min(_ts_ms(r["entry_time"]) for r in rs)
        interval = pick_interval((now_ms - start_ms) / 3_600_000)
        try:
            candles = fetch_range(client, sym, interval, start_ms, now_ms)
        except Exception:
            candles = []
        for r in rs:
            tp_pct, sl_pct = tp_sl_fn(r["timeframe"])
            status, exit_ms = simulate(r["direction"], float(r["entry_price"]),
                                       _ts_ms(r["entry_time"]), tp_pct, sl_pct, candles)
            r["resolved_by"] = f"replay_{interval}"
            r["tp_pct_used"], r["sl_pct_used"] = tp_pct, sl_pct
            if status in ("CLOSED_TP", "CLOSED_SL"):
                r["status"] = status
                r["pnl_pct"] = tp_pct if status == "CLOSED_TP" else -sl_pct
                r["exit_time"] = datetime.fromtimestamp(exit_ms / 1000).isoformat()
            elif status == "AMBIGUOUS":
                r["status"] = "AMBIGUOUS"
            else:
                r["status"] = "OPEN"          # still undecided -> stays open
    return records


# ------------------------------------------------------------------------------ model
class CalibrationModel:
    def __init__(self):
        self.blocks: List[Dict[str, float]] = []   # isotonic step function over raw score
        self.tf_stats: Dict[str, Dict[str, int]] = {}
        self.n = 0
        self.wins = 0
        self.base_rate = 0.0
        self.created = None

    @property
    def ready(self) -> bool:
        return self.n >= MIN_READY_SAMPLES and bool(self.blocks)

    # -- fitting
    def fit(self, records: List[Dict[str, Any]], prior: float = 10.0, tf_prior: float = 20.0):
        pts = [(float(r["confluence_score"]), 1 if r["status"] == "CLOSED_TP" else 0, r.get("timeframe"))
               for r in records
               if r.get("status") in ("CLOSED_TP", "CLOSED_SL") and r.get("confluence_score") is not None]
        pts.sort(key=lambda x: x[0])
        self.n = len(pts)
        self.wins = sum(p[1] for p in pts)
        self.base_rate = self.wins / self.n if self.n else 0.0
        self.tf_prior = tf_prior

        # Pool-Adjacent-Violators (isotonic, non-decreasing in score)
        blocks: List[List[float]] = []     # [wins, count, lo, hi]
        grouped: Dict[float, List[int]] = {}   # identical scores are pooled first (ties)
        for score, win, _ in pts:
            g = grouped.setdefault(round(score, 6), [0, 0])
            g[0] += win
            g[1] += 1
        for score in sorted(grouped):
            blocks.append([grouped[score][0], grouped[score][1], score, score])
            while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] > blocks[-1][0] / blocks[-1][1]:
                w, c, lo, hi = blocks.pop()
                blocks[-1][0] += w
                blocks[-1][1] += c
                blocks[-1][3] = hi
        self.blocks = [{
            "lo": b[2], "hi": b[3], "n": int(b[1]), "wins": int(b[0]),
            "p": (b[0] + prior * self.base_rate) / (b[1] + prior),        # shrunk toward base
            "p_raw": b[0] / b[1],
        } for b in blocks]

        self.tf_stats = {}
        for _, win, tf in pts:
            s = self.tf_stats.setdefault(tf, {"n": 0, "wins": 0})
            s["n"] += 1
            s["wins"] += win
        self.created = datetime.now().isoformat()
        return self

    # -- prediction
    def predict(self, raw_score: float, timeframe: Optional[str] = None) -> Optional[Dict[str, float]]:
        if not self.ready:
            return None
        blk = self.blocks[-1]
        for b in self.blocks:
            if raw_score <= b["hi"]:
                blk = b
                break
        p, n = blk["p"], blk["n"]
        s = self.tf_stats.get(timeframe or "")
        if s and s["n"] >= 8:               # blend in the timeframe's own track record
            p = (p * self.tf_prior + (s["wins"] / s["n"]) * s["n"]) / (self.tf_prior + s["n"])
        return {"p": p, "n": n, "lower": wilson_lower(int(round(p * n)), n)}

    def score_needed_for(self, target_p: float) -> Optional[float]:
        for b in self.blocks:
            if b["p"] >= target_p:
                return b["lo"]
        return None

    # -- persistence
    def to_dict(self) -> Dict[str, Any]:
        return {"blocks": self.blocks, "tf_stats": self.tf_stats, "n": self.n, "wins": self.wins,
                "base_rate": self.base_rate, "created": self.created,
                "tf_prior": getattr(self, "tf_prior", 20.0)}

    @classmethod
    def load(cls) -> "CalibrationModel":
        m = cls()
        if os.path.exists(MODEL_FILE):
            try:
                with open(MODEL_FILE, "r", encoding="utf-8") as f:
                    d = json.load(f)
                m.blocks, m.tf_stats = d["blocks"], d["tf_stats"]
                m.n, m.wins, m.base_rate = d["n"], d["wins"], d["base_rate"]
                m.created, m.tf_prior = d.get("created"), d.get("tf_prior", 20.0)
            except Exception:
                pass
        return m

    def save(self):
        with open(MODEL_FILE, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, indent=2)


# ---------------------------------------------------------------------------- report
def build_report(model: CalibrationModel, records: List[Dict[str, Any]],
                 tp_sl_fn: Callable[[str], Tuple[float, float]]) -> Dict[str, Any]:
    done = [r for r in records if r.get("status") in ("CLOSED_TP", "CLOSED_SL")]
    unresolved = sum(1 for r in records if r.get("status") == "OPEN")
    ambiguous = sum(1 for r in records if r.get("status") == "AMBIGUOUS")
    per_tf = []
    for tf in sorted({r["timeframe"] for r in done}, key=lambda t: list(INTERVAL_MS).index(t) if t in INTERVAL_MS else 99):
        rs = [r for r in done if r["timeframe"] == tf]
        w = sum(r["status"] == "CLOSED_TP" for r in rs)
        tp, sl = tp_sl_fn(tf)
        be = break_even_win_rate(tp, sl)
        wr = w / len(rs)
        per_tf.append({"timeframe": tf, "n": len(rs), "wins": w, "win_rate": wr,
                       "tp_pct": tp, "sl_pct": sl, "break_even": be,
                       "ev_per_trade_pct": wr * tp - (1 - wr) * sl})
    bands = []
    for lo, hi in [(0, 70), (70, 80), (80, 90), (90, 100.01)]:
        rs = [r for r in done if r.get("confluence_score") is not None and lo <= r["confluence_score"] < hi]
        if rs:
            w = sum(r["status"] == "CLOSED_TP" for r in rs)
            bands.append({"band": f"{lo}-{min(hi,100):.0f}", "n": len(rs), "wins": w,
                          "win_rate": w / len(rs), "wilson_lower": wilson_lower(w, len(rs))})
    return {
        "samples_used": model.n, "wins": model.wins, "base_rate": model.base_rate,
        "ready": model.ready, "min_ready": MIN_READY_SAMPLES,
        "unresolved_open": unresolved, "ambiguous_excluded": ambiguous,
        "score_needed_for_80pct": model.score_needed_for(0.80),
        "score_needed_for_90pct": model.score_needed_for(0.90),
        "score_needed_for_100pct": model.score_needed_for(0.999),
        "per_timeframe": per_tf, "score_bands": bands, "model_created": model.created,
    }


# ------------------------------------------------------------------------ orchestrator
def run_calibration(client, tp_sl_fn: Callable[[str], Tuple[float, float]],
                    include_legacy: bool = False, resimulate_all: bool = False,
                    progress: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
    recs = load_trade_records(include_legacy=include_legacy)
    if resimulate_all:        # apples-to-apples: judge EVERY record with the current TP/SL schedule
        for r in recs:
            if r.get("entry_price") and r.get("entry_time"):
                r["status"] = "OPEN"
    resolve_records(client, recs, tp_sl_fn, only_open=True, progress=progress)

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(recs, f, indent=1, ensure_ascii=False)

    model_recs = [r for r in recs if r.get("source") != "legacy_signal"]
    model = CalibrationModel().fit(model_recs)
    model.save()
    return build_report(model, recs, tp_sl_fn)
