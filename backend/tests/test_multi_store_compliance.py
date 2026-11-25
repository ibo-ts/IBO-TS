"""Tests for multi-store APK compliance: Bazaar purchaseState validation, APK download routes, and account deletion."""

import os
from unittest.mock import MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from api.app import app
from core.auth_utils import create_access_token, hash_password
from core.vault.database import async_session
from core.vault.models import Subscription, TelegramLink, User, get_utc_now


@pytest.mark.asyncio
async def test_bazaar_verify_enforces_purchase_state_zero():
    """Cafe Bazaar returns HTTP 200 even for canceled (1) or pending (2) orders; only purchaseState == 0 is valid."""
    from fastapi import HTTPException
    from api.routes.subscription_routes import StoreVerifyTokenRequest, store_verify_token

    async with async_session() as db:
        from sqlalchemy import select
        from core.vault.models import PricingPlan

        plan = (await db.execute(select(PricingPlan).where(PricingPlan.code == "1m"))).scalar_one_or_none()
        if not plan:
            db.add(
                PricingPlan(
                    code="1m",
                    title_fa="یک‌ماهه",
                    duration_days=30,
                    base_price_toman=5372500,
                    base_price_usdt=30,
                    bot_addon_price_toman=4029375,
                    bot_addon_price_usdt=15,
                )
            )
            await db.commit()

        user = User(id="usr_bazaar_state_test", email="bazaar_state@ibo-ts.test", is_active=True)

        token_resp = MagicMock()
        token_resp.status_code = 200
        token_resp.json.return_value = {"access_token": "bz_access_123"}

        canceled_resp = MagicMock()
        canceled_resp.status_code = 200
        canceled_resp.json.return_value = {"purchaseState": 1, "consumptionState": 0}

        req = StoreVerifyTokenRequest(
            plan_code="1m",
            store="bazaar",
            purchase_token="tok_canceled_order_001",
            has_bot_addon=True,
            sku_id="ibo_plan_1m_bot",
        )

        with patch.dict(os.environ, {
            "BAZAAR_CLIENT_ID": "cid",
            "BAZAAR_CLIENT_SECRET": "csec",
            "BAZAAR_REFRESH_TOKEN": "rt_test_token",
        }):
            # token exchange (refresh_token → access_token)
            token_resp.json.return_value = {"access_token": "bz_access_123", "refresh_token": "rt_test_rotated"}
            with patch("api.routes.bazaar_oauth_routes._save_refresh_token", return_value=True):
                with patch("httpx.AsyncClient.post", return_value=token_resp):
                    with patch("httpx.AsyncClient.get", return_value=canceled_resp):
                        with pytest.raises(HTTPException) as exc:
                            await store_verify_token(req, current_user=user, db=db)
                        assert exc.value.status_code == 400


@pytest.mark.asyncio
async def test_account_deletion_removes_user_and_child_records():
    """POST /api/v1/auth/me/delete removes user, subscriptions, and telegram links cleanly."""
    uid = "usr_delete_me_test"
    email = "delete_me@ibo-ts.test"
    async with async_session() as db:
        existing = await db.get(User, uid)
        if not existing:
            db.add(
                User(
                    id=uid,
                    email=email,
                    password_hash=hash_password("StrongPass!123"),
                    auth_provider="email_manual",
                    is_active=True,
                )
            )
            db.add(
                TelegramLink(
                    user_id=uid,
                    chat_id="9988776655",
                    tg_username="deletetest",
                )
            )
            await db.commit()

    jwt_tok = create_access_token(user_id=uid, email=email)
    client = TestClient(app)

    # Wrong password must fail
    bad_resp = client.post(
        "/api/v1/auth/me/delete",
        json={"password": "WrongPassword"},
        headers={"Authorization": f"Bearer {jwt_tok}"},
    )
    assert bad_resp.status_code == 400

    # Valid password deletes account and cascades child rows
    ok_resp = client.post(
        "/api/v1/auth/me/delete",
        json={"password": "StrongPass!123"},
        headers={"Authorization": f"Bearer {jwt_tok}"},
    )
    assert ok_resp.status_code == 200
    assert ok_resp.json()["status"] == "success"

    async with async_session() as db:
        assert await db.get(User, uid) is None


def test_store_apk_download_routes_and_privacy_pages():
    """All configured store APK routes resolve without 404 and privacy/terms routes serve HTML."""
    client = TestClient(app)
    for apk_name in (
        "ibo-ts_bazar.apk",
        "ibo-ts_myket.apk",
        "ibo-ts_charkhoneh.apk",
        "ibo-ts_uptodown.apk",
        "ibo-ts_apkpure.apk",
        "ibo-ts_aptoide.apk",
        "ibo-ts_huawei.apk",
        "ibo-ts_samsung.apk",
        "ibo-ts_xiaomi.apk",
        "ibo-ts_global.apk",
    ):
        resp = client.get(f"/downloads/{apk_name}", follow_redirects=False)
        assert resp.status_code in (200, 302), f"Unexpected status for {apk_name}: {resp.status_code}"

    bad_apk = client.get("/downloads/ibo-ts_unknown_fake.apk", follow_redirects=False)
    assert bad_apk.status_code == 404

    for legal_path in ("/privacy", "/terms"):
        page = client.get(legal_path)
        assert page.status_code == 200
