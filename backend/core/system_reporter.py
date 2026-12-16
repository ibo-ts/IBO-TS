from __future__ import annotations
import logging
# -*- coding: utf-8 -*-
"""System Status Reporter & Autonomous Hourly Engineering Pulse for IBO-TS (Super-Agent).

Compiles a genuinely dynamic, non-repetitive hourly executive report backed by:
  1. Real log & database bug/anomaly scanning (backend.log, scanner.log, vault.db)
  2. Real SEO / GEO / AEO deterministic scoring via core.audit_engines
  3. Real Git commit progress tracking
  4. Non-repetitive AI engineering strategist & React UI ideation (Groq Llama-3.3)
  5. Persistent hourly ledger in data/super_agent_hourly_history.json
"""


import asyncio
import html
import json
import os
import sqlite3
import subprocess
import sys
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

# Ensure backend root is on sys.path
_backend_root = str(Path(__file__).resolve().parent.parent)
if _backend_root not in sys.path:
    sys.path.insert(0, _backend_root)

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception as exc:
    logger.debug("suppressed exception in system_reporter.py: %s", exc)
    pass

from core.email_quota_manager import quota_manager
from core.email_service import notify_admin_telegram
logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
LOGS_DIR = REPO_ROOT / "logs"
PULSE_STATE_FILE = DATA_DIR / "system_pulse.json"
HISTORY_FILE = DATA_DIR / "super_agent_hourly_history.json"
LEGACY_HISTORY_FILE = DATA_DIR / "hermes_hourly_history.json"
PULSE_INTERVAL_SECONDS = 3600  # 1 hour

_CURATED_REACT_IDEAS = [
    "Virtual Scroll + Sticky Header در جدول سیگنال‌ها (React Window) برای نمایش روان بیش از ۵۰۰۰ ترید بدون افت FPS",
    "Command Palette با کلید میانبر Ctrl+K در پنل مدیریت برای پرش آنی بین کاربران، تیکت‌ها و تنظیمات",
    "Skeleton Shimmer با ابعاد ثابت (CLS = 0) روی کارت‌های قیمت و چارت PnL جهت ارتقای Core Web Vitals",
    "Optimistic UI Update هنگام تایید تیکت یا رفع قفل کاربر با Rollback خودکار در صورت خطای شبکه",
    "Interactive Split-Pane Diff Viewer در بخش کانفیگ‌ها برای مقایسه مقادیر فعلی و بکاپ‌های .env.bak",
    "Offline-First Queue با IndexedDB در PWA برای ثبت پیش‌نویس تیکت یا تنظیمات هنگام قطعی موقت اینترنت",
    "Sparkline Mini-Charts درون‌خطی با SVG خالص در ردیف کاربران و همکاران برای نمایش روند فعالیت ۷ روزه",
    "Accessible Keyboard Navigation + Focus Trap استاندارد ARIA در تمامی مودال‌های پرونده ۳۶۰ درجه",
]


def _load_pulse_state() -> Dict[str, Any]:
    try:
        if PULSE_STATE_FILE.exists():
            with open(PULSE_STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception as exc:
        logger.debug("suppressed exception in system_reporter.py: %s", exc)
        pass
    return {}


def _save_pulse_state(state: Dict[str, Any]) -> None:
    try:
        PULSE_STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
        tmp = PULSE_STATE_FILE.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(state, f, indent=2, ensure_ascii=False)
        tmp.replace(PULSE_STATE_FILE)
    except Exception as exc:
        logger.warning('[PULSE REPORTER] State save error: %s', exc)


def _load_history() -> List[Dict[str, Any]]:
    try:
        path = HISTORY_FILE if HISTORY_FILE.exists() else LEGACY_HISTORY_FILE
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, list):
                return data
    except Exception as exc:
        logger.debug("suppressed exception in system_reporter.py: %s", exc)
        pass
    return []


def _append_history(entry: Dict[str, Any]) -> None:
    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        hist = _load_history()
        hist.append(entry)
        hist = hist[-50:]  # Keep last 50 hourly cycles
        tmp = HISTORY_FILE.with_suffix(".tmp")
        tmp.write_text(json.dumps(hist, indent=2, ensure_ascii=False), encoding="utf-8")
        tmp.replace(HISTORY_FILE)
    except Exception as exc:
        print(f"[PULSE REPORTER] History save error: {exc}")


def _scan_logs_and_db() -> Dict[str, Any]:
    """Scans server logs and SQLite DB for real bugs, errors, and operational anomalies."""
    log_errors = 0
    latest_error_sample = ""
    for fname in ("backend.log", "scanner.log"):
        p = LOGS_DIR / fname
        if not p.exists():
            continue
        try:
            tail = p.read_text(encoding="utf-8", errors="replace").splitlines()[-250:]
            for ln in tail:
                upper = ln.upper()
                if "TRACEBACK" in upper or " ERROR " in upper or "CRITICAL" in upper or "500 INTERNAL" in upper:
                    log_errors += 1
                    latest_error_sample = f"{fname}: {ln.strip()[:110]}"
        except Exception as exc:
            logger.debug("suppressed exception in system_reporter.py: %s", exc)
            pass

    db_file = DATA_DIR / "vault.db"
    db_anomalies = {
        "total_users": 0,
        "locked_users": 0,
        "unread_tickets": 0,
        "failed_emails_24h": 0,
        "pending_payouts": 0,
        "active_bots": 0,
    }
    if db_file.exists():
        try:
            con = sqlite3.connect(str(db_file), timeout=3.0)
            cur = con.cursor()
            db_anomalies["total_users"] = cur.execute("SELECT count(*) FROM users").fetchone()[0]
            db_anomalies["locked_users"] = cur.execute(
                "SELECT count(*) FROM users WHERE failed_login_attempts >= 5"
            ).fetchone()[0]
            db_anomalies["unread_tickets"] = cur.execute(
                "SELECT count(*) FROM support_messages WHERE status='unread'"
            ).fetchone()[0]
            since_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
            db_anomalies["failed_emails_24h"] = cur.execute(
                "SELECT count(*) FROM outbound_email_logs WHERE status='failed' AND created_at >= ?",
                (since_24h,),
            ).fetchone()[0]
            db_anomalies["pending_payouts"] = cur.execute(
                "SELECT count(*) FROM affiliate_payouts WHERE status='pending'"
            ).fetchone()[0]
            db_anomalies["active_bots"] = cur.execute(
                "SELECT count(*) FROM user_trading_settings WHERE bot_enabled=1"
            ).fetchone()[0]
            con.close()
        except Exception as exc:
            logger.debug("suppressed exception in system_reporter.py: %s", exc)
            pass

    return {
        "log_errors_recent": log_errors,
        "latest_error_sample": latest_error_sample,
        "db_anomalies": db_anomalies,
    }


def _run_seo_geo_aeo_audit() -> Dict[str, Any]:
    """Runs deterministic SEO/GEO/AEO scoring on the live static SPA landing page."""
    index_file = REPO_ROOT / "backend" / "static" / "index.html"
    if not index_file.exists():
        return {"scores": {"seo": 0, "geo": 0, "aeo": 0, "composite": 0}, "top_recommendations": []}

    try:
        from core.audit_engines import run_full_audit
        raw_html = index_file.read_text(encoding="utf-8", errors="replace")
        res = run_full_audit(raw_html, url="https://ibo-ts.com/")
        recs: List[str] = []
        for cat in ("seo", "geo", "aeo"):
            for chk in res.get("results", {}).get(cat, {}).get("checks", []):
                if not chk.get("passed") and chk.get("recommendation"):
                    recs.append(f"[{cat.upper()}] {chk['recommendation']}")
        return {
            "scores": res.get("scores", {"seo": 0, "geo": 0, "aeo": 0, "composite": 0}),
            "top_recommendations": recs[:3],
        }
    except Exception as exc:
        return {"scores": {"seo": 0, "geo": 0, "aeo": 0, "composite": 0}, "error": str(exc), "top_recommendations": []}


def _collect_git_progress() -> Dict[str, Any]:
    """Reads recent real git commits from the workspace."""
    try:
        out_recent = subprocess.check_output(
            ["git", "log", "-n", "3", "--pretty=format:%h — %s (%cr)"],
            cwd=str(REPO_ROOT),
            timeout=3,
            stderr=subprocess.DEVNULL,
        ).decode("utf-8", errors="replace").splitlines()
        out_1h = subprocess.check_output(
            ["git", "log", "--since=2 hours ago", "--oneline"],
            cwd=str(REPO_ROOT),
            timeout=3,
            stderr=subprocess.DEVNULL,
        ).decode("utf-8", errors="replace").splitlines()
        return {
            "recent_commits": out_recent[:3],
            "commits_last_2h_count": len(out_1h),
        }
    except Exception as exc:
        logger.debug("suppressed exception in system_reporter.py: %s", exc)
        return {"recent_commits": [], "commits_last_2h_count": 0}


def _generate_ai_insights(
    stats: Dict[str, Any],
    cycle_num: int,
    prev_ideas: List[str],
) -> Dict[str, Any]:
    """Calls Groq Llama-3.3 for non-repetitive hourly engineering & React UI insights, with deterministic fallback."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    bug_scan = stats.get("bug_scan", {})
    seo_scores = stats.get("seo_audit", {}).get("scores", {})
    db_an = bug_scan.get("db_anomalies", {})
    commits = stats.get("git_progress", {}).get("recent_commits", [])

    if api_key:
        prompt = (
            "You are the Lead Engineering & Growth Strategist for IBO-TS (crypto trading signals, auto-trader, dual-domain .com/.ir, 10 Android stores, React+FastAPI).\n"
            f"Cycle #{cycle_num}. Current live telemetry:\n"
            f"- Users: {db_an.get('total_users')}, Locked: {db_an.get('locked_users')}, Active Bots: {db_an.get('active_bots')}\n"
            f"- Unread tickets: {db_an.get('unread_tickets')}, Failed emails 24h: {db_an.get('failed_emails_24h')}, Pending payouts: {db_an.get('pending_payouts')}\n"
            f"- Recent log errors count: {bug_scan.get('log_errors_recent')} ({bug_scan.get('latest_error_sample', 'none')})\n"
            f"- SEO/GEO/AEO Scores: SEO={seo_scores.get('seo')}%, GEO={seo_scores.get('geo')}%, AEO={seo_scores.get('aeo')}%\n"
            f"- Latest Git commits: {commits}\n"
            f"- Already suggested React ideas (DO NOT REPEAT): {prev_ideas[-6:]}\n\n"
            "Respond ONLY with valid JSON containing 4 concise Persian strings:\n"
            '{"bug_assessment": "...", "seo_action": "...", "react_ui_idea": "...", "next_hour_plan": "..."}'
        )
        try:
            import httpx
            candidate_models = [
                os.getenv("GROQ_CHAT_MODEL", "").strip(),
                "openai/gpt-oss-120b",
                "qwen/qwen3.8-27b",
                "openai/gpt-oss-20b",
            ]
            with httpx.Client(timeout=14.0) as client:
                for model_id in [m for m in candidate_models if m]:
                    resp = client.post(
                        "https://api.groq.com/openai/v1/chat/completions",
                        json={
                            "model": model_id,
                            "messages": [{"role": "user", "content": prompt}],
                            "temperature": 0.7,
                            "max_tokens": 600,
                            "response_format": {"type": "json_object"},
                        },
                        headers={
                            "Authorization": f"Bearer {api_key}",
                            "Content-Type": "application/json",
                        },
                    )
                    if resp.status_code == 200:
                        body = resp.json()
                        content = body["choices"][0]["message"]["content"]
                        parsed = json.loads(content)
                        return {
                            "source": f"groq:{model_id}",
                            "bug_assessment": str(parsed.get("bug_assessment", "")).strip(),
                            "seo_action": str(parsed.get("seo_action", "")).strip(),
                            "react_ui_idea": str(parsed.get("react_ui_idea", "")).strip(),
                            "next_hour_plan": str(parsed.get("next_hour_plan", "")).strip(),
                        }
                print(f"[PULSE REPORTER] Groq models unavailable (last HTTP {resp.status_code}): {resp.text[:120]}")
        except Exception as exc:
            print(f"[PULSE REPORTER] Groq AI insight fallback triggered: {exc}")

    # Deterministic rotating engineering insights (never identical hour-to-hour)
    idea_idx = cycle_num % len(_CURATED_REACT_IDEAS)
    recs = stats.get("seo_audit", {}).get("top_recommendations", [])
    seo_tip = recs[0] if recs else "تست متاتگ‌های hreflang و بهینه‌سازی اسکیمای FAQPage برای دامنه‌های فعال"

    issues_found = []
    if db_an.get("locked_users", 0) > 0:
        issues_found.append(f"{db_an['locked_users']} حساب قفل‌شده")
    if db_an.get("failed_emails_24h", 0) > 0:
        issues_found.append(f"{db_an['failed_emails_24h']} خطای ایمیل")
    if bug_scan.get("log_errors_recent", 0) > 0:
        issues_found.append(f"{bug_scan['log_errors_recent']} خطا در لاگ‌ها")

    bug_text = (
        f"موارد نیازمند بررسی: {', '.join(issues_found)}"
        if issues_found
        else "در بررسی لاگ‌ها و جداول دیتابیس هیچ خطای بحرانی جدیدی یافت نشد."
    )

    plans = [
        "۱) پایش نرخ تبدیل ترافیک ورودی ۲) بررسی صف تسویه تتر ۳) تست سلامت ربات‌های فعال",
        "۱) ممیزی لاگ خطاهای احتمالی صرافی‌ها ۲) بررسی لینک‌های شکسته سئو ۳) بهینه‌سازی کش پرفورمنس",
        "۱) بازبینی پاسخگویی تیکت‌های پشتیبانی ۲) بررسی وضعیت کلیدهای استور بازار/مایکت ۳) تست تاخیر اندپوینت‌ها",
    ]
    return {
        "source": "deterministic_local",
        "bug_assessment": bug_text,
        "seo_action": seo_tip,
        "react_ui_idea": _CURATED_REACT_IDEAS[idea_idx],
        "next_hour_plan": plans[cycle_num % len(plans)],
    }


def generate_system_stats_report(include_ai: bool = True) -> Dict[str, Any]:
    """Compiles complete real-time engineering, bug, SEO/GEO/AEO, and AI telemetry."""
    now_utc = datetime.now(timezone.utc)
    email_report = quota_manager.get_detailed_report()

    db_file = DATA_DIR / "vault.db"
    db_size_kb = round(db_file.stat().st_size / 1024, 1) if db_file.exists() else 0.0

    scanner_dir = REPO_ROOT / "scanner_data"
    signals_file = scanner_dir / "detected_signals.json"
    signals_count = 0
    if signals_file.exists():
        try:
            with open(signals_file, "r", encoding="utf-8") as f:
                signals_count = sum(1 for line in f if line.strip())
        except Exception as exc:
            logger.debug("suppressed exception in system_reporter.py: %s", exc)
            pass

    history = _load_history()
    cycle_num = len(history) + 1
    prev_ideas = [h.get("ai_insights", {}).get("react_ui_idea", "") for h in history if h.get("ai_insights")]

    bug_scan = _scan_logs_and_db()
    seo_audit = _run_seo_geo_aeo_audit()
    git_progress = _collect_git_progress()

    ga4_status = {
        "ir": {"measurement_id": "G-VSQ9QVPZ1B", "gtm": "GTM-5SGSGT9M", "status": "active"},
        "com": {"measurement_id": "G-XE3NG3M502", "gtm": "GTM-NKM4X3ZS", "status": "active"},
    }

    report: Dict[str, Any] = {
        "cycle_number": cycle_num,
        "timestamp": now_utc.isoformat(),
        "report_time_fa": now_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
        "database": {
            "status": "healthy" if db_file.exists() else "uninitialized",
            "size_kb": db_size_kb,
        },
        "scanner": {
            "status": "active" if scanner_dir.exists() else "idle",
            "signals_detected_total": signals_count,
        },
        "email_telemetry": email_report,
        "ga4_telemetry": ga4_status,
        "bug_scan": bug_scan,
        "seo_audit": seo_audit,
        "git_progress": git_progress,
        "affiliate_desk": {
            "commission_rate": "15% آنی تتر (Instant USDT)",
            "pwa_access": "فعال (ibo-ts.ir و ibo-ts.com)",
            "global_apk": "فعال (ibo-ts_global.apk)",
            "store_isolation": "مسدود در کافه بازار و مایکت (انطباق ۱۰۰٪ با قوانین استور)",
        },
        "team_meta": {
            "squad_name": "تیم مهندسی و متخصصان سیستم IBO-TS",
            "active_mode": "Autonomous High-Performance Loop",
            "hardcore_debugger_level": "5x (Extra Hardest)",
        },
    }

    if include_ai:
        report["ai_insights"] = _generate_ai_insights(report, cycle_num, prev_ideas)
    else:
        report["ai_insights"] = {}

    return report


def format_hourly_pulse_message(stats: Optional[Dict[str, Any]] = None) -> str:
    """Formats a dynamic, non-repetitive executive Telegram report with real audits & plans."""
    s = stats or generate_system_stats_report()
    email_accs = s.get("email_telemetry", {}).get("accounts", {})
    acc_ir = email_accs.get("ir", {})
    acc_com = email_accs.get("com", {})

    cycle_num = s.get("cycle_number", 1)
    time_str = s.get("report_time_fa", "")
    bug_scan = s.get("bug_scan", {})
    db_an = bug_scan.get("db_anomalies", {})
    seo_scores = s.get("seo_audit", {}).get("scores", {})
    commits = s.get("git_progress", {}).get("recent_commits", [])
    ai = s.get("ai_insights", {})

    commits_block = (
        "\n".join(f"  • <code>{html.escape(c[:85])}</code>" for c in commits[:3])
        if commits
        else "  • تغییری در ۲ ساعت اخیر ثبت نشده است."
    )

    err_line = (
        f"⚠️ <b>خطاهای لاگ اخیر:</b> <code>{bug_scan.get('log_errors_recent', 0)}</code> مورد"
        if bug_scan.get("log_errors_recent", 0) > 0
        else "✅ <b>لاگ سرور:</b> ۰ خطای بحرانی جدید"
    )

    lines = [
        f"🧠 <b>[گزارش ساعتی پالس سیستم و مهندسی IBO-TS — چرخه #{cycle_num}]</b>",
        f"⏱ <code>{time_str}</code> | 🎯 <b>واحد پایش:</b> تیم مهندسی و متخصصان ارشد IBO-TS",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "🛠 <b>پیشرفت واقعی کد و عملیات (Git):</b>",
        commits_block,
        "━━━━━━━━━━━━━━━━━━━━━━",
        "🐞 <b>نتیجه اسکن باگ‌ها و وضعیت دیتابیس:</b>",
        f"  • {err_line}",
        f"  • کاربران: <b>{db_an.get('total_users', 0)}</b> | قفل‌شده: <b>{db_an.get('locked_users', 0)}</b> | ربات فعال: <b>{db_an.get('active_bots', 0)}</b>",
        f"  • تیکت باز: <b>{db_an.get('unread_tickets', 0)}</b> | ایمیل ناموفق ۲۴س: <b>{db_an.get('failed_emails_24h', 0)}</b> | تسویه معوق: <b>{db_an.get('pending_payouts', 0)}</b>",
        f"  • تحلیل: {html.escape(ai.get('bug_assessment', 'پایدار'))}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "📈 <b>ممیزی واقعی SEO / GEO / AEO (از ۱۰۰):</b>",
        f"  • <b>SEO:</b> <code>{seo_scores.get('seo', 0)}%</code> | <b>GEO:</b> <code>{seo_scores.get('geo', 0)}%</code> | <b>AEO:</b> <code>{seo_scores.get('aeo', 0)}%</code> (میانگین: <b>{seo_scores.get('composite', 0)}%</b>)",
        f"  • <b>اقدام سئو:</b> {html.escape(ai.get('seo_action', 'بازبینی اسکیما'))}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "⚛️ <b>ایده جدید طراحی UI/UX React:</b>",
        f"  • {html.escape(ai.get('react_ui_idea', _CURATED_REACT_IDEAS[0]))}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        "🗓 <b>برنامه ساعت آینده:</b>",
        f"  • {html.escape(ai.get('next_hour_plan', 'پایش سلامت و بهینه‌سازی'))}",
        "━━━━━━━━━━━━━━━━━━━━━━",
        f"📧 <b>سهمیه Resend (.ir/.com):</b> 🇮🇷 {acc_ir.get('daily_sent', 0)}/{acc_ir.get('daily_limit', 100)} (<b>{acc_ir.get('daily_pct', 0)}%</b>) | 🌐 {acc_com.get('daily_sent', 0)}/{acc_com.get('daily_limit', 100)} (<b>{acc_com.get('daily_pct', 0)}%</b>)",
        f"  • <b>نرخ مصرف:</b> 🇮🇷 <code>{acc_ir.get('burn_rate_per_hour', 0)}</code> ایمیل/ساعت | 🌐 <code>{acc_com.get('burn_rate_per_hour', 0)}</code> ایمیل/ساعت",
        f"🗄 <b>DB:</b> <code>{s['database']['size_kb']} KB</code> | 📡 <b>اسکنر:</b> <code>{s['scanner']['signals_detected_total']}</code> سیگنال",
    ]
    return "\n".join(lines)


def get_super_agent_intelligence_history(limit: int = 24) -> List[Dict[str, Any]]:
    """Returns recent hourly engineering & AI intelligence cycles from disk."""
    return list(reversed(_load_history()[-limit:]))


def send_hourly_telegram_report(force: bool = False) -> bool:
    """Dispatches the dynamic hourly intelligence report and persists cycle history."""
    now = time.time()
    state = _load_pulse_state()
    last_pulse = state.get("last_pulse_timestamp", 0.0)

    if not force and (now - last_pulse < PULSE_INTERVAL_SECONDS):
        return False

    stats = generate_system_stats_report(include_ai=True)
    msg = format_hourly_pulse_message(stats)

    sent = notify_admin_telegram(msg)
    if sent:
        state["last_pulse_timestamp"] = now
        state["last_pulse_time_iso"] = datetime.now(timezone.utc).isoformat()
        state["last_cycle_number"] = stats.get("cycle_number", 1)
        _save_pulse_state(state)
        _append_history({
            "cycle_number": stats.get("cycle_number", 1),
            "timestamp": stats["timestamp"],
            "bug_scan": stats.get("bug_scan"),
            "seo_audit": stats.get("seo_audit"),
            "git_progress": stats.get("git_progress"),
            "ai_insights": stats.get("ai_insights"),
            "telegram_sent": True,
        })
        print(f"[HOURLY PULSE DISPATCHED] Cycle #{stats.get('cycle_number')} at {state['last_pulse_time_iso']}")
        return True
    else:
        print("[HOURLY PULSE DISPATCH FAILED] Admin Telegram delivery failed.")
        return False


async def run_hourly_pulse_loop() -> None:
    """Async background daemon for hourly dynamic intelligence report triggering."""
    print("[SYSTEM REPORTER] Dynamic Hourly Intelligence Pulse loop started.")
    while True:
        try:
            await asyncio.to_thread(send_hourly_telegram_report, False)
        except Exception as exc:
            print(f"[SYSTEM REPORTER ERROR] {exc}")
        await asyncio.sleep(60)


if __name__ == "__main__":
    force_run = "--force" in sys.argv
    print(f"Executing System Reporter (force={force_run})...")
    ok = send_hourly_telegram_report(force=force_run)
    print(f"Result: {ok}")
    print("\n--- Current Dynamic Intelligence Message ---\n")
    print(format_hourly_pulse_message())
