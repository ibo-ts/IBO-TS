"""F-12: bot spec/policy matrix hard tests."""
import asyncio
import os
from fastapi.testclient import TestClient

os.environ.setdefault("AUTH_SECRET_KEY", "ci-test-auth-secret-key")
os.environ.setdefault("VAULT_MASTER_KEY", "ci-test-vault-master-key")

from api.app import app
from core.auth_utils import create_access_token
from core.vault.database import async_session, init_db
from core.vault.models import User

client = TestClient(app)


async def _ensure_user(uid, email, role="user"):
    await init_db()
    async with async_session() as s:
        u = await s.get(User, uid)
        if not u:
            s.add(User(id=uid, email=email, auth_provider="email_manual", full_name=uid, role=role, is_active=True))
            await s.commit()


def _auth(uid, role="user", email=None):
    email = email or f"{uid}@test.local"
    asyncio.run(_ensure_user(uid, email, role=role))
    return {"Authorization": f"Bearer {create_access_token(user_id=uid, email=email, role=role)}"}


def test_bot_spec_requires_auth_and_subscription():
    r = client.get("/api/v1/bot/spec")
    assert r.status_code in (401, 403)


def test_bot_spec_exposes_security_policy_matrix():
    # admin bypasses subscription in require_active_subscription
    r = client.get("/api/v1/bot/spec", headers=_auth("adm_spec", role="admin", email="adm_spec@test.local"))
    assert r.status_code == 200
    body = r.json()
    spec = body.get("data", body)
    policy = spec.get("auth_policy", {})
    assert "bot_webhook" in policy
    assert "bot_spec" in policy
    ep = spec["standard_endpoints"]["bot_webhook"]
    assert ep["auth"] == "bearer_jwt+active_subscription+bot_addon+BOT_WEBHOOK_SECRET"
    assert "credentials" not in ep["body"]
    for k in ["account_balances","spot_create_order","spot_cancel_order","futures_create_order","futures_cancel_order","futures_positions"]:
        assert "credentials" not in spec["standard_endpoints"][k].get("body", {})
