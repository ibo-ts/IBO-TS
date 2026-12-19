# -*- coding: utf-8 -*-
"""Human-voice Persian narration for the IBO-TS super-agents.

Design rules (set by the project owner):
  * Every agent speaks Persian, in the first person, like a colleague - not a
    status template.
  * A report is only worth sending if something REAL changed since the last
    one.  "Changed" is decided from a fingerprint of the agent's meaningful
    (bucketed) metrics, never from timestamps.  Identical -> do not send.
  * Never invent facts: every sentence is derived from a metric that was
    actually collected; missing data sources are said out loud.

Everything here is pure (no I/O) so it can be unit-tested.
"""
from __future__ import annotations

import hashlib
import html
import json
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List, Optional, Tuple

TEHRAN = timezone(timedelta(hours=3, minutes=30))  # Iran has no DST since 2022

FA_TITLES: Dict[str, str] = {
    "manager_main": "مدیر ارکستر",
    "debug_loop_1h": "دیباگر ساعتی",
    "security_squad": "نگهبان امنیت",
    "analytics_growth": "تحلیلگر رشد",
    "ui_super_squads": "تیم رابط کاربری",
    "affiliate_super": "ناظر افیلیت",
    "telegram_control": "مسئول تلگرام",
    "planner_reporter": "برنامه‌ریز",
    "resource_guard": "نگهبان منابع",
}

_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def fa(n: Any) -> str:
    """Persian digits for numbers shown to the owner."""
    return str(n).translate(_FA_DIGITS)


def esc(s: Any) -> str:
    return html.escape(str(s), quote=False)


def tehran_clock(now: Optional[datetime] = None) -> str:
    now = (now or datetime.now(timezone.utc)).astimezone(TEHRAN)
    return fa(now.strftime("%H:%M"))


def ago_fa(dt: Optional[datetime], now: Optional[datetime] = None) -> str:
    if not dt:
        return "هنوز نه"
    now = now or datetime.now(timezone.utc)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    sec = max(0, int((now - dt).total_seconds()))
    if sec < 90:
        return "همین الان"
    if sec < 3600:
        return f"{fa(sec // 60)} دقیقه پیش"
    if sec < 86400:
        return f"{fa(sec // 3600)} ساعت پیش"
    return f"{fa(sec // 86400)} روز پیش"


# --------------------------------------------------------------------------
# Metrics -> stable, bucketed dict (this is what gets fingerprinted)
# --------------------------------------------------------------------------

def _bucket(v: Any, step: float) -> Optional[float]:
    try:
        return round(round(float(v) / step) * step, 2)
    except Exception:
        return None


def build_metrics(agent_key: str, raw: Dict[str, Any]) -> Dict[str, Any]:
    """Pick the meaningful facts for one agent out of the raw collectors.

    `raw` keys: db, logs, security(list), ui, res, peers(dict key->summary).
    Noisy numbers (CPU load, memory %) are bucketed so tiny jitter does not
    count as "something changed".
    """
    db = raw.get("db") or {}
    logs = raw.get("logs") or {}
    sec = raw.get("security") or []
    ui = raw.get("ui") or {}
    res = raw.get("res") or {}
    g = lambda k: int(db.get(k, 0) or 0)  # noqa: E731

    if agent_key == "debug_loop_1h":
        return {
            "db_ok": bool(db.get("db_exists")) and "error" not in db,
            "log_files": bool(logs.get("log_files_found", False)),
            "log_errors": int(logs.get("log_errors_recent", 0) or 0),
            "emails_failed_24h": g("emails_failed_24h"),
            "subs_pending": g("subs_pending"),
        }
    if agent_key == "security_squad":
        return {
            "findings": sorted(
                f"{x.get('severity')}|{x.get('item')}" for x in sec
                if x.get("severity") in ("P0", "P1", "P2")
            ),
            "users_locked": g("users_locked"),
        }
    if agent_key == "analytics_growth":
        return {
            "users_total": g("users_total"),
            "users_new_24h": g("users_new_24h"),
            "subs_active": g("subs_active"),
            "subs_pending": g("subs_pending"),
            "active_bots": g("active_bots"),
            "tickets_unread": g("tickets_unread"),
        }
    if agent_key == "ui_super_squads":
        return {
            "open": int(ui.get("open_items", 0) or 0),
            "progress": int(ui.get("in_progress_items", 0) or 0),
            "done": int(ui.get("done_items", 0) or 0),
        }
    if agent_key == "affiliate_super":
        return {
            "referrals": g("affiliate_referrals"),
            "pending_payouts": g("affiliate_pending_payouts"),
        }
    if agent_key == "telegram_control":
        return {"configured": bool(raw.get("tg_configured"))}
    if agent_key == "resource_guard":
        return {
            "flags": sorted(res.get("pressure_flags") or []),
            "mem_pct": _bucket(res.get("mem_used_pct"), 5),
            "disk_pct": _bucket(res.get("disk_used_pct"), 5),
        }
    if agent_key == "planner_reporter":
        p1 = [x for x in sec if x.get("severity") in ("P0", "P1")]
        return {
            "pending_payouts": g("affiliate_pending_payouts"),
            "tickets_unread": g("tickets_unread"),
            "subs_pending": g("subs_pending"),
            "users_locked": g("users_locked"),
            "ui_open": int(ui.get("open_items", 0) or 0),
            "p1": len(p1),
        }
    # manager_main: fingerprint = what every peer last reported
    return {"peers": dict(sorted((raw.get("peers") or {}).items()))}


def fingerprint(metrics: Dict[str, Any]) -> str:
    blob = json.dumps(metrics, sort_keys=True, ensure_ascii=False, default=str)
    return hashlib.sha256(blob.encode("utf-8")).hexdigest()[:32]


def text_hash(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()[:32]


# --------------------------------------------------------------------------
# Narration
# --------------------------------------------------------------------------

_OPENERS = [
    "سلام مدیر، من الان یه دور کامل سر زدم.",
    "مدیر جان، بررسی این دورم تموم شد.",
    "یه خبر تازه دارم برات.",
    "همین چند لحظه پیش چک کردم، این چیزی بود که عوض شده.",
    "گزارش دورم آماده‌ست، خلاصه‌ش اینه.",
    "سر زدم و چیزی که با دفعه‌ی قبل فرق داشت رو برات جدا کردم.",
]

_CLOSERS = [
    "دور بعد دوباره بررسی می‌کنم؛ اگه چیزی عوض نشه ساکت می‌مونم.",
    "تا چیز جدیدی نبینم دوباره مزاحمت نمی‌شم.",
    "فقط وقتی تغییری ببینم خبرت می‌کنم.",
    "اگه خواستی بیشتر توضیح بدم، همین پیام رو ریپلای کن.",
]


def _pick(options: List[str], cycle_no: int, avoid: Optional[str] = None) -> str:
    i = cycle_no % len(options)
    if avoid and options[i] == avoid:
        i = (i + 1) % len(options)
    return options[i]


def _d(cur: Dict[str, Any], prev: Optional[Dict[str, Any]], key: str) -> Optional[int]:
    """Numeric delta vs the previous report, None if not comparable."""
    if not prev or key not in prev:
        return None
    try:
        return int(cur[key]) - int(prev[key])
    except Exception:
        return None


def _delta_txt(d: Optional[int], unit: str) -> str:
    if not d:
        return ""
    sign = "بیشتر" if d > 0 else "کمتر"
    return f" ({fa(abs(d))} {unit} {sign} از دفعه‌ی قبل)"


def _facts(agent_key: str, m: Dict[str, Any], prev: Optional[Dict[str, Any]]) -> Tuple[List[str], List[str]]:
    """Return (fact_lines, attention_lines) in natural Persian."""
    facts: List[str] = []
    warn: List[str] = []

    if agent_key == "debug_loop_1h":
        if not m["db_ok"]:
            warn.append("به دیتابیس وصل نشدم؛ تا وصل نشه نمی‌تونم چیز دقیقی درباره‌ی سلامت سیستم بگم.")
        else:
            facts.append("دیتابیس جواب می‌ده و درخواست‌هام رو بدون مشکل جواب داد.")
        if not m["log_files"]:
            facts.append("روی این سرور فایل لاگ محلی وجود نداره، پس شمارش خطای لاگ‌ها رو نمی‌تونم ادعا کنم؛ لاگ‌های Railway رو باید جدا دید.")
        elif m["log_errors"]:
            warn.append(f"تو لاگ‌های اخیر {fa(m['log_errors'])} خط خطا پیدا کردم.")
        else:
            facts.append("تو لاگ‌های اخیر خطای تازه‌ای ندیدم.")
        if m["emails_failed_24h"]:
            warn.append(f"{fa(m['emails_failed_24h'])} ایمیل در ۲۴ ساعت گذشته ارسالش شکست خورده.")
        if m["subs_pending"]:
            facts.append(f"{fa(m['subs_pending'])} اشتراک هنوز در انتظار تأیید پرداخته" + _delta_txt(_d(m, prev, "subs_pending"), "مورد") + ".")

    elif agent_key == "security_squad":
        f = m["findings"]
        crit = [x.split("|", 1)[1] for x in f if x.startswith(("P0|", "P1|"))]
        low = [x.split("|", 1)[1] for x in f if x.startswith("P2|")]
        if crit:
            warn.append("این موارد امنیتیِ مهم هنوز بازن: " + "؛ ".join(esc(c) for c in crit[:3]))
        else:
            facts.append("مورد امنیتی فوری (P0/P1) پیدا نکردم.")
        if low:
            facts.append("یه نکته‌ی کم‌ریسک هم هست: " + esc(low[0]))
        if m["users_locked"]:
            warn.append(f"{fa(m['users_locked'])} حساب کاربری به‌خاطر تلاش‌های ناموفق ورود قفل شده؛ ممکنه حمله یا فقط کاربر فراموش‌کار باشه.")

    elif agent_key == "analytics_growth":
        facts.append(
            f"الان {fa(m['users_total'])} کاربر ثبت‌نام کرده" + _delta_txt(_d(m, prev, "users_total"), "نفر")
            + f"؛ {fa(m['users_new_24h'])} نفرشون تو ۲۴ ساعت اخیر اومدن."
        )
        facts.append(
            f"اشتراک فعال: {fa(m['subs_active'])}" + _delta_txt(_d(m, prev, "subs_active"), "مورد")
            + f"، در انتظار تأیید: {fa(m['subs_pending'])}."
        )
        if m["active_bots"]:
            facts.append(f"{fa(m['active_bots'])} کاربر ربات معاملاتی‌شون رو روشن گذاشتن.")
        else:
            facts.append("هیچ کاربری هنوز ربات معاملاتی‌ش رو روشن نکرده؛ برای همین معامله‌ی بسته‌شده و PnL واقعی‌ای وجود نداره.")
        if m["tickets_unread"]:
            warn.append(f"{fa(m['tickets_unread'])} پیام پشتیبانی بی‌پاسخ مونده.")

    elif agent_key == "ui_super_squads":
        facts.append(
            f"طبق فهرست کارهای پروژه: {fa(m['open'])} کار باز، {fa(m['progress'])} در حال انجام و {fa(m['done'])} انجام‌شده."
            + _delta_txt(_d(m, prev, "done"), "کار انجام‌شده‌ی")
        )
        if prev and m["done"] > prev.get("done", 0):
            facts.append("یعنی از دفعه‌ی قبل پیشرفت واقعی داشتیم.")

    elif agent_key == "affiliate_super":
        facts.append(f"تا الان {fa(m['referrals'])} ارجاع ثبت شده" + _delta_txt(_d(m, prev, "referrals"), "مورد") + ".")
        if m["pending_payouts"]:
            warn.append(f"{fa(m['pending_payouts'])} درخواست پرداخت کمیسیون منتظر بررسی توئه (پرداخت خودکار انجام نمی‌دم).")
        else:
            facts.append("درخواست پرداخت معلقی ندارم.")

    elif agent_key == "telegram_control":
        if m["configured"]:
            facts.append("توکن ربات و چت مدیر تنظیم‌ان و ارسال به تلگرام برقراره.")
        else:
            warn.append("توکن ربات یا چت مدیر تنظیم نیست؛ پس گزارش‌ها به دستت نمی‌رسه.")

    elif agent_key == "resource_guard":
        if m["flags"]:
            names = {"disk_high": "پر شدن دیسک", "memory_high": "فشار حافظه", "cpu_load_high": "بار زیاد پردازنده"}
            warn.append("فشار منابع دیدم: " + "، ".join(names.get(x, x) for x in m["flags"]) + ".")
        else:
            facts.append("منابع سرور تو محدوده‌ی عادیه.")
        if m.get("mem_pct") is not None:
            facts.append(f"حافظه حدود {fa(int(m['mem_pct']))}٪ و دیسک حدود {fa(int(m['disk_pct'] or 0))}٪ پره.")

    elif agent_key == "planner_reporter":
        todo: List[str] = []
        if m["pending_payouts"]:
            todo.append(f"رسیدگی به {fa(m['pending_payouts'])} پرداخت معلق افیلیت")
        if m["tickets_unread"]:
            todo.append(f"جواب دادن به {fa(m['tickets_unread'])} پیام پشتیبانی")
        if m["subs_pending"]:
            todo.append(f"تأیید {fa(m['subs_pending'])} اشتراک در انتظار")
        if m["users_locked"]:
            todo.append(f"بررسی {fa(m['users_locked'])} حساب قفل‌شده")
        if m["p1"]:
            todo.append(f"بستن {fa(m['p1'])} مورد امنیتی/اتصال ناقص")
        if m["ui_open"]:
            todo.append(f"ادامه‌ی {fa(m['ui_open'])} کار باز رابط کاربری")
        if todo:
            facts.append("با توجه به اتفاقات واقعی، برنامه‌ی پیشنهادی من برای ساعت‌های بعد: " + "؛ ".join(todo) + ".")
        else:
            facts.append("فعلاً هیچ کار فوری‌ای تو صف ندارم.")
    return facts, warn


def narrate(
    agent_key: str,
    metrics: Dict[str, Any],
    prev_metrics: Optional[Dict[str, Any]],
    cycle_no: int,
    last_closer: Optional[str] = None,
    now: Optional[datetime] = None,
) -> Tuple[str, str]:
    """Return (html_message, facts_block). facts_block is what the text-level
    de-dup hash is computed over (header/opener/closer excluded)."""
    title = FA_TITLES.get(agent_key, agent_key)
    facts, warn = _facts(agent_key, metrics, prev_metrics)
    facts_block = "\n".join(facts + warn)

    lines = [f"<b>{esc(title)}</b> · ساعت {tehran_clock(now)}", _pick(_OPENERS, cycle_no)]
    lines += [f"• {x}" for x in facts]
    lines += [f"⚠️ {x}" for x in warn]
    lines.append("")
    lines.append(f"<i>{esc(_pick(_CLOSERS, cycle_no + 1, avoid=last_closer))}</i>")
    return "\n".join(lines), facts_block


def narrate_manager(
    changed: List[Tuple[str, str]],
    failed: List[str],
    total: int,
    cycle_no: int,
    now: Optional[datetime] = None,
) -> Tuple[str, str]:
    """Manager digest: only built when at least one peer had real news."""
    lines = [f"<b>{esc(FA_TITLES['manager_main'])}</b> · ساعت {tehran_clock(now)}", _pick(_OPENERS, cycle_no)]
    if changed:
        lines.append(f"از {fa(total)} ایجنت، این‌ها خبر تازه داشتن:")
        for key, one_liner in changed:
            lines.append(f"• <b>{esc(FA_TITLES.get(key, key))}</b>: {esc(one_liner)}")
    quiet = total - len(changed)
    if quiet > 0:
        lines.append(f"بقیه ({fa(quiet)} ایجنت) چیز تازه‌ای نداشتن و عمداً پیام نفرستادن.")
    for k in failed:
        lines.append(f"⚠️ {esc(FA_TITLES.get(k, k))} این دور درست اجرا نشد؛ دوباره تلاش می‌کنه.")
    facts_block = "\n".join(lines[2:])
    lines.append("")
    lines.append(f"<i>{esc(_pick(_CLOSERS, cycle_no))}</i>")
    return "\n".join(lines), facts_block


def one_liner(agent_key: str, metrics: Dict[str, Any], prev: Optional[Dict[str, Any]]) -> str:
    facts, warn = _facts(agent_key, metrics, prev)
    pick = (warn or facts or ["بدون نکته‌ی خاص"])[0]
    return pick if len(pick) <= 140 else pick[:137] + "…"
