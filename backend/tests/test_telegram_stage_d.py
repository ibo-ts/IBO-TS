from __future__ import annotations
# -*- coding: utf-8 -*-
"""Stage D tests (P001): Real TDLib owner client channel creation, stats, feed read & fail-closed guards."""

import asyncio
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from starlette.testclient import TestClient

from api.app import app
from api.routes.admin_routes import require_admin_user
from core.telegram_account_control import get_owner_control_overview, update_owner_control_policy
from core.telegram_control_plane import set_emergency_halt
from core.telegram_tdlib_engine import (
    create_owner_channel,
    fetch_owner_channel_stats,
    read_owner_channel_messages,
)
from core.vault.database import Base, get_db
from core.vault.models import User


class _RecordingOwnerClient:
    """In-memory Telethon RPC recorder verifying real TL requests without network access."""

    def __init__(self, *, authorized: bool = True):
        self.authorized = authorized
        self.requests: list[object] = []

    async def connect(self) -> None:
        return None

    async def disconnect(self) -> None:
        return None

    async def is_user_authorized(self) -> bool:
        return self.authorized

    async def get_input_entity(self, target):
        return SimpleNamespace(username=str(target))

    async def get_entity(self, target):
        return SimpleNamespace(id=4455667788, title="IBO-TS Official")

    async def get_stats(self, entity):
        return SimpleNamespace(
            followers=SimpleNamespace(current=1200),
            views_per_post=SimpleNamespace(current=540),
            shares_per_post=SimpleNamespace(current=18),
        )

    async def get_messages(self, entity, limit: int = 10):
        return [
            SimpleNamespace(
                id=101,
                date=datetime(2026, 11, 26, 12, 0, tzinfo=timezone.utc),
                message="Official update api_secret=hiddenvalue",
                views=250,
                forwards=4,
            )
        ]

    async def __call__(self, req):
        self.requests.append(req)
        name = req.__class__.__name__
        if name == "CreateChannelRequest":
            return SimpleNamespace(chats=[SimpleNamespace(id=9988776655)])
        if name == "GetFullChannelRequest":
            return SimpleNamespace(full_chat=SimpleNamespace(participants_count=1200, admins_count=3))
        return SimpleNamespace()


@pytest.mark.asyncio
async def test_tdlib_owner_channel_creation_stats_and_security_guards(tmp_path, monkeypatch):
    db_path = tmp_path / "stage_d_tdlib.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    # Create dummy external session file path strictly outside repo
    sess_file = tmp_path / "owner_session.session"
    sess_file.write_bytes(b"sqlite")

    monkeypatch.setenv("TELEGRAM_API_ID", "123456")
    monkeypatch.setenv("TELEGRAM_API_HASH", "0123456789abcdef0123456789abcdef")
    monkeypatch.setenv("TELEGRAM_SESSION_FILE", str(sess_file))
    monkeypatch.setenv("TELEGRAM_BOT_USERNAME", "IBOTradingSignalsBot")

    async with Session() as db:
        # Fails while halted & in bot_only mode
        with pytest.raises(PermissionError, match="kill switch"):
            await create_owner_channel(db, title="Stage D Test")

        await set_emergency_halt(db, False, "Owner testing", actor="owner@ibo-ts.com")
        with pytest.raises(PermissionError, match="dual_bot_and_tdlib"):
            await create_owner_channel(db, title="Stage D Test")

        await update_owner_control_policy(
            db,
            actor="owner@ibo-ts.com",
            surface_mode="dual_bot_and_tdlib",
            allow_tdlib_channel_analytics=True,
            allow_tdlib_market_channel_read=True,
        )

        # Reject session path inside repo
        repo_bad_path = Path(__file__).resolve().parent.parent / "bad.session"
        monkeypatch.setenv("TELEGRAM_SESSION_FILE", str(repo_bad_path))
        with pytest.raises(PermissionError, match="outside the Git repository"):
            await create_owner_channel(db, title="Stage D Test")

        monkeypatch.setenv("TELEGRAM_SESSION_FILE", str(sess_file))
        recorder = _RecordingOwnerClient(authorized=True)
        created = await create_owner_channel(
            db,
            title="IBO-TS Automated Test",
            save_as_test_channel=True,
            actor="owner@ibo-ts.com",
            client_factory=lambda *args: recorder,
        )
        assert created["created"] is True
        assert created["chat_id"] == "-1009988776655"
        assert created["bot_promoted"] is True
        req_names = [r.__class__.__name__ for r in recorder.requests]
        assert "CreateChannelRequest" in req_names
        assert "EditAdminRequest" in req_names

        # Persisted directly in DB owner control policy
        ov = await get_owner_control_overview(db)
        assert ov["targets"]["test_channel_id"] == "-1009988776655"

        # Fetch channel stats + messages with redaction
        st = await fetch_owner_channel_stats(db, client_factory=lambda *args: recorder)
        assert st["participants_count"] == 1200
        assert st["broadcast_stats"]["followers"] == 1200

        msgs = await read_owner_channel_messages(
            db,
            channel_ref="@ibots_official",
            limit=5,
            client_factory=lambda *args: recorder,
        )
        assert msgs["count"] == 1
        assert "hiddenvalue" not in msgs["messages"][0]["text"]
        assert "[REDACTED]" in msgs["messages"][0]["text"]

    await engine.dispose()


def test_tdlib_routes_fail_closed_without_session_and_enforce_rbac(tmp_path, monkeypatch):
    monkeypatch.delenv("TELEGRAM_API_ID", raising=False)
    monkeypatch.delenv("TELEGRAM_API_HASH", raising=False)
    monkeypatch.delenv("TELEGRAM_SESSION_FILE", raising=False)

    db_path = tmp_path / "stage_d_routes.db"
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
        return User(id="adm-d", email="owner@ibo-ts.com", password_hash="x", role="admin", is_active=True)

    app.dependency_overrides[get_db] = _override_db
    try:
        client = TestClient(app)
        app.dependency_overrides[require_admin_user] = _deny
        assert client.post("/api/v1/telegram/control/channels/create-test", json={"title": "Test"}).status_code == 403

        app.dependency_overrides[require_admin_user] = _allow_admin
        res = client.post("/api/v1/telegram/control/channels/create-test", json={"title": "Test"})
        assert res.status_code == 423
    finally:
        app.dependency_overrides.clear()
        asyncio.run(engine.dispose())


@pytest.mark.asyncio
async def test_main_channel_bot_info_and_public_dispatch_resolution(tmp_path, monkeypatch):
    import json
    import httpx
    from core.telegram_account_control import fetch_live_bot_channel_info
    from core.telegram_control_plane import decide_approval_draft, seed_default_jobs, update_job_status
    from core.telegram_editorial_pipeline import VerifiedEventInput, process_verified_event
    from core.telegram_bot_adapter import dispatch_approved_draft
    from core import telegram_notifier

    db_path = tmp_path / "stage_d_main_bot.db"
    engine = create_async_engine(f"sqlite+aiosqlite:///{db_path}", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "12345:MAINBOTTOKEN_ABCDEFGHIJ")
    monkeypatch.setenv("TELEGRAM_CHANNEL_ID", "-1004336255732")
    monkeypatch.setenv("TELEGRAM_AUTOMATION_ENABLED", "true")

    def _bot_transport(request: httpx.Request) -> httpx.Response:
        u = str(request.url)
        if "/getMe" in u:
            return httpx.Response(200, json={"ok": True, "result": {"id": 999, "username": "IBOTradingSignalsBot"}})
        if "/getChatMemberCount" in u:
            return httpx.Response(200, json={"ok": True, "result": 2})
        if "/getChatMember" in u:
            return httpx.Response(
                200,
                json={"ok": True, "result": {"status": "administrator", "can_post_messages": True, "can_invite_users": True}},
            )
        if "/getChat" in u:
            return httpx.Response(200, json={"ok": True, "result": {"id": -1004336255732, "type": "channel", "title": "IBO-TS"}})
        if "/sendMessage" in u:
            payload = json.loads(request.content.decode("utf-8"))
            assert payload["chat_id"] == "-1004336255732"
            return httpx.Response(200, json={"ok": True, "result": {"message_id": 501}})
        return httpx.Response(404, json={})

    async with Session() as db:
        info = await fetch_live_bot_channel_info(
            db,
            surface="public_channel",
            transport=httpx.MockTransport(_bot_transport),
        )
        assert info["ok"] is True
        assert info["title"] == "IBO-TS"
        assert info["bot_status"] == "administrator"
        assert info["can_post_messages"] is True

        await set_emergency_halt(db, False, "Main channel active", actor="owner@ibo-ts.com")
        await update_owner_control_policy(
            db,
            actor="owner@ibo-ts.com",
            allow_channel_broadcast=True,
            prod_channel_id="-1004336255732",
        )
        ev = VerifiedEventInput(
            event_type="platform_release",
            event_id="rel_main_01",
            source_name="IBO-TS",
            occurred_at=datetime.now(timezone.utc),
            verified=True,
            material=True,
            language="fa",
            target_surface="public_channel",
            recipient_opted_in=True,
            domain="ir",
            hashtags=["#IBO_TS"],
            summary_facts={"headline": "انتشار کنترل‌پلین رسمی روی کانال اصلی", "detail": "اتصال مستقیم کنترل‌پلین به کانال اصلی تکمیل شد."},
        )
        queued = await process_verified_event(db, ev)
        assert queued["accepted"] is True
        await decide_approval_draft(db, queued["draft_id"], "approved", actor="owner@ibo-ts.com")

        res = await dispatch_approved_draft(db, queued["draft_id"], transport=httpx.MockTransport(_bot_transport))
        assert res == {"sent": True, "status": "published", "message_id": "501"}

        # Signal notifier control-plane gate honors pause/emergency halt
        await seed_default_jobs(db)
        await update_job_status(db, "telegram_signal_notifier", "paused", actor="owner@ibo-ts.com")
        monkeypatch.setattr(telegram_notifier, "async_session", Session)
        assert await telegram_notifier._control_plane_allows_signal_broadcast() is False
        await update_job_status(db, "telegram_signal_notifier", "enabled", actor="owner@ibo-ts.com")
        assert await telegram_notifier._control_plane_allows_signal_broadcast() is True
        await set_emergency_halt(db, True, "Operator stop", actor="owner@ibo-ts.com")
        assert await telegram_notifier._control_plane_allows_signal_broadcast() is False

    await engine.dispose()

