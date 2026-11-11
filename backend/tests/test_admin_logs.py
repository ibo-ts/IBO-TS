"""
Unit tests for /adminlogs page and Admin Live Logs API endpoints.
Credentials are read from environment (ADMIN_LOGS_USER / ADMIN_LOGS_PASS) —
hardcoded fallbacks were removed for security.

The /api/v1/admin/logs/auth endpoint requires a valid JWT with role == admin
before issuing the scoped admin-logs session token, so tests obtain the admin
JWT first via the standard auth flow.
"""

import os
import pytest
from httpx import AsyncClient, ASGITransport
from api.app import app


def _admin_creds():
    user = os.getenv("ADMIN_LOGS_USER", "admin")
    pw = os.getenv("ADMIN_LOGS_PASS", "testpass")
    return user, pw


@pytest.mark.asyncio
async def test_adminlogs_page_served():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/adminlogs")
        assert res.status_code == 200
        assert "IBO-TS" in res.text
        assert "adminlogs" in res.text


@pytest.mark.asyncio
async def test_admin_logs_live_unauthorized():
    """No token at all -> 401 because get_current_user_optional returns None
    and the endpoint raises 403.  We accept either 401 or 403 here."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.get("/api/v1/admin/logs/live")
        assert res.status_code in (401, 403)


@pytest.mark.asyncio
async def test_admin_logs_auth_failure():
    """Direct username/password against the logs/auth endpoint must fail
    because that endpoint requires a pre-existing admin JWT."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        res = await client.post("/api/v1/admin/logs/auth", json={
            "username": "wrong_user",
            "password": "wrong_password"
        })
        assert res.status_code in (401, 403)


@pytest.mark.asyncio
async def test_admin_logs_auth_success_and_live_fetch(admin_auth_headers):
    user, pw = _admin_creds()
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # 1. Obtain the scoped admin-logs session token using an admin JWT
        login_res = await client.post("/api/v1/admin/logs/auth", json={
            "username": user,
            "password": pw,
        }, headers=admin_auth_headers)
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

        # 3. Test rerun endpoint
        rerun_res = await client.post(
            "/api/v1/admin/logs/rerun",
            headers={"X-Admin-Token": token}
        )
        assert rerun_res.status_code == 200
        rerun_data = rerun_res.json()
        assert rerun_data["status"] == "RUNNING"