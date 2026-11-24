"""Test suite for Admin Affiliate CMS (Settings, Accounting Ledger, User Searcher, and Payout Actions)."""

import secrets
import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.vault.database import async_session
from core.vault.models import User, AffiliateReferral, AffiliatePayout
from core.auth_utils import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


@pytest.mark.asyncio
async def test_admin_affiliate_settings_flow(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_{suffix}"
    admin_email = f"admin_{suffix}@ibo-ts.test"
    user_id = f"usr_{suffix}"
    user_email = f"user_{suffix}@ibo-ts.test"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Admin Test",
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
        "/api/v1/admin/affiliate/settings",
        headers={"Authorization": f"Bearer {user_token}"}
    )
    assert res.status_code == 403

    # 2. Admin can get settings
    res = client.get(
        "/api/v1/admin/affiliate/settings",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    settings = res.json()["settings"]
    assert "default_commission_rate_pct" in settings

    # 3. Admin can update settings
    new_settings = {
        "default_commission_rate_pct": 20,
        "multi_tier_enabled": True,
        "tiers": [
            {"name": "Bronze", "min_conversions": 0, "rate_pct": 20},
            {"name": "Gold", "min_conversions": 10, "rate_pct": 30},
        ],
        "min_payout_amount_usdt": 25.0,
        "cookie_attribution_days": 45,
        "auto_approve_payouts": False,
        "supported_currencies": ["USDT", "TON"],
        "supported_networks": ["TRC20", "TON"],
        "payout_instruction_fa": "تسویه روزانه",
        "payout_instruction_en": "Daily settlements",
    }
    res_put = client.put(
        "/api/v1/admin/affiliate/settings",
        json=new_settings,
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_put.status_code == 200
    assert res_put.json()["settings"]["default_commission_rate_pct"] == 20
    assert res_put.json()["settings"]["cookie_attribution_days"] == 45


@pytest.mark.asyncio
async def test_admin_affiliate_accounting_and_payout_action(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_{suffix}"
    admin_email = f"admin_{suffix}@ibo-ts.test"
    partner_id = f"part_{suffix}"
    partner_email = f"partner_{suffix}@ibo-ts.test"
    ref_code = f"IBO-{suffix[:4].upper()}"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Admin Test",
            is_active=True,
            is_verified=True,
        )
        partner = User(
            id=partner_id,
            email=partner_email,
            role="user",
            full_name="Partner Pro",
            referral_code=ref_code,
            payout_wallet_address="T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb",
            payout_wallet_currency="USDT",
            payout_wallet_network="TRC20",
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        session.add(partner)
        await session.commit()

        ref1 = AffiliateReferral(
            referrer_user_id=partner_id,
            referral_code=ref_code,
            status="converted",
            plan_code="3m_pro",
            order_amount_usdt=100.0,
            commission_amount_usdt=15.0,
        )
        session.add(ref1)

        payout1 = AffiliatePayout(
            user_id=partner_id,
            amount_usdt=15.0,
            wallet_address="T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb",
            currency="USDT",
            network="TRC20",
            status="pending",
        )
        session.add(payout1)
        await session.commit()
        await session.refresh(payout1)
        payout_id = payout1.id

    admin_token = create_access_token(admin_id, admin_email, role="admin")

    # 1. Fetch accounting ledger
    res = client.get(
        "/api/v1/admin/affiliate/accounting",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res.status_code == 200
    body = res.json()
    assert "ledger" in body
    assert "payouts" in body
    assert body["ledger"]["total_revenue_usdt"] >= 100.0
    assert body["ledger"]["total_commission_generated_usdt"] >= 15.0

    # 2. Complete payout with TXID
    tx_hash = "0x" + "a" * 64
    act_res = client.post(
        f"/api/v1/admin/affiliate/payouts/{payout_id}/action",
        json={"action": "complete", "tx_hash": tx_hash, "note": "Transferred via TronLink"},
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert act_res.status_code == 200
    assert act_res.json()["payout"]["status"] == "completed"
    assert act_res.json()["payout"]["tx_hash"] == tx_hash

    # 3. Create manual payout
    man_res = client.post(
        "/api/v1/admin/affiliate/payouts/create",
        json={
            "user_id": partner_id,
            "amount_usdt": 50.0,
            "wallet_address": "T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb",
            "network": "TRC20",
            "currency": "USDT",
            "tx_hash": "0xmanual_tx_123",
            "note": "Bonus commission"
        },
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert man_res.status_code == 200
    assert man_res.json()["status"] == "success"


@pytest.mark.asyncio
async def test_admin_affiliate_search_and_dossier(client):
    suffix = secrets.token_hex(4)
    admin_id = f"adm_{suffix}"
    admin_email = f"admin_{suffix}@ibo-ts.test"
    partner_id = f"part_{suffix}"
    partner_email = f"partner_{suffix}@ibo-ts.test"
    ref_code = f"IBO-{suffix[:4].upper()}"

    async with async_session() as session:
        admin = User(
            id=admin_id,
            email=admin_email,
            role="admin",
            full_name="Admin Test",
            is_active=True,
            is_verified=True,
        )
        partner = User(
            id=partner_id,
            email=partner_email,
            role="user",
            full_name="Partner Pro",
            referral_code=ref_code,
            payout_wallet_address="T9yD14Nj9j7xAB4dbGeiX9h8unkKHxuWwb",
            payout_wallet_currency="USDT",
            payout_wallet_network="TRC20",
            is_active=True,
            is_verified=True,
        )
        session.add(admin)
        session.add(partner)
        await session.commit()

        ref1 = AffiliateReferral(
            referrer_user_id=partner_id,
            referral_code=ref_code,
            status="converted",
            plan_code="3m_pro",
            order_amount_usdt=100.0,
            commission_amount_usdt=15.0,
        )
        session.add(ref1)
        await session.commit()

    admin_token = create_access_token(admin_id, admin_email, role="admin")

    # Search by referral code
    res_code = client.get(
        f"/api/v1/admin/affiliate/users?q={ref_code}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_code.status_code == 200
    users = res_code.json()["users"]
    assert len(users) >= 1
    assert users[0]["id"] == partner_id
    assert users[0]["stats"]["conversions"] >= 1

    # Search by email
    res_email = client.get(
        f"/api/v1/admin/affiliate/users?q={partner_email}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_email.status_code == 200
    assert len(res_email.json()["users"]) >= 1

    # View User Dossier
    res_dossier = client.get(
        f"/api/v1/admin/affiliate/users/{partner_id}",
        headers={"Authorization": f"Bearer {admin_token}"}
    )
    assert res_dossier.status_code == 200
    dossier = res_dossier.json()
    assert dossier["user"]["email"] == partner_email
    assert len(dossier["referrals"]) >= 1
