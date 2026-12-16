from __future__ import annotations

"""IBO-TS Unified Super-Agent System (manager-approved, auto-rerun).

Replaces legacy Hermes/generic pulse reporting with a squad-based control system.
Safety invariants:
- No secrets in logs/messages.
- No fake external actions; Telegram send is attempted only when configured.
- Every loop auto-reruns on exception (never dies).
- Destructive/production actions require explicit operator config flags.
"""

import asyncio
import html
import json
import logging
import os
import sqlite3
import subprocess
import time
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from core.email_quota_manager import quota_manager
from core.email_service import notify_admin_telegram

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
LOGS_DIR = REPO_ROOT / "logs"
STATE_FILE = DATA_DIR / "super_agent_state.json"
ROADMAP_SENT_FILE = DATA_DIR / "super_agent_roadmap_sent.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

INTERVAL_DEBUG_SEC = int(os.getenv("SA_DEBUG_INTERVAL_SEC", "3600"))
INTERVAL_SECURITY_SEC = int(os.getenv("SA_SECURITY_INTERVAL_SEC", "3600"))
INTERVAL_ANALYTICS_SEC = int(os.getenv("SA_ANALYTICS_INTERVAL_SEC", "3600"))
INTERVAL_UI_SEC = int(os.getenv("SA_UI_INTERVAL_SEC", "7200"))
INTERVAL_AFFILIATE_SEC = int(os.getenv("SA_AFFILIATE_INTERVAL_SEC", "3600"))
INTERVAL_PLANNER_SEC = int(os.getenv("SA_PLANNER_INTERVAL_SEC", "3600"))


@dataclass
class SquadSpec:
    key: str
    name: str
    role: str
    owner: str
    interval_sec: int
    permissions: List[str]
    rules: List[str]
    status: str = "active"


SQUADS: List[SquadSpec] = [
    SquadSpec(
        key="manager_main",
        name="Manager-Main",
        role="Orchestrator/approver; prioritizes P0/P1, merges squad reports, enforces no-fake-action policy.",
        owner="system",
        interval_sec=INTERVAL_PLANNER_SEC,
        permissions=["read_code", "read_logs", "read_db_metadata", "queue_telegram", "create_internal_tasks"],
        rules=["No secrets in output", "No fake external actions", "Evidence required before claiming fix/deploy/send"],
    ),
    SquadSpec(
        key="debug_loop_1h",
        name="Debug-Loop-1H",
        role="Hourly health/log/API/db anomaly scan and regression detection.",
        owner="manager_main",
        interval_sec=INTERVAL_DEBUG_SEC,
        permissions=["read_logs", "read_db", "http_healthcheck"],
        rules=["Read-only diagnostics", "P0 first", "Auto-rerun on failure"],
    ),
    SquadSpec(
        key="security_squad",
        name="Security-Squad",
        role="Scans auth/config/exposure risks and prepares/fixes safe code-level issues.",
        owner="manager_main",
        interval_sec=INTERVAL_SECURITY_SEC,
        permissions=["read_code", "read_routes", "static_scan"],
        rules=["No secret exfiltration", "No destructive prod changes without flag", "Report evidence"],
    ),
    SquadSpec(
        key="analytics_growth",
        name="Analytics-Growth",
        role="Collects real visits/signups/subscriptions/customers/revenue signals from DB and configured analytics sources.",
        owner="manager_main",
        interval_sec=INTERVAL_ANALYTICS_SEC,
        permissions=["read_db", "read_analytics_configs"],
        rules=["No fabricated metrics", "Mark missing connectors clearly"],
    ),
    SquadSpec(
        key="ui_super_squads",
        name="UI-Super-Squads",
        role="Per-section UI audit/fix loop (Dashboard/Signals/Pricing/Performance/Affiliate/Settings/Admin/Auth).",
        owner="manager_main",
        interval_sec=INTERVAL_UI_SEC,
        permissions=["read_frontend", "edit_frontend", "run_build"],
        rules=["Preserve behavior", "Build must pass before claim", "Mobile/RTL/LTR checks"],
    ),
    SquadSpec(
        key="affiliate_super",
        name="Affiliate-Super",
        role="Monitors referrals/commissions/payouts/anti-fraud and manager reporting.",
        owner="manager_main",
        interval_sec=INTERVAL_AFFILIATE_SEC,
        permissions=["read_db", "read_affiliate_routes", "queue_report"],
        rules=["No payout execution without configured keys+approval policy", "Audit every action"],
    ),
    SquadSpec(
        key="telegram_control",
        name="Telegram-Control",
        role="Approval queue, kill-switch aware dispatch, roadmap/task reporting.",
        owner="manager_main",
        interval_sec=INTERVAL_PLANNER_SEC,
        permissions=["send_telegram_if_configured", "read_control_plane_state"],
        rules=["Respect kill-switch", "No fake sent status", "Redact secrets"],
    ),
]


def _load_state() -> Dict[str, Any]:
    try:
        if STATE_FILE.exists():
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"cycles": {}, "last_roadmap_sent_at": None}


def _save_state(state: Dict[str, Any]) -> None:
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def _safe_count(cur: sqlite3.Cursor, sql: str, params: tuple = ()) -> int:
    try:
        return int(cur.execute(sql, params).fetchone()[0] or 0)
    except Exception:
        return 0


def collect_db_metrics() -> Dict[str, Any]:
    db = DATA_DIR / "vault.db"
    out: Dict[str, Any] = {"db_exists": db.exists(), "db_size_kb": round(db.stat().st_size / 1024, 1) if db.exists() else 0}
    if not db.exists():
        return out
    con = sqlite3.connect(str(db), timeout=3.0)
    cur = con.cursor()
    since_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%d %H:%M:%S")
    out.update({
        "users_total": _safe_count(cur, "SELECT count(*) FROM users"),
        "users_new_24h": _safe_count(cur, "SELECT count(*) FROM users WHERE created_at >= ?", (since_24h,)),
        "users_locked": _safe_count(cur, "SELECT count(*) FROM users WHERE failed_login_attempts >= 5"),
        "subs_active": _safe_count(cur, "SELECT count(*) FROM subscriptions WHERE payment_status='active'"),
        "subs_pending": _safe_count(cur, "SELECT count(*) FROM subscriptions WHERE payment_status='pending'"),
        "tickets_unread": _safe_count(cur, "SELECT count(*) FROM support_messages WHERE status='unread'"),
        "affiliate_referrals": _safe_count(cur, "SELECT count(*) FROM affiliate_referrals"),
        "affiliate_pending_payouts": _safe_count(cur, "SELECT count(*) FROM affiliate_payouts WHERE status='pending'"),
        "emails_failed_24h": _safe_count(cur, "SELECT count(*) FROM outbound_email_logs WHERE status='failed' AND created_at >= ?", (since_24h,)),
        "active_bots": _safe_count(cur, "SELECT count(*) FROM user_trading_settings WHERE bot_enabled=1"),
    })
    con.close()
    return out


def collect_log_metrics() -> Dict[str, Any]:
    errors = 0
    sample = ""
    for name in ("backend.log", "scanner.log"):
        p = LOGS_DIR / name
        if not p.exists():
            continue
        try:
            for ln in p.read_text(errors="replace").splitlines()[-300:]:
                u = ln.upper()
                if "TRACEBACK" in u or " ERROR " in u or "CRITICAL" in u or "500 INTERNAL" in u:
                    errors += 1
                    sample = f"{name}: {ln.strip()[:140]}"
        except Exception:
            pass
    return {"log_errors_recent": errors, "latest_error_sample": sample}


def collect_security_findings() -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    # lightweight static checks (no exploitation)
    try:
        auth = (REPO_ROOT / "backend/api/routes/auth_routes.py").read_text(errors="replace")
        if "ALLOW_DEMO_LOGIN" in auth:
            findings.append({"severity": "P2", "item": "Demo-login code path exists; ensure disabled in production env."})
    except Exception:
        pass
    try:
        cm = (REPO_ROOT / "backend/api/routes/admin_cms_routes.py").read_text(errors="replace")
        if "ADMIN_CMS_PASSWORD" in cm and "hmac.compare_digest" in cm:
            findings.append({"severity": "INFO", "item": "CMS admin auth uses env vars + constant-time compare (good baseline)."})
    except Exception:
        pass
    # missing external connectors
    for k in ["CLOUDFLARE_API_TOKEN", "GOOGLE_ANALYTICS_REFRESH_TOKEN"]:
        if not os.getenv(k):
            findings.append({"severity": "P1", "item": f"Connector missing: {k} (analytics/security visibility incomplete)."})
    return findings[:8]


def collect_ui_todo_snapshot() -> Dict[str, Any]:
    todo = REPO_ROOT / "auto_set_full/TODO.md"
    text = todo.read_text(errors="replace") if todo.exists() else ""
    return {
        "open_items": text.count("- [ ]"),
        "in_progress_items": text.count("- [~]"),
        "done_items": text.count("- [x]"),
        "source": "auto_set_full/TODO.md",
    }


def build_roadmap_message() -> str:
    lines = [
        "🧭 <b>IBO-TS | Super-Agent Roadmap (Active)</b>",
        "مدیر اصلی: <b>Manager-Main</b> (تایید چرخه/اولویت/گزارش)",
        "",
    ]
    for s in SQUADS:
        lines.append(f"• <b>{html.escape(s.name)}</b> — {html.escape(s.role)}")
        lines.append(f"  ⏱ هر {max(1, s.interval_sec//60)} دقیقه | دسترسی: {', '.join(s.permissions[:3])}{'...' if len(s.permissions)>3 else ''}")
    lines += [
        "",
        "<b>قوانین:</b> بدون افشای سکرت؛ بدون ادعای ارسال/دیپلوی جعلی؛ auto-rerun در خطا؛ P0 اول.",
        "<b>اتصال‌های لازم (مالک):</b> TELEGRAM_BOT_TOKEN/CHAT_ID، Google OAuth redirect، GA4/GSC، Cloudflare token.",
        "<i>این پیام فقط در صورت ارسال موفق تلگرام واقعی معتبر است.</i>",
    ]
    return "\n".join(lines)


def build_hourly_report(state: Dict[str, Any]) -> str:
    dbm = collect_db_metrics()
    logs = collect_log_metrics()
    sec = collect_security_findings()
    ui = collect_ui_todo_snapshot()
    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    p0 = [f["item"] for f in sec if f["severity"] in ("P0", "P1")][:3]
    return "\n".join([
        "🤖 <b>IBO-TS Super-Agent Hourly Report</b>",
        f"⏱ <code>{now}</code>",
        f"👥 کاربران: <b>{dbm.get('users_total',0)}</b> (جدید ۲۴ساعت: {dbm.get('users_new_24h',0)}) | اشتراک فعال: <b>{dbm.get('subs_active',0)}</b> | در انتظار: {dbm.get('subs_pending',0)}",
        f"🎫 تیکت خوانده‌نشده: {dbm.get('tickets_unread',0)} | ربات فعال: {dbm.get('active_bots',0)} | قفل‌شده: {dbm.get('users_locked',0)}",
        f"🤝 Affiliate: ارجاع {dbm.get('affiliate_referrals',0)} | payout معلق {dbm.get('affiliate_pending_payouts',0)}",
        f"🪵 لاگ خطا اخیر: {logs.get('log_errors_recent',0)}",
        f"🛡 امنیت/کانکتور P1: {html.escape(' | '.join(p0)) if p0 else 'مورد P1 جدید شناسایی نشد'}",
        f"🎨 UI TODO: باز {ui.get('open_items',0)} | درحال {ui.get('in_progress_items',0)} | انجام {ui.get('done_items',0)}",
        "<i>ارسال فقط در صورت پیکربندی توکن تلگرام و موفقیت واقعی.</i>",
    ])


async def _maybe_send_telegram(text: str) -> bool:
    # safe: notify_admin_telegram returns False when not configured
    return await asyncio.to_thread(notify_admin_telegram, text)


async def run_super_agent_system() -> None:
    """Main never-die supervisor loop for all squads."""
    logger.info("[SUPER-AGENT] system started")
    state = _load_state()
    state.setdefault("cycles", {})
    # initial roadmap attempt (real send only if configured)
    try:
        sent = await _maybe_send_telegram(build_roadmap_message())
        state["last_roadmap_sent_at"] = datetime.now(timezone.utc).isoformat()
        state["last_roadmap_sent_ok"] = bool(sent)
        _save_state(state)
    except Exception as e:
        logger.warning("[SUPER-AGENT] roadmap send failed: %s", e)

    while True:
        try:
            # debug/security/analytics/affiliate/ui snapshots each cycle; planner sends hourly report
            now = time.time()
            cycles = state.setdefault("cycles", {})
            # hourly planner/report
            last_report = float(cycles.get("planner_last", 0))
            if now - last_report >= INTERVAL_PLANNER_SEC:
                report = build_hourly_report(state)
                ok = await _maybe_send_telegram(report)
                cycles["planner_last"] = now
                cycles["planner_last_ok"] = bool(ok)
                cycles["planner_last_iso"] = datetime.now(timezone.utc).isoformat()
                # also persist findings snapshot
                state["last_db_metrics"] = collect_db_metrics()
                state["last_log_metrics"] = collect_log_metrics()
                state["last_security_findings"] = collect_security_findings()
                state["last_ui_snapshot"] = collect_ui_todo_snapshot()
                _save_state(state)
            # lightweight heartbeat update
            state["last_heartbeat_iso"] = datetime.now(timezone.utc).isoformat()
            _save_state(state)
        except Exception as e:
            logger.warning("[SUPER-AGENT] loop error (auto-rerun): %s", e)
        await asyncio.sleep(60)

# ---- Snapshot/history API used by admin routes ----

def get_super_agent_snapshot() -> Dict[str, Any]:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "squads": [asdict(s) for s in SQUADS],
        "db": collect_db_metrics(),
        "logs": collect_log_metrics(),
        "security": collect_security_findings(),
        "ui_todo": collect_ui_todo_snapshot(),
        "roadmap": build_roadmap_message(),
    }


def get_super_agent_history(limit: int = 24) -> List[Dict[str, Any]]:
    state = _load_state()
    hist = state.get("history", [])
    if isinstance(hist, list):
        return hist[-limit:]
    return []


async def run_super_agent_report_now(force: bool = True) -> Dict[str, Any]:
    state = _load_state()
    snap = get_super_agent_snapshot()
    report = build_hourly_report(state)
    sent = await _maybe_send_telegram(report)
    entry = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "telegram_sent": bool(sent),
        "snapshot": snap,
        "report_preview": report[:500],
    }
    hist = state.setdefault("history", [])
    if isinstance(hist, list):
        hist.append(entry)
        state["history"] = hist[-200:]
    _save_state(state)
    return {"telegram_sent": bool(sent), "snapshot": snap}
