"""Regression tests: emitted signals must be recorded in history/statistics."""

import asyncio
import csv
import json

from api.routes import signals_routes


CSV_FIELDS = [
    "id", "symbol", "direction", "timeframe", "entry_price", "tp_price",
    "sl_price", "tp_pct", "sl_pct", "grade", "status", "pnl_pct",
    "entry_time", "exit_time", "exit_price", "reason",
]


def _write_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        for row in rows:
            writer.writerow(row)


def _write_journal(path, rows):
    with open(path, "w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def _patch_paths(monkeypatch, tmp_path):
    csv_path = tmp_path / "live_trades.csv"
    json_path = tmp_path / "live_trades.json"
    journal_path = tmp_path / "detected_signals.json"
    monkeypatch.setattr(signals_routes, "LIVE_TRADES_CSV_PATH", csv_path)
    monkeypatch.setattr(signals_routes, "LIVE_TRADES_PATH", json_path)
    monkeypatch.setattr(signals_routes, "DETECTED_SIGNALS_PATH", journal_path)
    return csv_path, json_path, journal_path


def _trade(id_, symbol, status, pnl, entry_time, exit_time="", exit_price=""):
    return {
        "id": str(id_),
        "symbol": symbol,
        "direction": "BUY",
        "timeframe": "1h",
        "entry_price": "100",
        "tp_price": "105",
        "sl_price": "98",
        "tp_pct": "5",
        "sl_pct": "2",
        "grade": "BEST DIAMOND",
        "status": status,
        "pnl_pct": str(pnl),
        "entry_time": entry_time,
        "exit_time": exit_time,
        "exit_price": exit_price,
        "reason": "test",
    }


def _journal_row(id_, symbol, timestamp, entry_price=100):
    return {
        "id": id_,
        "symbol": symbol,
        "direction": "SELL",
        "timeframe": "4h",
        "entry_price": entry_price,
        "tp_price": entry_price * 0.95,
        "sl_price": entry_price * 1.02,
        "tp_pct": 5,
        "sl_pct": 2,
        "grade": "BEST DIAMOND",
        "timestamp": timestamp,
        "reason": "journal",
    }


def test_history_uses_status_and_pnl(monkeypatch, tmp_path):
    csv_path, _, _ = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2026-10-20T10:00:00", "2026-10-20T12:00:00", "105"),
        _trade(2, "BBBUSDT", "SL_HIT", -2.0, "2026-10-20T11:00:00", "2026-10-20T13:00:00", "98"),
        _trade(3, "CCCUSDT", "OPEN", 0.0, "2026-10-20T12:00:00"),
    ])

    result = asyncio.run(signals_routes.get_signals_history(limit=50))
    history = {row["symbol"]: row for row in result["history"]}

    assert history["AAAUSDT"]["outcome"] == "TP (سود)"
    assert history["BBBUSDT"]["outcome"] == "SL (حد ضرر)"
    assert history["CCCUSDT"]["outcome"] == "OPEN (در جریان)"
    assert history["AAAUSDT"]["exit_price"] == "105"
    assert history["AAAUSDT"]["time"] == "2026-10-20T12:00:00"
    assert history["BBBUSDT"]["pnl_pct"] == -2.0


def test_performance_records_journal_only_signals(monkeypatch, tmp_path):
    csv_path, _, journal_path = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2026-10-20T10:00:00", "2026-10-20T12:00:00", "105"),
        _trade(2, "BBBUSDT", "SL_HIT", -2.0, "2026-10-20T11:00:00", "2026-10-20T13:00:00", "98"),
        _trade(3, "CCCUSDT", "OPEN", 0.0, "2026-10-20T12:00:00"),
    ])
    _write_journal(journal_path, [
        _journal_row(1, "AAAUSDT", 1792578000),
        _journal_row(2, "BBBUSDT", 1792578100),
        _journal_row(3, "CCCUSDT", 1792578200),
        _journal_row(4, "DDDUSDT", 1792578300, entry_price=20),
    ])

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    result = asyncio.run(signals_routes.get_portfolio_performance(timeframe="all"))

    assert result["signal_stats"]["emitted_total"] == 4
    assert result["signal_stats"]["journal_only_open"] == 1
    assert result["signal_stats"]["open_total"] == 2
    assert result["signal_stats"]["closed_total"] == 2
    assert result["metrics"]["total_trades"] == 2
    assert result["open_signals"] == 2
    assert result["total_signals"] == 4
    assert result["donut_chart"]["data"] == [1, 1, 2]
    assert any(p["symbol"] == "DDDUSDT" for p in result["open_positions"])
    assert result["signal_stats"]["last_emitted_utc"]


def test_live_feed_merges_history_and_excludes_closed(monkeypatch, tmp_path):
    csv_path, _, journal_path = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2026-10-20T10:00:00", "2026-10-20T12:00:00", "105"),
        _trade(2, "BBBUSDT", "OPEN", 0.0, "2026-10-20T11:00:00"),
    ])
    _write_journal(journal_path, [
        _journal_row(1, "AAAUSDT", 1792578000),
        _journal_row(2, "BBBUSDT", 1792578100),
        _journal_row(3, "CCCUSDT", 1792578200, entry_price=20),
    ])

    async def fake_subscription(*args, **kwargs):
        return True

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_check_subscription", fake_subscription)
    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    result = asyncio.run(signals_routes.get_live_open_signals(
        direction=None, limit=20, authorization="Bearer test", db=None))

    symbols = {s["symbol"] for s in result["signals"]}
    assert symbols == {"BBBUSDT", "CCCUSDT"}
    assert result["total_open_signals"] == 2


def test_performance_equity_curve_is_chronological(monkeypatch, tmp_path):
    csv_path, _, _ = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2026-10-20T10:00:00", "2026-10-20T11:00:00", "105"),
        _trade(2, "BBBUSDT", "SL_HIT", -2.0, "2026-10-20T11:00:00", "2026-10-20T12:00:00", "98"),
        _trade(3, "CCCUSDT", "TP_HIT", 3.0, "2026-10-20T12:00:00", "2026-10-20T13:00:00", "103"),
    ])

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    result = asyncio.run(signals_routes.get_portfolio_performance(timeframe="all"))

    assert result["metrics"]["total_trades"] == 3
    assert result["metrics"]["cumulative_pnl_pct"] == 6.0
    assert [p["cumulative_equity"] for p in result["equity_curve"]] == [5.0, 3.0, 6.0]


def test_performance_timeframe_filter_does_not_fall_back(monkeypatch, tmp_path):
    csv_path, _, _ = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2020-01-01T10:00:00", "2020-01-01T11:00:00", "105"),
    ])

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    result = asyncio.run(signals_routes.get_portfolio_performance(timeframe="24h"))

    assert result["metrics"]["total_trades"] == 0
    assert result["total_signals"] == 0
    assert result["donut_chart"]["data"] == [0, 0, 0]


def test_local_trades_prefers_closed_status_over_stale_open(monkeypatch, tmp_path):
    csv_path, json_path, _ = _patch_paths(monkeypatch, tmp_path)
    _write_csv(csv_path, [
        _trade(1, "AAAUSDT", "TP_HIT", 5.0, "2026-10-20T10:00:00", "2026-10-20T12:00:00", "105"),
    ])
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump([
            _trade(1, "AAAUSDT", "OPEN", 0.0, "2026-10-20T10:00:00"),
        ], fh)

    trades = signals_routes._load_local_trades()

    assert len(trades) == 1
    assert trades[0]["status"] == "TP_HIT"


def test_performance_filters_open_trades_and_utc_journal_by_timeframe(monkeypatch, tmp_path):
    import datetime as dt
    csv_path, _, journal_path = _patch_paths(monkeypatch, tmp_path)
    now = dt.datetime.now()
    old_ts = (now - dt.timedelta(days=3)).isoformat()
    recent_entry = (now - dt.timedelta(minutes=25)).isoformat()
    recent_exit = (now - dt.timedelta(minutes=10)).isoformat()
    stale_journal_epoch = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=3)).timestamp()

    _write_csv(csv_path, [
        _trade(1, "OLDOPENUSDT", "OPEN", 0.0, old_ts),
        _trade(2, "OLDCLOSEDUSDT", "TP_HIT", 4.0, old_ts, old_ts, "104"),
        _trade(3, "NEWOPENUSDT", "OPEN", 0.0, recent_entry),
        _trade(4, "NEWTPUSDT", "TP_HIT", 3.5, recent_entry, recent_exit, "103.5"),
    ])
    _write_journal(journal_path, [
        _journal_row(5, "STALEJRNUSDT", stale_journal_epoch, entry_price=50),
    ])

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    res_1h = asyncio.run(signals_routes.get_portfolio_performance(timeframe="1h", no_cache=True))
    assert res_1h["metrics"]["total_trades"] == 1
    assert res_1h["open_signals"] == 1
    assert res_1h["total_signals"] == 2
    assert res_1h["donut_chart"]["data"] == [1, 0, 1]

    res_all = asyncio.run(signals_routes.get_portfolio_performance(timeframe="all", no_cache=True))
    assert res_all["metrics"]["total_trades"] == 2
    assert res_all["open_signals"] == 3


def test_performance_real_drawdown_sharpe_grades_and_daily_sum(monkeypatch, tmp_path):
    import datetime as dt
    csv_path, _, _ = _patch_paths(monkeypatch, tmp_path)
    now = dt.datetime.now()
    rows = []
    # Create 60 closed trades (> 50 threshold that previously forced fake -4.2% and 1.85)
    for i in range(1, 31):
        t_time = (now - dt.timedelta(days=1, minutes=30 - i)).isoformat()
        row = _trade(i, f"GAIN{i}USDT", "TP_HIT", 2.0, t_time, t_time, "102")
        row["grade"] = "💎 BEST DIAMOND (100%)"
        rows.append(row)
    for i in range(31, 61):
        t_time = (now - dt.timedelta(minutes=61 - i)).isoformat()
        row = _trade(i, f"LOSS{i}USDT", "SL_HIT", -3.0, t_time, t_time, "97")
        row["grade"] = "⚠️ SUSPICIOUS (<60%)"
        rows.append(row)
    _write_csv(csv_path, rows)

    async def fake_analytics(force=False):
        return None

    monkeypatch.setattr(signals_routes, "_scanner_analytics", fake_analytics)

    res = asyncio.run(signals_routes.get_portfolio_performance(timeframe="7d", no_cache=True))
    metrics = res["metrics"]
    assert metrics["total_trades"] == 60
    assert metrics["cumulative_pnl_pct"] == -30.0
    assert metrics["max_drawdown_pct"] == -90.0  # 30 * 3% real drop, never clamped to -4.2%
    assert metrics["sharpe_ratio"] < 0.0         # negative mean return, never forced 1.85
    assert res["margin_distribution"] == [0, 0, 50, 50]  # [A, B, C(suspicious), S(diamond)]
    daily_sum = round(sum(d["pnl_pct"] for d in res["daily_table"]), 1)
    assert daily_sum == metrics["cumulative_pnl_pct"]
    assert any(d["max_dd"] < -10.0 for d in res["daily_table"])


def test_history_timeframe_filter_and_skips_corrupt_csv_rows(monkeypatch, tmp_path):
    import datetime as dt
    csv_path, _, _ = _patch_paths(monkeypatch, tmp_path)
    now = dt.datetime.now()
    old_ts = (now - dt.timedelta(days=5)).isoformat()
    recent_ts = (now - dt.timedelta(minutes=15)).isoformat()

    raw_csv = (
        ",".join(CSV_FIELDS) + "\n"
        f"1,OLDUSDT,BUY,1h,100,105,98,5,2,DIAMOND,TP_HIT,5.0,{old_ts},{old_ts},105,ok\n"
        "ectrum Vetted: 1m/3m Safe & Aligned,,,,,,,,,,,,,,,\n"
        "\x00\x00\x00\n"
        f"2,RECENTUSDT,SELL,15m,100,98,105,2,5,EXCELLENT,TP_HIT,2.0,{recent_ts},{recent_ts},98,ok\n"
    )
    csv_path.write_bytes(raw_csv.encode("utf-8"))

    res_1h = asyncio.run(signals_routes.get_signals_history(limit=50, timeframe="1h"))
    assert res_1h["total_records"] == 1
    assert res_1h["history"][0]["symbol"] == "RECENTUSDT"


def test_frontend_dashboard_and_performance_no_stale_hardcodes():
    from pathlib import Path
    static_dir = Path(__file__).resolve().parent.parent / "static"

    if (static_dir / "dashboard.html").exists():
        dash_html = (static_dir / "dashboard.html").read_text(encoding="utf-8")
        assert "pData.metrics.win_rate_pct" in dash_html
        assert "sigData.total_open_signals" in dash_html

    if (static_dir / "performance.html").exists():
        perf_html = (static_dir / "performance.html").read_text(encoding="utf-8")
        assert "perfRequestSeq" in perf_html
        assert "renderClosedTradesTable" in perf_html
        assert "buildRollingDailyData" not in perf_html
        for fake in ("73.2%", "+5106.9%", "17,832", "[0, 5.2, 12.8", "[2.4, 3.1, -1.2"):
            assert fake not in perf_html

    index_html = (static_dir / "index.html").read_text(encoding="utf-8")
    for fake in ("73.2%", "+5106.9%", "17,832"):
        assert fake not in index_html

    if (static_dir / "js" / "app.js").exists():
        app_js = (static_dir / "js" / "app.js").read_text(encoding="utf-8")
        assert "cumulative_pnl_pct || 0) < 4000" not in app_js
        assert "if (points.length < 2) return;" not in app_js
