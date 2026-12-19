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
    found = False
    for name in ("backend.log", "scanner.log"):
        p = LOGS_DIR / name
        if not p.exists():
            continue
        found = True
        try:
            for ln in p.read_text(errors="replace").splitlines()[-300:]:
                u = ln.upper()
                if "TRACEBACK" in u or " ERROR " in u or "CRITICAL" in u or "500 INTERNAL" in u:
                    errors += 1
                    sample = f"{name}: {ln.strip()[:140]}"
        except Exception:
            pass
    return {"log_errors_recent": errors, "latest_error_sample": sample, "log_files_found": found}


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


_MIRROR: Dict[str, Dict[str, Any]] = {}  # in-memory view for the sync admin routes
_HISTORY: List[Dict[str, Any]] = []
_SPEC_BY_KEY: Dict[str, SquadSpec] = {sp.key: sp for sp in SQUADS}


def _tg_configured() -> bool:
    return bool(os.getenv("TELEGRAM_BOT_TOKEN")) and bool(
        os.getenv("TELEGRAM_ADMIN_CHAT_ID") or os.getenv("ADMIN_TELEGRAM_CHAT_ID")
    )


async def _collect_raw() -> Dict[str, Any]:
    return {
        "db": await collect_db_metrics(),
        "logs": collect_log_metrics(),
        "security": collect_security_findings(),
        "ui": collect_ui_todo_snapshot(),
        "res": collect_resource_metrics(),
        "tg_configured": _tg_configured(),
    }


def _note(event: str, key: str, **extra: Any) -> None:
    _HISTORY.append({"ts": _now_iso(), "event": event, "agent": key, **extra})
    del _HISTORY[:-300]


def _report_keyboard(key: str) -> Dict[str, Any]:
    return {"inline_keyboard": [[
        {"text": "💬 گفتگو با این ایجنت", "callback_data": f"sa:chat:{key}"},
        {"text": "📜 تاریخچه", "callback_data": f"sa:hist:{key}"},
    ]]}


async def run_one_agent(db, spec: SquadSpec, raw: Dict[str, Any], force: bool = False,
                        peers: Dict[str, str] | None = None) -> Dict[str, Any]:
    """One cycle for one agent. Sends to Telegram ONLY if something real changed
    (or force=True, used when the admin explicitly asks for a fresh report)."""
    from core import agent_store as store
    from core import agent_narrator as nar

    st = await store.get_state(db, spec.key)
    now = datetime.now(timezone.utc)
    st.last_run_at = now
    st.cycle_no = int(st.cycle_no or 0) + 1
    st.status = "ACTIVE"
    st.last_error = None

    prev = None
    if st.last_metrics_json:
        try:
            prev = json.loads(st.last_metrics_json)
        except Exception:
            prev = None

    if spec.key == "manager_main":
        metrics = nar.build_metrics(spec.key, {"peers": peers or {}})
        prev_peers = (prev or {}).get("peers") or {}
        changed_keys = [k for k, v in (peers or {}).items() if prev_peers.get(k) != v]
        first_run = prev is None
        fp = nar.fingerprint(metrics)
        if first_run or (not changed_keys and not force):
            # Nothing new for the manager to say: record silently.
            st.last_metrics_json = json.dumps(metrics, ensure_ascii=False)
            st.last_fingerprint = fp
            st.unchanged_count = int(st.unchanged_count or 0) + 1
            return {"sent": False, "reason": "first_run" if first_run else "unchanged"}
        states = await store.all_states(db)
        changed = [(k, states[k].last_summary or "تغییر جدید ثبت شد") for k in changed_keys if k in states]
        text, facts = nar.narrate_manager(changed, [], len(SQUADS) - 1, st.cycle_no)
    else:
        metrics = nar.build_metrics(spec.key, raw)
        fp = nar.fingerprint(metrics)
        text, facts = nar.narrate(spec.key, metrics, prev, st.cycle_no)
        if not force and (fp == st.last_fingerprint):
            st.unchanged_count = int(st.unchanged_count or 0) + 1
            return {"sent": False, "reason": "unchanged"}
        if not force and nar.text_hash(facts) == st.last_text_hash:
            st.last_fingerprint = fp
            st.unchanged_count = int(st.unchanged_count or 0) + 1
            return {"sent": False, "reason": "same_text"}

    mid = await store.tg_send(text, reply_markup=_report_keyboard(spec.key))
    if not mid:
        st.last_error = "telegram_send_failed"
        return {"sent": False, "reason": "send_failed"}

    st.last_sent_at = now
    st.last_fingerprint = fp
    st.last_text_hash = nar.text_hash(facts)
    st.last_metrics_json = json.dumps(metrics, ensure_ascii=False, default=str)
    st.last_summary = nar.one_liner(spec.key, metrics, prev) if spec.key != "manager_main" else "خلاصه‌ی مدیر ارسال شد"
    st.unchanged_count = 0
    await store.log_chat(db, spec.key, "agent", text, kind="report", tg_message_id=mid)
    return {"sent": True, "reason": "changed" if not force else "forced", "message_id": mid}


def _due(spec: SquadSpec, st, now: datetime) -> bool:
    from core import agent_store as store
    if not st.enabled:
        return False
    if not st.last_run_at:
        return True
    last = st.last_run_at if st.last_run_at.tzinfo else st.last_run_at.replace(tzinfo=timezone.utc)
    return (now - last).total_seconds() >= store.interval_of(st, spec.interval_sec)


async def _tick() -> None:
    from core import agent_store as store
    from core.vault.database import async_session

    now = datetime.now(timezone.utc)
    raw = await _collect_raw()
    async with async_session() as db:
        states = await store.all_states(db)
        sysrow = await store.get_state(db, "_system")

        # One short boot note, at most once per hour (deploys are frequent).
        if STARTUP_NOTIFY and not _MIRROR.get("_booted"):
            _MIRROR["_booted"] = {"at": _now_iso()}
            last = sysrow.last_sent_at
            if (not last) or (now - (last if last.tzinfo else last.replace(tzinfo=timezone.utc))).total_seconds() > 3600:
                await store.tg_send(
                    "سلام مدیر، سیستم ایجنت‌ها دوباره بالا اومد. هر ایجنت فقط وقتی چیز تازه‌ای ببینه "
                    "پیام می‌ده و تکراری نمی‌فرسته. برای مدیریت: /agents"
                )
                sysrow.last_sent_at = now

        order = [sp for sp in SQUADS if sp.key != "manager_main"] + [_SPEC_BY_KEY["manager_main"]]
        for spec in order:
            st = states.get(spec.key) or await store.get_state(db, spec.key)
            if not _due(spec, st, now):
                continue
            peers = None
            if spec.key == "manager_main":
                fresh = await store.all_states(db)
                peers = {k: (v.last_fingerprint or "") for k, v in fresh.items()
                         if k not in ("manager_main", "_system")}
            try:
                res = await run_one_agent(db, spec, raw, peers=peers)
                _note("cycle", spec.key, **res)
                if res.get("sent"):
                    await asyncio.sleep(2)  # gentle pacing against Telegram flood limits
            except Exception as exc:  # noqa: BLE001
                st.status = "FAILED"
                st.last_error = str(exc)[:200]
                _note("error", spec.key, error=st.last_error)
                logger.warning("[SUPER-AGENT] %s failed: %s", spec.key, exc)

            _MIRROR[spec.key] = {
                "status": st.status, "last_run_iso": st.last_run_at.isoformat() if st.last_run_at else None,
                "last_sent_iso": st.last_sent_at.isoformat() if st.last_sent_at else None,
                "unchanged_count": st.unchanged_count, "last_summary": st.last_summary,
                "last_error": st.last_error, "enabled": st.enabled,
            }

        # Watchdog: alert ONCE per outage, never repeat.
        for spec in SQUADS:
            st = states.get(spec.key)
            if not st or not st.enabled or not st.last_run_at:
                continue
            last = st.last_run_at if st.last_run_at.tzinfo else st.last_run_at.replace(tzinfo=timezone.utc)
            limit = max(store.interval_of(st, spec.interval_sec) * 2, 300) + 120
            if (now - last).total_seconds() > limit and st.status != "STALE":
                st.status = "STALE"
                await store.tg_send(f"🚨 ایجنت <b>{html.escape(spec.name)}</b> مدتیه اجرا نشده و فکر کنم گیر کرده؛ به‌محض اجرای بعدی خودش وضعیت رو اعلام می‌کنه.")
        await db.commit()


async def run_agent_now(key: str) -> Dict[str, Any]:
    """Admin pressed 'run now': fresh report, always sent, de-dup bypassed."""
    from core.vault.database import async_session
    spec = _SPEC_BY_KEY.get(key)
    if not spec:
        return {"sent": False, "reason": "unknown_agent"}
    raw = await _collect_raw()
    async with async_session() as db:
        peers = None
        if key == "manager_main":
            from core import agent_store as store
            peers = {k: (v.last_fingerprint or "") for k, v in (await store.all_states(db)).items()
                     if k not in ("manager_main", "_system")}
        res = await run_one_agent(db, spec, raw, force=True, peers=peers)
        await db.commit()
    return res


async def run_super_agent_system() -> None:
    """Never dies: every tick is isolated; the loop sleeps HEARTBEAT_SEC between ticks."""
    await asyncio.sleep(20)  # let the app/DB finish booting
    while True:
        try:
            await _tick()
        except asyncio.CancelledError:
            raise
        except Exception as exc:  # noqa: BLE001
            logger.warning("[SUPER-AGENT] tick error (will retry): %s", exc)
        await asyncio.sleep(HEARTBEAT_SEC)


def get_super_agent_snapshot() -> Dict[str, Any]:
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "squads": [asdict(s) for s in SQUADS],
        "agents": {k: v for k, v in _MIRROR.items() if not k.startswith("_")},
        "logs": collect_log_metrics(),
        "security": collect_security_findings(),
        "ui_todo": collect_ui_todo_snapshot(),
    }


def get_super_agent_history(limit: int = 24) -> List[Dict[str, Any]]:
    return _HISTORY[-limit:]


async def run_super_agent_report_now(force: bool = True) -> Dict[str, Any]:
    """Admin route: one manager digest built from every agent's latest real finding."""
    from core import agent_store as store
    from core import agent_narrator as nar
    from core.vault.database import async_session

    _ = force
    async with async_session() as db:
        states = await store.all_states(db)
        items = [(k, v.last_summary) for k, v in states.items() if v.last_summary and not k.startswith("_")]
        text, _facts = nar.narrate_manager(items, [], len(SQUADS) - 1, 1)
        mid = await store.tg_send(text)
        await store.log_chat(db, "manager_main", "agent", text, kind="report", tg_message_id=mid)
        await db.commit()
    return {"telegram_sent": bool(mid), "snapshot": get_super_agent_snapshot()}
