"""Tests for SnappPay Official Merchant Gateway (Direct + 4-Installment BNPL)."""

import secrets
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.auth_utils import create_access_token
from core.snapppay_gateway import (
    SnappPayActionResult,
    SnappPayEligibilityResult,
    SnappPayTokenResult,
    normalize_iran_mobile,
)
from core.vault.database import async_session
from core.vault.models import PricingPlan, Subscription, User
from sqlalchemy import select


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c


def test_normalize_iran_mobile():
    assert normalize_iran_mobile("09123456789") == "+989123456789"
    assert normalize_iran_mobile("0912-345-6789") == "+989123456789"
    assert normalize_iran_mobile("+989123456789") == "+989123456789"
    assert normalize_iran_mobile("989123456789") == "+989123456789"
    with pytest.raises(ValueError):
        normalize_iran_mobile("12345")


@pytest.mark.asyncio
async def test_snapppay_status_and_fail_closed_without_credentials(client, monkeypatch):
    monkeypatch.setenv("SNAPPPAY_PUBLIC_ENABLED", "1")
    for var in ("SNAPPPAY_CLIENT_ID", "SNAPPPAY_CLIENT_SECRET", "SNAPPPAY_USERNAME", "SNAPPPAY_PASSWORD"):
        monkeypatch.delenv(var, raising=False)

    res = client.get("/api/v1/subscriptions/snapppay/status")
    assert res.status_code == 200
    body = res.json()
    assert body["configured"] is False
    assert "installment_4" in body["supported_modes"]
    assert "direct" in body["supported_modes"]
    assert body["installment_count"] == 4
    assert body["onboarding"]["portal_url"] == "https://portal.snapppay.ir"

    suffix = secrets.token_hex(4)
    uid = f"snp_u_{suffix}"
    email = f"snp_{suffix}@ibo-ts.ir"
    async with async_session() as db:
        db.add(User(id=uid, email=email, role="user", is_active=True, is_verified=True))
        await db.commit()
    token = create_access_token(uid, email, role="user")

    res_chk = client.post(
        "/api/v1/subscriptions/snapppay/checkout",
        headers={"Authorization": f"Bearer {token}"},
        json={"plan_code": "1m", "has_bot_addon": True, "mobile": "09123456789", "payment_mode": "installment_4"},
    )
    assert res_chk.status_code == 503


@pytest.mark.asyncio
async def test_snapppay_checkout_installment_and_callback_verify_settle(client, monkeypatch):
    monkeypatch.setenv("SNAPPPAY_PUBLIC_ENABLED", "1")
    monkeypatch.setenv("SNAPPPAY_CLIENT_ID", "cid-test")
    monkeypatch.setenv("SNAPPPAY_CLIENT_SECRET", "csec-test")
    monkeypatch.setenv("SNAPPPAY_USERNAME", "user-test")
    monkeypatch.setenv("SNAPPPAY_PASSWORD", "pass-test")

    suffix = secrets.token_hex(4)
    uid = f"snp_ok_{suffix}"
    email = f"snp_ok_{suffix}@ibo-ts.ir"
    async with async_session() as db:
        db.add(User(id=uid, email=email, role="user", is_active=True, is_verified=True))
        plan_res = await db.execute(select(PricingPlan).where(PricingPlan.code == "1m"))
        if not plan_res.scalar_one_or_none():
            db.add(
                PricingPlan(
                    code="1m",
                    title_fa="پلن یک‌ماهه",
                    duration_days=30,
                    base_price_toman=2_000_000,
                    base_price_usdt="25",
                    bot_addon_price_toman=1_000_000,
                    bot_addon_price_usdt="15",
                    is_active=True,
                )
            )
        await db.commit()

    token = create_access_token(uid, email, role="user")

    with (
        patch(
            "core.snapppay_gateway.check_eligibility",
            new=AsyncMock(
                return_value=SnappPayEligibilityResult(
                    ok=True, configured=True, eligible=True, title_message="4 قسطه فعال", description="اقساط ۴ ماهه"
                )
            ),
        ),
        patch(
            "core.snapppay_gateway.request_payment_token",
            new=AsyncMock(
                return_value=SnappPayTokenResult(
                    ok=True,
                    configured=True,
                    payment_token="spp_tok_12345",
                    payment_page_url="https://api.snapppay.ir/checkout/spp_tok_12345",
                    transaction_id="IBO00000001",
                )
            ),
        ) as mock_req_tok,
        patch(
            "core.snapppay_gateway.verify_payment",
            new=AsyncMock(return_value=SnappPayActionResult(ok=True, configured=True, status="OK")),
        ),
        patch(
            "core.snapppay_gateway.settle_payment",
            new=AsyncMock(return_value=SnappPayActionResult(ok=True, configured=True, status="OK")),
        ),
    ):
        elig_res = client.post(
            "/api/v1/subscriptions/snapppay/eligible",
            json={"plan_code": "1m", "has_bot_addon": True, "payment_mode": "installment_4"},
        )
        assert elig_res.status_code == 200
        assert elig_res.json()["eligible"] is True

        chk_res = client.post(
            "/api/v1/subscriptions/snapppay/checkout",
            headers={"Authorization": f"Bearer {token}", "Host": "ibo-ts.ir"},
            json={"plan_code": "1m", "has_bot_addon": True, "mobile": "09123456789", "payment_mode": "installment_4"},
        )
        assert chk_res.status_code == 200
        chk_data = chk_res.json()
        assert chk_data["gateway"] == "snapppay"
        assert chk_data["payment_mode"] == "installment_4"
        assert chk_data["amount_irr"] == chk_data["amount_toman"] * 10
        assert mock_req_tok.call_args.kwargs["mode"] == "installment_4"

        order_id = chk_data["order_id"]
        cb_res = client.post(
            f"/api/v1/subscriptions/snapppay/callback?order_id={order_id}",
            data={"state": "OK", "transactionId": chk_data["transaction_id"]},
            follow_redirects=False,
        )
        assert cb_res.status_code == 302
        assert "payment=success" in cb_res.headers["location"]
        assert "ibo-ts.ir" in cb_res.headers["location"]

        async with async_session() as db:
            sub = await db.get(Subscription, order_id)
            assert sub is not None
            assert sub.payment_status == "active"
            assert sub.payment_method == "snapppay_installment_4"
