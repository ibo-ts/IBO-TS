# -*- coding: utf-8 -*-
"""Super-agent reports: human Persian text, and NEVER a repeated message."""
import pytest
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from core import agent_narrator as nar
from core import agent_store as store
from core.vault.models import Base, SuperAgentState, SuperAgentChat  # noqa: F401


def _raw(users=5, pending=0, mem=61.0):
    return {
        "db": {"db_exists": True, "users_total": users, "users_new_24h": 1, "subs_active": 2,
               "subs_pending": pending, "active_bots": 0, "tickets_unread": 0,
               "affiliate_referrals": 3, "affiliate_pending_payouts": 0,
               "users_locked": 0, "emails_failed_24h": 0},
        "logs": {"log_files_found": False, "log_errors_recent": 0},
        "security": [], "ui": {"open_items": 4, "in_progress_items": 1, "done_items": 9},
        "res": {"pressure_flags": [], "mem_used_pct": mem, "disk_used_pct": 40.0},
        "tg_configured": True,
    }


def test_memory_jitter_is_not_news():
    a = nar.fingerprint(nar.build_metrics("resource_guard", _raw(mem=61.0)))
    b = nar.fingerprint(nar.build_metrics("resource_guard", _raw(mem=62.3)))
    c = nar.fingerprint(nar.build_metrics("resource_guard", _raw(mem=78.0)))
    assert a == b and a != c


def test_text_is_persian_first_person_and_honest_about_missing_logs():
    m = nar.build_metrics("debug_loop_1h", _raw())
    text, _ = nar.narrate("debug_loop_1h", m, None, 1)
    assert "دیباگر ساعتی" in text
    assert "فایل لاگ محلی وجود نداره" in text  # must not claim "no errors" blindly
    assert "مورد مسدودکننده" not in text      # the old robotic template is gone


def test_consecutive_cycles_use_different_wording():
    m = nar.build_metrics("analytics_growth", _raw())
    t1, _ = nar.narrate("analytics_growth", m, None, 1)
    t2, _ = nar.narrate("analytics_growth", m, m, 2)
    assert t1.splitlines()[1] != t2.splitlines()[1]


@pytest.fixture
def session_factory():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")

    async def _init():
        async with engine.begin() as conn:
            await conn.run_sync(lambda c: Base.metadata.create_all(
                c, tables=[SuperAgentState.__table__, SuperAgentChat.__table__]))
    return engine, async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False), _init


@pytest.mark.asyncio
async def test_identical_report_is_not_resent_but_change_is(monkeypatch, session_factory):
    from core.super_agent_system import run_one_agent, _SPEC_BY_KEY
    engine, maker, init = session_factory
    await init()
    sent = []

    async def fake_send(text, reply_markup=None, chat_id=None):
        sent.append(text)
        return 1000 + len(sent)

    monkeypatch.setattr(store, "tg_send", fake_send)
    spec = _SPEC_BY_KEY["analytics_growth"]

    async with maker() as db:
        r1 = await run_one_agent(db, spec, _raw(users=5))
        await db.commit()
    async with maker() as db:
        r2 = await run_one_agent(db, spec, _raw(users=5))   # hour later, nothing new
        await db.commit()
    async with maker() as db:
        r3 = await run_one_agent(db, spec, _raw(users=6))   # a real change
        await db.commit()
    async with maker() as db:
        r4 = await run_one_agent(db, spec, _raw(users=6), force=True)  # admin asked
        await db.commit()

    assert r1["sent"] is True
    assert r2["sent"] is False and r2["reason"] == "unchanged"
    assert r3["sent"] is True
    assert r4["sent"] is True
    assert len(sent) == 3
    await engine.dispose()
