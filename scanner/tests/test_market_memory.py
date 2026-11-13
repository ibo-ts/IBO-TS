from engine.smart_analyzer import SmartSignalAlert
from models import Candle
from market_memory.service import MarketMemoryService


def _alert(signal_id=7):
    return SmartSignalAlert(signal_id, "BTCUSDT", "BUY", 100.0, 101.0, 1.0, 99.0, 1.0,
                            "DIAMOND", ["DIAMOND"], ["1h"], 0.0, 1, 1)


def _candle():
    return Candle(1_700_000_000_000, 1.0, 2.0, 0.5, 0.0, 0.0, 0.0)


def test_snapshot_preserves_zero_and_is_idempotent(tmp_path):
    service = MarketMemoryService(str(tmp_path), enabled=True)
    first = service.capture("standalone", _alert(), {"1h": [_candle()]}, 0.0, 0.0)
    second = service.capture("standalone", _alert(), {"1h": [_candle()]}, 0.0, 0.0)
    rows = list(service._read(service.snapshots_path))
    assert first == second
    assert len(rows) == 1
    assert rows[0]["candles"]["1h"][0]["close"] == 0.0
    assert rows[0]["market_context"]["last_price"] == 0.0


def test_outcomes_are_separate_and_duplicate_safe(tmp_path):
    service = MarketMemoryService(str(tmp_path), enabled=True)
    snapshot_id = service.capture("standalone", _alert(), {"1h": [_candle()]})
    row = {"id": 7, "status": "TP_HIT", "entry_price": "100", "exit_price": "101", "pnl_pct": "1"}
    assert service.observe_outcomes([row]) == 1
    assert service.observe_outcomes([row]) == 0
    snapshot = list(service._read(service.snapshots_path))[0]
    outcome = list(service._read(service.outcomes_path))[0]
    assert outcome["snapshot_id"] == snapshot_id
    assert "outcome" not in snapshot
    assert set(service.features(snapshot)) == {"last_price", "pct_change_24h", "confidence_score", "tp_pct", "sl_pct"}


def test_similarity_uses_only_prior_snapshots(tmp_path):
    service = MarketMemoryService(str(tmp_path), enabled=True)
    old = service.capture("standalone", _alert(1), {"1h": [_candle()]}, 100.0, 1.0)
    current = service.capture("standalone", _alert(2), {"1h": [_candle()]}, 101.0, 1.0)
    current_row = [r for r in service._read(service.snapshots_path) if r["snapshot_id"] == current][0]
    current_row["captured_at_utc"] = "9999-01-01T00:00:00+00:00"
    assert [r["snapshot_id"] for r in service.similar(current_row)] == [old]
    assert service.shadow_report(current_row)["enabled"] is False
