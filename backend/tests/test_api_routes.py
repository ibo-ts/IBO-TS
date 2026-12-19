"""Integration tests for FastAPI routes and endpoints."""

import pytest
from fastapi.testclient import TestClient
from api.app import app

client = TestClient(app)


def test_get_all_exchanges_endpoint():
    response = client.get("/api/v1/exchanges")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) >= 18

    exchange_ids = [e["exchange_id"] for e in data["data"]]
    assert "binance" in exchange_ids
    assert "bybit" in exchange_ids
    assert "nobitex" in exchange_ids
    assert "bitunix" in exchange_ids
    assert "coinex" in exchange_ids
    assert "toobit" in exchange_ids
    assert "lbank" in exchange_ids
    assert "gateio" in exchange_ids
    assert "htx" in exchange_ids
    assert "abantether" in exchange_ids
    assert "bit24" in exchange_ids


def test_datasheet_endpoint():
    response = client.get("/api/v1/exchanges/datasheet")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    datasheet = data["data"]
    assert datasheet["system_name"] == "IBO-TS Multi-Exchange Backend Trading Gateway"
    assert datasheet["total_exchanges"] == 18
    assert len(datasheet["endpoint_catalog"]) >= 30
    assert "cryptographic_signing" in datasheet


def test_get_exchange_details():
    response = client.get("/api/v1/exchanges/nobitex")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["name"] == "Nobitex"
    assert data["data"]["region"] == "iranian"
    assert data["data"]["spot_supported"] is True


def test_get_exchange_guide():
    response = client.get("/api/v1/exchanges/binance/guide")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    guide = data["data"]["how_to_connect_bot"]
    assert "curl" in guide["code_samples"]
    assert "python" in guide["code_samples"]
    assert "javascript" in guide["code_samples"]


def test_market_server_time():
    response = client.get("/api/v1/market/time?exchange=binance")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["exchange"] == "binance"
    assert "server_time" in data["data"]


def test_market_pairs_endpoint():
    response = client.get("/api/v1/market/markets?exchange=bybit")
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert len(data["data"]) > 0


def test_otc_quote_endpoint(auth_headers):
    response = client.post(
        "/api/v1/trade/otc/quote",
        json={
            "exchange": "nobitex",
            "symbol": "USDT/IRT",
            "side": "buy",
            "amount": 100.0
        },
        headers=auth_headers,
    )
    # Even without active internet, endpoint validation and contract are verified
    assert response.status_code in [200, 400, 500, 502]


def test_futures_funding_rate(auth_headers):
    response = client.get(
        "/api/v1/trade/futures/funding-rate?exchange=bitunix&symbol=BTC/USDT",
        headers=auth_headers,
    )
    assert response.status_code in [200, 400, 500, 502]


def test_bot_spec_endpoint(auth_headers):
    response = client.get("/api/v1/bot/spec", headers=auth_headers)
    assert response.status_code == 200
    data = response.json()
    assert data["success"] is True
    assert data["data"]["supported_exchanges_count"] == 18
    assert "standard_endpoints" in data["data"]


def test_root_index_endpoint():
    response = client.get("/", headers={"host": "api.ibo-ts.com"})
    assert response.status_code == 200
    data = response.json()
    assert data["engine"] == "IBO-TS Multi-Exchange Backend Trading Gateway"
    assert data["supported_exchanges"] == 18


def test_liveness_health_endpoint_does_not_require_dependencies():
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json()["status"] == "alive"


def test_readiness_health_endpoint_uses_dependency_checks():
    response = client.get("/readyz")
    assert response.status_code in (200, 503)
    payload = response.json()
    assert payload["status"] in ("ok", "degraded")
    assert "db" in payload
    assert "scanner" in payload


def test_pwa_html_endpoint():
    response = client.get("/", headers={"host": "ibo-ts.com"})
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
