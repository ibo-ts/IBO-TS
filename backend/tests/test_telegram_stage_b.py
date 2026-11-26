# -*- coding: utf-8 -*-
"""Stage B tests (P001): Verified PNL gate, Editorial/UTM/SEO pipeline, Bot API circuit breaker."""
from __future__ import annotations

import asyncio
import json
from datetime import datetime, timedelta, timezone

import httpx
import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient

from api.app import app
from api.routes.admin_routes import require_admin_user
from core.telegram_bot_adapter import dispatch_approved_draft
from core.telegram_control_plane import (
    decide_approval_draft,
    get_emergency_state,
    list_jobs,
    list_recent_audit,
    set_emergency_halt,
)
from core.telegram_editorial_pipeline import (
    VerifiedEventInput,
    build_campaign_url,
    evaluate_content_quality,
    process_verified_event,
)
from core.telegram_pnl_gate import (
    PnlGatePolicy,
    PnlSnapshotInput,
    evaluate_verified_pnl_gate,
)
from core.vault.database import Base, get_db
from core.vault.models import User


# ---------------------------------------------------------------------------
# 1. Verified PNL Gate tests (P001 Section 8)
# ---------------------------------------------------------------------------

def test_pnl_gate_defaults_disabled_until_formula_approved():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    snap = PnlSnapshotInput(
        snapshot_id="pnl-1",
        source_system="ledger_v1",
        captured_at=now - timedelta(seconds=10),
        window_minutes=5,
        starting_equity_usdt=1000.0,
        gross_pnl_usdt=700.0,
        sample_size=10,
        independent_checksum="chk-abc",
    )
    res = evaluate_verified_pnl_gate(snap, now=now)
    assert res.should_trigger is False
    assert res.status == "disabled"
    assert "pnl_gate_disabled_pending_formula_approval" in res.reasons


def test_pnl_gate_reproducible_math_integrity_hysteresis_and_cooldown():
    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    policy = PnlGatePolicy(
        enabled=True,
        formula_approved=True,
        threshold_pct=60.0,
        hysteresis_pct=5.0,
        window_minutes=5,
        allowed_basis="realized",
        scope="portfolio",
        min_sample_size=5,
        max_data_age_sec=120,
        cooldown_minutes=60,
        max_plausible_pct=500.0,
    )

    # Gross 650 - 30 fees - 10 funding - 5 slippage = 605 net on 1000 equity => 60.5%
    # Net deposits/withdrawals (net_capital_flow_usdt=5000) must not inflate PnL numerator
    good_snap = PnlSnapshotInput(
        snapshot_id="pnl-good",
        source_system="ledger_v1",
        captured_at=now - timedelta(seconds=15),
        window_minutes=5,
        basis="realized",
        data_origin="live",
        scope="portfolio",
        starting_equity_usdt=1000.0,
        gross_pnl_usdt=650.0,
        fees_usdt=30.0,
        funding_usdt=10.0,
        slippage_usdt=5.0,
        net_capital_flow_usdt=5000.0,
        sample_size=8,
        completeness_ok=True,
        independent_checksum="sha256:999",
    )
    res = evaluate_verified_pnl_gate(good_snap, policy, now=now)
    assert res.should_trigger is True
    assert res.status == "triggered"
    assert res.computed_net_pnl_usdt == 605.0
    assert res.computed_pnl_pct == 60.5
    assert res.reproducibility_hash is not None
    assert "تضمین" in res.disclosure_fa and "guarantee" in res.disclosure_en.lower()

    # Identical inputs must yield exact same reproducibility hash
    res2 = evaluate_verified_pnl_gate(good_snap, policy, now=now)
    assert res2.reproducibility_hash == res.reproducibility_hash

    # Stale data rejected
    stale = PnlSnapshotInput(**{**good_snap.__dict__, "captured_at": now - timedelta(minutes=10)})
    assert evaluate_verified_pnl_gate(stale, policy, now=now).status == "suppressed"

    # Low sample size rejected
    low_sample = PnlSnapshotInput(**{**good_snap.__dict__, "sample_size": 2})
    assert evaluate_verified_pnl_gate(low_sample, policy, now=now).status == "suppressed"

    # Extreme outlier rejected
    outlier = PnlSnapshotInput(**{**good_snap.__dict__, "gross_pnl_usdt": 10000.0})
    res_out = evaluate_verified_pnl_gate(outlier, policy, now=now)
    assert res_out.status == "suppressed"
    assert "anomaly_outlier_cap_exceeded" in res_out.reasons

    # Hysteresis blocks repeat trigger at 58% when threshold=60 and hysteresis=5
    hyst = PnlSnapshotInput(
        **{**good_snap.__dict__, "gross_pnl_usdt": 625.0, "already_triggered_above_hysteresis": True}
    )
    assert evaluate_verified_pnl_gate(hyst, policy, now=now).status == "cooldown"

    # Cooldown window blocks trigger
    cool = PnlSnapshotInput(**{**good_snap.__dict__, "last_triggered_at": now - timedelta(minutes=20)})
    assert evaluate_verified_pnl_gate(cool, policy, now=now).status == "cooldown"


# ---------------------------------------------------------------------------
# 2. UTM Attribution & SEO/AEO/GEO Quality Pipeline tests (P001 Sections 9-10)
# ---------------------------------------------------------------------------

def test_utm_builder_and_seo_quality_checks():
    url = build_campaign_url(
        domain="ir",
        path="/signals",
        source="telegram",
        medium="channel",
        campaign="release_v280",
        content="fa",
    )
    assert url.startswith("https://ibo-ts.ir/signals?")
    assert "utm_source=telegram" in url
    assert "utm_campaign=release_v280" in url

    with pytest.raises(ValueError):
        build_campaign_url(domain="com", path="/test?bad=1", campaign="x1")

    with pytest.raises(ValueError):
        build_campaign_url(domain="com", path="/", campaign="user_09123456789")

    clean_eval = evaluate_content_quality(
        title="به‌روزرسانی موتور تحلیل چندصرافی IBO-TS",
        body="نسخه جدید سامانه پایش صرافی‌ها با تمرکز بر دقت داده و شفافیت گزارش‌ها منتشر شد.",
        language="fa",
        hashtags=["#الگوریتم", "#تحلیل_بازار"],
        destination_url=url,
        surface="public_channel",
    )
    assert clean_eval["passed"] is True
    assert clean_eval["score"] >= 90

    spam_eval = evaluate_content_quality(
        title="سود تضمینی بدون ریسک",
        body="ربات ربات ربات ربات ربات ربات برای تماس با 09123456789 پیام بدهید",
        language="fa",
        hashtags=["#a1", "#a2", "#a3", "#a4", "#a5", "#a6"],
        destination_url="https://evil.example.com/phish",
        surface="public_channel",
    )
    assert spam_eval["passed"] is False
    assert "misleading_guarantee_or_risk_free_claim" in spam_eval["blocking_issues"]
    assert "excessive_hashtags_spam" in spam_eval["blocking_issues"]
    assert "phone_number_pii_detected" in spam_eval["blocking_issues"]
    assert "unapproved_destination_domain" in spam_eval["blocking_issues"]


# ---------------------------------------------------------------------------
# 3. Event-Driven Pipeline & Bot API Circuit Breaker Integration Tests
# ---------------------------------------------------------------------------

@pytest.mark.asyncio
async def test_event_editorial_pipeline_filters_and_queues(tmp_path):
    db_path = tmp_path / "stage_b_editorial.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    base_kwargs = dict(
        event_type="platform_release",
        event_id="rel_2026_11_26",
        source_name="IBO-TS Release Ledger",
        occurred_at=now - timedelta(minutes=10),
        verified=True,
        material=True,
        language="fa",
        target_surface="test_channel",
        recipient_opted_in=True,
        domain="ir",
        landing_path="/releases",
        hashtags=["#IBO_TS", "#به‌روزرسانی"],
        summary_facts={
            "headline": "انتشار نسخه ۲.۸ داشبورد تحلیل IBO-TS",
            "detail": "گزارشگر جدید شفافیت داده و کنترل‌پلین نظارتی بدون تغییر در هسته اسکنر فعال شد.",
        },
    )

    async with Session() as db:
        # Unverified event rejected
        r_unv = await process_verified_event(
            db, VerifiedEventInput(**{**base_kwargs, "verified": False}), now=now
        )
        assert r_unv["accepted"] is False and r_unv["reason"] == "unverified_event"

        # Stale event rejected
        r_stale = await process_verified_event(
            db,
            VerifiedEventInput(**{**base_kwargs, "occurred_at": now - timedelta(hours=12)}),
            now=now,
        )
        assert r_stale["accepted"] is False and r_stale["reason"] == "stale_or_future_event"

        # Non-opted-in event rejected
        r_opt = await process_verified_event(
            db, VerifiedEventInput(**{**base_kwargs, "recipient_opted_in": False}), now=now
        )
        assert r_opt["accepted"] is False and r_opt["reason"] == "recipient_not_opted_in"

        # Valid event accepted & queued as pending
        r_ok = await process_verified_event(db, VerifiedEventInput(**base_kwargs), now=now)
        assert r_ok["accepted"] is True, r_ok
        assert r_ok["approval_status"] == "pending"
        assert "utm_campaign=platform_release_rel_2026_11_26" in r_ok["utm_url"]

        # Duplicate event rejected
        r_dup = await process_verified_event(db, VerifiedEventInput(**base_kwargs), now=now)
        assert r_dup["accepted"] is False and r_dup["reason"] == "duplicate_event"

        # Different event_id of same class within cooldown window suppressed
        r_cool = await process_verified_event(
            db, VerifiedEventInput(**{**base_kwargs, "event_id": "rel_2026_11_26_b"}), now=now
        )
        assert r_cool["accepted"] is False and r_cool["reason"] == "event_class_cooldown_active"

    await engine.dispose()


@pytest.mark.asyncio
async def test_bot_adapter_respects_gates_and_429_circuit_breaker(tmp_path):
    db_path = tmp_path / "stage_b_adapter.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    now = datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc)
    ev = VerifiedEventInput(
        event_type="educational_notice",
        event_id="edu_risk_01",
        source_name="IBO-TS Research Desk",
        occurred_at=now - timedelta(minutes=5),
        verified=True,
        material=True,
        language="en",
        target_surface="test_channel",
        recipient_opted_in=True,
        domain="com",
        landing_path="/academy",
        hashtags=["#RiskManagement"],
        summary_facts={
            "headline": "Managing Drawdown Limits in Volatile Futures Markets",
            "detail": "Structured position sizing and audited ledger tracking reduce operational errors.",
        },
    )

    async with Session() as db:
        queued = await process_verified_event(db, ev, now=now)
        draft_id = queued["draft_id"]

        # Disabled automation env fails closed
        with pytest.raises(PermissionError, match="TELEGRAM_AUTOMATION_ENABLED"):
            await dispatch_approved_draft(
                db,
                draft_id,
                bot_token="123456:TESTTOKEN_ABCDEFGHIJKLMNOP",
                enabled_override=False,
                target_chat_override="-1001234567890",
            )

        # Clear kill switch & approve draft in test scope
        await set_emergency_halt(db, False, "Authorized mocked test window", actor="admin@ibo-ts.com")
        await decide_approval_draft(db, draft_id, "approved", actor="admin@ibo-ts.com")

        # Simulate HTTP 429 from Telegram Bot API -> must auto-pause job & record audit
        def _handler_429(request: httpx.Request) -> httpx.Response:
            return httpx.Response(
                429,
                json={"ok": False, "error_code": 429, "description": "Too Many Requests: retry after 45", "parameters": {"retry_after": 45}},
            )

        r_429 = await dispatch_approved_draft(
            db,
            draft_id,
            bot_token="123456:TESTTOKEN_ABCDEFGHIJKLMNOP",
            transport=httpx.MockTransport(_handler_429),
            enabled_override=True,
            target_chat_override="-1001234567890",
        )
        assert r_429["sent"] is False
        assert r_429["status"] == "rate_limited_paused"
        assert r_429["retry_after"] == 45

        jobs = {j.job_key: j.status for j in await list_jobs(db)}
        assert jobs["p001_event_editorial_pipeline"] == "paused"

        # Simulate HTTP 200 ok=True -> transitions draft to published cleanly
        def _handler_ok(request: httpx.Request) -> httpx.Response:
            body = json.loads(request.content.decode("utf-8"))
            assert body["chat_id"] == "-1001234567890"
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 7788}})

        r_ok = await dispatch_approved_draft(
            db,
            draft_id,
            bot_token="123456:TESTTOKEN_ABCDEFGHIJKLMNOP",
            transport=httpx.MockTransport(_handler_ok),
            enabled_override=True,
            target_chat_override="-1001234567890",
        )
        assert r_ok == {"sent": True, "status": "published", "message_id": "7788"}

        # Ensure bot token never leaked into audit logs
        audit_text = " ".join(a.details_redacted or "" for a in await list_recent_audit(db, limit=20))
        assert "TESTTOKEN_ABCDEFGHIJKLMNOP" not in audit_text

        # Test restriction/403 triggers global emergency halt automatically
        ev2 = VerifiedEventInput(**{**ev.__dict__, "event_id": "edu_risk_02"})
        queued2 = await process_verified_event(db, ev2, cooldown_minutes=0, now=now)
        draft2 = queued2["draft_id"]
        await decide_approval_draft(db, draft2, "approved", actor="admin@ibo-ts.com")

        def _handler_403(request: httpx.Request) -> httpx.Response:
            return httpx.Response(403, json={"ok": False, "error_code": 403, "description": "Forbidden: bot was blocked"})

        r_403 = await dispatch_approved_draft(
            db,
            draft2,
            bot_token="123456:TESTTOKEN_ABCDEFGHIJKLMNOP",
            transport=httpx.MockTransport(_handler_403),
            enabled_override=True,
            target_chat_override="-1001234567890",
        )
        assert r_403["status"] == "restriction_halted"
        assert (await get_emergency_state(db)).outbound_halted is True

    await engine.dispose()


# ---------------------------------------------------------------------------
# 4. Stage B Admin API Routes Tests
# ---------------------------------------------------------------------------

def test_stage_b_admin_routes_rbac_and_responses(tmp_path):
    db_path = tmp_path / "stage_b_routes.db"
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
        return User(id="adm-b", email="admin@ibo-ts.com", password_hash="x", role="admin", is_active=True)

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        app.dependency_overrides[require_admin_user] = _deny
        assert client.post("/api/v1/telegram/control/quality-check", json={"title": "Test", "body": "Body test here"}).status_code == 403

        app.dependency_overrides[require_admin_user] = _allow_admin
        q_res = client.post(
            "/api/v1/telegram/control/quality-check",
            json={
                "title": "گزارش شفافیت عملکرد IBO-TS",
                "body": "تحلیل مستند بازار رمزارز بدون ادعای غیرواقعی و همراه با پیوند استاندارد.",
                "language": "fa",
                "hashtags": ["#تحلیل_بازار"],
                "surface": "public_channel",
            },
        )
        assert q_res.status_code == 200
        assert q_res.json()["passed"] is True

        p_res = client.post(
            "/api/v1/telegram/control/pnl/evaluate",
            json={
                "snapshot_id": "s1",
                "source_system": "ledger",
                "captured_at": "2026-11-26T11:55:00Z",
                "starting_equity_usdt": 1000.0,
                "gross_pnl_usdt": 700.0,
                "sample_size": 10,
                "independent_checksum": "c1",
            },
        )
        assert p_res.status_code == 200
        assert p_res.json()["should_trigger"] is False
        assert p_res.json()["status"] == "disabled"

        e_res = client.post(
            "/api/v1/telegram/control/events/draft",
            json={
                "event_type": "campaign_milestone",
                "event_id": "m_api_1",
                "source_name": "IBO-TS Desk",
                "occurred_at": datetime.now(timezone.utc).isoformat(),
                "verified": True,
                "material": True,
                "language": "fa",
                "target_surface": "test_channel",
                "recipient_opted_in": True,
                "domain": "ir",
                "landing_path": "/plans",
                "hashtags": ["#IBO_TS"],
                "summary_facts": {
                    "headline": "به‌روزرسانی دسترسی گزارش‌های دوره‌ای IBO-TS",
                    "detail": "گزارش شفافیت عملکرد با پشتیبانی از پارامترهای استاندارد کمپین آماده بررسی شد.",
                },
            },
        )
        assert e_res.status_code == 200
        assert e_res.json()["accepted"] is True
        assert e_res.json()["approval_status"] == "pending"
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())
