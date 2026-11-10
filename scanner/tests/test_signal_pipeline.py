"""Regression tests for the scanner signal -> persistence -> dashboard path."""

import csv
import json
import os
import sys

SCANNER_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCANNER_ROOT not in sys.path:
    sys.path.insert(0, SCANNER_ROOT)

from engine.smart_analyzer import SmartAnalyzerEngine  # noqa: E402
from models import Candle, Signal, SignalDirection  # noqa: E402


CONFIG = {
    "selected_timeframes": [
        "1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d",
    ],
    "strictness_percent": 15,
    "required_grade_contains": "DIAMOND",
    "sl_multiplier": 2.0,
    "auto_targets": True,
    "tp_pct": 0.75,
    "sl_pct": 10.0,
    "sound_enabled": False,
    "post_close_cooldown_seconds": 14400,
}


def _candles():
    out = []
    for i in range(40):
        price = 100 + i * 0.1
        out.append(Candle(
            timestamp=i * 60000,
            open=price,
            high=price + 0.5,
            low=price - 0.5,
            close=price,
            base_volume=1,
            quote_volume=1,
        ))
    return out


def _engine(tmp_path, monkeypatch, direction=SignalDirection.BUY):
    monkeypatch.chdir(tmp_path)
    config_path = tmp_path / "smart_analyzer_config.json"
    config_path.write_text(json.dumps(CONFIG), encoding="utf-8")
    monkeypatch.setenv("SMART_ANALYZER_CONFIG_FILE", str(config_path))
    monkeypatch.setenv("SCANNER_DATA_DIR", str(tmp_path))

    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "required_grade_contains": "DIAMOND",
        "sl_multiplier": 2.0,
        "auto_targets": True,
        "post_close_cooldown_seconds": 14400,
    })

    def fake_analyze(symbol, timeframe, candles):
        return Signal(
            symbol=symbol,
            direction=direction,
            timeframe=timeframe,
            price=candles[-1].close,
            reason="synthetic",
            indicators={"ub_slope_pct": 0.2, "lb_slope_pct": 0.0},
        )

    engine.strategy.analyze = fake_analyze
    tf_candles = {tf: _candles() for tf in engine.get_calculation_timeframes()}
    return engine, tf_candles


def _rows():
    with open("live_trades.csv", encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def test_anti_stacking_and_id_persistence(tmp_path, monkeypatch):
    engine, tf_candles = _engine(tmp_path, monkeypatch)

    first = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles, 1)
    assert first is not None and first.id == 1
    assert len(_rows()) == 1

    engine.symbol_alert_cooldown.clear()
    assert engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles, 2) is None
    assert engine.gate_stats["anti_stacking"] == 1
    assert len(_rows()) == 1

    analytics = engine.get_portfolio_analytics(
        current_prices={"BTCUSDT": first.tp_price + 0.01}
    )
    assert analytics["tp_hits"] == 1
    assert ("BTCUSDT", "BUY") not in engine._open_trade_keys

    restarted = SmartAnalyzerEngine(data_dir=str(tmp_path))
    assert restarted.alert_counter == 1
    assert ("BTCUSDT", "BUY") not in restarted._open_trade_keys


def test_post_close_cooldown_blocks_before_write(tmp_path, monkeypatch):
    engine, tf_candles = _engine(tmp_path, monkeypatch)
    first = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles, 1)
    assert first is not None

    engine.get_portfolio_analytics(current_prices={"BTCUSDT": first.tp_price + 0.01})
    engine.symbol_alert_cooldown.clear()
    rows_before = len(_rows())

    assert engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles, 2) is None
    assert engine.gate_stats["post_close_cooldown"] == 1
    assert len(_rows()) == rows_before


def test_reset_clears_journal_and_history(tmp_path, monkeypatch):
    engine, tf_candles = _engine(tmp_path, monkeypatch)
    alert = engine.evaluate_symbol("BTCUSDT", 104.0, 1.2, tf_candles, 1)
    assert alert is not None

    journal = tmp_path / "detected_signals.json"
    journal.write_text(json.dumps(alert.to_dict()) + "\n", encoding="utf-8")

    assert engine.reset_portfolio_history()
    assert _rows() == []
    assert journal.read_text(encoding="utf-8") == ""
    assert engine.alert_counter == 0
    assert engine.get_portfolio_analytics()["total_signals"] == 0


def test_read_history_rows_ignores_nul_and_corrupt_csv_lines(tmp_path, monkeypatch):
    engine, _ = _engine(tmp_path, monkeypatch)
    corrupt_csv = (
        "id,symbol,direction,timeframe,entry_price,tp_price,sl_price,tp_pct,sl_pct,grade,status,pnl_pct,entry_time,exit_time,exit_price,reason\n"
        "1,BTCUSDT,BUY,15m,100,101,95,1.0,5.0,DIAMOND,TP_HIT,1.0,2026-11-08T10:00:00,2026-11-08T11:00:00,101,ok\n"
        "ectrum Vetted: 1m/3m Safe & Aligned,,,,,,,,,,,,,,,\n"
        "\x00\x00\x00\x00\n"
        "2,ETHUSDT,SELL,1h,200,198,210,1.0,5.0,DIAMOND,OPEN,0.0,2026-11-08T12:00:00,,,ok\n"
    )
    with open(engine.csv_history_file, "wb") as fh:
        fh.write(corrupt_csv.encode("utf-8"))

    rows = engine._read_history_rows()
    assert len(rows) == 2
    assert {r["symbol"] for r in rows} == {"BTCUSDT", "ETHUSDT"}
