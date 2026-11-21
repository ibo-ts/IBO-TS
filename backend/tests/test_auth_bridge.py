import time
import pytest
from httpx import AsyncClient, ASGITransport
from api.app import app
from api.routes.auth_google import _sign_state


@pytest.mark.asyncio
async def test_google_login_redirects_via_com_bridge_for_ir_domain(monkeypatch):
    monkeypatch.setenv("GOOGLE_CLIENT_ID", "test-google-client-id")
    monkeypatch.setenv("GOOGLE_CLIENT_SECRET", "test-google-secret")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.ir") as client:
        resp = await client.get("/api/v1/auth/google/login", follow_redirects=False)
        assert resp.status_code == 302
        location = resp.headers["Location"]
        assert "accounts.google.com" in location
        # Must pass canonical .com callback so Google doesn't reject .ir
        assert "redirect_uri=https%3A%2F%2Fibo-ts.com%2Fapi%2Fv1%2Fauth%2Fgoogle%2Fcallback" in location


@pytest.mark.asyncio
async def test_github_login_redirects_via_com_bridge_for_ir_domain(monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "test-github-client-id")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "test-github-secret")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.ir") as client:
        resp = await client.get("/api/v1/auth/github/login", follow_redirects=False)
        assert resp.status_code == 302
        location = resp.headers["Location"]
        assert "github.com/login/oauth/authorize" in location
        assert "redirect_uri=https%3A%2F%2Fibo-ts.com%2Fapi%2Fv1%2Fauth%2Fgithub%2Fcallback" in location


@pytest.mark.asyncio
async def test_sso_bridge_endpoint_accepts_valid_ticket_and_sets_cookie():
    test_jwt = "header.payload.signature"
    ticket = _sign_state({"jwt": test_jwt, "u": "usr_test123", "vd": int(time.time())})

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.ir") as client:
        resp = await client.get(f"/api/v1/auth/sso-bridge?ticket={ticket}", follow_redirects=False)
        assert resp.status_code == 303
        assert resp.headers["Location"] == f"/?auth=ok&token={test_jwt}"
        assert "ibots_session_jwt" in resp.cookies


@pytest.mark.asyncio
async def test_sso_bridge_rejects_invalid_ticket():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.ir") as client:
        resp = await client.get("/api/v1/auth/sso-bridge?ticket=invalid.tampered", follow_redirects=False)
        assert resp.status_code == 403
