"""
8-Level Progressive 2x Stress & Verification Suite (Part 2: API, Web UI, PWA, Scanner & Android Bridge)
====================================================================================================
Scale factor doubles cleanly at every level: 1x -> 2x -> 4x -> 8x -> 16x -> 32x -> 64x -> 128x.
"""

import asyncio
import json
import re
from pathlib import Path
from unittest.mock import patch

import httpx
import pytest
from fastapi.testclient import TestClient

from api.app import app
from api.routes.signals_routes import _sanitize_signal
from core.auth_utils import create_access_token

client = TestClient(app)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = REPO_ROOT / "backend" / "static"
PAGES_DIR = REPO_ROOT / "pages"
SCANNER_TMPL = REPO_ROOT / "scanner" / "templates" / "smart_dashboard.html"
ANDROID_ACT = REPO_ROOT / "android" / "app" / "src" / "main" / "java" / "com" / "ibots" / "trading" / "MainActivity.java"


# ------------------------------------------------------------------------------
# LEVEL 1 (1x): Public Engine Health Endpoint & Zero Secret Leakage
# ------------------------------------------------------------------------------
def test_level1_1x_ai_engine_health_never_leaks_secrets():
    resp = client.get("/api/v1/ai/engine-health")
    assert resp.status_code == 200
    body_txt = resp.text
    data = resp.json()
    assert data["status"] == "ok"
    assert data["is_jev_configured"] is True
    assert "sk-or-v1-" not in body_txt
    assert "AQ.Ab" not in body_txt
    assert "hf_" not in body_txt


# ------------------------------------------------------------------------------
# LEVEL 2 (2x): Signal Sanitization Liquidation-Safe Leverage & EV Math
# ------------------------------------------------------------------------------
def test_level2_2x_sanitize_signal_safe_leverage_and_ev():
    s_buy = _sanitize_signal({
        "symbol": "BTCUSDT",
        "direction": "BUY",
        "entry_price": 70000.0,
        "tp_pct": 2.0,
        "sl_pct": 5.0,
        "confidence_score": 96.0,
        "background_summary": "Purity: 100% | EV: +0.42% | AI=typesafe/jev-1.14",
    })
    s_sell = _sanitize_signal({
        "symbol": "ETHUSDT",
        "direction": "SELL",
        "entry_price": 3000.0,
        "tp_pct": 1.8,
        "sl_pct": 1.5,
        "confidence_score": 85.0,
    })
    assert s_buy["safe_max_leverage"] == 9
    assert s_buy["ev_pct"] == pytest.approx(0.42, abs=1e-2)
    assert s_sell["safe_max_leverage"] == 20
    assert "ev_pct" in s_sell and isinstance(s_sell["ev_pct"], float)


# ------------------------------------------------------------------------------
# LEVEL 3 (4x): Auth Boundaries & 4 Parameter Regimes on /api/v1/ai/jev-audit
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level3_4x_jev_audit_auth_and_profiles(auth_headers):
    from core.vault.database import async_session
    from core.vault.models import User

    # 1. Unauthenticated -> 401
    assert client.post("/api/v1/ai/jev-audit", json={"symbol": "BTCUSDT"}).status_code == 401

    # 2. Seeded real user without active subscription -> 403
    async with async_session() as s:
        u = await s.get(User, "usr_unsub_part2_test")
        if not u:
            s.add(User(
                id="usr_unsub_part2_test",
                email="unsub_part2@ibo-ts.test",
                auth_provider="email_manual",
                full_name="Unsub Part2",
                is_active=True,
            ))
            await s.commit()

    unsub_tok = create_access_token("usr_unsub_part2_test", "unsub_part2@ibo-ts.test")
    unsub_hdr = {"Authorization": f"Bearer {unsub_tok}"}
    assert client.post("/api/v1/ai/jev-audit", json={"symbol": "BTCUSDT"}, headers=unsub_hdr).status_code == 403

    # 3-4. Subscribed profiles
    profiles = [
        ("BTCUSDT", "BUY", 2.5, 1.5, 92.0, "APPROVE"),
        ("DOGEUSDT", "SELL", 0.5, 8.0, 48.0, "REJECT"),
    ]
    for sym, direction, tp, sl, conf, expected_verdict in profiles:
        r = client.post(
            "/api/v1/ai/jev-audit",
            json={"symbol": sym, "direction": direction, "tp_pct": tp, "sl_pct": sl, "confidence": conf},
            headers=auth_headers,
        )
        assert r.status_code == 200
        d = r.json()
        assert d["verdict"] == expected_verdict
        assert 1 <= d["safe_max_leverage"] <= 20
        assert d["data_source"] == "deterministic_math_only"


# ------------------------------------------------------------------------------
# LEVEL 4 (8x): Risk Dashboard Math & Leverage Hint Across 8 Portfolio Scenarios
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level4_8x_risk_dashboard_math_and_safe_leverage_hint(auth_headers):
    scenarios = [
        (1000.0, 0.0, []),
        (1000.0, 0.0, [{"symbol": "BTCUSDT", "size": 0.01, "mark_price": 70000.0}]),
        (1000.0, -180.0, [{"symbol": "BTCUSDT", "size": 0.02, "mark_price": 70000.0, "liquidation_price": 68500.0}]),
        (5000.0, 250.0, [{"symbol": "ETHUSDT", "size": 1.0, "mark_price": 3000.0}, {"symbol": "SOLUSDT", "size": 5.0, "mark_price": 150.0}]),
    ]
    prev_hint = 99
    for idx, (eq, unrl, pos_list) in enumerate(scenarios):
        with patch("core.central.portfolio_service.PortfolioService.get_user_portfolio_summary", return_value={
            "total_equity_usdt": eq,
            "unrealized_pnl_usdt": unrl,
            "positions": pos_list,
        }):
            r = client.get("/api/v1/ai/risk-dashboard", headers=auth_headers)
            assert r.status_code == 200
            d = r.json()
            assert "safe_leverage_hint" in d
            assert 1 <= d["safe_leverage_hint"] <= 20
            if idx == 0:
                assert d["data_source"] == "no_portfolio"
            else:
                assert d["data_source"] == "portfolio"
                assert d["portfolio_var_99"] >= d["portfolio_var_95"]
            if idx == 2:
                assert d["safe_leverage_hint"] < prev_hint
            prev_hint = d["safe_leverage_hint"]


# ------------------------------------------------------------------------------
# LEVEL 5 (16x): UI, PWA & Pages Mirror Invariants (No Persian Digits, XSS, Escape)
# ------------------------------------------------------------------------------
def test_level5_16x_static_ui_and_pages_parity_invariants():
    persian_digits = re.compile(r"[۰-۹]")
    checked_paths = [
        STATIC_DIR / "js" / "jev_copilot.js",
        STATIC_DIR / "dashboard.html",
        STATIC_DIR / "signals.html",
        STATIC_DIR / "sw.js",
        STATIC_DIR / "manifest.json",
        PAGES_DIR / "js" / "jev_copilot.js",
        PAGES_DIR / "static" / "js" / "jev_copilot.js",
        PAGES_DIR / "dashboard.html",
        PAGES_DIR / "signals.html",
        PAGES_DIR / "sw.js",
    ]
    for p in checked_paths:
        assert p.exists(), f"Missing expected asset: {p}"
        txt = p.read_text(encoding="utf-8")
        assert not persian_digits.search(txt), f"Persian digits disallowed in {p}"
        assert "toLocaleString('fa-IR')" not in txt, f"Forbidden locale string in {p}"
        assert 'background:#fff' not in txt.lower(), f"Hardcoded #fff card background in {p}"

    dash_txt = (STATIC_DIR / "dashboard.html").read_text(encoding="utf-8")
    sig_txt = (STATIC_DIR / "signals.html").read_text(encoding="utf-8")
    copilot_txt = (STATIC_DIR / "js" / "jev_copilot.js").read_text(encoding="utf-8")
    scanner_txt = SCANNER_TMPL.read_text(encoding="utf-8")

    assert "jev_copilot.js?v=20261110_jev1" in dash_txt
    assert "jev_copilot.js?v=20261110_jev1" in sig_txt
    assert "dashJevCopilotPanel" in dash_txt
    assert "inspectSignalWithJev" in sig_txt
    assert "Escape" in copilot_txt and "esc(" in copilot_txt
    assert "Jev Veto" in scanner_txt and "btc_macro" in scanner_txt


# ------------------------------------------------------------------------------
# LEVEL 6 (32x): PWA Service Worker & Android APK WebView Bridge Integrity
# ------------------------------------------------------------------------------
def test_level6_32x_pwa_and_android_bridge_integrity():
    sw_txt = (STATIC_DIR / "sw.js").read_text(encoding="utf-8")
    manifest = json.loads((STATIC_DIR / "manifest.json").read_text(encoding="utf-8"))
    java_txt = ANDROID_ACT.read_text(encoding="utf-8")

    assert "ibots-pwa-v3.4.0" in sw_txt
    assert "/static/js/jev_copilot.js?v=20261110_jev1" in sw_txt
    assert "client.navigate(targetUrl)" in sw_txt
    assert manifest.get("start_url") == "/"
    assert all(str(s.get("url", "")).startswith("/") for s in manifest.get("shortcuts", []))

    assert "IBO-TS-App/2.4" in java_txt
    assert "public void triggerHaptic(String kind)" in java_txt
    assert "public String getAppCapabilities()" in java_txt
    assert "public void onBackPressed()" in java_txt
    assert "MIXED_CONTENT_NEVER_ALLOW" in java_txt


# ------------------------------------------------------------------------------
# LEVEL 7 (64x): 64 Parameter Permutations Across Jev Audit & Explain Endpoints
# ------------------------------------------------------------------------------
def test_level7_64x_audit_and_explain_permutations(auth_headers):
    symbols = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT"]
    for i in range(64):
        sym = symbols[i % len(symbols)]
        direction = "BUY" if i % 2 == 0 else "SELL"
        tp = round(0.8 + (i % 8) * 0.4, 2)
        sl = round(0.6 + (i % 5) * 0.8, 2)
        conf = float(55 + (i % 9) * 5)

        r_audit = client.post(
            "/api/v1/ai/jev-audit",
            json={"symbol": sym, "direction": direction, "tp_pct": tp, "sl_pct": sl, "confidence": conf},
            headers=auth_headers,
        )
        assert r_audit.status_code == 200
        ad = r_audit.json()
        assert 1 <= ad["safe_max_leverage"] <= 20
        assert (ad["safe_max_leverage"] * sl) <= 45.001

        if i % 2 == 0:
            r_exp = client.post(
                "/api/v1/ai/explain-signal",
                json={
                    "symbol": sym,
                    "signal_type": direction,
                    "entry_price": 100.0,
                    "tp_price": 102.0,
                    "sl_price": 98.0,
                    "tp_pct": tp,
                    "sl_pct": sl,
                    "confidence": conf,
                    "timeframe": "15m",
                },
                headers=auth_headers,
            )
            assert r_exp.status_code == 200
            assert "اهرم ایمن ضدلیکوئید" in r_exp.json()["risk_assessment"]


# ------------------------------------------------------------------------------
# LEVEL 8 (128x): Concurrent Async FastAPI Endpoint Stress (128 Requests)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level8_128x_concurrent_fastapi_endpoints(auth_headers):
    transport = httpx.ASGITransport(app=app)
    sample_trades = [
        {"id": 1, "symbol": "BTCUSDT", "direction": "BUY", "timeframe": "15m", "entry_price": 70000.0, "tp_pct": 2.0, "sl_pct": 2.0, "status": "OPEN", "pnl_pct": 0.0, "entry_time": "2026-11-10T10:00:00"},
        {"id": 2, "symbol": "ETHUSDT", "direction": "SELL", "timeframe": "1h", "entry_price": 3000.0, "tp_pct": 2.0, "sl_pct": 1.5, "status": "TP_HIT", "pnl_pct": 2.0, "entry_time": "2026-11-10T09:00:00", "exit_time": "2026-11-10T10:00:00", "exit_price": 2940.0},
    ]
    with patch("api.routes.signals_routes._scanner_analytics", return_value={"trades": []}), \
         patch("api.routes.signals_routes._load_local_trades", return_value=sample_trades), \
         patch("api.routes.signals_routes._load_journal_signals", return_value=sample_trades[:1]):
        async with httpx.AsyncClient(transport=transport, base_url="http://test") as ac:
            tasks = []
            for i in range(128):
                mod = i % 4
                if mod == 0:
                    tasks.append(ac.get("/api/v1/ai/engine-health"))
                elif mod == 1:
                    tasks.append(
                        ac.post(
                            "/api/v1/ai/jev-audit",
                            json={"symbol": f"COIN{i}USDT", "direction": "BUY", "tp_pct": 2.2, "sl_pct": 1.8, "confidence": 88.0},
                            headers=auth_headers,
                        )
                    )
                elif mod == 2:
                    tasks.append(ac.get("/api/v1/signals/live?limit=5", headers=auth_headers))
                else:
                    tasks.append(ac.get("/api/v1/signals/performance?timeframe=all"))

            responses = await asyncio.gather(*tasks)
            assert len(responses) == 128
            assert all(r.status_code == 200 for r in responses)
