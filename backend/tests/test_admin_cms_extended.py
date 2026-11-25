"""Comprehensive pytest suite for Admin Users & Operations CMS endpoints."""

import datetime
import secrets
import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.auth_utils import create_access_token
from core.vault.database import async_session
from core.vault.models import (
    ExternalIdentity,
    OutboundEmailLog,
    Subscription,
    SupportMessage,
    User,
    UserTradingSettings,
    get_utc_now,
)


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.asyncio
async def test_admin_users_troubleshooting_and_subscriptions(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_ext_{suffix}"
    admin_email = f"adm_ext_{suffix}@ibo-ts.test"
    target_id = f"usr_ext_{suffix}"
    target_email = f"usr_ext_{suffix}@ibo-ts.test"
    now = get_utc_now()

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Master Admin",
            is_active=True,
            is_verified=True,
        )
        # Provision a troubled user: locked, unverified, bot enabled with NO sub & NO exchange key
        target = User(
            id=target_id,
            email=target_email,
            role="user",
            full_name="Troubled Trader",
            auth_provider="email_manual",
            is_active=True,
            is_verified=False,
            failed_login_attempts=7,
            locked_until=now + datetime.timedelta(minutes=30),
        )
        session.add(admin)
        session.add(target)
        await session.flush()

        session.add(UserTradingSettings(
            user_id=target_id,
            exchange_id="nobitex",
            bot_enabled=True,
            capital_allocation_pct=5,
            market_type="futures",
        ))
        session.add(ExternalIdentity(
            user_id=target_id,
            issuer="https://accounts.google.com",
            subject=f"sub_{suffix}",
            provider="google",
            email_at_link=target_email,
        ))
        session.add(OutboundEmailLog(
            recipient_email=target_email,
            sender_email="auth@ibo-ts.ir",
            email_type="otp",
            subject="Test OTP",
            status="failed",
            error_detail="Simulated 429 rate limit",
        ))
        await session.commit()

    admin_token = create_access_token(admin_id, admin_email, role="admin")
    user_token = create_access_token(target_id, target_email, role="user")

    # 1. Non-admin forbidden
    res = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {user_token}"})
    assert res.status_code == 403

    # 2. Search troubled user + verify automated issue detection
    res = client.get(
        f"/api/v1/admin/users?q={target_email}&has_issues=yes",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    payload = res.json()
    assert payload["total"] == 1
    u_row = payload["users"][0]
    issue_codes = {i["code"] for i in u_row["issues"]}
    assert "account_locked" in issue_codes
    assert "unverified_email" in issue_codes
    assert "bot_without_addon" in issue_codes
    assert "bot_without_exchange" in issue_codes
    assert "email_delivery_failed" in issue_codes

    # 3. Inspect full 360 dossier
    res = client.get(
        f"/api/v1/admin/users/{target_id}/dossier",
        headers={"Authorization": f"Bearer {admin_token}"},
    )
    assert res.status_code == 200
    dossier = res.json()
    assert dossier["user"]["id"] == target_id
    assert len(dossier["external_identities"]) == 1
    assert len(dossier["email_logs"]) == 1
    assert len(dossier["trading_settings"]) == 1

    # 4. Self-demotion blocked for admin
    res = client.put(
        f"/api/v1/admin/users/{admin_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"role": "user"},
    )
    assert res.status_code == 400

    # 5. Update user fields flexibly
    res = client.put(
        f"/api/v1/admin/users/{target_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"full_name": "Fixed Trader Name", "referral_code": f"FX-{suffix[:4].upper()}"},
    )
    assert res.status_code == 200
    assert "full_name" in res.json()["changed_fields"]

    # 6. Execute troubleshooting actions: unlock, verify_email, reset_password, unlink_identity
    res = client.post(
        f"/api/v1/admin/users/{target_id}/actions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"action": "unlock"},
    )
    assert res.status_code == 200

    res = client.post(
        f"/api/v1/admin/users/{target_id}/actions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"action": "verify_email"},
    )
    assert res.status_code == 200

    res = client.post(
        f"/api/v1/admin/users/{target_id}/actions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"action": "reset_password", "new_password": "StrongTempPass123!"},
    )
    assert res.status_code == 200

    ext_id = dossier["external_identities"][0]["id"]
    res = client.post(
        f"/api/v1/admin/users/{target_id}/actions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"action": "unlink_identity", "target_id": ext_id},
    )
    assert res.status_code == 200

    # 7. Grant custom subscription with bot addon & patch duration
    res = client.post(
        f"/api/v1/admin/users/{target_id}/subscriptions",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"plan_code": "1m", "duration_days": 30, "has_bot_addon": False},
    )
    assert res.status_code == 200
    sub_id = res.json()["subscription_id"]

    res = client.patch(
        f"/api/v1/admin/users/subscriptions/{sub_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"extend_days": 15, "has_bot_addon": True},
    )
    assert res.status_code == 200
    assert res.json()["subscription"]["has_bot_addon"] is True


@pytest.mark.asyncio
async def test_admin_operations_overview_trading_comms_and_diagnostics(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_ops_{suffix}"
    admin_email = f"adm_ops_{suffix}@ibo-ts.test"
    user_id = f"usr_ops_{suffix}"
    user_email = f"usr_ops_{suffix}@ibo-ts.test"

    async with async_session() as session:
        session.add(User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Ops Admin",
            is_active=True,
            is_verified=True,
        ))
        session.add(User(
            id=user_id,
            email=user_email,
            role="user",
            full_name="Ops User",
            is_active=True,
            is_verified=True,
        ))
        ticket = SupportMessage(
            user_id=user_id,
            sender_email=user_email,
            sender_name="Ops User",
            subject="Need help with API",
            message="My exchange key shows invalid signature.",
            status="unread",
        )
        session.add(ticket)
        await session.commit()
        await session.refresh(ticket)
        ticket_id = ticket.id

    admin_token = create_access_token(admin_id, admin_email, role="admin")
    user_token = create_access_token(user_id, user_email, role="user")

    # Non-admin denied on ops
    assert client.get("/api/v1/admin/ops/overview", headers={"Authorization": f"Bearer {user_token}"}).status_code == 403

    # 1. Overview KPIs + Anomalies
    res = client.get("/api/v1/admin/ops/overview", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    ov = res.json()
    assert ov["kpis"]["total_users"] >= 2
    assert "email_quota" in ov
    assert isinstance(ov["anomalies"], list)

    # 2. Global Subscriptions ledger
    res = client.get("/api/v1/admin/ops/subscriptions", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert "subscriptions" in res.json()

    # 3. Trading Ops & Vault logs
    res = client.get("/api/v1/admin/ops/trading", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert "engine" in res.json()
    assert "bots" in res.json()

    # 4. Communications & Ticket status patch
    res = client.get("/api/v1/admin/ops/communications", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert len(res.json()["tickets"]) >= 1

    res = client.patch(
        f"/api/v1/admin/ops/support-tickets/{ticket_id}",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"status": "closed"},
    )
    assert res.status_code == 200

    # 5. Notifications hub
    res = client.get("/api/v1/admin/ops/notifications", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert "telegram" in res.json()
    assert "web_push" in res.json()

    # 6. Diagnostics & Logs tailer
    res = client.get("/api/v1/admin/ops/diagnostics", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    diag = res.json()
    assert len(diag["database"]["tables"]) >= 10

    res = client.get("/api/v1/admin/ops/logs?file=backend.log&lines=20", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    assert res.json()["file"] == "backend.log"

    # 7. Multi-store APKs & SEO Hub
    res = client.get("/api/v1/admin/ops/stores-seo", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    ss = res.json()
    assert len(ss["stores"]) == 10
    assert "com" in ss["dual_domain"] and "ir" in ss["dual_domain"]

    # 8. Signals & Scanner Hub
    res = client.get("/api/v1/admin/ops/signals-scanner?limit=10", headers={"Authorization": f"Bearer {admin_token}"})
    assert res.status_code == 200
    sig = res.json()
    assert "engine_status" in sig
    assert "stats" in sig

    # 9. Bulk users action
    res = client.post(
        "/api/v1/admin/users/bulk-action",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"user_ids": [user_id, admin_id], "action": "suspend"},
    )
    assert res.status_code == 200
    # Admin self-suspension skipped; only user_id updated
    assert res.json()["updated_count"] == 1

    # 10. Bazaar OAuth test connection endpoint
    res = client.post(
        "/api/v1/admin/configs/test-connection",
        headers={"Authorization": f"Bearer {admin_token}"},
        json={"service": "bazaar_oauth"},
    )
    assert res.status_code == 200
    assert res.json()["service"] == "bazaar_oauth"
