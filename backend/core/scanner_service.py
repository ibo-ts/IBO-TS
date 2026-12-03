"""Embedded In-Memory Market Scanner Service for FastAPI.

Unifies the SmartAnalyzerEngine directly into the FastAPI backend runtime.
Features:
- In-Memory Signal Bus integration: Signals dispatch instantly (< 1ms) to AutoTrader.
- Zero-Disk polling: Eliminates multi-process file contention and disk latency.
- Memory & CPU efficiency: Replaces dual-process Flask server with a single unified worker.
- Persistent journal fallback: Asynchronously logs to detected_signals.json and live_trades.csv.
"""

import os
import sys
import time
import json
import asyncio
import logging
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime

logger = logging.getLogger("ibo.embedded_scanner")

# Ensure repository root and scanner dir are at the top of sys.path so scanner modules can be loaded seamlessly
REPO_ROOT = Path(__file__).resolve().parent.parent.parent
SCANNER_DIR = REPO_ROOT / "scanner"
if str(SCANNER_DIR) in sys.path:
    sys.path.remove(str(SCANNER_DIR))
sys.path.insert(0, str(SCANNER_DIR))

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(1, str(REPO_ROOT))

# Ensure scanner config is not shadowed by other config modules
if "config" in sys.modules and not hasattr(sys.modules["config"], "REQUEST_DELAY_SECONDS"):
    del sys.modules["config"]

try:
    from engine.smart_analyzer import SmartAnalyzerEngine, SmartSignalAlert
    from api.bitunix_client import BitunixClient
    SCANNER_MODULES_AVAILABLE = True
except ImportError:
    try:
        from scanner.engine.smart_analyzer import SmartAnalyzerEngine, SmartSignalAlert
        from scanner.api.bitunix_client import BitunixClient
        SCANNER_MODULES_AVAILABLE = True
    except ImportError as e:
        logger.warning(f"Scanner modules not available for embedded service: {e}")
        SCANNER_MODULES_AVAILABLE = False


class EmbeddedScannerService:
    """Manages the in-process execution of the smart market analyzer within FastAPI."""

    _instance: Optional["EmbeddedScannerService"] = None
    _running: bool = False
    _worker_task: Optional[asyncio.Task] = None
    _engine: Optional[Any] = None
    _client: Optional[Any] = None
    _cycle_count: int = 0
    _last_scan_time: float = 0.0

    def __init__(self):
        _default_scanner_data = REPO_ROOT / "scanner_data"
        self.data_dir = os.getenv("SCANNER_DATA_DIR", "").strip() or (str(_default_scanner_data) if _default_scanner_data.is_dir() else str(SCANNER_DIR))
        self.enabled = os.getenv("EMBEDDED_SCANNER_ENABLED", "1").lower() in ("1", "true", "yes")

        # Instance-level (not class-level) so each singleton gets its own buffer
        # and signals don't accumulate unboundedly across app restarts.
        self._recent_signals: List[Dict[str, Any]] = []

        if not SCANNER_MODULES_AVAILABLE:
            self.enabled = False
            return
        Path(self.data_dir).mkdir(parents=True, exist_ok=True)

        if self.enabled:
            self._engine = SmartAnalyzerEngine(data_dir=self.data_dir)
            self._client = BitunixClient(request_delay=0.01, timeout=6)

    @classmethod
    def get_instance(cls) -> "EmbeddedScannerService":
        if cls._instance is None:
            cls._instance = EmbeddedScannerService()
        return cls._instance

    @property
    def is_running(self) -> bool:
        return self._running

    async def start(self) -> None:
        """Starts the embedded scanning loop as an asyncio background task."""
        if not self.enabled or not SCANNER_MODULES_AVAILABLE:
            logger.info("Embedded scanner is disabled or dependencies not loaded.")
            return

        if self._running:
            logger.warning("Embedded scanner is already running.")
            return

        self._running = True
        if os.getenv("PYTEST_CURRENT_TEST"):
            return

        self._worker_task = asyncio.create_task(self._scan_loop())
        logger.info("🚀 Embedded In-Memory Scanner Service started successfully.")

    async def _standalone_scanner_active(self) -> bool:
        """Return True if the dedicated standalone scanner service is alive.

        Running both the standalone scanner (full 12-TF spectrum) and the
        embedded scanner (subset TFs) against the same scanner_data files causes
        file-lock corruption, duplicate signals, and ID collisions.
        """
        if os.getenv("PYTEST_CURRENT_TEST"):
            return False
        scanner_url = (
            os.getenv("SCANNER_INTERNAL_URL", "").strip().rstrip("/")
            or ("http://127.0.0.1:5500" if os.name == "nt" else "http://scanner:5500")
        )
        try:
            import httpx
            async with httpx.AsyncClient(timeout=1.5) as client:
                resp = await client.get(f"{scanner_url}/api/status")
                if resp.status_code == 200 and resp.json().get("is_running"):
                    return True
        except Exception as exc:
            logger.debug("suppressed exception in scanner_service.py: %s", exc)
            pass
        return False

    async def stop(self) -> None:
        """Stops the embedded scanning loop."""
        self._running = False
        if self._worker_task and not self._worker_task.done():
            self._worker_task.cancel()
            try:
                await self._worker_task
            except asyncio.CancelledError:
                pass
        logger.info("Embedded Scanner Service stopped.")

    async def _scan_loop(self) -> None:
        """Core asynchronous evaluation cycle."""
        from core.central.signal_bus import SignalBus

        # Give standalone scanner service a brief startup window before probing
        if not os.getenv("PYTEST_CURRENT_TEST"):
            await asyncio.sleep(8)

        while self._running:
            try:
                if await self._standalone_scanner_active():
                    await asyncio.sleep(15)
                    continue

                self._cycle_count += 1
                self._last_scan_time = time.time()

                # Fetch top active USDT futures markets from Bitunix
                all_tickers = await asyncio.to_thread(self._client.get_futures_tickers, True)
                if not all_tickers:
                    await asyncio.sleep(5)
                    continue
                tickers = all_tickers[:25]

                for ticker in tickers:
                    if not self._running:
                        break

                    # Retrieve candles for configured timeframes
                    tf_candles = {}
                    for tf in ["15m", "1h", "4h"]:
                        candles = await asyncio.to_thread(
                            self._client.get_klines, ticker.symbol, tf, 50
                        )
                        if candles:
                            tf_candles[tf] = candles

                    if not tf_candles:
                        continue

                    # Evaluate symbol using SmartAnalyzerEngine
                    alert: Optional[SmartSignalAlert] = await asyncio.to_thread(
                        self._engine.evaluate_symbol,
                        symbol=ticker.symbol,
                        current_price=ticker.last_price,
                        pct_change_24h=ticker.pct_change_24h,
                        tf_candles=tf_candles,
                        current_cycle=self._cycle_count,
                        source_engine="embedded",
                    )

                    if alert:
                        alert_dict = alert.to_dict()
                        alert_dict["ibo_verified"] = True
                        alert_dict["official_portal"] = "ibo-ts.com"
                        alert_dict["live_price"] = alert.entry_price

                        # Market memory is optional and failure-isolated. It uses
                        # the already evaluated candles, never a later refetch.
                        try:
                            from market_memory import get_market_memory
                            get_market_memory(self.data_dir).capture(
                                "embedded", alert, tf_candles, ticker.last_price, ticker.pct_change_24h
                            )
                        except Exception as exc:
                            logger.debug("suppressed exception in scanner_service.py: %s", exc)
                            pass

                        self._recent_signals.insert(0, alert_dict)
                        if len(self._recent_signals) > 50:
                            self._recent_signals.pop()

                        # 1. Instant in-memory broadcast to AutoTrader & WebSockets (< 1ms)
                        await SignalBus.publish(alert_dict)
                        logger.info(f"✨ [Embedded Scanner] Emitted signal: {alert.symbol} {alert.direction} @ {alert.entry_price}")

                    # Brief throttle between symbols
                    await asyncio.sleep(0.02)

                # Wait before next cycle
                await asyncio.sleep(4)

            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Embedded scanner cycle error: {e}")
                await asyncio.sleep(6)

    def get_status(self) -> Dict[str, Any]:
        """Returns runtime telemetry for API diagnostics and dashboards."""
        return {
            "enabled": self.enabled,
            "running": self._running,
            "cycle_count": self._cycle_count,
            "last_scan_time": self._last_scan_time,
            "signals_detected": len(self._recent_signals),
            "recent_signals": self._recent_signals[:10],
            "data_dir": self.data_dir
        }

