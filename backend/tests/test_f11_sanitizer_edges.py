"""F-11: hard edge-case tests for user-facing negative-number sanitizer."""
from fastapi import FastAPI
from fastapi.testclient import TestClient

from api.app import app, _display_safe_numbers, _USER_FACING_SANITIZE_PREFIXES, ai_crawler_telemetry_middleware


def test_sanitizer_preserves_sharpe_ratio_negative():
    payload = {"sharpe_ratio": -1.23, "pnl": -50, "nested": [{"sharpe_ratio": -0.5, "drawdown": -10}]}
    out = _display_safe_numbers(payload)
    assert out["sharpe_ratio"] == -1.23
    assert out["pnl"] == 0
    assert out["nested"][0]["sharpe_ratio"] == -0.5
    assert out["nested"][0]["drawdown"] == 0


def test_sanitizer_handles_string_and_numeric_edges():
    payload = {
        "a": -5, "b": -1.5, "c": "-2", "d": "-3.5%", "e": "-0", "f": "1.2%",
        "g": "N/A", "h": True, "i": False, "j": [0, -1, "-4.0"],
    }
    out = _display_safe_numbers(payload)
    assert out["a"] == 0 and out["b"] == 0
    assert out["c"] == "0" and out["d"] == "0.00%"
    assert out["e"] == "0"
    assert out["f"] == "1.2%"
    assert out["g"] == "N/A"
    assert out["h"] is True and out["i"] is False
    assert out["j"] == [0, 0, "0"]


def test_sanitizer_exempts_history_and_admin_paths_contract():
    # history is user-auditable raw record path: exempt from display sanitizer
    path = "/api/v1/signals/history"
    assert any(path.startswith(p) for p in _USER_FACING_SANITIZE_PREFIXES)
    import inspect, api.app as app_mod
    src = inspect.getsource(app_mod.ai_crawler_telemetry_middleware)
    assert '/api/v1/signals/history' in src
    assert '/api/v1/admin' in src


def test_sanitizer_applies_on_user_facing_prefixes_and_preserves_sharpe():
    # Build isolated app with same middleware behavior
    mini = FastAPI()
    mini.middleware("http")(ai_crawler_telemetry_middleware)

    @mini.get("/api/v1/signals/performance")
    async def perf():
        return {"pnl": -5, "sharpe_ratio": -1.2, "nested": {"x": -3, "sharpe_ratio": -9}}

    @mini.get("/api/v1/signals/history")
    async def hist():
        return {"history": [{"pnl": -12.3, "sharpe_ratio": -1.0}]}

    @mini.get("/api/v1/admin/something")
    async def admin():
        return {"pnl": -7}

    c = TestClient(mini)
    r = c.get("/api/v1/signals/performance")
    assert r.status_code == 200
    body = r.json()
    assert body["pnl"] == 0
    assert body["sharpe_ratio"] == -1.2
    assert body["nested"]["x"] == 0
    assert body["nested"]["sharpe_ratio"] == -9

    r2 = c.get("/api/v1/signals/history")
    assert r2.status_code == 200
    assert r2.json()["history"][0]["pnl"] == -12.3

    r3 = c.get("/api/v1/admin/something")
    assert r3.status_code == 200
    assert r3.json()["pnl"] == -7
