"""Integration tests for Multi-Tenant Vault and Central Server Relay."""

import pytest
import pytest_asyncio
from fastapi.testclient import TestClient
from api.app import app
from core.vault.database import init_db
from core.auth_utils import create_access_token
from core.vault.models import User, get_utc_now
from core.vault.database import async_session

client = TestClient(app)

TEST_USER_ID = "usr_test_google_101"
ADMIN_USER_ID = "usr_test_admin_001"
NO_BOT_USER_ID = "usr_test_no_bot_102"
NO_SUB_USER_ID = "usr_test_no_sub_103"


@pytest.fixture(scope="module", autouse=True)
def setup_database():
    import asyncio
    from datetime import timedelta
    from sqlalchemy import select
    from core.vault.models import Subscription, get_utc_now

    async def _seed():
        await init_db()
        async with async_session() as session:
            existing = await session.get(User, TEST_USER_ID)
            if not existing:
                user = User(
                    id=TEST_USER_ID,
                    email="trader101@gmail.com",
                    auth_provider="google_sso",
                    full_name="Google Trader 101",
                    is_active=True,
                )
                session.add(user)
                await session.commit()

            admin = await session.get(User, ADMIN_USER_ID)
            if not admin:
                session.add(
                    User(
                        id=ADMIN_USER_ID,
                        email="admin101@ibo-ts.test",
                        auth_provider="email_manual",
                        full_name="CI Admin",
                        is_active=True,
                        role="admin",
                    )
                )
                await session.commit()

            no_bot = await session.get(User, NO_BOT_USER_ID)
            if not no_bot:
                session.add(
                    User(
                        id=NO_BOT_USER_ID,
                        email="nobot102@ibo-ts.test",
                        auth_provider="email_manual",
                        full_name="No Bot Trader",
                        is_active=True,
                    )
                )
                await session.commit()

            no_sub = await session.get(User, NO_SUB_USER_ID)
            if not no_sub:
                session.add(
                    User(
                        id=NO_SUB_USER_ID,
                        email="nosub103@ibo-ts.test",
                        auth_provider="email_manual",
                        full_name="No Sub Trader",
                        is_active=True,
                    )
                )
                await session.commit()

            now = get_utc_now()
            result = await session.execute(
                select(Subscription).where(Subscription.user_id == TEST_USER_ID)
            )
            sub_test = result.scalars().first()
            if not sub_test:
                session.add(
                    Subscription(
                        user_id=TEST_USER_ID,
                        plan_code="1m",
                        plan_title="Test Plan",
                        has_bot_addon=True,
                        payment_status="active",
                        starts_at=now,
                        expires_at=now + timedelta(days=30),
                    )
                )
            else:
                sub_test.has_bot_addon = True

            result_nb = await session.execute(
                select(Subscription).where(Subscription.user_id == NO_BOT_USER_ID)
            )
            if not result_nb.scalars().first():
                session.add(
                    Subscription(
                        user_id=NO_BOT_USER_ID,
                        plan_code="1m",
                        plan_title="No Bot Plan",
                        has_bot_addon=False,
                        payment_status="active",
                        starts_at=now,
                        expires_at=now + timedelta(days=30),
                    )
                )

            await session.commit()

    asyncio.run(_seed())


def _auth_headers(user_id: str = TEST_USER_ID, email: str = "trader101@gmail.com", role: str = "user") -> dict:
    return {"Authorization": f"Bearer {create_access_token(user_id=user_id, email=email, role=role)}"}


def test_vault_user_sync():
    """Test user synchronization from Google SSO or Manual Email."""
    resp = client.post(
        "/api/v1/vault/users",
        json={
            "user_id": TEST_USER_ID,
            "auth_provider": "google_sso",
            "full_name": "Google Trader 101"
        },
        headers=_auth_headers()
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["user_id"] == TEST_USER_ID
    assert data["data"]["auth_provider"] == "google_sso"


def test_vault_user_sync_forbidden_without_token():
    """Vault endpoints require authentication (FIXED security model)."""
    resp = client.post("/api/v1/vault/users", json={"auth_provider": "email_manual"})
    assert resp.status_code == 401


def test_vault_save_and_list_credential():
    """Test saving encrypted API key & secret key, and verifying masked list."""
    # 1. Save credential for Binance
    save_resp = client.post(
        "/api/v1/vault/credentials",
        json={
            "exchange_id": "binance",
            "api_key": "binance_public_key_abc123456789",
            "secret_key": "binance_secret_key_xyz987654321",
            "label": "Primary",
            "testnet": True
        },
        headers=_auth_headers()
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
            "exchange_id": "nobitex",
            "api_key": "nobitex_token_key_11223344",
            "secret_key": "nobitex_secret_55667788",
            "label": "Primary"
        },
        headers=_auth_headers()
    )
    assert save_nobitex.status_code == 200

    # 3. List user credentials (should have both Binance and Nobitex)
    list_resp = client.get("/api/v1/vault/credentials", headers=_auth_headers())
    assert list_resp.status_code == 200
    list_data = list_resp.json()
    assert list_data["success"] is True
    assert len(list_data["data"]) >= 2
    exchanges = [c["exchange_id"] for c in list_data["data"]]
    assert "binance" in exchanges
    assert "nobitex" in exchanges


def test_central_portfolio_calculation():
    """Test aggregated portfolio inquiry for a user."""
    resp = client.get(
        "/api/v1/central/portfolio/usr_test_google_101",
        headers=_auth_headers(ADMIN_USER_ID, "admin101@ibo-ts.test"),
    )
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
        },
        headers=_auth_headers(ADMIN_USER_ID, "admin101@ibo-ts.test"),
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["success"] is True
    assert data["data"]["kill_switch_executed"] is True


def test_vault_delete_credential():
    """Test deleting stored credential."""
    del_resp = client.delete(
        "/api/v1/vault/credentials/nobitex?label=Primary",
        headers=_auth_headers()
    )
    assert del_resp.status_code == 200
    del_data = del_resp.json()
    assert del_data["success"] is True
    assert del_data["data"]["deleted"] is True


def test_vault_balance_endpoint():
    """Test POST /api/v1/vault/balance endpoint requires valid authentication and credentials."""
    # Test without auth -> 401
    resp_no_auth = client.post("/api/v1/vault/balance", json={"exchange_id": "binance", "label": "Primary"})
    assert resp_no_auth.status_code == 401

    # Test with valid auth but non-existent credential -> 400
    resp_with_auth = client.post(
        "/api/v1/vault/balance",
        json={"exchange_id": "nonexistent_exchange", "label": "Primary"},
        headers=_auth_headers()
    )
    assert resp_with_auth.status_code in (400, 500)


def test_vault_requires_bot_addon_when_addon_false():
    """Verify that users with active subscription but WITHOUT bot addon cannot connect exchange keys (403 BOT_ADDON_REQUIRED)."""
    # 1. User with subscription but no bot addon -> 403
    resp_no_bot = client.post(
        "/api/v1/vault/credentials",
        json={
            "exchange_id": "binance",
            "api_key": "some_binance_api_key",
            "secret_key": "some_binance_secret_key",
            "label": "Primary"
        },
        headers=_auth_headers(NO_BOT_USER_ID, "nobot102@ibo-ts.test")
    )
    assert resp_no_bot.status_code == 403
    data = resp_no_bot.json()
    assert data["detail"]["error"] == "BOT_ADDON_REQUIRED"
    assert "افزونه ربات" in data["detail"]["message"]

    # 2. User without subscription -> 402
    resp_no_sub = client.post(
        "/api/v1/vault/credentials",
        json={
            "exchange_id": "binance",
            "api_key": "some_binance_api_key",
            "secret_key": "some_binance_secret_key",
            "label": "Primary"
        },
        headers=_auth_headers(NO_SUB_USER_ID, "nosub103@ibo-ts.test")
    )
    assert resp_no_sub.status_code == 402
    assert resp_no_sub.json()["detail"]["error"] == "SUBSCRIPTION_REQUIRED"


def test_signals_live_locked_without_subscription():
    """Verify that unsubscribed users receive locked status and empty signals on /api/v1/signals/live."""
    # With auth token but no active subscription
    resp = client.get(
        "/api/v1/signals/live",
        headers=_auth_headers(NO_SUB_USER_ID, "nosub103@ibo-ts.test")
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "locked"
    assert data["is_subscribed"] is False
    assert data["signals"] == []
    assert "پوزیشن‌های فعال ربات" in data["message"]

    # Without token
    resp_anon = client.get("/api/v1/signals/live")
    assert resp_anon.status_code == 200
    assert resp_anon.json()["status"] == "locked"
    assert resp_anon.json()["is_subscribed"] is False
    assert resp_anon.json()["signals"] == []


def test_signals_history_contains_only_closed_trades():
    """Verify that /api/v1/signals/history strictly contains closed trades and no open positions."""
    resp = client.get("/api/v1/signals/history?limit=100")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    history = data.get("history", [])
    for trade in history:
        assert "OPEN" not in str(trade.get("status", "")).upper()
        assert "در جریان" not in str(trade.get("outcome", ""))



def test_websocket_central_events_requires_admin():
    """Admin-authenticated clients can use central WS; anonymous/query-token/non-admin rejected (F-09)."""
    from starlette.websockets import WebSocketDisconnect

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/central") as websocket:
            websocket.receive_json()

    user_token = create_access_token(TEST_USER_ID, "vault-test@ibo-ts.test", role="user")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/central?token={user_token}") as websocket:
            websocket.receive_json()
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/central", headers={"Authorization": f"Bearer {user_token}"}) as websocket:
            websocket.receive_json()

    admin_headers = _auth_headers(ADMIN_USER_ID, "admin@ibo-ts.test", role="admin")
    token = admin_headers["Authorization"].split(" ", 1)[1]
    with client.websocket_connect("/ws/central", headers={"Authorization": f"Bearer {token}"}) as websocket:
        initial = websocket.receive_json()
        assert initial["event"] == "connected"
        websocket.send_text("hello_central")
        ack = websocket.receive_json()
        assert ack["event"] == "ack"
        assert ack["received"] == "hello_central"


def test_websocket_portfolio_authz_and_query_fallback(monkeypatch):
    """F-09: portfolio WS requires subject/admin; accepts header/cookie and query fallback (migration)."""
    from starlette.websockets import WebSocketDisconnect
    import api.routes.websocket_stream as ws_mod

    async def fake_summary(*args, **kwargs):
        return {"nav": 1.0, "positions": []}

    class FakeSession:
        async def __aenter__(self):
            return object()
        async def __aexit__(self, exc_type, exc, tb):
            return False

    monkeypatch.setattr(ws_mod.PortfolioService, "get_user_portfolio_summary", fake_summary)
    monkeypatch.setattr(ws_mod, "AsyncSessionLocal", lambda: FakeSession())

    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}") as websocket:
            websocket.receive_json()

    other_token = create_access_token("usr_other", "other@ibo-ts.test", role="user")
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}", headers={"Authorization": f"Bearer {other_token}"}) as websocket:
            websocket.receive_json()

    own_token = create_access_token(TEST_USER_ID, "vault-test@ibo-ts.test", role="user")
    with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}", headers={"Authorization": f"Bearer {own_token}"}) as websocket:
        msg = websocket.receive_json()
        assert msg["event"] == "portfolio_update"
        assert msg["user_id"] == TEST_USER_ID

    with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}?token={own_token}") as websocket:
        msg = websocket.receive_json()
        assert msg["event"] == "portfolio_update"

    with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}", headers={"Cookie": f"ibots_session_jwt={own_token}"}) as websocket:
        msg = websocket.receive_json()
        assert msg["event"] == "portfolio_update"

    admin_token = create_access_token(ADMIN_USER_ID, "admin@ibo-ts.test", role="admin")
    with client.websocket_connect(f"/ws/portfolio/{TEST_USER_ID}", headers={"Authorization": f"Bearer {admin_token}"}) as websocket:
        msg = websocket.receive_json()
        assert msg["event"] == "portfolio_update"

