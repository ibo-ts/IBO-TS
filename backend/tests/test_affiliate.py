"""Comprehensive Test Suite for IBO-TS Backend Affiliate & Crypto Payout System.

Covers:
  1. Public affiliate info and terms endpoint (/public-info)
  2. Referral code generation and uniqueness (IBO-XXXX format)
  3. Authenticated dashboard endpoint (/me) with auto-generated code and invite links
  4. Payout wallet configuration with validation (TRC20, BEP20/ERC20, TON)
  5. Payout wallet rejection on malformed address/network
  6. Referral tracking endpoint (/track) and attribution cookie
  7. Registration with referral code linkage
  8. Self-referral protection
  9. Instant 15% commission attribution on subscription conversion
  10. Payout logs and pending earnings math in /me
  11. Unauthorized access guards
"""

import secrets
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from api.app import app
from core.vault.database import async_session
from core.vault.models import User, AffiliateReferral, AffiliatePayout
from core.affiliate_utils import (
    generate_referral_code,
    assign_referral_code_if_needed,
    link_referred_user,
    attribute_subscription_commission,
)
from core.auth_utils import create_access_token


@pytest.fixture
def client():
    return TestClient(app)


# ==============================================================================
# 1. PUBLIC INFO & TERMS
# ==============================================================================

def test_affiliate_public_info(client):
    """Public info endpoint must return 15% commission rate and free participation terms."""
    resp = client.get("/api/v1/affiliate/public-info")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["commission_rate_pct"] == 15
    assert data["subscription_required"] is False
    assert "USDT" in data["supported_currencies"]
    assert "TRC20" in data["supported_networks"]
    assert "TON" in data["supported_networks"]
    assert "15%" in data["headline_fa"] or "۱۵٪" in data["headline_fa"]
    assert "15%" in data["headline_en"]


# ==============================================================================
# 2. REFERRAL CODE GENERATION
# ==============================================================================

def test_referral_code_format():
    """Referral code must conform to 'IBO-XXXX' format (8 characters, uppercase alphanumeric)."""
    for _ in range(20):
        code = generate_referral_code()
        assert len(code) == 8, f"Code {code} must be exactly 8 characters"
        assert code.startswith("IBO-"), f"Code {code} must start with 'IBO-'"
        suffix = code.split("-")[1]
        assert len(suffix) == 4
        assert suffix.isalnum()
        assert suffix.isupper()


# ==============================================================================
# 3. AUTHENTICATED /me ENDPOINT & AUTO CODE CREATION
# ==============================================================================

def test_affiliate_me_unauthorized(client):
    """Accessing /api/v1/affiliate/me without token must be strictly rejected with 401."""
    resp = client.get("/api/v1/affiliate/me")
    assert resp.status_code == 401


@pytest.mark.asyncio
async def test_affiliate_me_auto_generates_code_and_links(client):
    """Calling /me creates referral code if missing, returns .com and .ir links, and initial wallet state."""
    rnd = secrets.token_hex(4)
    test_uid = f"usr_aff_test_{rnd}"
    test_email = f"aff_test_{rnd}@ibo-ts.test"
    token = create_access_token(user_id=test_uid, email=test_email)

    async with async_session() as session:
        user = User(
            id=test_uid,
            email=test_email,
            auth_provider="email_manual",
            full_name="Affiliate Tester One",
            is_active=True,
            referral_code=None,
            payout_wallet_address=None
        )
        session.add(user)
        await session.commit()

    resp = client.get("/api/v1/affiliate/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    code = data["referral_code"]
    assert code.startswith("IBO-")
    assert len(code) == 8

    # Verify invite links
    assert data["invite_link_com"] == f"https://ibo-ts.com/?ref={code}"
    assert data["invite_link_ir"] == f"https://ibo-ts.ir/?ref={code}"
    assert data["commission_rate_pct"] == 15

    # Verify wallet unconfigured
    assert data["wallet"]["is_configured"] is False
    assert data["wallet"]["address"] is None
    assert data["wallet"]["currency"] == "USDT"
    assert data["wallet"]["network"] == "TRC20"

    # Verify user in DB was updated with the new code
    async with async_session() as session:
        refreshed = await session.get(User, test_uid)
        assert refreshed.referral_code == code


# ==============================================================================
# 4. PAYOUT WALLET CONFIGURATION & VALIDATION
# ==============================================================================

@pytest.mark.asyncio
async def test_update_payout_wallet_trc20(client):
    """Updates payout wallet with a valid TRC20 address and checks persistence."""
    rnd = secrets.token_hex(4)
    test_uid = f"usr_wallet_trc_{rnd}"
    test_email = f"wallet_trc_{rnd}@ibo-ts.test"
    token = create_access_token(user_id=test_uid, email=test_email)

    async with async_session() as session:
        session.add(User(id=test_uid, email=test_email, auth_provider="email_manual", is_active=True))
        await session.commit()

    valid_trc20 = "TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q"
    payload = {
        "wallet_address": valid_trc20,
        "currency": "USDT",
        "network": "TRC20"
    }

    resp = client.post(
        "/api/v1/affiliate/wallet",
        json=payload,
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["wallet"]["address"] == valid_trc20
    assert data["wallet"]["network"] == "TRC20"
    assert data["wallet"]["is_configured"] is True

    # Confirm in /me
    me_resp = client.get("/api/v1/affiliate/me", headers={"Authorization": f"Bearer {token}"})
    me_data = me_resp.json()
    assert me_data["wallet"]["address"] == valid_trc20
    assert me_data["wallet"]["is_configured"] is True


@pytest.mark.asyncio
async def test_update_payout_wallet_bep20_and_ton(client):
    """Updates payout wallet with BEP20/ERC20 (0x...) and TON (EQ...) formats."""
    rnd = secrets.token_hex(4)
    test_uid = f"usr_wallet_multi_{rnd}"
    test_email = f"wallet_multi_{rnd}@ibo-ts.test"
    token = create_access_token(user_id=test_uid, email=test_email)

    async with async_session() as session:
        session.add(User(id=test_uid, email=test_email, auth_provider="email_manual", is_active=True))
        await session.commit()

    # 1. BEP20
    valid_bep20 = "0x71C0086E2f0f498308D648943f25B2e256b9c977"
    resp1 = client.post(
        "/api/v1/affiliate/wallet",
        json={"wallet_address": valid_bep20, "currency": "USDT", "network": "BEP20"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp1.status_code == 200
    assert resp1.json()["wallet"]["network"] == "BEP20"

    # 2. TON
    valid_ton = "EQB4q7n8n2e8f7g6h5j4k3m2p1q0r9s8t7u6v5w4x3y2z1a0"
    resp2 = client.post(
        "/api/v1/affiliate/wallet",
        json={"wallet_address": valid_ton, "currency": "TON", "network": "TON"},
        headers={"Authorization": f"Bearer {token}"}
    )
    assert resp2.status_code == 200
    assert resp2.json()["wallet"]["currency"] == "TON"
    assert resp2.json()["wallet"]["network"] == "TON"


@pytest.mark.asyncio
async def test_update_payout_wallet_validation_rejections(client):
    """Strictly rejects invalid or mismatched cryptocurrency addresses."""
    rnd = secrets.token_hex(4)
    test_uid = f"usr_wallet_rej_{rnd}"
    test_email = f"wallet_rej_{rnd}@ibo-ts.test"
    token = create_access_token(user_id=test_uid, email=test_email)

    async with async_session() as session:
        session.add(User(id=test_uid, email=test_email, auth_provider="email_manual", is_active=True))
        await session.commit()

    headers = {"Authorization": f"Bearer {token}"}

    # Too short
    resp = client.post("/api/v1/affiliate/wallet", json={"wallet_address": "T12345", "network": "TRC20"}, headers=headers)
    assert resp.status_code in (400, 422)

    # TRC20 not starting with T
    resp = client.post("/api/v1/affiliate/wallet", json={"wallet_address": "0x71C0086E2f0f498308D648943f25B2e256b9c977", "network": "TRC20"}, headers=headers)
    assert resp.status_code == 400
    assert "TRC20" in resp.json()["detail"]

    # BEP20 not starting with 0x
    resp = client.post("/api/v1/affiliate/wallet", json={"wallet_address": "TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q", "network": "BEP20"}, headers=headers)
    assert resp.status_code == 400
    assert "0x" in resp.json()["detail"]


# ==============================================================================
# 5. REFERRAL TRACKING ENDPOINT (/track)
# ==============================================================================

@pytest.mark.asyncio
async def test_affiliate_track_endpoint(client):
    """Tests referral link tracking, cookie setting, and click counter."""
    rnd = secrets.token_hex(4)
    ref_user_id = f"usr_ref_{rnd}"
    test_code = f"IBO-{secrets.token_hex(2).upper()}"

    async with async_session() as session:
        user = User(
            id=ref_user_id,
            email=f"ref_{rnd}@ibo-ts.test",
            full_name="Master Affiliate",
            referral_code=test_code,
            is_active=True
        )
        session.add(user)
        await session.commit()

    # Valid track
    resp = client.get(f"/api/v1/affiliate/track?ref={test_code}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "success"
    assert data["valid"] is True
    assert data["ref"] == test_code
    assert "Master Affiliate" in data["referrer_name"]
    # Check cookie
    assert f"ibo_ref={test_code}" in resp.headers.get("set-cookie", "")

    # Invalid track
    resp_invalid = client.get("/api/v1/affiliate/track?ref=IBO-FAKE")
    assert resp_invalid.status_code == 200
    assert resp_invalid.json()["valid"] is False


# ==============================================================================
# 6. USER REGISTRATION WITH REFERRAL & SELF-REFERRAL PREVENTION
# ==============================================================================

@pytest.mark.asyncio
async def test_user_registration_with_referral():
    """New user registered with referral code is correctly linked in DB."""
    rnd = secrets.token_hex(4)
    referrer_id = f"usr_inviter_{rnd}"
    invitee_id = f"usr_invitee_{rnd}"
    test_code = f"IBO-{secrets.token_hex(2).upper()}"

    async with async_session() as session:
        # Create inviter
        inviter = User(
            id=referrer_id,
            email=f"inviter_{rnd}@ibo-ts.test",
            referral_code=test_code,
            is_active=True
        )
        session.add(inviter)
        await session.commit()

        # Create invitee
        invitee = User(
            id=invitee_id,
            email=f"invitee_{rnd}@ibo-ts.test",
            is_active=True
        )
        session.add(invitee)

        # Link referral
        ref_record = await link_referred_user(session, invitee, test_code)
        await session.commit()

        assert ref_record is not None
        assert ref_record.referrer_user_id == referrer_id
        assert ref_record.referred_user_id == invitee_id
        assert ref_record.status == "registered"
        assert invitee.referred_by_code == test_code


@pytest.mark.asyncio
async def test_self_referral_prevented():
    """User cannot refer themselves using their own referral code."""
    rnd = secrets.token_hex(4)
    self_id = f"usr_self_ref_{rnd}"
    test_code = f"IBO-{secrets.token_hex(2).upper()}"

    async with async_session() as session:
        user = User(
            id=self_id,
            email=f"selfref_{rnd}@ibo-ts.test",
            referral_code=test_code,
            is_active=True
        )
        session.add(user)
        await session.commit()

        # Attempt self-referral
        result = await link_referred_user(session, user, test_code)
        assert result is None
        assert user.referred_by_code is None


# ==============================================================================
# 7. 15% INSTANT COMMISSION ATTRIBUTION & PAYOUT MATH
# ==============================================================================

@pytest.mark.asyncio
async def test_commission_attribution_and_payout_logs(client):
    """When a referred user buys a plan, 15% commission is attributed and /me shows correct metrics."""
    rnd = secrets.token_hex(4)
    comm_code = f"IBO-{secrets.token_hex(2).upper()}"
    agent_id = f"usr_agent_{rnd}"
    buyer_id = f"usr_buyer_{rnd}"
    agent_email = f"agent_{rnd}@ibo-ts.test"
    token = create_access_token(user_id=agent_id, email=agent_email)

    async with async_session() as session:
        # Create agent
        agent = User(
            id=agent_id,
            email=agent_email,
            referral_code=comm_code,
            payout_wallet_address="TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q",
            payout_wallet_currency="USDT",
            payout_wallet_network="TRC20",
            is_active=True
        )
        session.add(agent)

        # Create referred buyer
        buyer = User(
            id=buyer_id,
            email=f"buyer_{rnd}@ibo-ts.test",
            referred_by_code=comm_code,
            is_active=True
        )
        session.add(buyer)
        await session.commit()

        # Simulate 100 USDT subscription purchase -> 15% = 15.0 USDT
        conv = await attribute_subscription_commission(
            session,
            user=buyer,
            plan_code="3m",
            amount_usdt=100.0
        )
        assert conv is not None
        assert conv.commission_amount_usdt == 15.0
        assert conv.status == "converted"

        # Record a past payout of 5.0 USDT
        payout = AffiliatePayout(
            user_id=agent_id,
            amount_usdt=5.0,
            wallet_address="TQr2yH6eMvGzS9vPzT7p4j8w3r1x9k5m2q",
            currency="USDT",
            network="TRC20",
            tx_hash=f"tx_hash_{secrets.token_hex(8)}",
            status="completed"
        )
        session.add(payout)
        await session.commit()

    # Check dashboard via /me
    resp = client.get("/api/v1/affiliate/me", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    data = resp.json()

    assert data["total_conversions"] == 1
    assert data["total_earnings_usdt"] == 15.0
    assert data["total_paid_usdt"] == 5.0
    assert data["pending_earnings_usdt"] == 10.0  # 15.0 - 5.0
    assert len(data["payouts"]) >= 1
    assert data["payouts"][0]["amount_usdt"] == 5.0
    assert len(data["referrals"]) >= 1
    assert data["referrals"][0]["commission_amount_usdt"] == 15.0
