# -*- coding: utf-8 -*-
"""Manage and talk to the super-agents from the Telegram admin bot.

Everything the owner can do with an agent lives here:
  list / inspect / pause / resume / change interval / edit task / edit rules
  / run now / read history / CHAT (mode, /ask, or just reply to its report).
Every exchange and every edit is stored in super_agent_chat, so the
conversation with the agents survives deploys and is visible in /agent_history.
"""
from __future__ import annotations

import html
import json
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

from core import agent_narrator as nar
from core import agent_store as store

CHAT_PREFIX = "agent_chat:"

_MENU_BUTTONS = {
    "🆕 New Session", "🕘 History Session", "📊 گزارش وضعیت سرور",
    "📬 صندوق تیکت‌ها و پیام‌ها", "🔑 آخرین کدهای تأیید 6 رقمی",
    "✉️ ارسال ایمیل رسمی", "🌐 وضعیت ایمیل/کلودفلر", "🏠 Main Menu", "❌ Cancel", "⬅️ Back",
}
_LIST_BUTTONS = {"🤖 مدیریت سوپر-ایجنت‌ها", "🤖 وضعیت سوپر-ایجنت‌ها"}


@dataclass
class Handled:
    new_mode: Optional[str] = None
    passthrough: bool = False  # True: reset mode, but let the normal handler process the text


def _specs():
    from core.super_agent_system import SQUADS
    return SQUADS


def resolve(ref: str):
    ref = (ref or "").strip().lower()
    specs = _specs()
    if not ref:
        return None
    if ref.isdigit():
        i = int(ref.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))) - 1
        return specs[i] if 0 <= i < len(specs) else None
    for sp in specs:
        if ref == sp.key:
            return sp
    for sp in specs:
        if ref in sp.key.lower() or ref in sp.name.lower() or ref in nar.FA_TITLES.get(sp.key, ""):
            return sp
    return None


def _fa_ref(ref: str) -> str:
    return ref.translate(str.maketrans("۰۱۲۳۴۵۶۷۸۹", "0123456789"))


def _title(key: str) -> str:
    return nar.FA_TITLES.get(key, key)


async def _say(text: str, markup: Optional[Dict[str, Any]] = None) -> Optional[int]:
    return await store.tg_send(text, reply_markup=markup)


HELP = (
    "🤖 <b>مدیریت سوپر-ایجنت‌ها</b>\n"
    "ایجنت‌ها فقط وقتی چیز تازه‌ای ببینن گزارش می‌دن و پیام تکراری نمی‌فرستن.\n\n"
    "<b>دیدن و اجرا</b>\n"
    "/agents — فهرست و وضعیت\n"
    "/agent <code>۲</code> — جزئیات یک ایجنت (شماره یا اسم)\n"
    "/run <code>۲</code> — همین الان گزارش تازه بده\n\n"
    "<b>گفتگو</b>\n"
    "/chat <code>۲</code> — وارد گفتگوی مستقیم شو (خروج: Main Menu)\n"
    "/ask <code>۲</code> سوالت — یک سوال تکی\n"
    "یا روی خود پیام گزارش ایجنت <b>ریپلای</b> کن و بنویس.\n"
    "/agent_history <code>۲</code> — تاریخچه‌ی گفتگو و ویرایش‌ها\n\n"
    "<b>ویرایش</b>\n"
    "/agent_pause <code>۲</code> و /agent_resume <code>۲</code>\n"
    "/agent_interval <code>۲ ۳۰</code> — بازه‌ی بررسی به دقیقه (حداقل ۵)\n"
    "/agent_task <code>۲ متن وظیفه‌ی جدید</code>\n"
    "/agent_rules <code>۲</code> — دیدن قوانین\n"
    "/agent_rule_add <code>۲ متن قانون</code> و /agent_rule_del <code>۲ شماره</code>\n"
    "/agent_reset <code>۲</code> — برگشت به تنظیمات پیش‌فرض"
)


def _agent_buttons(key: str, enabled: bool) -> List[Dict[str, str]]:
    return [
        {"text": f"💬 {_title(key)}", "callback_data": f"sa:chat:{key}"},
        {"text": "⏸" if enabled else "▶️", "callback_data": f"sa:tog:{key}"},
        {"text": "🔄", "callback_data": f"sa:run:{key}"},
    ]


async def show_list(db) -> None:
    states = await store.all_states(db)
    lines = ["🤖 <b>سوپر-ایجنت‌های IBO-TS</b>", ""]
    rows: List[List[Dict[str, str]]] = []
    for i, sp in enumerate(_specs(), start=1):
        st = states.get(sp.key)
        enabled = st.enabled if st else True
        dot = "🟢" if enabled and (not st or st.status in ("ACTIVE", None)) else ("⏸" if not enabled else "🟠")
        last = nar.ago_fa(st.last_sent_at) if st else "هنوز نه"
        quiet = f" · {nar.fa(st.unchanged_count)} دور بی‌تغییر" if st and st.unchanged_count else ""
        lines.append(f"{nar.fa(i)}) {dot} <b>{html.escape(_title(sp.key))}</b> — آخرین گزارش: {last}{quiet}")
        rows.append(_agent_buttons(sp.key, enabled))
    lines += ["", "راهنما: /agents_help"]
    await _say("\n".join(lines), {"inline_keyboard": rows})


async def show_agent(db, sp) -> None:
    st = await store.get_state(db, sp.key)
    rules = store.rules_of(st, sp.rules)
    mins = store.interval_of(st, sp.interval_sec) // 60
    edited = []
    if st.task_override:
        edited.append("وظیفه")
    if st.rules_override:
        edited.append("قوانین")
    if st.interval_sec:
        edited.append("بازه")
    lines = [
        f"<b>{html.escape(_title(sp.key))}</b> <code>{sp.key}</code>",
        f"وضعیت: {'فعال' if st.enabled else 'متوقف'} · بازه‌ی بررسی: {nar.fa(mins)} دقیقه",
        f"آخرین بررسی: {nar.ago_fa(st.last_run_at)} · آخرین گزارش: {nar.ago_fa(st.last_sent_at)}",
        "",
        f"<b>وظیفه:</b> {html.escape(store.task_of(st, sp.task))}",
        "<b>قوانین:</b>",
    ] + [f"{nar.fa(i)}. {html.escape(r)}" for i, r in enumerate(rules, start=1)]
    if st.last_summary:
        lines += ["", f"<b>آخرین یافته:</b> {html.escape(st.last_summary)}"]
    if edited:
        lines += ["", "✏️ ویرایش‌شده توسط مدیر: " + "، ".join(edited)]
    await _say("\n".join(lines), {"inline_keyboard": [_agent_buttons(sp.key, st.enabled),
                                                    [{"text": "📜 تاریخچه", "callback_data": f"sa:hist:{sp.key}"}]]})


async def show_history(db, sp, limit: int = 10) -> None:
    rows = await store.history(db, sp.key, limit)
    if not rows:
        await _say(f"هنوز گفتگویی با «{html.escape(_title(sp.key))}» ثبت نشده.")
        return
    out = [f"📜 <b>تاریخچه‌ی {html.escape(_title(sp.key))}</b>"]
    for r in rows:
        who = {"admin": "🧑 تو", "agent": "🤖 ایجنت", "system": "✏️ ویرایش"}.get(r.role, r.role)
        kind = " (گزارش)" if r.kind == "report" else ""
        body = html.escape((r.content or "").replace("\n", " ")[:260])
        out.append(f"{who}{kind}: {body}")
    await _say("\n\n".join(out))


async def _log_edit(db, key: str, what: str) -> None:
    await store.log_chat(db, key, "system", what, kind="edit")


# ---------------------------------------------------------------- chat

def _persona_prompt(sp, st, ctx_extra: str) -> str:
    rules = "\n".join(f"- {r}" for r in store.rules_of(st, sp.rules))
    return (
        f"تو «{_title(sp.key)}» هستی، یکی از ایجنت‌های هوشمند پروژه‌ی IBO-TS (پلتفرم معاملات و سیگنال).\n"
        f"وظیفه‌ات: {store.task_of(st, sp.task)}\nقوانینت:\n{rules}\n\n"
        "با مدیر پروژه فارسی، صمیمی و کوتاه و مثل یک همکار انسانی حرف بزن (حداکثر ۶ جمله).\n"
        "فقط از داده‌هایی که پایین می‌بینی استفاده کن. اگه داده‌ای نداری صریح بگو «این رو نمی‌دونم» "
        "و هرگز عدد، اقدام یا نتیجه‌ی ساختگی نگو. تو خودت تغییری تو سیستم اعمال نمی‌کنی؛ "
        "اگه مدیر خواست وظیفه/قانون/بازه‌ات عوض بشه، دستورش رو بهش بگو "
        "(/agent_task، /agent_rule_add، /agent_interval).\n\n"
        f"--- داده‌های لحظه‌ای تو ---\n{ctx_extra}"
    )


async def _context(db, sp, st) -> str:
    lines = [
        f"آخرین بررسی: {nar.ago_fa(st.last_run_at)}؛ آخرین گزارش ارسالی: {nar.ago_fa(st.last_sent_at)}.",
        f"آخرین یافته‌ی من: {st.last_summary or 'هنوز یافته‌ای ثبت نشده'}",
    ]
    if st.last_metrics_json:
        lines.append(f"معیارهای آخر (JSON): {st.last_metrics_json[:900]}")
    if sp.key == "manager_main":
        for k, v in (await store.all_states(db)).items():
            if not k.startswith("_") and k != "manager_main" and v.last_summary:
                lines.append(f"- {_title(k)}: {v.last_summary}")
    return "\n".join(lines)


def _offline_answer(sp, st) -> str:
    base = st.last_summary or "هنوز یافته‌ی ثبت‌شده‌ای ندارم."
    return (f"الان مغز زبانی‌م (اتصال هوش مصنوعی) در دسترس نیست، ولی چیزی که از آخرین بررسی می‌دونم اینه: {base}\n"
            "برای سوال‌های آزادتر باید کلید هوش مصنوعی سرور (OPENAI_API_KEY یا Gemini/Groq) فعال باشه.")


async def ask_agent(db, key: str, question: str) -> None:
    from api.routes.telegram_routes import _call_openai_chat  # lazy: avoids a circular import

    sp = next(s for s in _specs() if s.key == key)
    st = await store.get_state(db, key)
    past = await store.history(db, key, 8)
    messages = [{"role": "system", "content": _persona_prompt(sp, st, await _context(db, sp, st))}]
    for r in past:
        if r.kind == "edit":
            continue
        messages.append({"role": "assistant" if r.role == "agent" else "user", "content": r.content[:1200]})
    messages.append({"role": "user", "content": question})

    await store.log_chat(db, key, "admin", question)
    ok, answer = await _call_openai_chat(messages)
    if not ok:
        answer = _offline_answer(sp, st)
    answer = answer.strip()[:3500]
    mid = await _say(f"<b>{html.escape(_title(key))}</b>\n{html.escape(answer)}",
                     {"inline_keyboard": [[{"text": "📜 تاریخچه", "callback_data": f"sa:hist:{key}"}]]})
    await store.log_chat(db, key, "agent", answer, tg_message_id=mid)
    await db.commit()


# ---------------------------------------------------------------- dispatch

async def _enter_chat(db, key: str) -> Handled:
    await _say(f"💬 الان مستقیم با <b>{html.escape(_title(key))}</b> حرف می‌زنی. هر چی بنویسی به خودش می‌رسه.\n"
               "برای خروج: Main Menu")
    return Handled(new_mode=CHAT_PREFIX + key)


async def handle_admin_text(db, text: str, reply_to_mid: Optional[int], mode: str) -> Optional[Handled]:
    t = (text or "").strip()
    cmd, _, rest = t.partition(" ")
    cmd = cmd.split("@")[0].lower()
    rest = rest.strip()

    if t in _LIST_BUTTONS or cmd in ("/agents", "/agent_list"):
        await show_list(db)
        return Handled(new_mode="menu")
    if cmd in ("/agents_help", "/agent_help"):
        await _say(HELP)
        return Handled()

    def need(argc_msg: str):
        return _say(f"⚠️ {argc_msg}\nمثال و راهنما: /agents_help")

    if cmd in ("/agent", "/agent_history", "/agent_pause", "/agent_resume", "/run", "/chat", "/agent_reset", "/agent_rules"):
        sp = resolve(_fa_ref(rest.split(" ")[0] if rest else ""))
        if not sp:
            await need("ایجنت پیدا نشد؛ شماره یا اسمش رو بده (فهرست: /agents).")
            return Handled()
        if cmd == "/agent":
            await show_agent(db, sp)
        elif cmd == "/agent_history":
            await show_history(db, sp)
        elif cmd in ("/agent_pause", "/agent_resume"):
            st = await store.get_state(db, sp.key)
            st.enabled = cmd == "/agent_resume"
            await _log_edit(db, sp.key, "ایجنت " + ("از سر گرفته شد" if st.enabled else "متوقف شد"))
            await db.commit()
            await _say(f"{'▶️ فعال شد' if st.enabled else '⏸ متوقف شد'}: <b>{html.escape(_title(sp.key))}</b>")
        elif cmd == "/run":
            from core.super_agent_system import run_agent_now
            res = await run_agent_now(sp.key)
            if not res.get("sent"):
                await _say(f"گزارش فرستاده نشد ({html.escape(str(res.get('reason')))}).")
        elif cmd == "/chat":
            return await _enter_chat(db, sp.key)
        elif cmd == "/agent_reset":
            st = await store.get_state(db, sp.key)
            st.task_override = st.rules_override = None
            st.interval_sec = None
            await _log_edit(db, sp.key, "تنظیمات به حالت پیش‌فرض برگشت")
            await db.commit()
            await _say(f"♻️ تنظیمات «{html.escape(_title(sp.key))}» پیش‌فرض شد.")
        elif cmd == "/agent_rules":
            st = await store.get_state(db, sp.key)
            rules = store.rules_of(st, sp.rules)
            await _say(f"<b>قوانین {html.escape(_title(sp.key))}</b>\n" +
                       "\n".join(f"{nar.fa(i)}. {html.escape(r)}" for i, r in enumerate(rules, start=1)))
        return Handled()

    if cmd in ("/agent_interval", "/agent_task", "/agent_rule_add", "/agent_rule_del", "/ask"):
        parts = rest.split(" ", 1)
        sp = resolve(_fa_ref(parts[0])) if parts and parts[0] else None
        arg = parts[1].strip() if len(parts) > 1 else ""
        if not sp or not arg:
            await need("ایجنت و مقدار رو هم بنویس.")
            return Handled()
        st = await store.get_state(db, sp.key)
        if cmd == "/ask":
            await ask_agent(db, sp.key, arg)
        elif cmd == "/agent_interval":
            digits = _fa_ref(arg.split()[0])
            if not digits.isdigit() or not (5 <= int(digits) <= 1440):
                await need("بازه باید عددی بین ۵ تا ۱۴۴۰ دقیقه باشه.")
                return Handled()
            st.interval_sec = int(digits) * 60
            await _log_edit(db, sp.key, f"بازه‌ی بررسی روی {digits} دقیقه تنظیم شد")
            await db.commit()
            await _say(f"⏱ بازه‌ی «{html.escape(_title(sp.key))}» شد {nar.fa(digits)} دقیقه.")
        elif cmd == "/agent_task":
            st.task_override = arg[:500]
            await _log_edit(db, sp.key, f"وظیفه عوض شد: {arg[:300]}")
            await db.commit()
            await _say(f"✏️ وظیفه‌ی جدید «{html.escape(_title(sp.key))}» ثبت شد.")
        elif cmd == "/agent_rule_add":
            rules = store.rules_of(st, sp.rules) + [arg[:300]]
            st.rules_override = json.dumps(rules, ensure_ascii=False)
            await _log_edit(db, sp.key, f"قانون اضافه شد: {arg[:300]}")
            await db.commit()
            await _say(f"✅ قانون اضافه شد (الان {nar.fa(len(rules))} قانون داره).")
        elif cmd == "/agent_rule_del":
            n = _fa_ref(arg.split()[0])
            rules = store.rules_of(st, sp.rules)
            if not n.isdigit() or not (1 <= int(n) <= len(rules)):
                await need(f"شماره‌ی قانون باید بین ۱ تا {nar.fa(len(rules))} باشه (/agent_rules).")
                return Handled()
            gone = rules.pop(int(n) - 1)
            st.rules_override = json.dumps(rules, ensure_ascii=False)
            await _log_edit(db, sp.key, f"قانون حذف شد: {gone[:300]}")
            await db.commit()
            await _say("🗑 قانون حذف شد.")
        return Handled()

    in_chat = mode.startswith(CHAT_PREFIX)
    if in_chat and (t in _MENU_BUTTONS):
        return Handled(new_mode="menu", passthrough=True)
    if in_chat and t and not t.startswith("/"):
        await ask_agent(db, mode[len(CHAT_PREFIX):], t)
        return Handled()
    if reply_to_mid and t and not t.startswith("/"):
        key = await store.agent_for_message(db, int(reply_to_mid))
        if key:
            await ask_agent(db, key, t)
            return Handled()
    return None


async def handle_callback(db, cq: Dict[str, Any]) -> Optional[str]:
    """Inline-button presses. Returns a new UI mode when one must be set."""
    data = str(cq.get("data") or "")
    await store.tg_call("answerCallbackQuery", {"callback_query_id": cq.get("id")})
    if not data.startswith("sa:"):
        return None
    _, action, key = (data.split(":", 2) + ["", ""])[:3]
    sp = next((s for s in _specs() if s.key == key), None)
    if action == "list":
        await show_list(db)
        return None
    if not sp:
        return None
    if action == "chat":
        h = await _enter_chat(db, sp.key)
        return h.new_mode
    if action == "hist":
        await show_history(db, sp)
    elif action == "tog":
        st = await store.get_state(db, sp.key)
        st.enabled = not st.enabled
        await _log_edit(db, sp.key, "ایجنت " + ("از سر گرفته شد" if st.enabled else "متوقف شد"))
        await db.commit()
        await _say(f"{'▶️ فعال شد' if st.enabled else '⏸ متوقف شد'}: <b>{html.escape(_title(sp.key))}</b>")
    elif action == "run":
        from core.super_agent_system import run_agent_now
        res = await run_agent_now(sp.key)
        if not res.get("sent"):
            await _say(f"گزارش فرستاده نشد ({html.escape(str(res.get('reason')))}).")
    return None
