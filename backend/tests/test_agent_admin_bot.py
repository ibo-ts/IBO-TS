# -*- coding: utf-8 -*-
"""Managing and chatting with super-agents through the Telegram admin bot."""
import sys
import types

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from core import agent_admin_bot as bot
from core import agent_store as store
from core.vault.models import Base, SuperAgentState, SuperAgentChat


@pytest_asyncio.fixture
async def env(monkeypatch):
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: Base.metadata.create_all(
            c, tables=[SuperAgentState.__table__, SuperAgentChat.__table__]))
    maker = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    sent = []

    async def fake_send(text, reply_markup=None, chat_id=None):
        sent.append(text)
        return 500 + len(sent)

    async def fake_tg_call(method, payload):
        return {"ok": True}

    async def fake_llm(messages):
        return True, "جواب آزمایشی ایجنت بر اساس داده‌ها"

    monkeypatch.setattr(store, "tg_send", fake_send)
    monkeypatch.setattr(store, "tg_call", fake_tg_call)
    fake_routes = types.ModuleType("api.routes.telegram_routes")
    fake_routes._call_openai_chat = fake_llm
    monkeypatch.setitem(sys.modules, "api.routes.telegram_routes", fake_routes)
    yield maker, sent
    await engine.dispose()


def test_resolve_by_number_key_and_persian_name():
    assert bot.resolve("1").key == "manager_main"
    assert bot.resolve("۲").key == "debug_loop_1h"
    assert bot.resolve("security_squad").key == "security_squad"
    assert bot.resolve("نگهبان امنیت").key == "security_squad"
    assert bot.resolve("zzz") is None


@pytest.mark.asyncio
async def test_edit_commands_persist_and_are_logged(env):
    maker, sent = env
    async with maker() as db:
        await bot.handle_admin_text(db, "/agent_interval 2 30", None, "menu")
        await bot.handle_admin_text(db, "/agent_task ۲ فقط خطاهای پرداخت را بررسی کن", None, "menu")
        await bot.handle_admin_text(db, "/agent_rule_add 2 هیچ‌وقت چیزی را حذف نکن", None, "menu")
        await bot.handle_admin_text(db, "/agent_pause 2", None, "menu")
        st = await store.get_state(db, "debug_loop_1h")
        assert st.interval_sec == 1800
        assert st.task_override.startswith("فقط خطاهای پرداخت")
        assert "هیچ‌وقت چیزی را حذف نکن" in st.rules_override
        assert st.enabled is False
        edits = [r for r in await store.history(db, "debug_loop_1h", 20) if r.kind == "edit"]
        assert len(edits) == 4


@pytest.mark.asyncio
async def test_interval_below_five_minutes_is_refused(env):
    maker, sent = env
    async with maker() as db:
        await bot.handle_admin_text(db, "/agent_interval 2 1", None, "menu")
        st = await store.get_state(db, "debug_loop_1h")
        assert st.interval_sec is None


@pytest.mark.asyncio
async def test_chat_mode_and_reply_routing(env):
    maker, sent = env
    async with maker() as db:
        res = await bot.handle_admin_text(db, "/chat 3", None, "menu")
        assert res.new_mode == "agent_chat:security_squad"
        # free text while in chat mode goes to that agent
        res = await bot.handle_admin_text(db, "وضعیت امنیت چطوره؟", None, res.new_mode)
        assert res is not None
        hist = await store.history(db, "security_squad", 10)
        assert [h.role for h in hist] == ["admin", "agent"]
        # replying to that agent's message (id was recorded) routes back to it
        agent_mid = int(hist[-1].tg_message_id)
        res = await bot.handle_admin_text(db, "یه توضیح بیشتر بده", agent_mid, "menu")
        assert res is not None
        assert len(await store.history(db, "security_squad", 10)) == 4
        # unrelated text with no reply and no chat mode is NOT swallowed
        assert await bot.handle_admin_text(db, "سلام", None, "menu") is None


@pytest.mark.asyncio
async def test_menu_button_exits_chat_mode_and_passes_through(env):
    maker, sent = env
    async with maker() as db:
        res = await bot.handle_admin_text(db, "📊 گزارش وضعیت سرور", None, "agent_chat:debug_loop_1h")
        assert res.passthrough is True and res.new_mode == "menu"
