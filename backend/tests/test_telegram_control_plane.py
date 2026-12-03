from __future__ import annotations
# -*- coding: utf-8 -*-
"""Stage A security, secret-hygiene, RBAC, kill-switch & control-plane tests (P001)."""

from pathlib import Path
import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient

from api.app import app
from api.routes.admin_routes import require_admin_user
from core.ga_measurement_protocol import GAMeasurementProtocolService
from core.telegram_control_plane import (
    create_approval_draft,
    decide_approval_draft,
    get_emergency_state,
    list_jobs,
    list_recent_audit,
    redact_secrets,
    set_emergency_halt,
    update_job_status,
)
from core.vault.database import Base, get_db
from core.vault.models import User


def test_ga4_no_hardcoded_fallback_secrets(monkeypatch):
    """GA4 Measurement Protocol must fail closed when env API secrets are absent."""
    monkeypatch.delenv("GA_API_SECRET_IR", raising=False)
    monkeypatch.delenv("GA_API_SECRET_COM", raising=False)
    src = (Path(__file__).resolve().parent.parent / "core" / "ga_measurement_protocol.py").read_text(encoding="utf-8")
    assert "AIF6K" not in src
    assert "nlzzn" not in src

    svc = GAMeasurementProtocolService()
    res = svc.send_event_sync("page_view", {"page_location": "https://ibo-ts.com"}, domain="com")
    assert res["success"] is False
    assert res["status_code"] == 503
    assert res["configured"] is False


def test_secret_redaction_strips_tokens_and_secrets():
    raw = "bot123456789:AAH_abcdefghijklmnopqrstuvwxyz api_secret=supersecret Bearer xyz.abc.123"
    cleaned = redact_secrets(raw)
    assert "AAH_abcdefghijklmnopqrstuvwxyz" not in cleaned
    assert "supersecret" not in cleaned
    assert "xyz.abc.123" not in cleaned
    assert "[REDACTED_BOT_TOKEN]" in cleaned


@pytest.mark.asyncio
async def test_control_plane_jobs_kill_switch_and_approvals(tmp_path):
    """Verify job inventory, pause/resume, kill switch halt blocking, deduplication & audit."""
    db_path = tmp_path / "stage_a_test.db"
    test_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestSession = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async with TestSession() as db:
        jobs = await list_jobs(db)
        keys = {j.job_key for j in jobs}
        assert {"telegram_signal_notifier", "p001_event_editorial_pipeline", "p001_pnl_trigger_monitor"} <= keys

        # Default Stage A safety state must keep outbound halted
        emerg = await get_emergency_state(db)
        assert emerg.outbound_halted is True

        # Queue draft and check deduplication
        draft = await create_approval_draft(
            db,
            event_type="platform_release",
            source_ref="release:v2.7.0",
            title="انتشار نسخه جدید IBO-TS",
            content_body="اطلاعیه رسمی نسخه جدید سامانه بدون هیچ ادعای اغراق‌آمیز.",
            language="fa",
            utm_url="https://ibo-ts.ir/?utm_source=telegram&utm_medium=channel&utm_campaign=release_v270",
        )
        with pytest.raises(ValueError, match="Duplicate event"):
            await create_approval_draft(
                db,
                event_type="platform_release",
                source_ref="release:v2.7.0",
                title="Duplicate",
                content_body="Duplicate body",
            )

        # Approving while kill switch is halted must be blocked & audited
        with pytest.raises(PermissionError, match="halted by kill switch"):
            await decide_approval_draft(db, draft.id, "approved", actor="admin@ibo-ts.com")

        # Pause job & verify status update
        paused = await update_job_status(db, "telegram_signal_notifier", "paused", actor="admin@ibo-ts.com")
        assert paused is not None and paused.status == "paused"

        # Clear kill switch -> approval succeeds -> re-halt immediately
        emerg = await set_emergency_halt(db, False, "Authorized staging window", actor="admin@ibo-ts.com")
        assert emerg.outbound_halted is False
        approved = await decide_approval_draft(db, draft.id, "approved", actor="admin@ibo-ts.com", note="QA OK")
        assert approved is not None and approved.approval_status == "approved"

        emerg = await set_emergency_halt(db, True, "Staging check finished", actor="admin@ibo-ts.com")
        assert emerg.outbound_halted is True

        audit = await list_recent_audit(db, limit=20)
        actions = [a.action for a in audit]
        assert "draft_approve_blocked" in actions
        assert "job_status_change" in actions
        assert "emergency_halt" in actions

    await test_engine.dispose()


def test_control_plane_routes_require_admin_and_work(tmp_path):
    """Non-admin users receive 401/403; authorized admin can inspect overview & toggle kill switch."""
    # Unauthenticated request rejected
    unauth_client = TestClient(app)
    res_unauth = unauth_client.get("/api/v1/telegram/control/overview")
    assert res_unauth.status_code in (401, 403)

    # Setup isolated DB & admin override
    import asyncio
    db_path = tmp_path / "stage_a_api.db"
    test_engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)

    async def _init():
        async with test_engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    asyncio.run(_init())
    TestSession = async_sessionmaker(test_engine, class_=AsyncSession, expire_on_commit=False)

    async def _override_db():
        async with TestSession() as session:
            yield session

    async def _deny_non_admin():
        raise HTTPException(status_code=403, detail="Forbidden")

    async def _allow_admin():
        return User(id="adm-1", email="admin@ibo-ts.com", password_hash="x", role="admin", is_active=True)

    app.dependency_overrides[get_db] = _override_db
    try:
        app.dependency_overrides[require_admin_user] = _deny_non_admin
        client = TestClient(app)
        assert client.get("/api/v1/telegram/control/overview").status_code == 403

        app.dependency_overrides[require_admin_user] = _allow_admin
        res = client.get("/api/v1/telegram/control/overview")
        assert res.status_code == 200
        body = res.json()
        assert body["emergency_state"]["outbound_halted"] is True
        assert len(body["jobs"]) >= 5

        res_pause = client.post("/api/v1/telegram/control/jobs/telegram_signal_notifier/status", json={"status": "paused"})
        assert res_pause.status_code == 200
        assert res_pause.json()["status"] == "paused"
    finally:
        app.dependency_overrides.clear()
        asyncio.run(test_engine.dispose())

