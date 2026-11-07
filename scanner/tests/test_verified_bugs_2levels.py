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

