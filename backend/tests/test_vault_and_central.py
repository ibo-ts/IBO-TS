"""Integration tests for Multi-Tenant Vault and Central Server Relay."""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from api.app import app
from core.vault.database import init_db

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    import asyncio
    asyncio.run(init_db())


def test_vault_user_sync():
    """Test user synchronization from Google SSO or Manual Email."""
    resp = client.post(
        "/api/v1/vault/users",
        json={
            "user_id": "usr_test_google_101",
            "email": "trader101@gmail.com",
            "auth_provider": "google_sso",
            "full_name": "Google Trader 101"
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["user_id"] == "usr_test_google_101"
    assert data["data"]["auth_provider"] == "google_sso"


def test_vault_save_and_list_credential():
    """Test saving encrypted API key & secret key, and verifying masked list."""
    # 1. Save credential for Binance
    save_resp = client.post(
        "/api/v1/vault/credentials",
        json={
            "user_id": "usr_test_google_101",
            "exchange_id": "binance",
            "api_key": "binance_public_key_abc123456789",
            "secret_key": "binance_secret_key_xyz987654321",
            "label": "Primary",
            "testnet": True
        }
    )
    assert save_resp.status_code == 200
    save_data = save_resp.json()
    assert save_data["success"] is True
    assert "api_key_masked" in save_data["data"]
    assert "xyz987654321" not in save_data["data"]["api_key_masked"]  # Secret never exposed

    # 2. Save credential for Nobitex (Iranian exchange)
    save_nobitex = client.post(
        "/api/v1/vault/credentials",
        json={
            "user_id": "usr_test_google_101",
            "exchange_id": "nobitex",
            "api_key": "nobitex_token_key_11223344",
            "secret_key": "nobitex_secret_55667788",
            "label": "Primary"
        }
    )
    assert save_nobitex.status_code == 200

    # 3. List user credentials (should have both Binance and Nobitex)
    list_resp = client.get("/api/v1/vault/credentials/usr_test_google_101")
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert list_data["success"] is True
    assert len(list_data["data"]) >= 2
    exchanges = [c["exchange_id"] for c in list_data["data"]]
    assert "binance" in exchanges
    assert "nobitex" in exchanges


def test_central_portfolio_calculation():
    """Test aggregated portfolio inquiry for a user."""
    resp = client.get("/api/v1/central/portfolio/usr_test_google_101")
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    summary = data["data"]
    assert summary["user_id"] == "usr_test_google_101"
    assert "total_equity_usdt" in summary
    assert "total_equity_irt" in summary
    assert "balances" in summary


def test_central_panic_kill_switch():
    """Test emergency kill-switch cancel endpoint."""
    resp = client.post(
        "/api/v1/central/kill-switch",
        json={
            "user_id": "usr_test_google_101"
        }
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["kill_switch_executed"] is True


def test_vault_delete_credential():
    """Test deleting stored credential."""
    del_resp = client.delete("/api/v1/vault/credentials/usr_test_google_101/nobitex?label=Primary")
    assert del_resp.status_code == 200
    del_data = del_resp.json()
    assert del_data["success"] is True
    assert del_data["data"]["deleted"] is True


def test_websocket_central_events():
    """Test WebSocket inter-service connection and ping-pong message."""
    with client.websocket_connect("/ws/central") as websocket:
        initial = websocket.receive_json()
        assert initial["event"] == "connected"
        websocket.send_text("hello_central")
        ack = websocket.receive_json()
        assert ack["event"] == "ack"
        assert ack["received"] == "hello_central"

