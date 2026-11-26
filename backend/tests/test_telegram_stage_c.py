# -*- coding: utf-8 -*-
"""Stage C tests (P001): Owner dual-surface account control, GSC OAuth2 JWT, VIP invites, and Control Plane API."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient

from api.app import app
from api.routes.admin_routes import require_admin_user
from core.telegram_account_control import (
    IMMUTABLE_SAFETY_GUARDS,
    create_vip_invite_link,
    get_owner_control_overview,
    update_owner_control_policy,
)
from core.telegram_analytics_sync import (
    build_analytics_reconciliation_report,
    fetch_bot_channel_member_count,
    query_search_console_performance,
)
from core.telegram_control_plane import decide_approval_draft, set_emergency_halt
from core.telegram_editorial_pipeline import VerifiedEventInput, process_verified_event
from core.vault.database import Base, get_db
from core.vault.models import User


@pytest.mark.asyncio
async def test_owner_control_policy_and_vip_invite_flow(tmp_path):
    db_path = tmp_path / "stage_c_owner.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with Session() as db:
        initial = await get_owner_control_overview(db)
        assert initial["surface_mode"] == "bot_only"
        assert initial["emergency_halted"] is True
        assert initial["permissions"]["allow_channel_broadcast"] is False
        assert initial["immutable_safety_guards"] == IMMUTABLE_SAFETY_GUARDS

        updated = await update_owner_control_policy(
            db,
            actor="owner@ibo-ts.com",
            surface_mode="dual_bot_and_tdlib",
            allow_channel_broadcast=True,
            allow_vip_invite_links=True,
            allow_tdlib_channel_analytics=True,
            test_channel_id="-1001122334455",
            max_posts_per_day=12,
        )
        assert updated.surface_mode == "dual_bot_and_tdlib"
        assert updated.allow_vip_invite_links is True
        assert updated.max_posts_per_day == 12

        # Creating VIP invite blocked while emergency halt active
        with pytest.raises(PermissionError, match="kill switch"):
            await create_vip_invite_link(db, name="Test VIP", bot_token="12345:SECRETTOKEN")

        await set_emergency_halt(db, False, "Owner authorized window", actor="owner@ibo-ts.com")

        def _handler_invite(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content.decode("utf-8"))
            assert body["chat_id"] == "-1001122334455"
            assert body["member_limit"] == 3
            return httpx.Response(200, json={"ok": True, "result": {"invite_link": "https://t.me/+REALINVITE123"}})

        inv = await create_vip_invite_link(
            db,
            name="VIP 3-use",
            member_limit=3,
            expire_minutes=30,
            surface="test_channel",
            bot_token="12345:SECRETTOKEN",
            transport=httpx.MockTransport(_handler_invite),
            actor="owner@ibo-ts.com",
        )
        assert inv["created"] is True
        assert inv["invite_link"] == "https://t.me/+REALINVITE123"

        # Real DB analytics reconciliation never returns fake counts
        report = await build_analytics_reconciliation_report(db)
        assert report["ibo_ts_internal_ledger"]["total_users"] == 0
        assert len(report["measurement_caveats"]) >= 2

    await engine.dispose()


@pytest.mark.asyncio
async def test_gsc_real_oauth_jwt_exchange_and_fail_closed(tmp_path):
    # Fails closed when credentials & site_url absent
    unconf = await query_search_console_performance(start_date="2026-11-01", end_date="2026-11-26")
    assert unconf["configured"] is False
    assert unconf["status_code"] == 503

    # Ephemeral test-only RSA keypair verifying RS256 OAuth2 assertion + GSC endpoint serialization
    priv = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    pem = priv.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.PKCS8,
        encryption_algorithm=serialization.NoEncryption(),
    ).decode("utf-8")
    sa_file = tmp_path / "gsc_sa.json"
    sa_file.write_text(
        json.dumps(
            {
                "client_email": "gsc-reader@ibo-ts-test.iam.gserviceaccount.com",
                "private_key": pem,
                "token_uri": "https://oauth2.googleapis.com/token",
            }
        ),
        encoding="utf-8",
    )

    def _gsc_transport(request: httpx.Request) -> httpx.Response:
        if "oauth2.googleapis.com/token" in str(request.url):
            assert b"jwt-bearer" in request.content
            return httpx.Response(200, json={"access_token": "ya29.ephemeral-access-token"})
        if "searchAnalytics/query" in str(request.url):
            assert request.headers["Authorization"] == "Bearer ya29.ephemeral-access-token"
            return httpx.Response(200, json={"rows": [{"keys": ["ibo-ts", "https://ibo-ts.com/"], "clicks": 42, "impressions": 420}]})
        return httpx.Response(404, json={})

    res = await query_search_console_performance(
        site_url="sc-domain:ibo-ts.com",
        credentials_file=str(sa_file),
        start_date="2026-11-01",
        end_date="2026-11-26",
        transport=httpx.MockTransport(_gsc_transport),
    )
    assert res["configured"] is True
    assert res["success"] is True
    assert res["rows"][0]["clicks"] == 42

    def _member_transport(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"ok": True, "result": 1540})

    mc = await fetch_bot_channel_member_count(
        "-1001122334455",
        bot_token="12345:SECRETTOKEN",
        transport=httpx.MockTransport(_member_transport),
    )
    assert mc["success"] is True and mc["member_count"] == 1540


def test_stage_c_api_endpoints_and_rbac(tmp_path):
    db_path = tmp_path / "stage_c_api.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)

    async def _init():
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_db():
        async with Session() as s:
            yield s

    async def _deny():
        raise HTTPException(status_code=403, detail="Forbidden")

    async def _allow_admin():
        return User(id="adm-c", email="owner@ibo-ts.com", password_hash="x", role="admin", is_active=True)

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        app.dependency_overrides[require_admin_user] = _deny
        assert client.get("/api/v1/telegram/control/account-control").status_code == 403
        assert client.get("/api/v1/telegram/control/analytics/reconciliation").status_code == 403

        app.dependency_overrides[require_admin_user] = _allow_admin
        r_ac = client.get("/api/v1/telegram/control/account-control")
        assert r_ac.status_code == 200
        assert r_ac.json()["surface_mode"] == "bot_only"

        r_put = client.put(
            "/api/v1/telegram/control/account-control",
            json={
                "surface_mode": "dual_bot_and_tdlib",
                "allow_vip_invite_links": True,
                "max_posts_per_day": 10,
            },
        )
        assert r_put.status_code == 200
        assert r_put.json()["surface_mode"] == "dual_bot_and_tdlib"
        assert r_put.json()["permissions"]["allow_vip_invite_links"] is True

        r_an = client.get("/api/v1/telegram/control/analytics/reconciliation")
        assert r_an.status_code == 200
        assert r_an.json()["google_search_console"]["configured"] is False

        # GSC live query fails closed (503) without real credentials on disk
        r_gsc = client.post(
            "/api/v1/telegram/control/analytics/gsc-query",
            json={"start_date": "2026-11-01", "end_date": "2026-11-26"},
        )
        assert r_gsc.status_code == 503

        # Dispatch endpoint fails closed (403) while allow_channel_broadcast is false
        async def _seed_draft():
            async with Session() as s:
                await set_emergency_halt(s, False, "Ready", actor="owner@ibo-ts.com")
                ev = VerifiedEventInput(
                    event_type="platform_release",
                    event_id="rel_c_1",
                    source_name="IBO-TS",
                    occurred_at=datetime.now(timezone.utc) - timedelta(minutes=2),
                    verified=True,
                    material=True,
                    language="fa",
                    target_surface="test_channel",
                    recipient_opted_in=True,
                    domain="ir",
                    hashtags=["#IBO_TS"],
                    summary_facts={"headline": "آپدیت کنترل‌پلین تلگرام", "detail": "نسخه نهایی کنترل‌پلین آماده بهره‌برداری است."},
                )
                queued = await process_verified_event(s, ev)
                await decide_approval_draft(s, queued["draft_id"], "approved", actor="owner@ibo-ts.com")
                return queued["draft_id"]

        draft_id = asyncio.run(_seed_draft())
        r_disp = client.post(f"/api/v1/telegram/control/approvals/{draft_id}/dispatch")
        assert r_disp.status_code == 403
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())

