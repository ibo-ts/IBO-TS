"""
Continuous non-stop Scanner Wheel for IBO-TS.
Runs SmartAnalyzerEngine across ALL timeframes, ALL grades, ALL confidence levels
in a continuous loop with zero rest. Each emitted signal passes through Jev vetting
then is published to SignalBus and persisted to journal.
"""

from __future__ import annotations

import json
import os
import sys
import time
import threading
import logging
from typing import Any, Callable, Dict, List, Optional

from .rate_limiter import MultiExchangeRateLimiter
from .smart_analyzer import ALL_AVAILABLE_TIMEFRAMES, SmartAnalyzerEngine
from .jev_vetter import JevSignalVetter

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
        jev: Optional[JevSignalVetter] = None,
        cycle_interval_seconds: float = 1.0,
        strictness_percent: int = 1,
        emit_all_grades: bool = True,
        fail_open: bool = False,
    ):
        self.analyzer = analyzer or SmartAnalyzerEngine()
        self.jev = jev or JevSignalVetter(fail_open=fail_open)

        cfg = self.analyzer.config
        cfg.update({
            "strictness_percent": max(0, min(100, int(strictness_percent))),
            "grade_diamond": True,
            "grade_excellent": True,
            "grade_balanced": True,
            "grade_suspicious": True,
            "required_grade_contains": "",
            "enable_jev_vetting": True,
            "jev_fail_open": fail_open,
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
            "jev_approved": 0,
            "jev_rejected": 0,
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
                self.stats["cycles"] += 1
                self.stats["last_cycle_ts"] = time.time()

            elapsed = time.time() - cycle_start
            sleep_for = max(0.0, self.cycle_interval - elapsed)
            if sleep_for > 0:
                time.sleep(sleep_for)

    def _run_one_cycle(self, market_data_provider: Callable[[str], Optional[Dict[str, Any]]]) -> None:
        try:
            self.analyzer.reload_config_if_changed()
        except Exception:
            pass

        cfg = self.analyzer.config
        cfg["post_close_cooldown_seconds"] = 0.0
        cfg["required_grade_contains"] = ""

        symbols = self._discover_symbols(market_data_provider)
        self.stats["symbols_scanned"] = len(symbols)

        for symbol in symbols:
            try:
                data = market_data_provider(symbol)
                if not data:
                    continue
                self._process_symbol(symbol, data)
            except Exception as exc:  # noqa: BLE001
                logger.debug(f"Skipping symbol {symbol}: {exc}")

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

        self.analyzer.symbol_alert_cooldown[symbol] = 0.0
        alert: Optional[SmartSignalAlert] = self.analyzer.evaluate_symbol(
            symbol=symbol,
            current_price=price,
            pct_change_24h=chg_24h,
            tf_candles=tf_candles,
            current_cycle=self.stats["cycles"],
        )

        if alert is None:
            return

        jev_state = self._extract_jev_state(alert, data)
        jev_verdict = self.jev.vet(jev_state)

        if not jev_verdict.get("approve", False):
            with self._lock:
                self.stats["jev_rejected"] += 1
            logger.info(
                f"JEV REJECT {symbol} {alert.direction} "
                f"reason={jev_verdict.get('reason')} tail={jev_verdict.get('tail_risk_prob')} "
                f"feas={jev_verdict.get('tp_sl_feasibility')}"
            )
            return

        if jev_verdict.get("suggested_tp_pct"):
            try:
                alert.tp_pct = float(jev_verdict["suggested_tp_pct"])
            except Exception:
                pass
        if jev_verdict.get("suggested_sl_pct"):
            try:
                alert.sl_pct = float(jev_verdict["suggested_sl_pct"])
            except Exception:
                pass

        alert.background_summary = (
            f"{alert.background_summary} | Jev={jev_verdict.get('decision')} "
            f"conf={jev_verdict.get('confidence')} TP={jev_verdict.get('suggested_tp_pct')} "
            f"SL={jev_verdict.get('suggested_sl_pct')}"
        )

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
            "jeV_decision": jev_verdict.get("decision"),
            "jeV_confidence": jev_verdict.get("confidence"),
            "jeV_tp": jev_verdict.get("suggested_tp_pct"),
            "jeV_sl": jev_verdict.get("suggested_sl_pct"),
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
            self.stats["jev_approved"] += 1

        logger.info(
            f"SIGNAL {symbol} {alert.direction} grade={alert.grade} "
            f"TP={alert.tp_pct}% SL={alert.sl_pct}% Jev={jev_verdict.get('decision')}"
        )

    def _refresh_discovered_symbols(self) -> None:
        """Pull symbols from all exchange discovery classes and store them."""
        from .multi_exchange_clients import discover_all_symbols, DISCOVERY_REGISTRY
        try:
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

    def _wheel_loop(self, market_data_provider: Callable[[str], Optional[Dict[str, Any]]]) -> None:
        """Main continuous scanning loop.

        Cycles through all discovered symbols from all exchanges,
        respects the multi-exchange rate limiter, runs SmartAnalyzerEngine
        across all timeframes, vets through Jev, and emits approved signals.
        """
        logger.info("ContinuousScannerWheel _wheel_loop started")
        while self._running:
            cycle_start = time.time()
            self.stats["cycles"] += 1
            total_symbols = 0
            for exchange, symbols in self.discovered_symbols.items():
                total_symbols += len(symbols)
                # Rate limit per exchange: 3% of free-tier quota
                # The rate_limiter will sleep if needed to stay within limits
                for symbol in symbols:
                    if not self._running:
                        break
                    # Acquire rate limit token (will block if needed)
                    self.rate_limiter.acquire(exchange)
                    try:
                        # Get market data via the provided market_data_provider
                        md = market_data_provider(symbol)
                        if md is None:
                            # No data available for this symbol right now
                            continue
                        # Run SmartAnalyzerEngine across all timeframes
                        for tf in FULL_TIMEFRAMES:
                            if not self._running:
                                break
                            try:
                                analysis = self.analyzer.evaluate_symbol(
                                    symbol=symbol,
                                    current_price=md.get("price"),
                                    pct_change_24h=md.get("chg_24h", 0.0),
                                    tf_candles=md.get("candles", []),
                                    current_cycle=self.stats["cycles"],
                                )
                                # Pass through Jev vetting
                                jev_verdict = self.jev.vet(analysis)
                                if jev_verdict.get("approve", False):
                                    # Build signal alert
                                    alert = SmartSignalAlert(
                                        symbol=symbol,
                                        direction=analysis.get("direction", "BUY"),
                                        grade=analysis.get("grade", "BALANCED"),
                                        tp_pct=analysis.get("tp_pct", 0.0),
                                        sl_pct=analysis.get("sl_pct", 0.0),
                                        confidence_score=analysis.get("confidence_score", 0.0),
                                        matched_timeframes=analysis.get("matched_timeframes", []),
                                        jeV_decision=jev_verdict.get("decision"),
                                        jeV_confidence=jev_verdict.get("confidence"),
                                        jeV_tp=jev_verdict.get("suggested_tp_pct"),
                                        jeV_sl=jev_verdict.get("suggested_sl_pct"),
                                        cycle=self.stats["cycles"],
                                        timestamp=time.time(),
                                        reason=jev_verdict.get("reason", ""),
                                    )
                                    # Publish the signal (non-blocking)
                                    try:
                                        self._publish_signal_sync(alert.__dict__)
                                    except Exception as e:
                                        logger.debug(f"SignalBus publish failed for {symbol}: {e}")
                                    # Update stats within lock
                                    with self._lock:
                                        self.stats["signals_emitted"] += 1
                                        self.stats["jev_approved"] += 1
                                    # Small sleep to avoid hammering in rapid succession
                                    time.sleep(0.05)
                            except Exception as e:
                                logger.debug(f"Analysis error for {symbol}/{tf}: {e}")
                    except Exception as e:
                        logger.warning(f"Rate limit or data error for {symbol} on {exchange}: {e}")
                    # Brief pause between symbols to avoid tight loop
                    time.sleep(0.01)
            # After scanning all symbols once, update symbols_scanned
            with self._lock:
                self.stats["symbols_scanned"] = total_symbols
            # Log cycle time
            cycle_duration = time.time() - cycle_start
            if cycle_duration > 5.0:
                logger.warning(f"Wheel cycle took {cycle_duration:.1f}s (>{self.cycle_interval}s interval)")
            # Sleep to respect the cycle interval (minimum 0.2s)
            elapsed = time.time() - cycle_start
            if self.cycle_interval > elapsed:
                time.sleep(max(0.1, self.cycle_interval - elapsed))
        logger.info("ContinuousScannerWheel _wheel_loop stopped")

    @staticmethod
    def _extract_jev_state(alert: SmartSignalAlert, data: Dict[str, Any]) -> Dict[str, Any]:
        micro = data.get("micro") or {}
        return {
            "regime_fit": data.get("regime_fit", "mean_reversion_ok"),
            "tp_sl_feasibility": float(data.get("feasibility", alert.confidence_score / 100.0)),
            "tail_risk_prob": float(data.get("tail_risk", 0.3)),
            "atr_pct": float(micro.get("atr_pct", 0.0) or 0.0),
            "purity_index": float(data.get("purity_index", alert.confidence_score)),
        }
