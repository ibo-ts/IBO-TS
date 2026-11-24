"""Unit test suite for Admin System Configs & Live Connectivity Testing."""

import secrets
import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.vault.database import async_session
from core.vault.models import User
from core.auth_utils import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.asyncio
async def test_admin_configs_access_control_and_masking(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_cfg_{suffix}"
    admin_email = f"admin_cfg_{suffix}@ibo-ts.test"
    user_id = f"usr_cfg_{suffix}"
    user_email = f"user_cfg_{suffix}@ibo-ts.test"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Config Admin",
            is_active=True,
            is_verified=True,
        )
        user = User(
            id=user_id,
            email=user_email,
            role="user",
            full_name="Regular User",
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        session.add(user)
        await session.commit()

    admin_token = create_access_token(admin_id, admin_email, role="admin")
    user_token = create_access_token(user_id, user_email, role="user")

    # 1. Non-admin forbidden
    res = client.get(
        "/api/v1/admin/configs",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert res.status_code == 403

    # 2. Admin allowed, receives full catalog & stats
    res = client.get(
        "/api/v1/admin/configs",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "categories" in data
    assert "configs" in data
    assert "stats" in data
    assert data["stats"]["total_keys"] > 20
    assert 0 <= data["stats"]["readiness_pct"] <= 100

    # 3. Check secret masking
    configs = {c["key"]: c for c in data["configs"]}
    assert "RESEND_API_KEY_COM" in configs
    resend_item = configs["RESEND_API_KEY_COM"]
    assert resend_item["is_secret"] is True
    # Secret should NOT be returned raw in `value`
    assert resend_item["value"] == ""
    if resend_item["is_set"]:
        assert "••••" in resend_item["masked_value"]

    # 4. Reveal secret endpoint
    res = client.get(
        "/api/v1/admin/configs/reveal/RESEND_API_KEY_COM",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    reveal_data = res.json()
    assert reveal_data["key"] == "RESEND_API_KEY_COM"
    assert "value" in reveal_data

    # Non-admin forbidden from reveal
    res = client.get(
        "/api/v1/admin/configs/reveal/RESEND_API_KEY_COM",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert res.status_code == 403


@pytest.mark.asyncio
async def test_admin_configs_update_and_backup(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_upd_{suffix}"
    admin_email = f"admin_upd_{suffix}@ibo-ts.test"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Config Updater",
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        await session.commit()

    admin_token = create_access_token(admin_id, admin_email, role="admin")

    # Update a non-breaking key like RESEND_FROM_NAME
    res = client.put(
        "/api/v1/admin/configs",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"updates": {"RESEND_FROM_NAME": "IBO-TS Trading System"}},
    )
    assert res.status_code == 200
    data = res.json()
    assert data["status"] == "success"
    assert "RESEND_FROM_NAME" in data["updated_keys"]
    assert "backup_created" in data


@pytest.mark.asyncio
async def test_admin_configs_test_connection(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_tst_{suffix}"
    admin_email = f"admin_tst_{suffix}@ibo-ts.test"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Tester Admin",
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        await session.commit()

    admin_token = create_access_token(admin_id, admin_email, role="admin")

    # 1. Test SQLite DB connection
    res = client.post(
        "/api/v1/admin/configs/test-connection",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"service": "sqlite_db"}
    )
    assert res.status_code == 200
    data = res.json()
    assert data["success"] is True
    assert data["service"] == "sqlite_db"
    assert "user_count" in data["details"]

    # 2. Test Store RSA Key validation with a known sample or real key
    res = client.post(
        "/api/v1/admin/configs/test-connection",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"service": "store_rsa"}
    )
    assert res.status_code == 200
    rsa_data = res.json()
    assert rsa_data["service"] == "store_rsa"
    # Even if unconfigured or configured, it returns a structured 200 JSON
    assert "success" in rsa_data
