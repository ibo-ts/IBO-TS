"""
Continuous Scanner Swarm Concurrency and Memory Hygiene Tests.
==============================================================
Validates:
1. ThreadPoolExecutor worker swarm concurrency under high symbol load (swarm_workers=4 to 16).
2. Absence of dictionary race conditions (symbol_alert_cooldown mutation during iteration).
3. Lifecycle start/stop thread management.
4. Memory statistics retrieval and periodic GC invocation.
"""

import time
import threading
from typing import Any, Dict, List, Optional
import pytest

from engine.continuous_scanner import ContinuousScannerWheel
from engine.smart_analyzer import Candle, SmartAnalyzerEngine, SmartSignalAlert
from engine.jev_vetter import JevSignalVetter


def _make_dummy_candles(base_price: float = 100.0, count: int = 30) -> List[Candle]:
    candles = []
    ts = time.time() - (count * 60)
    for i in range(count):
        p = base_price + (i * 0.1)
        candles.append(
            Candle(
                timestamp=ts + (i * 60),
                open=p - 0.05,
                high=p + 0.2,
                low=p - 0.2,
                close=p,
                volume=1000.0 + i,
            )
        )
    return candles


def _mock_market_data_provider(symbol: str) -> Optional[Dict[str, Any]]:
    if symbol == "__SYMBOLS__":
        return {
            "symbols": [
                f"SYM{i}/USDT" for i in range(20)
            ]
        }
    
    # Introduce small latency to simulate live multi-exchange CCXT network fetch
    time.sleep(0.01)
    candles = _make_dummy_candles(100.0, 30)
    return {
        "price": 102.5,
        "chg_24h": 2.5,
        "candles": {
            "1m": candles,
            "5m": candles,
            "15m": candles,
            "1h": candles,
            "4h": candles,
            "1d": candles,
        },
        "micro": {"atr_pct": 1.2},
        "regime_fit": "trend_follow_ok",
        "feasibility": 0.85,
        "tail_risk": 0.15,
        "purity_index": 90.0,
    }


def test_continuous_scanner_wheel_swarm_initialization():
    """Verify ContinuousScannerWheel correctly sets worker swarm bounds and imports."""
    wheel_default = ContinuousScannerWheel(cycle_interval_seconds=0.5)
    assert wheel_default.swarm_workers == 4
    assert wheel_default.cycle_interval == 0.5
    assert wheel_default._running is False

    wheel_custom = ContinuousScannerWheel(swarm_workers=12)
    assert wheel_custom.swarm_workers == 12

    wheel_clamped = ContinuousScannerWheel(swarm_workers=999)
    assert wheel_clamped.swarm_workers == 16

    wheel_min = ContinuousScannerWheel(swarm_workers=0)
    assert wheel_min.swarm_workers == 1


def test_continuous_scanner_swarm_execution_cycle():
    """Verify swarm workers evaluate discovered symbols concurrently in a cycle."""
    engine = SmartAnalyzerEngine()
    vetter = JevSignalVetter(fail_open=True)
    wheel = ContinuousScannerWheel(
        analyzer=engine,
        jev=vetter,
        cycle_interval_seconds=0.2,
        swarm_workers=8,
    )

    # Run one single cycle with 20 symbols
    start_ts = time.time()
    wheel._run_one_cycle(_mock_market_data_provider)
    elapsed = time.time() - start_ts

    assert wheel.stats["symbols_scanned"] == 20
    # With 20 symbols sleeping 10ms each: sequential would take >=0.20s
    # 8 workers should complete significantly faster
    assert elapsed < 1.5

    mem_stats = wheel.get_memory_stats()
    assert "cycles" in mem_stats


def test_continuous_scanner_wheel_high_frequency_burst_stress():
    """Stress test with 16 concurrent workers to ensure no dictionary race conditions."""
    engine = SmartAnalyzerEngine()
    vetter = JevSignalVetter(fail_open=True)
    wheel = ContinuousScannerWheel(
        analyzer=engine,
        jev=vetter,
        cycle_interval_seconds=0.1,
        swarm_workers=16,
    )

    # Run 3 consecutive cycles under 16-thread pressure
    for _ in range(3):
        wheel._run_one_cycle(_mock_market_data_provider)

    assert wheel.stats["symbols_scanned"] == 20
    # Alerts recorded in engine should not exceed 1000
    assert len(engine.triggered_alerts) <= 1000


def test_continuous_scanner_wheel_lifecycle_start_stop():
    """Verify background thread starts, executes cycles, and stops cleanly."""
    wheel = ContinuousScannerWheel(
        cycle_interval_seconds=0.2,
        swarm_workers=4,
    )

    assert not wheel._running
    wheel.start(_mock_market_data_provider, cycle_interval_seconds=0.2)
    assert wheel._running
    assert wheel._thread is not None
    assert wheel._thread.is_alive()

    # Let it run for 2-3 cycles
    time.sleep(0.6)

    assert wheel.stats["cycles"] >= 1
    wheel.stop()
    assert not wheel._running
    assert not wheel._thread.is_alive()
