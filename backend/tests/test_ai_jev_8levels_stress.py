"""
8-Level Progressive 2x Stress & Verification Suite (Backend AI Switcher, Jev & Execution Risk)
=============================================================================================
Scale factor doubles cleanly at every level: 1x -> 2x -> 4x -> 8x -> 16x -> 32x -> 64x -> 128x.
"""

import asyncio
import importlib
import json
import os
import sys
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
import pytest

kv_mod = importlib.import_module("core.ai_switcher.key_vault")
reg_mod = importlib.import_module("core.ai_switcher.model_registry")
sw_mod = importlib.import_module("core.ai_switcher.auto_switcher")
from core.ai_switcher.key_vault import AIKeyVault, _infer_provider
from core.ai_switcher.auto_switcher import AIAutoSwitcher
from core.central.execution_service import CentralExecutionService
from core.central.auto_trader import _calculate_order_quantity, _process_signal, _signal_key
from core.models import AccountBalances, Balance, MarketType


def _isolated_switcher(tmp_path, monkeypatch) -> AIAutoSwitcher:
    kv_m = sys.modules["core.ai_switcher.key_vault"]
    reg_m = sys.modules["core.ai_switcher.model_registry"]
    sw_m = sys.modules["core.ai_switcher.auto_switcher"]
    vault_file = tmp_path / "ai_keys_status.json"
    cache_file = tmp_path / "ai_models_cache.json"
    monkeypatch.setattr(kv_m, "VAULT_STORAGE_FILE", vault_file)
    monkeypatch.setattr(reg_m, "MODEL_CACHE_FILE", cache_file)
    monkeypatch.setattr(reg_m, "_LIVE_DISCOVERED_MODELS", [])
    monkeypatch.setattr(reg_m, "_LAST_DISCOVERY_TS", 0.0)
    monkeypatch.setattr(sw_m, "KILO_CONFIG_FILE", tmp_path / "kilo_cfg.json")

    v = AIKeyVault()
    sw = AIAutoSwitcher()
    sw.vault = v
    sw._catalog_refresh_attempted = True  # tests control catalog explicitly
    return sw


# ------------------------------------------------------------------------------
# LEVEL 1 (1x): Key Prefix Inference & Untracked Override Loading
# ------------------------------------------------------------------------------
def test_level1_1x_key_vault_external_file_ingestion(tmp_path, monkeypatch):
    ext_file = tmp_path / "xxx.txt"
    ext_file.write_text(
        "# User API key drop\n"
        "sk-or-v1-testoverridekey00000000000000000000000000000000000000000001\n"
        "AQ.TestOverrideGeminiKey00000000000000000000000000001\n"
        "hf_TestOverrideHfKey00000000000000001\n",
        encoding="utf-8",
    )
    assert _infer_provider("sk-or-v1-abc") == "openrouter"
    assert _infer_provider("AQ.Ab8RN6xyz") == "gemini"
    assert _infer_provider("AIzaSyTest") == "gemini"
    assert _infer_provider("hf_abc") == "huggingface"

    monkeypatch.setenv("AI_KEYS_FILE", str(ext_file))
    sw = _isolated_switcher(tmp_path, monkeypatch)
    or_keys = {k["key"] for k in sw.vault.get_all_keys_by_provider("openrouter")}
    g_keys = {k["key"] for k in sw.vault.get_all_keys_by_provider("gemini")}
    assert "sk-or-v1-testoverridekey00000000000000000000000000000000000000000001" in or_keys
    assert "AQ.TestOverrideGeminiKey00000000000000000000000000001" in g_keys


# ------------------------------------------------------------------------------
# LEVEL 2 (2x): 402 Paid-Credit Depletion Must Preserve :free Access
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level2_2x_openrouter_402_preserves_free_models(tmp_path, monkeypatch):
    sw = _isolated_switcher(tmp_path, monkeypatch)

    async def fake_post(self, url, headers=None, json=None, **kwargs):
        if "/api/alpha/decisions" in url:
            return httpx.Response(402, text='{"error":"Insufficient credits"}')
        if "/api/v1/chat/completions" in url:
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": '{"regime_fit":"aligned_trend","tp_sl_feasibility":0.82,"vet_action":"APPROVE","tail_risk_prob":0.2}'}}]},
            )
        return httpx.Response(500, text="unexpected")

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    res = await sw.execute_jev_decision(
        state={"symbol": "BTCUSDT"},
        questions={
            "regime_fit": {"type": "choice", "choices": ["aligned_trend", "choppy_trap"]},
            "tp_sl_feasibility": {"type": "noul"},
            "vet_action": {"type": "choice", "choices": ["APPROVE", "REJECT"]},
            "tail_risk_prob": {"type": "noul"},
        },
        allow_free_llm_fallback=True,
    )
    assert res["ok"] is True
    assert res["is_live_ai"] is True
    # OpenRouter keys hit 402 on Jev paid credits, MUST NOT be marked BURNED so :free won't break!
    or_items = sw.vault.get_all_keys_by_provider("openrouter")
    assert all(item["status"] != "BURNED" for item in or_items)
    assert all(item.get("paid_credits_exhausted") is True for item in or_items)


# ------------------------------------------------------------------------------
# LEVEL 3 (4x): 429 Multi-Key Rotation -> Cross-Provider Fallback (OR -> Gemini)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level3_4x_rate_limit_rotation_and_cross_provider_switch(tmp_path, monkeypatch):
    sw = _isolated_switcher(tmp_path, monkeypatch)
    seen_calls = []

    async def fake_post(self, url, headers=None, json=None, **kwargs):
        if "openrouter.ai" in url:
            seen_calls.append(("openrouter", headers.get("Authorization", "")[-6:]))
            return httpx.Response(429, headers={"Retry-After": "120"}, text="Daily limit exceeded")
        if "generativelanguage.googleapis.com" in url:
            seen_calls.append(("gemini", url[-6:]))
            return httpx.Response(
                200,
                json={
                    "candidates": [
                        {"content": {"parts": [{"text": '{"regime_fit":"aligned_trend","tp_sl_feasibility":0.79,"vet_action":"APPROVE","tail_risk_prob":0.22}'}]}}
                    ]
                },
            )
        return httpx.Response(500, text="err")

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post)
    res = await sw.execute_jev_decision(
        state={"symbol": "ETHUSDT"},
        questions={
            "regime_fit": {"type": "choice", "choices": ["aligned_trend", "choppy_trap"]},
            "tp_sl_feasibility": {"type": "noul"},
            "vet_action": {"type": "choice", "choices": ["APPROVE", "REJECT"]},
            "tail_risk_prob": {"type": "noul"},
        },
        allow_free_llm_fallback=True,
    )
    assert res["ok"] is True
    assert res["provider"] == "gemini"
    assert res["is_jev_native"] is False
    assert res["answers"]["vet_action"]["choice"] == "APPROVE"
    # Verify OpenRouter rate limits triggered and rotated before switching cleanly to Gemini
    or_keys_tried = {c[1] for c in seen_calls if c[0] == "openrouter"}
    assert len(or_keys_tried) == 3


# ------------------------------------------------------------------------------
# LEVEL 4 (8x): Liquidation-Safe Leverage & Equity-Risk Position Sizing
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level4_8x_liquidation_safe_leverage_and_equity_sizing():
    mock_ex = AsyncMock()
    mock_ex.fetch_max_leverage = AsyncMock(return_value=200)

    # 8 SL regimes across high-max exchange: NEVER allow leverage where SL triggers liquidation
    for sl_pct in [0.5, 1.0, 1.5, 2.0, 3.0, 5.0, 8.0, 10.0]:
        lev = await CentralExecutionService.resolve_entry_leverage(mock_ex, "BTCUSDT", requested=None, sl_pct=sl_pct)
        assert lev >= 1
        assert lev <= 20
        assert (lev * sl_pct) <= 45.001, f"Toxic leverage {lev}x for SL={sl_pct}%"

    # Even explicit requested=150x with sl_pct=5.0 must be clamped against SL liquidation!
    clamped = await CentralExecutionService.resolve_entry_leverage(mock_ex, "BTCUSDT", requested=150, sl_pct=5.0)
    assert clamped <= 9

    # Risk-bounded quantity sizing: even with capital_allocation_pct=100, single SL loss <= 5% equity
    mock_db = AsyncMock()
    bal = AccountBalances(
        exchange="bitunix",
        market_type=MarketType.FUTURES,
        balances=[Balance(asset="USDT", free=1000.0, locked=0.0, total=1000.0)],
        timestamp=1,
    )
    with patch("core.vault.service.VaultService.get_decrypted_credentials", return_value={"api_key": "a", "secret_key": "b"}):
        with patch("core.central.auto_trader.create_exchange_instance") as mf:
            ex_inst = AsyncMock()
            ex_inst.fetch_balance = AsyncMock(return_value=bal)
            ex_inst.__aenter__.return_value = ex_inst
            ex_inst.__aexit__.return_value = None
            mf.return_value = ex_inst
            qty = await _calculate_order_quantity(
                mock_db,
                user_id="u1",
                exchange_id="bitunix",
                entry_price=100.0,
                capital_pct=100,
                market_type=MarketType.FUTURES,
                sl_pct=5.0,
            )
            # Max notional for 5% risk on $1000 at 5% SL = ($50 / 0.05) = $1000 => max 10.0 units
            assert 0 < qty <= 10.0


# ------------------------------------------------------------------------------
# LEVEL 5 (16x): Live Auto-Discovery Upgrades Newer Jev & Gemini Free Versions
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level5_16x_dynamic_catalog_auto_discovers_latest_models(tmp_path, monkeypatch):
    monkeypatch.setattr(reg_mod, "MODEL_CACHE_FILE", tmp_path / "cache.json")
    monkeypatch.setattr(reg_mod, "_LIVE_DISCOVERED_MODELS", [])
    monkeypatch.setattr(reg_mod, "_LAST_DISCOVERY_TS", 0.0)

    or_payload = {
        "data": [
            {"id": "typesafe/jev-2.0", "name": "Jev 2.0", "pricing": {"prompt": "0.00000004", "completion": "0.0000001"}},
            *[{"id": f"newvendor/model-{i}:free", "name": f"Free {i}", "pricing": {"prompt": "0", "completion": "0"}} for i in range(15)],
        ]
    }
    gemini_payload = {
        "models": [
            {"name": "models/gemini-4.0-flash", "displayName": "Gemini 4.0 Flash", "supportedGenerationMethods": ["generateContent"]},
            {"name": "models/gemini-2.5-flash-preview-tts", "displayName": "TTS", "supportedGenerationMethods": ["generateContent"]},
        ]
    }

    async def fake_get(self, url, **kwargs):
        if "openrouter.ai" in url:
            return httpx.Response(200, json=or_payload)
        return httpx.Response(200, json=gemini_payload)

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    res = await reg_mod.refresh_live_catalog(gemini_key="AQ.dummy", force=True)
    assert res["refreshed"] is True and res["count"] >= 16

    jevs = reg_mod.get_jev_decision_models()
    assert jevs[0]["id"] == "typesafe/jev-2.0"

    frees = {m["id"] for m in reg_mod.get_ranked_free_models()}
    assert "gemini-4.0-flash" in frees
    assert "gemini-2.5-flash-preview-tts" not in frees  # audio TTS excluded properly
    assert "newvendor/model-14:free" in frees


# ------------------------------------------------------------------------------
# LEVEL 6 (32x): Total Cloud Blackout Zero-Hallucination Failure Semantics
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level6_32x_total_cloud_failure_never_fabricates_success(tmp_path, monkeypatch):
    sw = _isolated_switcher(tmp_path, monkeypatch)

    async def fake_post_down(self, url, **kwargs):
        return httpx.Response(503, text="Upstream outage")

    monkeypatch.setattr(httpx.AsyncClient, "post", fake_post_down)

    for _ in range(16):
        r1 = await sw.execute_completion("Ping", timeout=1.0)
        assert r1["ok"] is False and r1["is_live_ai"] is False
        r2 = await sw.execute_jev_decision({"symbol": "BTCUSDT"}, {"q": {"type": "noul"}}, timeout=1.0)
        assert r2["ok"] is False and r2["is_live_ai"] is False


# ------------------------------------------------------------------------------
# LEVEL 7 (64x): Multi-Signal AutoTrader Shield (64 Mixed Signals & Multi-Exchange)
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level7_64x_autotrader_grade_filter_and_dispatch_scale():
    mock_db = AsyncMock()
    mock_db.add = MagicMock()
    executed_map = {}
    traders = [{"user_id": "u_top", "exchange_id": "bitunix", "capital_allocation_pct": 10, "market_type": "futures"}]

    grades = ["💎 DIAMOND (100%)", "⭐ EXCELLENT (80%)", "🔷 BALANCED (60%)", "⚠️ SUSPICIOUS (<60%)"]
    exec_calls = []

    async def fake_exec(**kwargs):
        exec_calls.append(kwargs)
        return MagicMock(order_id=f"ord_{len(exec_calls)}")

    with patch("core.central.auto_trader._calculate_order_quantity", return_value=0.02):
        with patch("core.central.execution_service.CentralExecutionService.execute_user_order", side_effect=fake_exec):
            for i in range(64):
                sig = {
                    "id": f"s_{i}",
                    "symbol": f"COIN{i}USDT",
                    "direction": "BUY" if i % 2 == 0 else "SELL",
                    "entry_price": 100.0,
                    "sl_pct": 3.0,
                    "grade": grades[i % 4],
                    "timeframe": "15m",
                }
                await _process_signal(mock_db, sig, traders, executed_map)

    # Half (32) are BALANCED/SUSPICIOUS -> blocked; remaining 32 (DIAMOND/EXCELLENT) execute with safe <=15x leverage
    assert len(exec_calls) == 32
    assert all(c["leverage"] is not None and c["leverage"] <= 15 for c in exec_calls)


# ------------------------------------------------------------------------------
# LEVEL 8 (128x): High-Concurrency 128 Async Tasks Key Rotation & Fair Spreading
# ------------------------------------------------------------------------------
@pytest.mark.asyncio
async def test_level8_128x_concurrent_async_rotation_fairness(tmp_path, monkeypatch):
    sw = _isolated_switcher(tmp_path, monkeypatch)

    async def fast_ok(self, url, headers=None, json=None, **kwargs):
        if "/api/alpha/decisions" in url:
            return httpx.Response(
                200,
                json={
                    "model": "typesafe/jev-1.14-20261014",
                    "answers": {
                        "regime_fit": {"type": "choice", "choice": "aligned_trend"},
                        "tp_sl_feasibility": {"type": "noul", "noul": 0.88},
                        "vet_action": {"type": "choice", "choice": "APPROVE"},
                        "tail_risk_prob": {"type": "noul", "noul": 0.12},
                    },
                },
            )
        return httpx.Response(404)

    monkeypatch.setattr(httpx.AsyncClient, "post", fast_ok)
    q = {
        "regime_fit": {"type": "choice", "choices": ["aligned_trend", "choppy_trap"]},
        "tp_sl_feasibility": {"type": "noul"},
        "vet_action": {"type": "choice", "choices": ["APPROVE", "REJECT"]},
        "tail_risk_prob": {"type": "noul"},
    }
    results = await asyncio.gather(*[sw.execute_jev_decision({"i": i}, q) for i in range(128)])
    assert len(results) == 128
    assert all(r["ok"] and r["is_jev_native"] for r in results)

    # Confirm LRU rotation distributed load evenly across all 3 OpenRouter keys (~42-43 each)
    counts = [item["total_calls"] for item in sw.vault.get_all_keys_by_provider("openrouter")]
    assert sum(counts) == 128
    assert min(counts) >= 35
