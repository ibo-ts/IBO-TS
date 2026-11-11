"""
Continuous non-stop Scanner Wheel for IBO-TS.
Runs SmartAnalyzerEngine across ALL timeframes, ALL grades, ALL confidence levels
in a continuous loop with zero rest. Each emitted signal passes through Jev vetting
then is published to SignalBus and persisted to journal.
"""

from __future__ import annotations

import os
import time
import threading
import logging
from typing import Any, Callable, Dict, List, Optional

from .smart_analyzer import SmartAnalyzerEngine, SmartSignalAlert, ALL_AVAILABLE_TIMEFRAMES
from .jev_vetter import JevSignalVetter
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