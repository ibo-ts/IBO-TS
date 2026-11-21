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
        assert resp.status_code in (302, 303, 307, 503)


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
