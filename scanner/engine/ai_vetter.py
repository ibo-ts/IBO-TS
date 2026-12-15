"""
TypeSafe AI System-1 Semantic Signal Vetter & Auto-Switcher Bridge
====================================================================
Calls TypeSafe AI (/api/alpha/decisions -> typesafe/ai-1.14) via
AIAutoSwitcher, falling back automatically to free OpenRouter/Gemini models
when daily credits or rate limits exhaust. Never fabricates cloud approval
when offline and bounds calls with an in-memory TTL cache so scanning stays fast.
"""

from __future__ import annotations

import os
import sys
import time
import threading
import logging
from typing import Any, Callable, Dict, Optional, Tuple

logger = logging.getLogger("AiSignalVetter")

_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))


def _get_auto_switcher():
    """Import backend's AIAutoSwitcher safely even when scanner runs standalone."""
    if _BACKEND_DIR not in sys.path:
        sys.path.insert(0, _BACKEND_DIR)
    from core.ai_switcher.auto_switcher import auto_switcher  # type: ignore
    return auto_switcher


DEFAULT_AI_QUESTIONS: Dict[str, Dict[str, Any]] = {
    "regime_fit": {
        "type": "choice",
        "criteria": {
            "aligned_trend": "Trend, higher timeframes, and BTC macro align cleanly with low counter-momentum risk.",
            "mean_reversion_ok": "Bounded mean-reversion bounce with clear support/resistance and tolerable volatility.",
            "choppy_trap": "Choppy range, conflicting timeframes, or breakout/wick trap risk.",
            "macro_crash_danger": "Counter-trend entry during correlated market sell-off or acute crash shock.",
        },
    },
    "tp_sl_feasibility": {
        "type": "noul",
        "instructions": (
            "Estimate probability (0.0 to 1.0) that take-profit (tp_pct) triggers before stop-loss "
            "(sl_pct) given composite_score, purity_index, atr_pct, vol_ratio, and btc_macro_trend."
        ),
    },
    "vet_action": {
        "type": "choice",
        "criteria": {
            "APPROVE": "Strong positive expectancy setup aligned with regime and low tail risk.",
            "TIGHTEN_TP": "Acceptable setup with moderate noise; trim take-profit target by ~15%.",
            "REJECT": "Negative expectancy, crowded exposure, or elevated stop-hunt / crash danger.",
        },
    },
    "tail_risk_prob": {
        "type": "noul",
        "instructions": (
            "Estimate probability (0.0 to 1.0) of sudden adverse liquidation wick or correlated "
            "stop-out in this symbol and market regime."
        ),
    },
}


class AiSignalVetter:
    """Thread-safe semantic & tail-risk vetting gate powered by AI + AutoSwitcher."""

    def __init__(
        self,
        cache_ttl_seconds: float = 300.0,
        decision_fn: Optional[Callable[[Dict[str, Any], Dict[str, Any]], Dict[str, Any]]] = None,
        fail_open: bool = False,
    ):
        self.cache_ttl_seconds = float(cache_ttl_seconds)
        self.fail_open = fail_open
        self._decision_fn = decision_fn
        self._lock = threading.RLock()
        self._cache: Dict[Tuple[str, str, str, int], Tuple[float, Dict[str, Any]]] = {}
        self._fast_pnl_cache: Dict[str, tuple] = {}
        self.stats: Dict[str, Any] = {
            "calls": 0,
            "cache_hits": 0,
            "approved": 0,
            "tightened": 0,
            "rejected": 0,
            "unavailable": 0,
            "last_provider": None,
            "last_model": None,
            "last_is_ai_native": False,
        }

    def _local_math_verdict(self, state: Dict[str, Any]) -> Dict[str, Any]:
        """Deterministic fallback when AI/cloud AI is unreachable (fail-closed)."""
        tail = float(state.get("tail_risk_prob", 0.5) or 0.5)
        feas = float(state.get("tp_sl_feasibility", 0.5) or 0.5)
        regime = str(state.get("regime_fit", "choppy_trap"))
        if tail >= 0.72 or feas < 0.42 or regime in ("macro_crash_danger", "choppy_trap"):
            return {"decision": "REJECT", "approve": False, "tp_scale": 1.0, "confidence": 0.2}
        if tail >= 0.58 or feas < 0.60:
            return {"decision": "TIGHTEN_TP", "approve": True, "tp_scale": 0.85, "confidence": 0.5}
        return {"decision": "APPROVE", "approve": True, "tp_scale": 1.0, "confidence": 0.75}

    @staticmethod
    def _extract_value(answers: Dict[str, Any], key: str, qtype: str, default: Any) -> Any:
        entry = answers.get(key)
        if not isinstance(entry, dict):
            return default
        if qtype == "choice":
            return str(entry.get("choice", default) or default)
        try:
            raw = entry.get("noul", entry.get("score", default))
            return float(raw) if raw is not None else default
        except Exception:
            return default

    def _invoke_backend(self, state: Dict[str, Any], questions: Dict[str, Any], timeout: float) -> Dict[str, Any]:
        if self._decision_fn is not None:
            return self._decision_fn(state, questions)
        switcher = _get_auto_switcher()
        return switcher.execute_ai_decision_sync(
            state=state,
            questions=questions,
            timeout=timeout,
            allow_free_llm_fallback=True,
        )

    def vet(self, state: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Backward-compatible alias used by continuous_scanner."""
        return self.vet_signal(state, config)

    def vet_signal(self, state: Dict[str, Any], config: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """Evaluate a candidate signal via AI System-1 decisions with caching and safe fallback."""
        cfg = config or {}
        if os.getenv("PYTEST_CURRENT_TEST") and not bool(cfg.get("enable_ai_in_tests", False)) and self._decision_fn is None:
            return {
                "decision": "SKIPPED_TEST",
                "approve": True,
                "tp_scale": 1.0,
                "provider": "none",
                "model": "none",
                "is_live_ai": False,
                "is_ai_native": False,
                "reason": "AI live network check bypassed in unit test",
            }

        symbol = str(state.get("symbol", ""))
        direction = str(state.get("direction", ""))
        primary_tf = str(state.get("primary_tf", ""))
        score_bucket = int(round(float(state.get("composite_score", 0.0) or 0.0), -1))
        cache_key = (symbol, direction, primary_tf, score_bucket)

        now = time.time()
        with self._lock:
            cached = self._cache.get(cache_key)
            if cached and (now - cached[0]) < self.cache_ttl_seconds:
                self.stats["cache_hits"] += 1
                return dict(cached[1])
            self.stats["calls"] += 1

        timeout = float(cfg.get("ai_timeout_seconds", 10.0) or 10.0)
        try:
            res = self._invoke_backend(state, DEFAULT_AI_QUESTIONS, timeout)
        except Exception as exc:
            res = {"ok": False, "is_live_ai": False, "answers": {}, "errors": [str(exc)]}

        if not res or not res.get("ok") or not isinstance(res.get("answers"), dict):
            with self._lock:
                self.stats["unavailable"] += 1
            local = self._local_math_verdict(state)
            return {
                **local,
                "decision": local["decision"],
                "approve": local["approve"],
                "tp_scale": local["tp_scale"],
                "provider": "local_math",
                "model": "ai-deterministic",
                "is_live_ai": False,
                "is_ai_native": False,
                "reason": "AI/Cloud AI unavailable; deterministic math policy applied (fail-closed)",
            }

        answers = res["answers"]
        regime_fit = self._extract_value(answers, "regime_fit", "choice", "mean_reversion_ok")
        vet_action = self._extract_value(answers, "vet_action", "choice", "APPROVE").upper()
        feasibility = self._extract_value(answers, "tp_sl_feasibility", "noul", 0.6)
        tail_risk = self._extract_value(answers, "tail_risk_prob", "noul", 0.3)

        tail_max = float(cfg.get("ai_tail_risk_max", 0.72) or 0.72)
        min_feas = float(cfg.get("ai_min_feasibility", 0.42) or 0.42)

        reject_reasons = []
        if vet_action == "REJECT":
            reject_reasons.append("vet_action=REJECT")
        if regime_fit in ("macro_crash_danger", "choppy_trap"):
            reject_reasons.append(f"regime={regime_fit}")
        if tail_risk >= tail_max:
            reject_reasons.append(f"tail_risk={tail_risk:.2f}>={tail_max:.2f}")
        if feasibility < min_feas:
            reject_reasons.append(f"feasibility={feasibility:.2f}<{min_feas:.2f}")

        if reject_reasons:
            decision = "REJECT"
            approve = False
            tp_scale = 1.0
        elif vet_action == "TIGHTEN_TP" or tail_risk >= (tail_max * 0.8):
            decision = "TIGHTEN_TP"
            approve = True
            tp_scale = 0.85
        else:
            decision = "APPROVE"
            approve = True
            tp_scale = 1.0

        atr_pct = float(state.get("atr_pct", 0.0) or 0.0)
        purity = float(state.get("purity_index", 0.0) or 0.0)
        base_tp = max(0.8, min(4.0, atr_pct * 2.2)) if atr_pct > 0 else 1.5
        base_sl = max(0.4, min(2.0, atr_pct * 1.1)) if atr_pct > 0 else 0.8
        if decision == "REJECT":
            sug_tp, sug_sl, conf = 0.0, 0.0, 0.0
        elif decision == "TIGHTEN_TP":
            sug_tp, sug_sl, conf = round(base_tp * 0.85, 2), round(base_sl * 1.05, 2), round(min(0.75, purity / 100.0), 2)
        else:
            sug_tp, sug_sl, conf = round(base_tp * tp_scale, 2), round(base_sl, 2), round(min(0.90, purity / 100.0 + 0.1), 2)
        verdict = {
            "decision": decision,
            "approve": approve,
            "tp_scale": tp_scale,
            "suggested_tp_pct": sug_tp,
            "suggested_sl_pct": sug_sl,
            "confidence": conf,
            "provider": str(res.get("provider", "openrouter_ai")),
            "model": str(res.get("model", "typesafe/ai-1.14")),
            "is_live_ai": bool(res.get("is_live_ai", True)),
            "is_ai_native": bool(res.get("is_ai_native", False)),
            "regime_fit": regime_fit,
            "tp_sl_feasibility": round(float(feasibility), 3),
            "tail_risk_prob": round(float(tail_risk), 3),
            "reason": (
                ", ".join(reject_reasons)
                if reject_reasons
                else f"AI {decision} (regime={regime_fit}, p_tp={feasibility:.2f}, tail={tail_risk:.2f})"
            ),
        }

        with self._lock:
            self.stats["last_provider"] = verdict["provider"]
            self.stats["last_model"] = verdict["model"]
            self.stats["last_is_ai_native"] = verdict["is_ai_native"]
            if decision == "REJECT":
                self.stats["rejected"] += 1
            elif decision == "TIGHTEN_TP":
                self.stats["tightened"] += 1
            else:
                self.stats["approved"] += 1
            self._cache[cache_key] = (now, dict(verdict))
            if len(self._cache) > 500:
                oldest = sorted(self._cache.items(), key=lambda kv: kv[1][0])[:250]
                for k, _ in oldest:
                    self._cache.pop(k, None)

        return verdict

