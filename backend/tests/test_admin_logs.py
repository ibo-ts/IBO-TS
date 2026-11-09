"""
Unit tests for /adminlogs page and Admin Live Logs API endpoints.
"""

import pytest
from httpx import AsyncClient, ASGITransport
from api.app import app


@pytest.mark.asyncio
async def test_adminlogs_page_served():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/adminlogs")
        assert res.status_code == 200
        assert "IBO-TS Master Admin" in res.text
        assert "AliKhani0916@" in res.text
        assert "adminlogs" in res.text


@pytest.mark.asyncio
async def test_admin_logs_live_unauthorized():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/v1/admin/logs/live")
        assert res.status_code == 401
        assert "WWW-Authenticate" in res.headers


@pytest.mark.asyncio
async def test_admin_logs_auth_failure():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post("/api/v1/admin/logs/auth", json={
            "username": "wrong_user",
            "password": "wrong_password"
        })
        assert res.status_code == 401


@pytest.mark.asyncio
async def test_admin_logs_auth_success_and_live_fetch():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Login with specified credentials
        login_res = await client.post("/api/v1/admin/logs/auth", json={
            "username": "AliKhani0916@",
            "password": "Ali0916/Ali0916/"
        })
        assert login_res.status_code == 200
        login_data = login_res.json()
        assert login_data["success"] is True
        token = login_data["token"]
        assert token

        # 2. Fetch live logs using token in Authorization Bearer
        live_res = await client.get(
            "/api/v1/admin/logs/live",
            headers={"Authorization": f"Bearer {token}"}
        )
        assert live_res.status_code == 200
        data = live_res.json()
        assert data["status"] in ("RUNNING", "STOPPED")
        assert "tehran_time" in data
        assert "html_output" in data
        assert "raw_output" in data
        assert "IBO-TS MASTER SYSTEM" in data["raw_output"]

        # 3. Test rerun endpoint
        rerun_res = await client.post(
            "/api/v1/admin/logs/rerun",
            headers={"X-Admin-Token": token}
        )
        assert rerun_res.status_code == 200
        rerun_data = rerun_res.json()
        assert rerun_data["status"] == "RUNNING"

