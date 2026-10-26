"""Tests for the AI signal explainer and risk dashboard endpoints."""

from fastapi.testclient import TestClient

from api.app import app

client = TestClient(app)

SIGNAL_PAYLOAD = {
    "symbol": "BTCUSDT",
    "signal_type": "BUY",
    "entry_price": 65000.0,
    "tp_price": 69000.0,
    "sl_price": 63000.0,
    "tp_pct": 6.15,
    "sl_pct": 3.08,
    "confidence": 82.0,
    "timeframe": "1h",
    "indicators": {"rsi": 74.5, "macd_signal": "bullish", "volume_spike": True},
}


def test_explain_signal_requires_auth():
    response = client.post("/api/v1/ai/explain-signal", json=SIGNAL_PAYLOAD)
    assert response.status_code == 401


def test_explain_signal_with_subscription(auth_headers):
    response = client.post(
        "/api/v1/ai/explain-signal", json=SIGNAL_PAYLOAD, headers=auth_headers
    )
    assert response.status_code == 200
    data = response.json()
    assert data["explanation"]
    assert isinstance(data["key_factors"], list)
    assert data["key_factors"]
    assert data["risk_assessment"]
    assert data["confidence_explanation"]


def test_risk_dashboard_with_bot_addon(auth_headers):
    response = client.get("/api/v1/ai/risk-dashboard", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["data_source"] in ("portfolio", "no_portfolio")
    assert data["positions_evaluated"] >= 0
    assert isinstance(data["recommendations"], list)
    assert data["recommendations"]
    assert 0.0 <= data["risk_score"] <= 100.0


def test_risk_dashboard_requires_auth():
    response = client.get("/api/v1/ai/risk-dashboard")
    assert response.status_code == 401
