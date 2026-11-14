"""
8-Level Progressive 2x Stress & Verification Suite (Scanner + Jev Vetter)
=======================================================================
Scale factor doubles cleanly at every level: 1x -> 2x -> 4x -> 8x -> 16x -> 32x -> 64x -> 128x.
"""

import csv
import os
import sys
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone, timedelta

import pytest

SCANNER_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if SCANNER_ROOT not in sys.path:
    sys.path.insert(0, SCANNER_ROOT)

from models import Candle, Signal, SignalDirection  # noqa: E402
from engine.smart_analyzer import SmartAnalyzerEngine  # noqa: E402
from engine.jev_vetter import JevSignalVetter  # noqa: E402


def _make_candles(base_price: float = 100.0, count: int = 35, upper_wick: float = 0.0, vol: float = 100.0):
    out = []
    step = base_price * 0.001
    wick_pad = base_price * 0.0035
    for i in range(count):
        p = base_price + i * step
        hi = p + wick_pad + (upper_wick if i == count - 1 else 0.0)
        lo = p - wick_pad
        v = vol
        out.append(
            Candle(
                timestamp=i * 60000,
                open=p - (step * 0.5),
                high=hi,
                low=lo,
                close=p,
                base_volume=v,
                quote_volume=v * p,
            )
        )
    return out


def _attach_grade_mock(engine: SmartAnalyzerEngine, direction: SignalDirection, ub_slope: float):
    def fake_analyze(symbol, timeframe, candles):
        return Signal(
            symbol=symbol,
            direction=direction,
            timeframe=timeframe,
            price=candles[-1].close,
            reason="synthetic",
            indicators={"ub_slope_pct": ub_slope, "lb_slope_pct": 0.0},
        )
    engine.strategy.analyze = fake_analyze


# ------------------------------------------------------------------------------
# LEVEL 1 (1x): Grade Toggle Enforcement + Expected Value (EV) Gate
# ------------------------------------------------------------------------------
def test_level1_1x_grade_toggle_and_ev_gate(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "required_grade_contains": "",
        "grade_diamond": True,
        "grade_excellent": True,
        "grade_balanced": False,
        "grade_suspicious": False,
        "enable_ev_gate": True,
        "min_expected_value_pct": -5.0,
        "enable_jev_vetting": False,
    })

    # Balanced slope (~0.04 => tf_score ~ 60) must be blocked by grade_balanced=False / EV gate
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.04)
    tf_c = {"15m": _make_candles()}
    blocked = engine.evaluate_symbol("SOLUSDT", 104.0, 1.0, tf_c, 1)
    assert blocked is None
    assert (engine.gate_stats["grade_toggle"] + engine.gate_stats["ev_gate"]) >= 1

    # Diamond slope (0.20 => tf_score 100) must pass cleanly
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.20)
    engine.symbol_alert_cooldown.clear()
    passed = engine.evaluate_symbol("SOLUSDT", 104.0, 1.0, tf_c, 2)
    assert passed is not None and "DIAMOND" in passed.grade


# ------------------------------------------------------------------------------
# LEVEL 2 (2x): Asymmetric Wick Exhaustion & BTC Macro Shock Guard
# ------------------------------------------------------------------------------
def test_level2_2x_wick_trap_and_btc_macro_shock(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 20,
        "required_grade_contains": "EXCELLENT",
        "grade_excellent": True,
        "enable_btc_macro_filter": True,
        "btc_macro_shock_pct": 3.5,
        "enable_microstructure_gate": True,
        "enable_jev_vetting": False,
    })
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.075)  # EXCELLENT (~77.5)

    # 1. BTC crash (-4.5%) blocks counter-trend altcoin BUY
    engine.update_market_regime(btc_price=68000.0, btc_chg_24h=-4.5)
    alt_candles = {"15m": _make_candles(100.0)}
    assert engine.evaluate_symbol("ETHUSDT", 103.5, -2.0, alt_candles, 1) is None
    assert engine.gate_stats["btc_macro"] == 1

    # 2. Recover BTC to neutral; extreme upper wick on BUY candle blocks entry
    engine.update_market_regime(btc_price=72000.0, btc_chg_24h=1.2)
    engine.symbol_alert_cooldown.clear()
    wick_candles = {"15m": _make_candles(100.0, upper_wick=3.5)}
    assert engine.evaluate_symbol("ETHUSDT", 103.5, 1.0, wick_candles, 2) is None
    assert engine.gate_stats["microstructure"] == 1


# ------------------------------------------------------------------------------
# LEVEL 3 (4x): Jev System-1 Semantic Vetting (4 Modes + Cache + Fail Policy)
# ------------------------------------------------------------------------------
def test_level3_4x_jev_semantic_vetting_outcomes(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "required_grade_contains": "DIAMOND",
        "sl_multiplier": 1.0,
        "enable_jev_vetting": True,
        "enable_jev_in_tests": True,
        "jev_fail_open": False,
    })
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.25)
    tf_c = {"15m": _make_candles()}

    # Case 1: REJECT stops entry before CSV journal or cooldowns are touched
    engine.jev_vetter = JevSignalVetter(
        decision_fn=lambda s, q: {
            "ok": True,
            "is_live_ai": True,
            "is_jev_native": True,
            "provider": "openrouter_jev",
            "model": "typesafe/jev-1.14",
            "answers": {
                "regime_fit": {"type": "choice", "choice": "macro_crash_danger"},
                "tp_sl_feasibility": {"type": "noul", "noul": 0.25},
                "vet_action": {"type": "choice", "choice": "REJECT"},
                "tail_risk_prob": {"type": "noul", "noul": 0.85},
            },
        }
    )
    assert engine.evaluate_symbol("XRPUSDT", 104.0, 0.5, tf_c, 1) is None
    assert engine.gate_stats["jev_veto"] == 1
    assert engine.alert_counter == 0

    # Case 2: UNAVAILABLE with fail_open=False blocks cleanly
    engine.symbol_alert_cooldown.clear()
    engine.jev_vetter = JevSignalVetter(decision_fn=lambda s, q: {"ok": False, "is_live_ai": False, "answers": {}})
    assert engine.evaluate_symbol("XRPUSDT", 104.0, 0.5, tf_c, 2) is None

    # Case 3: TIGHTEN_TP shrinks tp_pct by 0.85x AND updates tp_price proportionally
    engine.symbol_alert_cooldown.clear()
    engine.jev_vetter = JevSignalVetter(
        decision_fn=lambda s, q: {
            "ok": True,
            "is_live_ai": True,
            "is_jev_native": True,
            "provider": "openrouter_jev",
            "model": "typesafe/jev-1.14",
            "answers": {
                "regime_fit": {"type": "choice", "choice": "mean_reversion_ok"},
                "tp_sl_feasibility": {"type": "noul", "noul": 0.65},
                "vet_action": {"type": "choice", "choice": "TIGHTEN_TP"},
                "tail_risk_prob": {"type": "noul", "noul": 0.45},
            },
        }
    )
    tight = engine.evaluate_symbol("XRPUSDT", 100.0, 0.5, tf_c, 3)
    assert tight is not None
    expected_tp_px = round(100.0 * (1.0 + tight.tp_pct / 100.0), 6)
    assert tight.tp_price == pytest.approx(expected_tp_px, rel=1e-4)
    assert "TIGHTEN_TP" in tight.background_summary

    # Case 4: Identical symbol/dir/tf re-vet hits cache without re-invoking decision_fn
    calls = {"n": 0}
    def counted_approve(s, q):
        calls["n"] += 1
        return {
            "ok": True,
            "is_live_ai": True,
            "is_jev_native": True,
            "answers": {
                "regime_fit": {"type": "choice", "choice": "aligned_trend"},
                "tp_sl_feasibility": {"type": "noul", "noul": 0.82},
                "vet_action": {"type": "choice", "choice": "APPROVE"},
                "tail_risk_prob": {"type": "noul", "noul": 0.18},
            },
        }

    engine.jev_vetter = JevSignalVetter(decision_fn=counted_approve)
    v1 = engine.jev_vetter.vet_signal({"symbol": "ADAUSDT", "direction": "BUY", "primary_tf": "15m", "composite_score": 92}, engine.config)
    v2 = engine.jev_vetter.vet_signal({"symbol": "ADAUSDT", "direction": "BUY", "primary_tf": "15m", "composite_score": 93}, engine.config)
    assert v1["approve"] and v2["approve"] and calls["n"] == 1
    assert engine.jev_vetter.stats["cache_hits"] == 1


# ------------------------------------------------------------------------------
# LEVEL 4 (8x): Multi-TF Advisor Report + 8-SL Streak Circuit Breaker
# ------------------------------------------------------------------------------
def test_level4_8x_circuit_breaker_and_multi_tf_advisor(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "enable_drawdown_circuit_breaker": True,
        "max_consecutive_sl": 8,
        "max_24h_drawdown_pct": -15.0,
        "enable_jev_vetting": False,
    })

    now = datetime.now()
    for i in range(1, 9):
        t_iso = (now - timedelta(minutes=20 - i)).isoformat()
        engine.append_trade_to_csv({
            "id": i,
            "symbol": f"LOSS{i}USDT",
            "direction": "BUY",
            "timeframe": "15m+1h",
            "entry_price": 100.0,
            "tp_price": 102.0,
            "sl_price": 98.0,
            "tp_pct": 2.0,
            "sl_pct": 2.0,
            "grade": "💎 DIAMOND (100%)",
            "status": "SL_HIT",
            "pnl_pct": -2.0,
            "entry_time": t_iso,
            "exit_time": t_iso,
        })

    # Invalidate advisor cache and verify multi-TF rows count once in total_pnl (8 * -2.0 = -16.0)
    engine._cached_advisor_time = 0.0
    rep = engine.get_24h_ai_advisor_report()
    assert rep["total_24h_trades"] == 8
    assert rep["total_pnl"] == pytest.approx(-16.0, abs=0.1)
    assert rep["consecutive_sl_recent"] == 8
    assert rep["timeframe_breakdown"]["15m"]["losses"] == 8
    assert rep["timeframe_breakdown"]["1h"]["losses"] == 8

    # Circuit breaker must now block fresh entries cleanly
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.25)
    assert engine.evaluate_symbol("BTCUSDT", 104.0, 1.0, {"15m": _make_candles()}, 1) is None
    assert engine.gate_stats["circuit_breaker"] == 1

    # Verify Glass Card analytics breakdown (closed + open == total)
    engine.append_trade_to_csv({
        "id": 99,
        "symbol": "OPENXUSDT",
        "direction": "BUY",
        "timeframe": "15m",
        "entry_price": 100.0,
        "tp_price": 110.0,
        "sl_price": 90.0,
        "tp_pct": 10.0,
        "sl_pct": 10.0,
        "grade": "💎 DIAMOND (100%)",
        "status": "OPEN",
        "pnl_pct": 0.0,
        "entry_time": now.isoformat(),
    })
    analytics = engine.get_portfolio_analytics(current_prices={"OPENXUSDT": 103.5})
    assert analytics["closed_pnl_pct"] == pytest.approx(-16.0, abs=0.1)
    assert analytics["cumulative_pnl_pct"] == analytics["closed_pnl_pct"]
    assert analytics["open_pnl_pct"] == pytest.approx(3.5, abs=0.1)
    assert analytics["total_pnl_pct"] == pytest.approx(analytics["closed_pnl_pct"] + analytics["open_pnl_pct"], abs=0.1)


# ------------------------------------------------------------------------------
# LEVEL 5 (16x): Correlated Exposure Cap Across 16 Simultaneous Symbols
# ------------------------------------------------------------------------------
def test_level5_16x_correlated_direction_flood_cap(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "sl_multiplier": 1.0,
        "max_concurrent_open_positions": 10,
        "max_same_direction_open": 8,
        "enable_drawdown_circuit_breaker": False,
        "enable_jev_vetting": False,
    })
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.25)

    emitted = []
    for i in range(16):
        alert = engine.evaluate_symbol(f"ALT{i}USDT", 104.0, 2.0, {"15m": _make_candles()}, i + 1)
        if alert is not None:
            emitted.append(alert)

    assert len(emitted) == 8, f"Expected exact 8 same-direction cap, got {len(emitted)}"
    assert engine.gate_stats["portfolio_risk"] == 8


# ------------------------------------------------------------------------------
# LEVEL 6 (32x): Adversarial Edge-Cases (Meme Sub-1e-4, Dead Vol, Corrupt CSV)
# ------------------------------------------------------------------------------
def test_level6_32x_adversarial_prices_dead_vol_and_corrupt_csv(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "sl_multiplier": 2.0,
        "enable_microstructure_gate": True,
        "enable_drawdown_circuit_breaker": False,
        "enable_jev_vetting": False,
    })
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.25)

    # Dead volume series (median > 0 with real variance in history, final bar near zero) -> 16 blocks
    dead_vol_candles = _make_candles(base_price=0.00001234, count=35, vol=1000.0)
    for k in range(15, 34):
        c = dead_vol_candles[k]
        dead_vol_candles[k] = Candle(c.timestamp, c.open, c.high, c.low, c.close, 900.0 + (k % 3) * 100.0, c.quote_volume)
    last_c = dead_vol_candles[-1]
    dead_vol_candles[-1] = Candle(last_c.timestamp, last_c.open, last_c.high, last_c.low, last_c.close, 5.0, last_c.quote_volume)
    for idx in range(16):
        assert engine.evaluate_symbol(f"DEAD{idx}USDT", 0.00001275, 1.0, {"15m": dead_vol_candles}, idx) is None

    # Valid tiny meme prices must NOT collapse tp_price/sl_price to entry_price -> 16 passes
    valid_meme = _make_candles(base_price=0.00001234, count=35, vol=1000.0)
    passed = 0
    for idx in range(16):
        al = engine.evaluate_symbol(f"MEME{idx}USDT", 0.00001234, 1.0, {"15m": valid_meme}, 100 + idx)
        if al is not None:
            assert al.tp_price > al.entry_price
            assert al.sl_price < al.entry_price
            assert al.sl_pct <= 10.0
            passed += 1
    assert passed == 16
    assert engine.gate_stats["microstructure"] == 16


# ------------------------------------------------------------------------------
# LEVEL 7 (64x): Empirical Replay Gate Audit on Historical Trade Records
# ------------------------------------------------------------------------------
def test_level7_64x_historical_noise_pruning_projection():
    repo_root = os.path.dirname(SCANNER_ROOT)
    csv_path = os.path.join(repo_root, "scanner_data", "live_trades.csv")
    if not os.path.isfile(csv_path):
        pytest.skip("scanner_data/live_trades.csv not present on host")

    raw_rows = []
    with open(csv_path, encoding="utf-8-sig", errors="ignore", newline="") as fh:
        reader = csv.DictReader(fh)
        for r in reader:
            st = str(r.get("status", "")).upper()
            if st in ("TP_HIT", "SL_HIT"):
                raw_rows.append(r)

    assert len(raw_rows) >= 640
    # Deterministic filter policy: exclude BALANCED & SUSPICIOUS + evaluate recent subset (last 6400 trades)
    recent = raw_rows[-min(len(raw_rows), 6400):]
    unfiltered_pnl = sum(float(r.get("pnl_pct") or 0.0) for r in recent)
    filtered = [
        r for r in recent
        if ("DIAMOND" in str(r.get("grade", "")).upper() or "EXCELLENT" in str(r.get("grade", "")).upper())
    ]
    assert len(filtered) > 0
    filtered_pnl = sum(float(r.get("pnl_pct") or 0.0) for r in filtered)
    balanced_bleed = sum(
        float(r.get("pnl_pct") or 0.0) for r in recent
        if "BALANCED" in str(r.get("grade", "")).upper() or "SUSPICIOUS" in str(r.get("grade", "")).upper()
    )
    # Filtered elite grades must outperform or improve expectancy whenever noisy grades bled
    if balanced_bleed < 0:
        assert filtered_pnl > unfiltered_pnl


# ------------------------------------------------------------------------------
# LEVEL 8 (128x): Concurrent Thread-Safe Engine & CSV Stress (128 Workers)
# ------------------------------------------------------------------------------
def test_level8_128x_multithreaded_concurrent_evaluation(tmp_path):
    engine = SmartAnalyzerEngine(data_dir=str(tmp_path))
    engine.config.update({
        "strictness_percent": 15,
        "sl_multiplier": 1.0,
        "max_concurrent_open_positions": 0,
        "max_same_direction_open": 0,
        "enable_drawdown_circuit_breaker": False,
        "enable_jev_vetting": True,
        "enable_jev_in_tests": True,
    })
    engine.jev_vetter = JevSignalVetter(
        decision_fn=lambda s, q: {
            "ok": True,
            "is_live_ai": True,
            "is_jev_native": True,
            "provider": "openrouter_jev",
            "model": "typesafe/jev-1.14",
            "answers": {
                "regime_fit": {"type": "choice", "choice": "aligned_trend"},
                "tp_sl_feasibility": {"type": "noul", "noul": 0.85},
                "vet_action": {"type": "choice", "choice": "APPROVE"},
                "tail_risk_prob": {"type": "noul", "noul": 0.15},
            },
        }
    )
    _attach_grade_mock(engine, SignalDirection.BUY, ub_slope=0.25)
    candles = {"15m": _make_candles()}
    lock = threading.Lock()
    results = []

    def _worker(idx: int):
        res = engine.evaluate_symbol(f"CONC{idx}USDT", 104.0, 1.5, candles, idx + 1)
        with lock:
            if res:
                results.append(res.id)

    with ThreadPoolExecutor(max_workers=16) as pool:
        list(pool.map(_worker, range(128)))

    assert len(results) == 128
    assert len(set(results)) == 128
    assert len(engine._read_history_rows()) == 128
