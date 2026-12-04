import pytest
from httpx import AsyncClient, ASGITransport
from api.app import app


@pytest.mark.asyncio
async def test_github_auth_config():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost:3001") as client:
        resp = await client.get("/api/v1/auth/github/config")
        assert resp.status_code == 200
        data = resp.json()
        assert "configured" in data
        assert "client_id" in data


@pytest.mark.asyncio
async def test_google_auth_login_endpoint_exists():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost:3001") as client:
        resp = await client.get("/api/v1/auth/google/login", follow_redirects=False)
        assert resp.status_code in (302, 307, 503)


@pytest.mark.asyncio
async def test_github_auth_login_endpoint():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://localhost:3001") as client:
        resp = await client.get("/api/v1/auth/github/login", follow_redirects=False)
        # localhost without config may sandbox-login (303 /?auth=ok&token=...) or redirect to GitHub
        assert resp.status_code in (302, 303, 307)
        loc = resp.headers.get("location", "")
        assert "github.com/login/oauth/authorize" in loc or "auth=ok" in loc or "auth_error=" in loc


@pytest.mark.asyncio
async def test_github_auth_domain_resolution(monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID_IR", "client_id_ir_val")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET_IR", "client_sec_ir_val")
    monkeypatch.setenv("GITHUB_CLIENT_ID_COM", "client_id_com_val")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET_COM", "client_sec_com_val")

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.ir") as client:
        resp = await client.get("/api/v1/auth/github/config")
        assert resp.status_code == 200
        assert resp.json()["client_id"] == "client_id_ir_val"

    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.com") as client:
        resp = await client.get("/api/v1/auth/github/config")
        assert resp.status_code == 200
        assert resp.json()["client_id"] == "client_id_com_val"


@pytest.mark.asyncio
async def test_github_unconfigured_public_host_redirects_with_error(monkeypatch):
    for k in ["GITHUB_CLIENT_ID","GITHUB_CLIENT_SECRET","GITHUB_CLIENT_ID_COM","GITHUB_CLIENT_SECRET_COM","GITHUB_CLIENT_ID_IR","GITHUB_CLIENT_SECRET_IR"]:
        monkeypatch.delenv(k, raising=False)
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.com") as client:
        resp = await client.get("/api/v1/auth/github/start", follow_redirects=False)
        assert resp.status_code == 303
        assert "auth_error=github_unconfigured" in resp.headers.get("location", "")


@pytest.mark.asyncio
async def test_github_callback_error_redirects(monkeypatch):
    monkeypatch.setenv("GITHUB_CLIENT_ID", "cid")
    monkeypatch.setenv("GITHUB_CLIENT_SECRET", "sec")
    async with AsyncClient(transport=ASGITransport(app=app), base_url="https://ibo-ts.com") as client:
        resp = await client.get("/api/v1/auth/github/callback?error=access_denied&state=x&code=y", follow_redirects=False)
        assert resp.status_code == 303
        assert "auth_error=github_access_denied" in resp.headers.get("location", "")
