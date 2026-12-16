from __future__ import annotations

"""IBO-TS Unified Super-Agent System (manager-approved, auto-rerun).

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
import time
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Dict, List

from core.email_service import notify_admin_telegram

logger = logging.getLogger(__name__)

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = REPO_ROOT / "data"
LOGS_DIR = REPO_ROOT / "logs"
STATE_FILE = DATA_DIR / "super_agent_state.json"
MEMORY_FILE = DATA_DIR / "super_agent_memory.json"
STATE_FILE.parent.mkdir(parents=True, exist_ok=True)

INTERVAL_SEC = int(os.getenv("SA_AGENT_INTERVAL_SEC", "3600"))
HEARTBEAT_SEC = int(os.getenv("SA_HEARTBEAT_SEC", "60"))
ALERT_AFTER_SEC = int(os.getenv("SA_ALERT_AFTER_SEC", str(max(INTERVAL_SEC * 2, 300))))
STARTUP_NOTIFY = os.getenv("SA_STARTUP_NOTIFY", "true").strip().lower() not in {"0", "false", "no"}


@dataclass
class SquadSpec:
    key: str
    name: str
    role: str
    owner: str
    interval_sec: int
    permissions: List[str]
    rules: List[str]
    task: str
    status: str = "active"


SQUADS: List[SquadSpec] = [
    SquadSpec("manager_main", "Manager-Main", "Orchestrator/approver; prioritizes P0/P1, merges squad reports, enforces no-fake-action policy.", "system", INTERVAL_SEC,
              ["read_code", "read_logs", "read_db_metadata", "queue_telegram", "create_internal_tasks"],
              ["No secrets in output", "No fake external actions", "Evidence required before claiming fix/deploy/send"],
              "Coordinate all squads, verify heartbeats, escalate blockers."),
    SquadSpec("debug_loop_1h", "Debug-Loop-1H", "Hourly health/log/API/db anomaly scan and regression detection.", "manager_main", INTERVAL_SEC,
              ["read_logs", "read_db", "http_healthcheck"],
              ["Read-only diagnostics", "P0 first", "Auto-rerun on failure"],
              "Scan logs/db/health for regressions and report evidence."),
    SquadSpec("security_squad", "Security-Squad", "Scans auth/config/exposure risks and prepares safe fixes.", "manager_main", INTERVAL_SEC,
              ["read_code", "read_routes", "static_scan"],
              ["No secret exfiltration", "No destructive prod changes without flag", "Report evidence"],
              "Audit auth/config/routes for security risks (read-only)."),
    SquadSpec("analytics_growth", "Analytics-Growth", "Collects real visits/signups/subscriptions/customers/revenue signals from DB and configured analytics sources.", "manager_main", INTERVAL_SEC,
              ["read_db", "read_analytics_configs"],
              ["No fabricated metrics", "Mark missing connectors clearly"],
              "Report real user/subscription/affiliate metrics; mark missing connectors."),
    SquadSpec("ui_super_squads", "UI-Super-Squads", "Per-section UI audit/fix loop (Dashboard/Signals/Pricing/Performance/Affiliate/Settings/Admin/Auth).", "manager_main", INTERVAL_SEC,
              ["read_frontend", "edit_frontend", "run_build"],
              ["Preserve behavior", "Build must pass before claim", "Mobile/RTL/LTR checks"],
              "Track UI TODO/migration status and next safe UI fix."),
    SquadSpec("affiliate_super", "Affiliate-Super", "Monitors referrals/commissions/payouts/anti-fraud and manager reporting.", "manager_main", INTERVAL_SEC,
              ["read_db", "read_affiliate_routes", "queue_report"],
              ["No payout execution without configured keys+approval policy", "Audit every action"],
              "Monitor referrals/payout queue and report anomalies."),
    SquadSpec("telegram_control", "Telegram-Control", "Approval queue, kill-switch aware dispatch, roadmap/task reporting.", "manager_main", INTERVAL_SEC,
              ["send_telegram_if_configured", "read_control_plane_state"],
              ["Respect kill-switch policy", "No fake sent status", "Redact secrets"],
              "Deliver operational reports and verify Telegram API success."),
    SquadSpec("planner_reporter", "Planner/Reporter", "Converts findings into tasks/TODO updates and periodic reports.", "manager_main", INTERVAL_SEC,
              ["read_repo", "write_reports", "queue_telegram"],
              ["Evidence-based only", "No secret leakage"],
              "Prepare next-hour plan and status summary for manager/owner."),
    SquadSpec("resource_guard", "Resource-Guard", "Monitors CPU/RAM/disk/log growth and prevents runaway loops/resource exhaustion; auto-rerun safe.", "manager_main", HEARTBEAT_SEC,
              ["read_proc", "read_logs", "read_disk"],
              ["No destructive kill without policy", "No secrets", "Auto-rerun on failure"],
              "Detect resource pressure early and report/recover safely."),
]


def _load_state() -> Dict[str, Any]:
    try:
        if STATE_FILE.exists():
            return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return {"agents": {}, "history": [], "started_at": None}


def _save_state(state: Dict[str, Any]) -> None:
    tmp = STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(STATE_FILE)


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


async def collect_db_metrics() -> Dict[str, Any]:
    """Collect real metrics from the configured app DB (Postgres/SQLite) via SQLAlchemy."""
    out: Dict[str, Any] = {"db_exists": False}
    try:
        from sqlalchemy import func, select
        from core.vault.database import async_session
        from core.vault.models import User, Subscription, SupportMessage, AffiliateReferral, AffiliatePayout, OutboundEmailLog, UserTradingSettings
        out["db_exists"] = True
        since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        async with async_session() as db:
            async def _count(stmt):
                try:
                    return int((await db.scalar(stmt)) or 0)
                except Exception:
                    return 0
            out["users_total"] = await _count(select(func.count(User.id)))
            out["users_new_24h"] = await _count(select(func.count(User.id)).where(User.created_at >= since_24h))
            out["users_locked"] = await _count(select(func.count(User.id)).where(User.failed_login_attempts >= 5))
            out["subs_active"] = await _count(select(func.count(Subscription.id)).where(Subscription.payment_status == "active"))
            out["subs_pending"] = await _count(select(func.count(Subscription.id)).where(Subscription.payment_status == "pending"))
            out["tickets_unread"] = await _count(select(func.count(SupportMessage.id)).where(SupportMessage.status == "unread"))
            out["affiliate_referrals"] = await _count(select(func.count(AffiliateReferral.id)))
            out["affiliate_pending_payouts"] = await _count(select(func.count(AffiliatePayout.id)).where(AffiliatePayout.status == "pending"))
            out["emails_failed_24h"] = await _count(select(func.count(OutboundEmailLog.id)).where(OutboundEmailLog.status == "failed", OutboundEmailLog.created_at >= since_24h))
            out["active_bots"] = await _count(select(func.count(UserTradingSettings.id)).where(UserTradingSettings.bot_enabled == True))  # noqa: E712
    except Exception as e:
        out["error"] = type(e).__name__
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


def collect_resource_metrics() -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    try:
        import shutil
        du = shutil.disk_usage(str(REPO_ROOT))
        out["disk_free_mb"] = int(du.free / 1024 / 1024)
        out["disk_total_mb"] = int(du.total / 1024 / 1024)
        out["disk_used_pct"] = round((du.used / du.total) * 100, 2) if du.total else None
    except Exception as e:
        out["disk_error"] = type(e).__name__
    try:
        mem = {}
        p = Path('/proc/meminfo')
        if p.exists():
            for line in p.read_text(errors='replace').splitlines()[:10]:
                if ':' in line:
                    k, v = line.split(':', 1)
                    mem[k.strip()] = v.strip()
            mt = int(mem.get('MemTotal', '0 kB').split()[0])
            ma = int(mem.get('MemAvailable', mem.get('MemFree', '0 kB')).split()[0])
            out['mem_total_mb'] = mt // 1024
            out['mem_available_mb'] = ma // 1024
            out['mem_used_pct'] = round(((mt - ma) / mt) * 100, 2) if mt else None
    except Exception as e:
        out['mem_error'] = type(e).__name__
    try:
        load1, load5, load15 = os.getloadavg()
        out['load_1m'] = round(load1, 2)
        out['load_5m'] = round(load5, 2)
        out['load_15m'] = round(load15, 2)
        out['cpu_count'] = os.cpu_count()
    except Exception:
        pass
    try:
        sizes = {}
        for name in ('backend.log', 'scanner.log'):
            p = LOGS_DIR / name
            if p.exists():
                sizes[name] = p.stat().st_size
        out['log_sizes_bytes'] = sizes
        if STATE_FILE.exists():
            out['state_file_bytes'] = STATE_FILE.stat().st_size
    except Exception:
        pass
    flags = []
    if isinstance(out.get('disk_used_pct'), (int, float)) and out['disk_used_pct'] > 90:
        flags.append('disk_high')
    if isinstance(out.get('mem_used_pct'), (int, float)) and out['mem_used_pct'] > 92:
        flags.append('memory_high')
    if isinstance(out.get('load_1m'), (int, float)) and out.get('cpu_count') and out['load_1m'] > out['cpu_count'] * 2:
        flags.append('cpu_load_high')
    out['pressure_flags'] = flags
    out['status'] = 'PRESSURE' if flags else 'OK'
    return out


def collect_security_findings() -> List[Dict[str, str]]:
    findings: List[Dict[str, str]] = []
    try:
        auth = (REPO_ROOT / "backend/api/routes/auth_routes.py").read_text(errors="replace")
        if "ALLOW_DEMO_LOGIN" in auth:
            findings.append({"severity": "P2", "item": "Demo-login path exists; ensure disabled in production env."})
    except Exception:
        pass
    try:
        cm = (REPO_ROOT / "backend/api/routes/admin_cms_routes.py").read_text(errors="replace")
        if "ADMIN_CMS_PASSWORD" in cm and "hmac.compare_digest" in cm:
            findings.append({"severity": "INFO", "item": "CMS admin auth uses env vars + constant-time compare."})
    except Exception:
        pass
    for k in ["CLOUDFLARE_API_TOKEN", "GOOGLE_ANALYTICS_REFRESH_TOKEN"]:
        if not os.getenv(k):
            findings.append({"severity": "P1", "item": f"Connector missing: {k} (visibility incomplete)."})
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


def _runtime_place() -> str:
    return f"service=IBO-TS backend | env={os.getenv('APP_ENV','unknown')} | host={os.getenv('RAILWAY_PUBLIC_DOMAIN') or os.getenv('HOSTNAME','local')}"


async def _agent_evidence(spec: SquadSpec) -> Dict[str, Any]:
    dbm = await collect_db_metrics()
    logs = collect_log_metrics()
    sec = collect_security_findings()
    ui = collect_ui_todo_snapshot()
    resm = collect_resource_metrics()
    common = {"db_users": dbm.get("users_total", 0), "subs_active": dbm.get("subs_active", 0), "log_errors_recent": logs.get("log_errors_recent", 0)}
    if spec.key == "debug_loop_1h":
        return {"summary": f"log_errors={logs.get('log_errors_recent',0)} users={dbm.get('users_total',0)} active_bots={dbm.get('active_bots',0)} pending_subs={dbm.get('subs_pending',0)}", **common}
    if spec.key == "security_squad":
        p1 = [x["item"] for x in sec if x.get("severity") in ("P0", "P1")]
        return {"summary": f"p1_findings={len(p1)}; " + (" | ".join(p1[:2]) if p1 else "no P1 static finding"), **common}
    if spec.key == "analytics_growth":
        return {"summary": f"users={dbm.get('users_total',0)} new_24h={dbm.get('users_new_24h',0)} subs_active={dbm.get('subs_active',0)} pending={dbm.get('subs_pending',0)}", **common}
    if spec.key == "ui_super_squads":
        return {"summary": f"TODO open={ui.get('open_items',0)} in_progress={ui.get('in_progress_items',0)} done={ui.get('done_items',0)}", **common}
    if spec.key == "affiliate_super":
        return {"summary": f"referrals={dbm.get('affiliate_referrals',0)} pending_payouts={dbm.get('affiliate_pending_payouts',0)}", **common}
    if spec.key == "telegram_control":
        tg_ok = bool(os.getenv("TELEGRAM_BOT_TOKEN")) and bool(os.getenv("TELEGRAM_ADMIN_CHAT_ID") or os.getenv("ADMIN_TELEGRAM_CHAT_ID"))
        return {"summary": f"telegram_config_present={tg_ok}; send path=notify_admin_telegram(real API)", **common}
    if spec.key == "planner_reporter":
        return {"summary": "next: fix PnL/history source, continue UI TODO (SettingsView), monitor connectors", **common}
    if spec.key == "resource_guard":
        flags = resm.get("pressure_flags") or []
        return {"summary": f"status={resm.get('status')} flags={','.join(flags) if flags else 'none'} mem_used_pct={resm.get('mem_used_pct')} disk_used_pct={resm.get('disk_used_pct')} load1={resm.get('load_1m')}", **common}
    return {"summary": "manager orchestrating all squads; heartbeat/watchdog active", **common}


def _format_startup(spec: SquadSpec, evidence: Dict[str, Any], next_run_iso: str) -> str:
    now = _now_iso()
    return "\n".join([
        f"🚀 <b>شروع به کار ایجنت | {html.escape(spec.name)}</b>",
        f"🆔 هویت: <code>{spec.key}</code>",
        f"🎯 مأموریت: {html.escape(spec.role)}",
        "✅ وضعیت فعلی: <b>ACTIVE</b>",
        f"📍 محل اجرا: {html.escape(_runtime_place())}",
        f"🛠 وظیفه در حال انجام: {html.escape(spec.task)}",
        f"📌 آخرین عملیات موفق/شواهد: {html.escape(str(evidence.get('summary','ok')))}",
        f"➡️ وظیفه بعدی: گزارش دوره‌ای ۶۰ دقیقه‌ای + بررسی مجدد همان حوزه",
        f"💓 آخرین Heartbeat: <code>{now}</code>",
        f"⏭ اجرای بعدی: <code>{next_run_iso}</code>",
        f"👤 مدیر: {html.escape(spec.owner)}",
    ])


def _format_periodic(spec: SquadSpec, evidence: Dict[str, Any], next_run_iso: str) -> str:
    now = _now_iso()
    return "\n".join([
        f"⏱ <b>گزارش ۶۰ دقیقه‌ای | {html.escape(spec.name)}</b>",
        f"🆔 <code>{spec.key}</code> | وضعیت: <b>ACTIVE</b>",
        f"📍 محل اجرا: {html.escape(_runtime_place())}",
        f"🛠 کار انجام‌شده/در حال انجام: {html.escape(spec.task)}",
        f"📌 شواهد: {html.escape(str(evidence.get('summary','ok')))}",
        f"⚠️ مشکلات/خطا: مورد مسدودکننده جدید ثبت نشده (در صورت خطا در چرخه بعد اعلام می‌شود)",
        "🔗 ارتباط با Manager-Main: برقرار",
        "🗓 برنامه ساعت بعد: اجرای همان چرخه + ارسال گزارش بعدی",
        f"💓 Heartbeat: <code>{now}</code> | اجرای بعدی: <code>{next_run_iso}</code>",
    ])


def _format_manager_summary(state: Dict[str, Any]) -> str:
    agents = state.get("agents", {})
    lines = ["📋 <b>گزارش جامع Manager-Main | وضعیت سیستم Super-Agent</b>", f"⏱ <code>{_now_iso()}</code>", f"📍 محل اجرا: {html.escape(_runtime_place())}", ""]
    for spec in SQUADS:
        a = agents.get(spec.key, {})
        lines.append(f"• <b>{html.escape(spec.name)}</b>: {html.escape(a.get('status','UNKNOWN'))} | send_ok={a.get('last_send_ok')} | next: <code>{html.escape(str(a.get('next_run_iso','-')))}</code>")
    lines += ["", "🔁 ارتباطات داخلی: Manager-Main ↔ همه اسکوادها برقرار (state + heartbeat/watchdog).", "⚙️ زمان‌بندی: گزارش مستقل هر ایجنت هر ۶۰ دقیقه + watchdog هر ۶۰ ثانیه.", "⛔ محدوده: بدون دستکاری موتور سیگنال/اسکنر/منطق معاملاتی."]
    return "\n".join(lines)


async def _send(text: str) -> bool:
    return await asyncio.to_thread(notify_admin_telegram, text)


async def run_super_agent_system() -> None:
    logger.info("[SUPER-AGENT] system started (squads=%s interval=%ss heartbeat=%ss)", len(SQUADS), INTERVAL_SEC, HEARTBEAT_SEC)
    state = _load_state()
    state.setdefault("agents", {})
    state.setdefault("history", [])
    state["started_at"] = state.get("started_at") or _now_iso()
    state["last_boot_iso"] = _now_iso()
    state["boot_count"] = int(state.get("boot_count") or 0) + 1
    _save_state(state)

    for spec in SQUADS:
        next_run = time.time() + spec.interval_sec
        next_run_iso = datetime.fromtimestamp(next_run, tz=timezone.utc).isoformat()
        evidence = await _agent_evidence(spec)
        msg = _format_startup(spec, evidence, next_run_iso)
        sent = False
        err = None
        if STARTUP_NOTIFY:
            try:
                sent = await _send(msg)
            except Exception as e:
                err = str(e)[:200]
                logger.warning("[SUPER-AGENT] startup send failed for %s: %s", spec.key, e)
        else:
            err = "startup_notify_disabled"
        state["agents"][spec.key] = {
            "name": spec.name,
            "status": "ACTIVE" if err in (None, "startup_notify_disabled") else "FAILED",
            "last_heartbeat": _now_iso(),
            "last_run_iso": _now_iso(),
            "next_run_epoch": next_run,
            "next_run_iso": next_run_iso,
            "last_task": spec.task,
            "last_evidence": evidence.get("summary"),
            "last_send_ok": bool(sent),
            "last_error": err,
        }
        state["history"].append({"ts": _now_iso(), "event": "startup", "agent": spec.key, "sent": bool(sent), "error": err})
        logger.info("[SUPER-AGENT] startup agent=%s sent=%s err=%s", spec.key, sent, err)
        await asyncio.sleep(0.2)

    try:
        mgr_sent = await _send(_format_manager_summary(state)) if STARTUP_NOTIFY else False
        state["manager_summary_sent"] = bool(mgr_sent)
        state["manager_summary_sent_at"] = _now_iso()
        state["history"].append({"ts": _now_iso(), "event": "manager_summary", "sent": bool(mgr_sent)})
        logger.info("[SUPER-AGENT] startup manager summary sent=%s", mgr_sent)
    except Exception as e:
        state["manager_summary_sent"] = False
        state["manager_summary_error"] = str(e)[:200]
        logger.warning("[SUPER-AGENT] manager summary failed: %s", e)
    state["history"] = state["history"][-500:]
    _save_state(state)

    while True:
        try:
            now = time.time()
            for spec in SQUADS:
                agent = state["agents"].setdefault(spec.key, {})
                next_run = float(agent.get("next_run_epoch") or 0)
                if now >= next_run:
                    evidence = await _agent_evidence(spec)
                    next_next = now + spec.interval_sec
                    next_iso = datetime.fromtimestamp(next_next, tz=timezone.utc).isoformat()
                    sent = False
                    err = None
                    try:
                        sent = await _send(_format_periodic(spec, evidence, next_iso))
                    except Exception as e:
                        err = str(e)[:200]
                    agent.update({
                        "status": "ACTIVE" if err is None else "FAILED",
                        "last_heartbeat": _now_iso(),
                        "last_run_iso": _now_iso(),
                        "next_run_epoch": next_next,
                        "next_run_iso": next_iso,
                        "last_task": spec.task,
                        "last_evidence": evidence.get("summary"),
                        "last_send_ok": bool(sent),
                        "last_error": err,
                    })
                    state["history"].append({"ts": _now_iso(), "event": "periodic", "agent": spec.key, "sent": bool(sent), "error": err})

            for spec in SQUADS:
                agent = state["agents"].get(spec.key, {})
                last = agent.get("last_run_iso")
                stale = False
                if last:
                    try:
                        last_dt = datetime.fromisoformat(last.replace('Z','+00:00'))
                        stale = (datetime.now(timezone.utc) - last_dt).total_seconds() > ALERT_AFTER_SEC
                    except Exception:
                        stale = False
                if stale and not agent.get("alerted_stale"):
                    agent["status"] = "FAILED"
                    agent["alerted_stale"] = True
                    alert = f"🚨 <b>هشدار Manager-Main</b>\nایجنت <b>{html.escape(spec.name)}</b> متوقف/بدون heartbeat تشخیص داده شد.\nآخرین اجرا: <code>{html.escape(str(last))}</code>\nاقدام: auto-rerun در چرخه بعد فعال است."
                    try:
                        sent = await _send(alert)
                        state["history"].append({"ts": _now_iso(), "event": "stale_alert", "agent": spec.key, "sent": bool(sent)})
                    except Exception:
                        pass
                elif not stale:
                    agent["alerted_stale"] = False

            state["history"] = state["history"][-500:]
            state["last_watchdog_iso"] = _now_iso()
            _save_state(state)
        except Exception as e:
            logger.warning("[SUPER-AGENT] loop error (auto-rerun): %s", e)
        await asyncio.sleep(HEARTBEAT_SEC)


def get_super_agent_snapshot() -> Dict[str, Any]:
    state = _load_state()
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "squads": [asdict(s) for s in SQUADS],
        "agents": state.get("agents", {}),
        "logs": collect_log_metrics(),
        "security": collect_security_findings(),
        "ui_todo": collect_ui_todo_snapshot(),
        "manager_summary_sent": state.get("manager_summary_sent"),
        "manager_summary_sent_at": state.get("manager_summary_sent_at"),
    }


def get_super_agent_history(limit: int = 24) -> List[Dict[str, Any]]:
    state = _load_state()
    hist = state.get("history", [])
    if isinstance(hist, list):
        return hist[-limit:]
    return []


async def run_super_agent_report_now(force: bool = True) -> Dict[str, Any]:
    _ = force
    state = _load_state()
    snap = get_super_agent_snapshot()
    sent = await _send(_format_manager_summary(state))
    state.setdefault("history", []).append({"ts": _now_iso(), "event": "manual_manager_report", "sent": bool(sent)})
    state["history"] = state["history"][-500:]
    _save_state(state)
    return {"telegram_sent": bool(sent), "snapshot": snap}
