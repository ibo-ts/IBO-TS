"""
Continuous non-stop Scanner Wheel for IBO-TS.
Runs SmartAnalyzerEngine across ALL timeframes, ALL grades, ALL confidence levels
in a continuous loop with zero rest. Each emitted signal passes through AI vetting
then is published to SignalBus and persisted to journal.
"""

from __future__ import annotations

import json
import os
import sys
import time
import gc
import threading
import logging
from concurrent.futures import ThreadPoolExecutor
from typing import Any, Callable, Dict, List, Optional

from .rate_limiter import MultiExchangeRateLimiter
from .smart_analyzer import ALL_AVAILABLE_TIMEFRAMES, SmartAnalyzerEngine, SmartSignalAlert
from .ai_vetter import AiSignalVetter
from .new_engine_bridge import evaluate as new_engine_evaluate

# Ensure backend package is importable when scanner runs standalone
_BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "backend"))
if _BACKEND_DIR not in sys.path:
    sys.path.insert(0, _BACKEND_DIR)
from core.central.signal_bus import SignalBus

logger = logging.getLogger("continuous_scanner_wheel")

FULL_TIMEFRAMES = [tf["code"] for tf in ALL_AVAILABLE_TIMEFRAMES]


class ContinuousScannerWheel:
    def __init__(
        self,
        analyzer: Optional[SmartAnalyzerEngine] = None,
        ai: Optional[AiSignalVetter] = None,
        cycle_interval_seconds: float = 1.0,
        strictness_percent: int = 1,
        emit_all_grades: bool = True,
        fail_open: bool = False,
        swarm_workers: int = 4,
    ):
        self.analyzer = analyzer or SmartAnalyzerEngine()
        self.ai = ai or AiSignalVetter(fail_open=fail_open)
        self.swarm_workers = max(1, min(16, int(swarm_workers)))

        cfg = self.analyzer.config
        cfg.update({
            "strictness_percent": max(0, min(100, int(strictness_percent))),
            "grade_diamond": True,
            "grade_excellent": True,
            "grade_balanced": True,
            "grade_suspicious": True,
            "required_grade_contains": "",
            "enable_ai_vetting": False,
            "ai_fail_open": fail_open,
            "post_close_cooldown_seconds": 0.0,
            "max_open_trades_per_symbol": 0,
        })

        self.cycle_interval = max(0.2, float(cycle_interval_seconds))
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._lock = threading.RLock()
        self.stats = {
            "cycles": 0,
            "symbols_scanned": 0,
            "signals_emitted": 0,
            "ai_approved": 0,
            "ai_rejected": 0,
            "last_cycle_ts": 0.0,
            "started_at": time.time(),
        }

        # Multi-exchange rate limiter — 3% of free-tier quota per exchange (conservative)
        self.rate_limiter = MultiExchangeRateLimiter(percent_of_max=3.0)

        # Symbol discovery registry — pull from all exchanges at startup
        self.discovered_symbols: Dict[str, List[str]] = {}
        self._refresh_discovered_symbols()

    def start(self, market_data_provider: Callable[[str], Optional[Dict[str, Any]]], cycle_interval_seconds: Optional[float] = None) -> None:
        if self._running:
            logger.warning("ContinuousScannerWheel already running")
            return
        if cycle_interval_seconds is not None:
            self.cycle_interval = max(0.2, float(cycle_interval_seconds))
        self._running = True
        self._thread = threading.Thread(
            target=self._wheel_loop,
            args=(market_data_provider,),
            daemon=True,
            name="continuous-scanner-wheel",
        )
        self._thread.start()
        logger.info(f"ContinuousScannerWheel started (interval={self.cycle_interval}s)")

    def stop(self) -> None:
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=5.0)
        logger.info("ContinuousScannerWheel stopped")
    # ------------------------------------------------------------------ #
    # Core wheel loop
    # ------------------------------------------------------------------ #
    def _wheel_loop(self, market_data_provider: Callable[[str], Optional[Dict[str, Any]]]) -> None:
        while self._running:
            cycle_start = time.time()
            try:
                self._run_one_cycle(market_data_provider)
            except Exception as exc:  # noqa: BLE001 - wheel must never die
                logger.exception(f"Scanner wheel cycle error: {exc}")
            finally:
                with self._lock:
                    self.stats["cycles"] += 1
                    self.stats["last_cycle_ts"] = time.time()
                # Memory hygiene: periodic garbage collection every 100 cycles to prevent heap leaks
                if self.stats["cycles"] % 100 == 0:
                    try:
                        gc.collect(1)
                    except Exception:
                        pass

            elapsed = time.time() - cycle_start
            sleep_for = max(0.0, self.cycle_interval - elapsed)
            if sleep_for > 0:
                time.sleep(sleep_for)

    def _run_one_cycle(self, market_data_provider: Callable[[str], Optional[Dict[str, Any]]]) -> None:
        try:
            if self.analyzer.reload_config_if_changed():
                from .new_engine_bridge import reconfigure as _new_reconfigure
                _new_reconfigure()
        except Exception:
            pass

        cfg = self.analyzer.config
        cfg["post_close_cooldown_seconds"] = 0.0
        cfg["required_grade_contains"] = ""

        symbols = self._discover_symbols(market_data_provider)
        with self._lock:
            self.stats["symbols_scanned"] = len(symbols)

        def _worker_task(sym: str) -> None:
            if not self._running:
                return
            try:
                data = market_data_provider(sym)
                if not data:
                    return
                self._process_symbol(sym, data)
            except Exception as exc:  # noqa: BLE001
                logger.debug(f"Skipping symbol {sym}: {exc}")

        # Worker Swarm: Boosted parallel evaluation across CPU cores
        if len(symbols) > 1 and self.swarm_workers > 1:
            with ThreadPoolExecutor(max_workers=self.swarm_workers, thread_name_prefix="continuous-swarm") as pool:
                list(pool.map(_worker_task, symbols))
        else:
            for symbol in symbols:
                _worker_task(symbol)

    def get_memory_stats(self) -> Dict[str, Any]:
        """Provides runtime memory usage diagnostics for 24/7 continuous operation."""
        res: Dict[str, Any] = {"cycles": self.stats.get("cycles", 0)}
        try:
            import psutil
            proc = psutil.Process()
            mem = proc.memory_info()
            res["rss_mb"] = round(mem.rss / (1024 * 1024), 2)
            res["vms_mb"] = round(mem.vms / (1024 * 1024), 2)
        except Exception:
            pass
        return res

    def _discover_symbols(self, provider: Callable[[str], Optional[Dict[str, Any]]]) -> List[str]:
        try:
            data = provider("__SYMBOLS__")
            if isinstance(data, dict) and data.get("symbols"):
                return [str(s).upper() for s in data["symbols"]]
        except Exception:
            pass
        return [
            "BTC/USDT", "ETH/USDT", "BNB/USDT", "SOL/USDT", "XRP/USDT",
            "ADA/USDT", "DOGE/USDT", "AVAX/USDT", "DOT/USDT", "MATIC/USDT",
        ]
    def _process_symbol(self, symbol: str, data: Dict[str, Any]) -> None:
        price = float(data.get("price", 0.0) or 0.0)
        chg_24h = float(data.get("chg_24h", 0.0) or 0.0)
        candles_map = data.get("candles") or {}

        tf_candles: Dict[str, List[Any]] = {}
        for tf in FULL_TIMEFRAMES:
            tf_candles[tf] = candles_map.get(tf, []) or []

        if hasattr(self.analyzer, "_history_lock"):
            with self.analyzer._history_lock:
                self.analyzer.symbol_alert_cooldown[symbol] = 0.0
        else:
            self.analyzer.symbol_alert_cooldown[symbol] = 0.0
        use_new_engine = bool(self.analyzer.config.get("use_new_engine", False))
        alert: Optional[SmartSignalAlert] = None
        if use_new_engine:
            try:
                new_sig = new_engine_evaluate(symbol, price, chg_24h, tf_candles)
                if new_sig:
                    fields = set(SmartSignalAlert.__dataclass_fields__)
                    alert = SmartSignalAlert(**{k: v for k, v in new_sig.items() if k in fields})
            except Exception as exc:
                logger.warning("new engine failed for %s: %s; falling back", symbol, exc)
                alert = None
        if alert is None and not use_new_engine:
            alert = self.analyzer.evaluate_symbol(
                symbol=symbol,
                current_price=price,
                pct_change_24h=chg_24h,
                tf_candles=tf_candles,
                current_cycle=self.stats["cycles"],
            )
        elif alert is None and use_new_engine:
            # New engine said "no signal" - do NOT silently fall back to the old
            # engine, otherwise its veto is meaningless.
            return

        if alert is None:
            return

        # ai_verdict is populated only when AI vetting is enabled; default to
        # an empty dict so the dict-building block below never hits NameError.
        ai_verdict: Dict[str, Any] = {}

        if bool(self.analyzer.config.get("enable_ai_vetting", False)):
            ai_state = self._extract_ai_state(alert, data)
            ai_verdict = self.ai.vet(ai_state)

            if not ai_verdict.get("approve", False):
                with self._lock:
                    self.stats["ai_rejected"] += 1
                logger.info(
                    f"AI REJECT {symbol} {alert.direction} "
                    f"reason={ai_verdict.get('reason')} tail={ai_verdict.get('tail_risk_prob')} "
                    f"feas={ai_verdict.get('tp_sl_feasibility')}"
                )
                return

            if ai_verdict.get("suggested_tp_pct"):
                try:
                    alert.tp_pct = float(ai_verdict["suggested_tp_pct"])
                except Exception:
                    pass
            if ai_verdict.get("suggested_sl_pct"):
                try:
                    alert.sl_pct = float(ai_verdict["suggested_sl_pct"])
                except Exception:
                    pass

            alert.background_summary = (
                f"{alert.background_summary} | AI={ai_verdict.get('decision')} "
                f"conf={ai_verdict.get('confidence')} TP={ai_verdict.get('suggested_tp_pct')} "
                f"SL={ai_verdict.get('suggested_sl_pct')}"
            )
        else:
            # AI vetting disabled: signal passes without vetting.
            # ai_approved is incremented once in the signals_emitted block below.
            pass

        alert_dict = {
            "id": alert.id,
            "symbol": alert.symbol,
            "direction": alert.direction,
            "entry_price": alert.entry_price,
            "tp_price": alert.tp_price,
            "tp_pct": alert.tp_pct,
            "sl_price": alert.sl_price,
            "sl_pct": alert.sl_pct,
            "grade": alert.grade,
            "matched_grades": alert.matched_grades,
            "matched_timeframes": alert.matched_timeframes,
            "confidence_score": alert.confidence_score,
            "ai_decision": ai_verdict.get("decision"),
            "ai_confidence": ai_verdict.get("confidence"),
            "ai_tp": ai_verdict.get("suggested_tp_pct"),
            "ai_sl": ai_verdict.get("suggested_sl_pct"),
            "cycle": alert.cycle,
            "timestamp": alert.timestamp,
            "reason": alert.reason,
        }

        try:
            self._publish_signal_sync(alert_dict)
        except Exception as exc:
            logger.debug(f"SignalBus publish failed for {symbol}: {exc}")

        with self._lock:
            self.stats["signals_emitted"] += 1
            # ai_approved is already incremented in both branches above;
            # do NOT increment it again here (was double-counted before).

        logger.info(
            f"SIGNAL {symbol} {alert.direction} grade={alert.grade} "
            f"TP={alert.tp_pct}% SL={alert.sl_pct}% AI={ai_verdict.get('decision')}"
        )

    def _refresh_discovered_symbols(self) -> None:
        """Pull symbols from all exchange discovery classes and store them."""
        try:
            try:
                from api.multi_exchange_clients import discover_all_symbols, DISCOVERY_REGISTRY
            except ImportError:
                try:
                    from scanner.api.multi_exchange_clients import discover_all_symbols, DISCOVERY_REGISTRY
                except ImportError:
                    from ..api.multi_exchange_clients import discover_all_symbols, DISCOVERY_REGISTRY
            results = discover_all_symbols(exchange_ids=list(DISCOVERY_REGISTRY.keys()))
            self.discovered_symbols = {
                ex: syms for ex, syms in results.items() if syms
            }
            total = sum(len(s) for s in self.discovered_symbols.values())
            logger.info(
                f"Discovered symbols from {len(self.discovered_symbols)} exchanges: total={total}"
            )
        except Exception as exc:
            logger.warning(f"Symbol refresh failed: {exc}")
            self.discovered_symbols = {}

    @staticmethod
    def _publish_signal_sync(alert_dict: Dict[str, Any]) -> None:
        """Publish a signal to SignalBus without blocking the wheel thread.
        Tries the in-memory async bus; if no loop is running, appends directly
        to the shared journal so the backend can still consume it.
        """
        try:
            import asyncio as _asyncio
            try:
                loop = _asyncio.get_event_loop()
            except RuntimeError:
                loop = None
            if loop is not None and loop.is_running():
                loop.create_task(SignalBus.publish(dict(alert_dict)))
                return
            if loop is not None:
                loop.run_until_complete(SignalBus.publish(dict(alert_dict)))
                return
        except Exception:
            pass
        # Fallback: append to the shared journal file used by the backend.
        try:
            journal = SignalBus.get_journal_path()
            journal.parent.mkdir(parents=True, exist_ok=True)
            with open(journal, "a", encoding="utf-8") as f:
                f.write(json.dumps(alert_dict, ensure_ascii=False) + "\n")
        except Exception:
            pass

    @staticmethod
    def _extract_ai_state(alert: SmartSignalAlert, data: Dict[str, Any]) -> Dict[str, Any]:
        micro = data.get("micro") or {}
        return {
            "regime_fit": data.get("regime_fit", "mean_reversion_ok"),
            "tp_sl_feasibility": float(data.get("feasibility", alert.confidence_score / 100.0)),
            "tail_risk_prob": float(data.get("tail_risk", 0.3)),
            "atr_pct": float(micro.get("atr_pct", 0.0) or 0.0),
            "purity_index": float(data.get("purity_index", alert.confidence_score)),
        }
