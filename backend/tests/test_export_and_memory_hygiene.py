"""
Unit and Integration Tests for Google Sheets Exporter and Memory Hygiene.
"""

import csv
import json
import os
import tempfile
from pathlib import Path
import pytest
from httpx import AsyncClient, ASGITransport

from api.app import app
from core.export.gsheets_exporter import GoogleSheetsExporter
from tools.manage_dependencies import check_declared_packages, is_venv_active


@pytest.mark.asyncio
async def test_gsheets_export_endpoints_all_formats():
    """Verify /api/v1/export/gsheets returns valid JSON, CSV, and TSV."""
    from types import SimpleNamespace
    from api.routes.auth_routes import get_current_user

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 0. Export endpoints must never be publicly readable.
        res_anon = await client.get("/api/v1/export/gsheets?tab=all&format=json")
        assert res_anon.status_code == 401

        app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
            id="test-user", email="test@example.com", role="user", is_active=True
        )
        try:
            await _assert_export_formats(client)
        finally:
            app.dependency_overrides.pop(get_current_user, None)


async def _assert_export_formats(client):
    # 1. Test JSON format (Google Sheets API 2D Matrix)
    res_json = await client.get("/api/v1/export/gsheets?tab=all&format=json")
    assert res_json.status_code == 200
    data = res_json.json()
    assert data["status"] == "success"
    assert "values" in data
    assert isinstance(data["values"], list)
    assert "kpis" in data

    # 2. Test CSV format
    res_csv = await client.get("/api/v1/export/gsheets?tab=kpis&format=csv")
    assert res_csv.status_code == 200
    assert "text/csv" in res_csv.headers["content-type"]
    assert "Win Rate (%)" in res_csv.text

    # 3. Test TSV format
    res_tsv = await client.get("/api/v1/export/gsheets?tab=kpis&format=tsv")
    assert res_tsv.status_code == 200
    assert "text/tab-separated-values" in res_tsv.headers["content-type"]
    assert "\t" in res_tsv.text

    # 4. Test Trades direct download
    res_trades = await client.get("/api/v1/export/trades?format=csv")
    assert res_trades.status_code == 200
    assert "ID,Symbol,Direction" in res_trades.text


def test_gsheets_exporter_handles_corrupt_files_and_empty_dirs():
    """Verify exporter never crashes on corrupted or missing files."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        exporter = GoogleSheetsExporter(data_dir=tmp_dir)

        # Non-existent files
        trades = exporter.read_live_trades()
        assert trades == []
        signals = exporter.read_detected_signals()
        assert signals == []

        # Corrupt files
        csv_file = Path(tmp_dir) / "live_trades.csv"
        csv_file.write_text("corrupted,binary,\x00\x00,lines\nbad_row\n", encoding="utf-8")

        json_file = Path(tmp_dir) / "detected_signals.json"
        json_file.write_text("{not valid json\n", encoding="utf-8")

        safe_trades = exporter.read_live_trades()
        assert isinstance(safe_trades, list)

        safe_signals = exporter.read_detected_signals()
        assert isinstance(safe_signals, list)

        kpis = exporter.compute_summary_kpis(safe_trades)
        assert kpis["closed_trades"] == 0
        assert kpis["win_rate_pct"] == 0.0


def test_smart_analyzer_alerts_memory_bound():
    """Verify triggered_alerts in SmartAnalyzerEngine does not grow without bound."""
    from engine.smart_analyzer import SmartAnalyzerEngine, SmartSignalAlert
    import time

    engine = SmartAnalyzerEngine()
    # Simulate triggering 1,200 alerts through engine's thread-safe record_alert method
    for i in range(1200):
        dummy_alert = SmartSignalAlert(
            id=i + 1,
            symbol=f"TEST{i}/USDT",
            direction="BUY",
            entry_price=100.0,
            tp_price=105.0,
            tp_pct=5.0,
            sl_price=95.0,
            sl_pct=5.0,
            grade="DIAMOND",
            matched_grades=["DIAMOND"],
            matched_timeframes=["15m"],
            confidence_score=95.0,
            cycle=1,
            strictness_level=50,
            background_summary="test",
            timestamp=time.time(),
            reason="test",
        )
        engine.record_alert(dummy_alert)

    assert len(engine.triggered_alerts) == 1000
    assert engine.triggered_alerts[-1].id == 1200
    assert engine.triggered_alerts[0].id == 201


def test_dependency_manager_tool():
    """Verify that the dependency manager audit function verifies existing files correctly."""
    repo_root = Path(__file__).resolve().parent.parent.parent
    root_req = repo_root / "requirements.txt"
    assert root_req.exists()

    status = check_declared_packages(root_req)
    assert status["total"] > 20
    # In minimal CI/dev sandboxes some heavy optional deps may be absent.
    env_tolerated_missing = {
        "pillow", "uvicorn", "websockets", "asyncpg", "chromadb", "dkimpy", "gunicorn", "psutil", "psycopg2_binary", "psycopg2-binary"
    }
    missing = set(status["missing"]) - env_tolerated_missing
    assert not missing, f"unexpected missing packages: {sorted(missing)}"
    assert isinstance(is_venv_active(), bool)
