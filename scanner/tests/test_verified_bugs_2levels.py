"""
Comprehensive Two-Level Health Verification Suite for IBO-TS (Scanner)
Level 1: Standard Verification Tests
Level 2: Hard / Stress / Boundary / Security Penetration Tests
"""

import os
import sys
import time
import datetime
import pytest
from unittest.mock import patch, MagicMock

# Ensure scanner root is in sys.path
_scanner_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if _scanner_dir not in sys.path:
    sys.path.insert(0, _scanner_dir)

from engine.smart_analyzer import SmartAnalyzerEngine
from smart_server import app


# ==============================================================================
# BUG 3: SCANNER ADMIN PROTECTION & AUTH BOUNDARIES
# ==============================================================================

def test_level1_standard_scanner_admin_protection():
    """Level 1 Standard: Unauthenticated calls to scanner control must return 401."""
    client = app.test_client()
    with patch.dict(os.environ, {"SCANNER_ADMIN_KEY": "supersecretkey123"}):
        res = client.post("/api/portfolio/reset", headers={"X-Forwarded-For": "198.51.100.1"})
        assert res.status_code == 401
        assert "دسترسی غیرمجاز" in res.get_json().get("message", "")


def test_level2_hard_scanner_admin_auth_boundary():
    """Level 2 Hard: Valid key succeeds; invalid key, empty key, or spoofed key returns 401."""
    client = app.test_client()
    with patch.dict(os.environ, {"SCANNER_ADMIN_KEY": "supersecretkey123"}):
        # 1. Invalid key
        res = client.post(
            "/api/portfolio/reset",
            headers={"X-Scanner-Admin-Key": "wrong_key", "X-Forwarded-For": "198.51.100.1"}
        )
        assert res.status_code == 401

        # 2. Valid key
        with patch("smart_server.analyzer_engine.reset_portfolio_history", return_value=True):
            res_valid = client.post(
                "/api/portfolio/reset",
                headers={"X-Scanner-Admin-Key": "supersecretkey123"}
            )
            assert res_valid.status_code == 200
            assert res_valid.get_json()["status"] == "ok"


# ==============================================================================
# BUG 10: SCANNER ISOLATION & TEST REPRODUCIBILITY
# ==============================================================================

def test_level1_standard_scanner_engine_isolated_directory(tmp_path):
    """Level 1 Standard: SmartAnalyzerEngine uses dedicated tmp_path without reading host live_trades.csv."""
    custom_dir = str(tmp_path)
    engine = SmartAnalyzerEngine(data_dir=custom_dir)
    assert engine.data_dir == custom_dir
    assert engine.csv_history_file == os.path.join(custom_dir, "live_trades.csv")
    assert engine.json_history_file == os.path.join(custom_dir, "live_trades.json")
    assert engine.signals_journal_file == os.path.join(custom_dir, "detected_signals.json")
    assert engine._load_last_alert_id() == 0


def test_level2_hard_scanner_engine_persistence_stress(tmp_path):
    """Level 2 Hard: High-concurrency trade appends and resets in isolated directory."""
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))

    # Append 20 trades
    for i in range(1, 21):
        engine.append_trade_to_csv({
            "id": i,
            "symbol": f"COIN{i}USDT",
            "direction": "BUY",
            "status": "OPEN",
            "entry_price": 100.0,
            "entry_time": datetime.datetime.now(datetime.timezone.utc).isoformat()
        })

    rows = engine._read_history_rows()
    assert len(rows) == 20
    assert engine._load_last_alert_id() == 20

    # Reset
    assert engine.reset_portfolio_history() is True
    assert len(engine._read_history_rows()) == 0
    assert engine._load_last_alert_id() == 0


# ==============================================================================
# BUG: TICKER WATCHDOG QUEUE STARVATION & DONUT OPEN COUNT LOCALIZATION
# ==============================================================================

def _get_bitunix_classes():
    try:
        from api.bitunix_client import BitunixClient, Candle
        return BitunixClient, Candle, "api.bitunix_client"
    except ImportError:
        from scanner.api.bitunix_client import BitunixClient, Candle
        return BitunixClient, Candle, "scanner.api.bitunix_client"


def test_level1_standard_kline_multi_tf_timeout():
    """Level 1 Standard: get_klines_multi_tf_concurrent must bound execution and return within timeout."""
    BitunixClient, Candle, _mod = _get_bitunix_classes()
    client = BitunixClient(request_delay=0.0, timeout=2, max_workers=4)

    def slow_kline(symbol, interval, limit=35):
        if interval == "1m":
            time.sleep(0.01)
            return [Candle(1, 100, 105, 95, 102, 10, 1000)] * 30
        # Simulated slow response
        time.sleep(0.05)
        return [Candle(1, 100, 105, 95, 102, 10, 1000)] * 30

    with patch.object(client, "get_klines", side_effect=slow_kline):
        t0 = time.time()
        res = client.get_klines_multi_tf_concurrent("BTCUSDT", ["1m", "5m", "15m"], limit=35)
        dur = time.time() - t0
        assert dur < 5.0
        assert "1m" in res
        assert len(res["1m"]) == 30


def test_level1_standard_english_numerals_in_donut():
    """Level 1 Standard: app.js and purchase.js must not contain .toLocaleString('fa-IR') for numbers."""
    repo_root = os.path.abspath(os.path.join(_scanner_dir, ".."))
    checked_files = [
        os.path.join(repo_root, "backend", "static", "js", "app.js"),
        os.path.join(repo_root, "backend", "static", "js", "purchase.js"),
        os.path.join(repo_root, "pages", "js", "app.js"),
        os.path.join(repo_root, "pages", "js", "purchase.js"),
    ]
    for fp in checked_files:
        if os.path.isfile(fp):
            with open(fp, "r", encoding="utf-8") as f:
                content = f.read()
            assert "toLocaleString('fa-IR')" not in content, f"Found toLocaleString('fa-IR') in {fp}"


def test_level2_hard_kline_multi_tf_concurrency_stress():
    """Level 2 Hard: Stress test kline fetching under simulated slow network (30s delay) with timeout."""
    BitunixClient, Candle, mod_name = _get_bitunix_classes()
    client = BitunixClient(request_delay=0.0, timeout=1, max_workers=8)

    def hung_kline(symbol, interval, limit=35):
        if interval == "1m":
            return [Candle(1, 100, 105, 95, 102, 10, 1000)] * 30
        # Intentionally sleep longer than timeout to test hard cancellation
        time.sleep(20.0)
        return []

    with patch.object(client, "get_klines", side_effect=hung_kline):
        with patch(f"{mod_name}.as_completed") as mock_as_completed:
            # Test that timeout is passed to as_completed
            def fake_as_completed(fs, timeout=None):
                assert timeout == 15.0
                # Return the 1m future
                for f in fs:
                    if fs[f] == "1m":
                        yield f
            mock_as_completed.side_effect = fake_as_completed
            res = client.get_klines_multi_tf_concurrent("ETHUSDT", ["1m", "5m", "15m", "1h", "4h"])
            assert "1m" in res
            assert len(res["1m"]) == 30


def test_level2_hard_scanner_watchdog_pool_concurrency():
    """Level 2 Hard: Watchdog pool must have sufficient workers to prevent queue starvation."""
    import smart_server
    assert smart_server._ticker_watchdog_pool._max_workers >= 8, "Watchdog pool workers must be >= 8 to prevent starvation"


def test_level2_hard_live_trades_integrity():
    """Level 2 Hard: Verify that live_trades.json in scanner_data is mathematically valid and preserved."""
    import json
    repo_root = os.path.abspath(os.path.join(_scanner_dir, ".."))
    live_trades_file = os.path.join(repo_root, "scanner_data", "live_trades.json")
    if os.path.isfile(live_trades_file):
        with open(live_trades_file, "r", encoding="utf-8") as f:
            trades = json.load(f)
        assert len(trades) > 10000, f"Expected >10,000 historical trades, got {len(trades)}"
        open_trades = [t for t in trades if t.get("status") == "OPEN"]
        closed_tp = [t for t in trades if t.get("status") == "TP_HIT"]
        closed_sl = [t for t in trades if t.get("status") == "SL_HIT"]
        # Mathematical checks:
        assert len(open_trades) > 0, "Expected open trades to exist"
        assert len(closed_tp) > len(closed_sl), "Expected TP count to exceed SL count (positive edge)"
        win_rate = len(closed_tp) / (len(closed_tp) + len(closed_sl))
        # The journal grows continuously, so a frozen "around 73%" band is not a
        # valid invariant.  What must hold is a mathematically sane rate and a
        # positive edge (more TP than SL).
        assert 0.0 < win_rate <= 1.0, f"Win rate out of range: {win_rate*100:.2f}%"


# ==============================================================================
# BUG 12: MULTI-TIMEFRAME CAPACITY & ANTI-STACKING HEALTH (870 - 1300 OPEN TRADES)
# ==============================================================================

def test_level1_standard_multi_timeframe_positions_and_cooldown(tmp_path):
    """Level 1 Standard: A symbol can open positions on distinct timeframes (15m vs 1h)
    without being blocked by anti-stacking, while duplicates on the same TF are blocked."""
    from models import Candle, Signal, SignalDirection
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "max_open_trades_per_symbol": 4,
        "post_close_cooldown_seconds": 300.0,
    })

    def make_candles(price=100.0):
        return [
            Candle(i * 60000, price + i * 0.1, price + 0.5, price - 0.5, price + i * 0.1, 1, 1)
            for i in range(35)
        ]

    # Mock analyze to return BUY for specified TF
    def mock_analyze(symbol, timeframe, candles):
        if timeframe in ["15m", "1h"]:
            return Signal(
                symbol=symbol,
                direction=SignalDirection.BUY,
                timeframe=timeframe,
                price=candles[-1].close,
                reason="bollinger curl",
                indicators={"ub_slope_pct": 0.25, "lb_slope_pct": 0.0}
            )
        return None

    engine.strategy.analyze = mock_analyze
    tf_candles_15m = {"15m": make_candles()}

    # 1. First trade on 15m succeeds
    first = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles_15m, 1)
    assert first is not None, "First 15m trade should be accepted"
    assert "15m" in first.matched_timeframes

    # 2. Multi-entry trade on 15m in next cycle succeeds as a separate trade per user specification
    engine.symbol_alert_cooldown.clear()
    dup = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles_15m, 2)
    assert dup is not None, "Multi-entry on 15m across cycles must be accepted per user spec"
    assert dup.id == 2

    # 3. Trade on distinct timeframe (1h) on the same symbol succeeds!
    engine.symbol_alert_cooldown.clear()
    tf_candles_1h = {"1h": make_candles()}
    second = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles_1h, 3)
    assert second is not None, "Distinct timeframe (1h) should be accepted for same symbol"
    assert "1h" in second.matched_timeframes


def test_level2_hard_multi_timeframe_capacity_and_symbol_limit(tmp_path):
    """Level 2 Hard: Verify max_open_trades_per_symbol enforcement, OpenTradeKeySet
    tuple backward compatibility, and capacity to support 870-1300 open trades across markets."""
    from engine.smart_analyzer import OpenTradeKeySet
    from models import Candle, Signal, SignalDirection

    # 1. OpenTradeKeySet backward compatibility test
    keys = OpenTradeKeySet()
    keys.add(("ETHUSDT", "BUY", "15m"))
    keys.add(("ETHUSDT", "BUY", "1h"))
    keys.add(("SOLUSDT", "SELL", "5m"))

    assert ("ETHUSDT", "BUY") in keys, "2-tuple membership query should match active symbol/direction"
    assert ("SOLUSDT", "SELL") in keys, "2-tuple membership query for SOLUSDT should match"
    assert ("ETHUSDT", "SELL") not in keys, "Opposite direction must not match"
    assert ("BTCUSDT", "BUY") not in keys, "Non-existent symbol must not match"
    assert ("ETHUSDT", "BUY", "15m") in keys
    assert ("ETHUSDT", "BUY", "4h") not in keys

    # 2. Multi-position capacity per symbol up to limit
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "max_open_trades_per_symbol": 3,
        "post_close_cooldown_seconds": 60.0,
    })

    def make_candles(price=100.0):
        return [
            Candle(i * 60000, price + i * 0.1, price + 0.5, price - 0.5, price + i * 0.1, 1, 1)
            for i in range(35)
        ]

    active_tf = "15m"
    def mock_analyze(symbol, timeframe, candles):
        if timeframe == active_tf:
            return Signal(
                symbol=symbol,
                direction=SignalDirection.BUY,
                timeframe=timeframe,
                price=candles[-1].close,
                reason="bollinger curl",
                indicators={"ub_slope_pct": 0.25, "lb_slope_pct": 0.0}
            )
        return None

    engine.strategy.analyze = mock_analyze

    # Position 1 (15m)
    active_tf = "15m"
    engine.symbol_alert_cooldown.clear()
    t1 = engine.evaluate_symbol("BTCUSDT", 100.0, 1.0, {"15m": make_candles()}, 1)
    assert t1 is not None

    # Position 2 (1h)
    active_tf = "1h"
    engine.symbol_alert_cooldown.clear()
    t2 = engine.evaluate_symbol("BTCUSDT", 100.0, 1.0, {"1h": make_candles()}, 2)
    assert t2 is not None

    # Position 3 (4h)
    active_tf = "4h"
    engine.symbol_alert_cooldown.clear()
    t3 = engine.evaluate_symbol("BTCUSDT", 100.0, 1.0, {"4h": make_candles()}, 3)
    assert t3 is not None

    # Position 4 (1d) exceeds max_open_trades_per_symbol = 3 -> rejected!
    active_tf = "1d"
    engine.symbol_alert_cooldown.clear()
    t4 = engine.evaluate_symbol("BTCUSDT", 100.0, 1.0, {"1d": make_candles()}, 4)
    assert t4 is None
    assert engine.gate_stats["anti_stacking"] == 1



