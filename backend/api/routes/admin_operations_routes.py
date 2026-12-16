import logging
"""Admin Operations, Billing Ledger, Trading Control, Communications & Diagnostics Router.

Centralizes backend telemetry and operational management for the specialized Admin CMS sections:
  - Executive Overview & Automated Anomaly Radar (/overview)
  - Global Subscriptions & Payments Ledger (/subscriptions)
  - Auto-Trader Engine Control, Kill Switch, Active Bots & Vault Audit (/trading)
  - Support Tickets, Email Quota Telemetry & Outbound Email Logs (/communications)
  - Telegram Operations, Push Subscribers & Live Dispatch (/notifications)
  - System Diagnostics, SQLite Table Inspector, .env Backups & Log Tailer (/diagnostics, /logs)
"""

import json
import os
import re
from pathlib import Path
from typing import Any, Dict, List, Optional
import datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from core.email_quota_manager import quota_manager
from core.email_service import send_system_email
from core.vault.database import get_db
from core.vault.models import (
    AffiliatePayout,
    AffiliateReferral,
    OutboundEmailLog,
    PricingPlan,
    PushSubscription,
    Subscription,
    SupportMessage,
    TelegramLink,
    TelegramLoginSession,
    User,
    UserExchangeCredential,
    UserTradingSettings,
    VaultAuditLog,
    ensure_aware,
    get_utc_now,
)
from api.routes.admin_routes import require_admin_user
from api.routes.admin_config_routes import _atomic_write_env

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin/ops", tags=["Admin Operations & Diagnostics"])


def _safe_float(val: Any, default: float = 0.0) -> float:
    """Parse float safely without crashing on malformed CSV timestamps."""
    try:
        if val is None or val == "":
            return default
        return float(val)
    except Exception as exc:
        logger.warning("admin_operations suppressed exception: %s", exc)
        return default

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
REPO_ROOT = BACKEND_DIR.parent
DATA_DIR = Path(os.getenv("DATA_DIR", "").strip() or str(REPO_ROOT / "data"))
SCANNER_DIR = Path(os.getenv("SCANNER_DATA_DIR", "").strip() or str(REPO_ROOT / "scanner_data"))
LOGS_DIR = REPO_ROOT / "logs"


# ==============================================================================
# 1. MASTER OVERVIEW & ANOMALY RADAR
# ==============================================================================

@router.get("/overview")
async def get_master_overview(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Aggregates KPIs across every subsystem + live platform anomaly radar."""
    now = get_utc_now()
    soon_48h = now + datetime.timedelta(hours=48)
    day_ago = now - datetime.timedelta(hours=24)

    total_users = await db.scalar(select(func.count(User.id))) or 0
    verified_users = await db.scalar(select(func.count(User.id)).where(User.is_verified == True)) or 0
    locked_users = await db.scalar(
        select(func.count(User.id)).where(or_(User.failed_login_attempts >= 5, User.locked_until > now))
    ) or 0
    disabled_users = await db.scalar(select(func.count(User.id)).where(User.is_active == False)) or 0

    active_subs_rows = (await db.execute(
        select(Subscription).where(Subscription.payment_status == "active")
    )).scalars().all()
    active_subs_valid = [s for s in active_subs_rows if (ensure_aware(s.expires_at) or now) > now]
    expiring_soon_count = sum(
        1 for s in active_subs_valid if (ensure_aware(s.expires_at) or now) <= soon_48h
    )
    pending_subs_count = await db.scalar(
        select(func.count(Subscription.id)).where(Subscription.payment_status == "pending")
    ) or 0

    all_paid_subs = (await db.execute(
        select(Subscription.price_usdt, Subscription.price_toman).where(Subscription.payment_status == "active")
    )).all()
    total_rev_usdt = 0.0
    total_rev_toman = 0
    for pu, pt in all_paid_subs:
        try:
            total_rev_usdt += float(pu or 0)
        except Exception as exc:
            logger.warning("admin_operations suppressed exception: %s", exc)
            pass
        total_rev_toman += int(pt or 0)

    # Bots & Credentials
    enabled_bots = (await db.execute(
        select(UserTradingSettings).where(UserTradingSettings.bot_enabled == True)
    )).scalars().all()
    active_cred_users = set((await db.execute(
        select(UserExchangeCredential.user_id).where(UserExchangeCredential.is_active == True)
    )).scalars().all())
    addon_sub_users = {s.user_id for s in active_subs_valid if s.has_bot_addon}

    misconfigured_bots = sum(
        1 for ts in enabled_bots
        if ts.user_id not in active_cred_users or ts.user_id not in addon_sub_users
    )

    # Support & Email
    unread_tickets = await db.scalar(
        select(func.count(SupportMessage.id)).where(SupportMessage.status == "unread")
    ) or 0
    failed_emails_24h = await db.scalar(
        select(func.count(OutboundEmailLog.id)).where(
            OutboundEmailLog.status == "failed",
            OutboundEmailLog.created_at >= day_ago,
        )
    ) or 0
    sent_emails_24h = await db.scalar(
        select(func.count(OutboundEmailLog.id)).where(
            OutboundEmailLog.status == "sent",
            OutboundEmailLog.created_at >= day_ago,
        )
    ) or 0

    # Affiliate Pending Payouts
    pending_payouts_count = await db.scalar(
        select(func.count(AffiliatePayout.id)).where(AffiliatePayout.status == "pending")
    ) or 0

    # Telegram & Push
    tg_links_count = await db.scalar(select(func.count(TelegramLink.id)).where(TelegramLink.is_active == True)) or 0
    push_subs_count = await db.scalar(select(func.count(PushSubscription.id))) or 0

    # Auto-Trader State
    import core.central.auto_trader as auto_trader_mod
    autotrade_state = {}
    state_file = DATA_DIR / "autotrade_state.json"
    if state_file.exists():
        try:
            autotrade_state = json.loads(state_file.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("admin_operations suppressed exception: %s", exc)
            pass

    email_quota = quota_manager.get_detailed_report()

    # Anomaly Radar Items
    anomalies: List[Dict[str, Any]] = []
    if locked_users > 0:
        anomalies.append({
            "id": "locked_users",
            "severity": "critical",
            "count": locked_users,
            "title_fa": f"{locked_users} حساب کاربری قفل شده (Brute-Force)",
            "title_en": f"{locked_users} Locked User Accounts",
            "target_section": "users",
            "target_filter": "locked=yes",
        })
    if misconfigured_bots > 0:
        anomalies.append({
            "id": "misconfigured_bots",
            "severity": "warning",
            "count": misconfigured_bots,
            "title_fa": f"{misconfigured_bots} ربات فعال بدون اشتراک افزونه یا بدون کلید صرافی",
            "title_en": f"{misconfigured_bots} Misconfigured Active Bots",
            "target_section": "trading",
            "target_filter": "",
        })
    if pending_subs_count > 0:
        anomalies.append({
            "id": "pending_subs",
            "severity": "warning",
            "count": pending_subs_count,
            "title_fa": f"{pending_subs_count} سفارش اشتراک در انتظار تایید",
            "title_en": f"{pending_subs_count} Pending Subscriptions",
            "target_section": "subscriptions",
            "target_filter": "",
        })
    if pending_payouts_count > 0:
        anomalies.append({
            "id": "pending_payouts",
            "severity": "warning",
            "count": pending_payouts_count,
            "title_fa": f"{pending_payouts_count} درخواست تسویه همکاری در فروش منتظر پرداخت",
            "title_en": f"{pending_payouts_count} Pending Affiliate Payouts",
            "target_section": "accounting",
            "target_filter": "",
        })
    if unread_tickets > 0:
        anomalies.append({
            "id": "unread_tickets",
            "severity": "info",
            "count": unread_tickets,
            "title_fa": f"{unread_tickets} تیکت پشتیبانی خوانده‌نشده",
            "title_en": f"{unread_tickets} Unread Support Tickets",
            "target_section": "support",
            "target_filter": "",
        })
    if failed_emails_24h > 0:
        anomalies.append({
            "id": "failed_emails",
            "severity": "critical",
            "count": failed_emails_24h,
            "title_fa": f"{failed_emails_24h} خطای ارسال ایمیل در ۲۴ ساعت اخیر",
            "title_en": f"{failed_emails_24h} Failed Emails (24h)",
            "target_section": "support",
            "target_filter": "",
        })
    if expiring_soon_count > 0:
        anomalies.append({
            "id": "expiring_soon",
            "severity": "info",
            "count": expiring_soon_count,
            "title_fa": f"{expiring_soon_count} اشتراک فعال در کمتر از ۴۸ ساعت آینده منقضی می‌شود",
            "title_en": f"{expiring_soon_count} Subscriptions Expiring < 48h",
            "target_section": "subscriptions",
            "target_filter": "",
        })

    return {
        "status": "success",
        "kpis": {
            "total_users": total_users,
            "verified_users": verified_users,
            "verified_pct": round((verified_users / total_users * 100), 1) if total_users else 0.0,
            "locked_users": locked_users,
            "disabled_users": disabled_users,
            "active_subscriptions": len(active_subs_valid),
            "pending_subscriptions": pending_subs_count,
            "expiring_48h": expiring_soon_count,
            "revenue_usdt": round(total_rev_usdt, 2),
            "revenue_toman": total_rev_toman,
            "active_bots": len(enabled_bots),
            "misconfigured_bots": misconfigured_bots,
            "active_exchanges": len(active_cred_users),
            "unread_tickets": unread_tickets,
            "sent_emails_24h": sent_emails_24h,
            "failed_emails_24h": failed_emails_24h,
            "pending_payouts": pending_payouts_count,
            "telegram_linked": tg_links_count,
            "push_subscribers": push_subs_count,
            "autotrade_enabled": bool(auto_trader_mod.ENABLED),
            "autotrade_kill_switch": bool(auto_trader_mod.KILL_SWITCH),
            "autotrade_executed_signals": len(autotrade_state.get("executed", {})),
        },
        "email_quota": email_quota,
        "anomalies": anomalies,
        "timestamp": now.isoformat(),
    }


# ==============================================================================
# 2. GLOBAL SUBSCRIPTIONS & TRANSACTIONS LEDGER
# ==============================================================================

@router.get("/subscriptions")
async def list_all_subscriptions(
    q: Optional[str] = Query(None, description="Search user email, tx_hash, plan_code"),
    status_filter: str = Query("all", description="all | active | pending | expired | cancelled"),
    payment_method: str = Query("all"),
    bot_addon: str = Query("all", description="all | yes | no"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Searchable global ledger of all subscription orders and admin grants."""
    now = get_utc_now()
    stmt = (
        select(Subscription, User.email, User.full_name)
        .join(User, User.id == Subscription.user_id)
        .order_by(desc(Subscription.created_at))
    )

    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            User.email.ilike(like),
            User.full_name.ilike(like),
            Subscription.tx_hash.ilike(like),
            Subscription.plan_code.ilike(like),
            Subscription.user_id.ilike(like),
        ))
    if status_filter != "all":
        stmt = stmt.where(Subscription.payment_status == status_filter)
    if payment_method != "all":
        stmt = stmt.where(Subscription.payment_method == payment_method)
    if bot_addon == "yes":
        stmt = stmt.where(Subscription.has_bot_addon == True)
    elif bot_addon == "no":
        stmt = stmt.where(Subscription.has_bot_addon == False)

    rows = (await db.execute(stmt)).all()
    total = len(rows)
    start = (page - 1) * page_size
    sliced = rows[start:start + page_size]

    items = []
    for sub, u_email, u_name in sliced:
        exp = ensure_aware(sub.expires_at)
        items.append({
            "id": sub.id,
            "user_id": sub.user_id,
            "user_email": u_email,
            "user_name": u_name,
            "plan_code": sub.plan_code,
            "plan_title": sub.plan_title,
            "has_bot_addon": bool(sub.has_bot_addon),
            "price_usdt": sub.price_usdt,
            "price_toman": sub.price_toman,
            "payment_method": sub.payment_method,
            "tx_hash": sub.tx_hash,
            "payment_status": sub.payment_status,
            "is_currently_valid": bool(sub.payment_status == "active" and exp and exp > now),
            "starts_at": sub.starts_at.isoformat() if sub.starts_at else None,
            "expires_at": exp.isoformat() if exp else None,
            "created_at": sub.created_at.isoformat() if sub.created_at else None,
        })

    return {
        "status": "success",
        "total": total,
        "page": page,
        "page_size": page_size,
        "subscriptions": items,
    }


# ==============================================================================
# 3. TRADING ENGINE, BOTS, VAULT AUDIT & KILL SWITCH
# ==============================================================================

class KillSwitchRequest(BaseModel):
    kill_switch: bool
    autotrade_enabled: Optional[bool] = None


@router.get("/trading")
async def get_trading_operations(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns auto-trader state, all configured bots with health checks, vault logs, and scanner feed counts."""
    now = get_utc_now()
    import core.central.auto_trader as auto_trader_mod

    bot_rows = (await db.execute(
        select(UserTradingSettings, User.email, User.full_name)
        .join(User, User.id == UserTradingSettings.user_id)
        .order_by(desc(UserTradingSettings.bot_enabled), desc(UserTradingSettings.updated_at))
    )).all()

    creds_rows = (await db.execute(
        select(UserExchangeCredential).where(UserExchangeCredential.is_active == True)
    )).scalars().all()
    creds_set = {(c.user_id, c.exchange_id.lower()) for c in creds_rows}

    active_addon_users = set((await db.execute(
        select(Subscription.user_id).where(
            Subscription.payment_status == "active",
            Subscription.has_bot_addon == True,
            Subscription.expires_at > now,
        )
    )).scalars().all())

    bots_out = []
    for ts, email, full_name in bot_rows:
        has_cred = (ts.user_id, ts.exchange_id.lower()) in creds_set
        has_addon = ts.user_id in active_addon_users
        bots_out.append({
            "id": ts.id,
            "user_id": ts.user_id,
            "user_email": email,
            "user_name": full_name,
            "exchange_id": ts.exchange_id,
            "bot_enabled": bool(ts.bot_enabled),
            "capital_allocation_pct": ts.capital_allocation_pct,
            "market_type": ts.market_type,
            "auto_convert_to_usdt": bool(ts.auto_convert_to_usdt),
            "has_active_credential": has_cred,
            "has_bot_addon_sub": has_addon,
            "ready_to_trade": bool(ts.bot_enabled and has_cred and has_addon),
            "updated_at": ts.updated_at.isoformat() if ts.updated_at else None,
        })

    vault_logs = (await db.execute(
        select(VaultAuditLog, User.email)
        .join(User, User.id == VaultAuditLog.user_id)
        .order_by(desc(VaultAuditLog.timestamp))
        .limit(60)
    )).all()

    state_file = DATA_DIR / "autotrade_state.json"
    executed_count = 0
    if state_file.exists():
        try:
            st = json.loads(state_file.read_text(encoding="utf-8"))
            executed_count = len(st.get("executed", {}))
        except Exception as exc:
            logger.warning("admin_operations suppressed exception: %s", exc)
            pass

    signals_file = SCANNER_DIR / "detected_signals.json"
    detected_count = 0
    if signals_file.exists():
        try:
            with open(signals_file, "r", encoding="utf-8") as f:
                detected_count = sum(1 for ln in f if ln.strip())
        except Exception as exc:
            logger.warning("admin_operations suppressed exception: %s", exc)
            pass

    return {
        "status": "success",
        "engine": {
            "autotrade_enabled": bool(auto_trader_mod.ENABLED),
            "kill_switch": bool(auto_trader_mod.KILL_SWITCH),
            "max_daily_loss_pct": auto_trader_mod.MAX_DAILY_LOSS_PCT,
            "poll_seconds": auto_trader_mod.POLL_SECONDS,
            "executed_signals_tracked": executed_count,
            "scanner_detected_signals": detected_count,
        },
        "bots": bots_out,
        "vault_audit_logs": [
            {
                "id": log.id,
                "user_id": log.user_id,
                "user_email": em,
                "exchange_id": log.exchange_id,
                "action": log.action,
                "details": log.details,
                "ip_address": log.ip_address,
                "timestamp": log.timestamp.isoformat() if log.timestamp else None,
            }
            for log, em in vault_logs
        ],
    }


@router.post("/trading/kill-switch")
async def toggle_autotrade_kill_switch(
    req: KillSwitchRequest,
    admin: User = Depends(require_admin_user),
):
    """Updates runtime Auto-Trader Kill Switch / Enabled status and persists to backend/.env."""
    import core.central.auto_trader as auto_trader_mod

    auto_trader_mod.KILL_SWITCH = req.kill_switch
    updates = {"AUTOTRADE_KILL_SWITCH": "1" if req.kill_switch else "0"}

    if req.autotrade_enabled is not None:
        auto_trader_mod.ENABLED = req.autotrade_enabled
        updates["AUTOTRADE_ENABLED"] = "1" if req.autotrade_enabled else "0"

    backup_file = _atomic_write_env(updates)
    return {
        "status": "success",
        "message": "کلید اضطراری توقف ربات‌ها فعال شد." if req.kill_switch else "کلید اضطراری ربات‌ها غیرفعال و موتور در حالت نرمال است.",
        "kill_switch": bool(auto_trader_mod.KILL_SWITCH),
        "autotrade_enabled": bool(auto_trader_mod.ENABLED),
        "backup_created": backup_file,
    }


# ==============================================================================
# 4. SUPPORT TICKETS, EMAIL LOGS & DIRECT DISPATCH
# ==============================================================================

class SupportStatusPatchRequest(BaseModel):
    status: str = Field(..., pattern="^(unread|replied|closed)$")


class SendAdminEmailRequest(BaseModel):
    to_email: str = Field(..., min_length=5, max_length=255)
    domain: str = Field("ibo-ts.com", pattern="^(ibo-ts\\.com|ibo-ts\\.ir)$")
    subject: str = Field(..., min_length=2, max_length=255)
    body: str = Field(..., min_length=5, max_length=10000)


@router.get("/communications")
async def get_communications_hub(
    ticket_status: str = Query("all"),
    email_status: str = Query("all"),
    q: Optional[str] = Query(None),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Unified support inbox, Resend dual-domain quota telemetry, and outbound email audit logs."""
    t_stmt = select(SupportMessage).order_by(desc(SupportMessage.created_at)).limit(150)
    if ticket_status != "all":
        t_stmt = t_stmt.where(SupportMessage.status == ticket_status)
    if q and q.strip():
        like = f"%{q.strip()}%"
        t_stmt = t_stmt.where(or_(
            SupportMessage.sender_email.ilike(like),
            SupportMessage.subject.ilike(like),
            SupportMessage.message.ilike(like),
        ))
    tickets = (await db.execute(t_stmt)).scalars().all()

    e_stmt = select(OutboundEmailLog).order_by(desc(OutboundEmailLog.created_at)).limit(150)
    if email_status != "all":
        e_stmt = e_stmt.where(OutboundEmailLog.status == email_status)
    if q and q.strip():
        like = f"%{q.strip()}%"
        e_stmt = e_stmt.where(or_(
            OutboundEmailLog.recipient_email.ilike(like),
            OutboundEmailLog.subject.ilike(like),
            OutboundEmailLog.email_type.ilike(like),
        ))
    email_logs = (await db.execute(e_stmt)).scalars().all()

    return {
        "status": "success",
        "email_quota": quota_manager.get_detailed_report(),
        "tickets": [
            {
                "id": t.id,
                "user_id": t.user_id,
                "sender_email": t.sender_email,
                "sender_name": t.sender_name,
                "subject": t.subject,
                "message": t.message,
                "status": t.status,
                "reply_text": t.reply_text,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in tickets
        ],
        "email_logs": [
            {
                "id": e.id,
                "recipient_email": e.recipient_email,
                "sender_email": e.sender_email,
                "email_type": e.email_type,
                "subject": e.subject,
                "status": e.status,
                "delivery_channel": e.delivery_channel,
                "error_detail": e.error_detail,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in email_logs
        ],
    }


@router.patch("/support-tickets/{ticket_id}")
async def patch_support_ticket_status(
    ticket_id: int,
    req: SupportStatusPatchRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Updates ticket workflow status (unread / replied / closed)."""
    ticket = (await db.execute(select(SupportMessage).where(SupportMessage.id == ticket_id))).scalar_one_or_none()
    if not ticket:
        raise HTTPException(status_code=404, detail="تیکت یافت نشد.")
    ticket.status = req.status
    await db.commit()
    return {"status": "success", "message": f"وضعیت تیکت #{ticket.id} به {req.status} تغییر یافت."}


@router.post("/send-email")
async def send_custom_admin_email(
    req: SendAdminEmailRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Dispatches a live transactional/diagnostic email using Resend dual-domain routing."""
    import asyncio

    is_ir = req.domain == "ibo-ts.ir"
    from_addr = f"support@{req.domain}"
    dir_attr = "rtl" if is_ir else "ltr"
    font_fam = "Vazirmatn, Tahoma, sans-serif" if is_ir else "Inter, Arial, sans-serif"
    safe_body = req.body.replace("\n", "<br/>")
    html_body = (
        f'<div dir="{dir_attr}" style="font-family:{font_fam};background:#f8fafc;padding:24px;">'
        f'<div style="max-width:560px;margin:auto;background:#ffffff;border:1px solid #e2e8f0;border-radius:16px;padding:28px;color:#0f172a;">'
        f'<h2 style="margin-top:0;color:#4f46e5;">IBO-TS Notification</h2>'
        f'<p style="line-height:1.8;font-size:14px;">{safe_body}</p>'
        f'<hr style="border:none;border-top:1px solid #e2e8f0;margin:20px 0;"/>'
        f'<div style="font-size:12px;color:#64748b;">Sent via {req.domain} Official System Mailer</div>'
        f'</div></div>'
    )

    ok = await asyncio.to_thread(
        send_system_email,
        req.to_email.strip(),
        req.subject.strip(),
        req.body,
        html_body,
        from_addr,
    )

    db.add(OutboundEmailLog(
        recipient_email=req.to_email.strip(),
        sender_email=from_addr,
        email_type="admin_manual",
        subject=req.subject.strip(),
        status="sent" if ok else "failed",
        delivery_channel=f"resend_{'ir' if is_ir else 'com'}",
        error_detail=None if ok else "Delivery transport returned False",
    ))
    await db.commit()

    if not ok:
        raise HTTPException(status_code=502, detail="ارسال ایمیل از طریق سرور ارسال ناموفق بود.")

    return {
        "status": "success",
        "message": f"ایمیل زنده با مبدا {from_addr} برای {req.to_email} ارسال شد.",
    }


# ==============================================================================
# 5. TELEGRAM & WEB PUSH HUB
# ==============================================================================

class TelegramBroadcastRequest(BaseModel):
    target: str = Field(..., pattern="^(admin|channel|chat_id)$")
    chat_id: Optional[str] = None
    text: str = Field(..., min_length=2, max_length=4000)


@router.get("/notifications")
async def get_notifications_hub(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns Telegram user links, Web Push subscribers, and bot/VAPID readiness."""
    tg_rows = (await db.execute(
        select(TelegramLink, User.email, User.full_name)
        .join(User, User.id == TelegramLink.user_id)
        .order_by(desc(TelegramLink.created_at))
        .limit(150)
    )).all()

    push_count = await db.scalar(select(func.count(PushSubscription.id))) or 0
    push_recent = (await db.execute(
        select(PushSubscription).order_by(desc(PushSubscription.created_at)).limit(20)
    )).scalars().all()
    tg_logins_total = await db.scalar(
        select(func.count(TelegramLoginSession.token)).where(TelegramLoginSession.status == "authenticated")
    ) or 0

    return {
        "status": "success",
        "telegram": {
            "bot_username": os.getenv("TELEGRAM_BOT_USERNAME", ""),
            "enabled": os.getenv("TELEGRAM_ENABLED", "false").lower() in ("1", "true", "yes"),
            "channel_id": os.getenv("TELEGRAM_CHANNEL_ID", ""),
            "admin_chat_id": os.getenv("TELEGRAM_ADMIN_CHAT_ID", ""),
            "linked_count": len(tg_rows),
            "authenticated_sessions": tg_logins_total,
            "links": [
                {
                    "id": tl.id,
                    "user_id": tl.user_id,
                    "user_email": em,
                    "user_name": fn,
                    "chat_id": tl.chat_id,
                    "tg_username": tl.tg_username,
                    "tg_first_name": tl.tg_first_name,
                    "is_active": bool(tl.is_active),
                    "created_at": tl.created_at.isoformat() if tl.created_at else None,
                    "last_sent_at": tl.last_sent_at.isoformat() if tl.last_sent_at else None,
                }
                for tl, em, fn in tg_rows
            ],
        },
        "web_push": {
            "vapid_configured": bool(os.getenv("VAPID_PUBLIC_KEY") and os.getenv("VAPID_PRIVATE_KEY")),
            "subscribers_count": push_count,
            "recent_subscribers": [
                {
                    "id": p.id,
                    "user_id": p.user_id,
                    "endpoint_host": p.endpoint.split("/")[2] if "://" in (p.endpoint or "") else "unknown",
                    "created_at": p.created_at.isoformat() if p.created_at else None,
                }
                for p in push_recent
            ],
        },
    }


@router.post("/notifications/telegram-send")
async def send_telegram_admin_message(
    req: TelegramBroadcastRequest,
    admin: User = Depends(require_admin_user),
):
    """Dispatches a verified live message via Telegram Bot API."""
    token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
    if not token:
        raise HTTPException(status_code=400, detail="توکن ربات تلگرام تنظیم نشده است.")

    if req.target == "admin":
        dest = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()
    elif req.target == "channel":
        dest = os.getenv("TELEGRAM_CHANNEL_ID", "").strip()
    else:
        dest = (req.chat_id or "").strip()

    if not dest:
        raise HTTPException(status_code=400, detail="شناسه چت/کانال مقصد یافت نشد.")

    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.post(
            f"https://api.telegram.org/bot{token}/sendMessage",
            json={"chat_id": dest, "text": req.text, "parse_mode": "HTML"},
        )
        if res.status_code != 200:
            raise HTTPException(status_code=502, detail=f"خطای تلگرام ({res.status_code}): {res.text}")

    return {
        "status": "success",
        "message": f"پیام تلگرام با موفقیت به مقصد ({dest}) ارسال شد.",
        "telegram_response": res.json().get("result", {}).get("message_id"),
    }


# ==============================================================================
# 6. SYSTEM DIAGNOSTICS, DB INSPECTOR & LOG TAILER
# ==============================================================================

ALLOWED_TABLES = [
    "users", "external_identities", "user_exchange_credentials", "vault_audit_logs",
    "email_otps", "subscriptions", "pricing_plans", "user_trading_settings",
    "support_messages", "push_subscriptions", "telegram_links", "telegram_link_codes",
    "user_notification_settings", "telegram_login_sessions", "outbound_email_logs",
    "vector_documents", "affiliate_referrals", "affiliate_payouts",
]


@router.get("/diagnostics")
async def get_system_diagnostics(
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns database table row counts, disk usage, backups list, and available log files."""
    table_stats = []
    for tbl in ALLOWED_TABLES:
        try:
            cnt = await db.scalar(text(f"SELECT count(*) FROM {tbl}"))
            table_stats.append({"table": tbl, "rows": int(cnt or 0)})
        except Exception as exc:
            logger.warning("admin_operations suppressed exception: %s", exc)
            pass

    db_file = DATA_DIR / "vault.db"
    db_size_kb = round(db_file.stat().st_size / 1024, 2) if db_file.exists() else 0.0

    backups = []
    for bp in sorted(BACKEND_DIR.glob(".env.bak.*"), key=lambda p: p.stat().st_mtime, reverse=True)[:10]:
        backups.append({
            "name": bp.name,
            "size_bytes": bp.stat().st_size,
            "modified_at": datetime.datetime.fromtimestamp(bp.stat().st_mtime, datetime.timezone.utc).isoformat(),
        })

    available_logs = []
    if LOGS_DIR.exists():
        for lf in sorted(LOGS_DIR.glob("*.log")):
            available_logs.append({
                "name": lf.name,
                "size_kb": round(lf.stat().st_size / 1024, 2),
                "modified_at": datetime.datetime.fromtimestamp(lf.stat().st_mtime, datetime.timezone.utc).isoformat(),
            })

    return {
        "status": "success",
        "database": {
            "path": str(db_file),
            "size_kb": db_size_kb,
            "tables": table_stats,
        },
        "env_backups": backups,
        "available_logs": available_logs,
        "server_time_utc": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }


@router.get("/logs")
async def tail_server_log(
    file: str = Query("backend.log", description="Whitelisted log filename inside logs/"),
    lines: int = Query(120, ge=10, le=500),
    grep: Optional[str] = Query(None),
    admin: User = Depends(require_admin_user),
):
    """Safely tails a whitelisted server log file inside logs/."""
    safe_name = Path(file).name
    if not safe_name.endswith(".log"):
        raise HTTPException(status_code=400, detail="نام فایل لاگ نامعتبر است.")

    target = LOGS_DIR / safe_name
    if not target.exists():
        return {
            "status": "success",
            "file": safe_name,
            "lines": [],
            "message": f"فایل لاگ {safe_name} در سرور موجود نیست.",
        }

    try:
        def _tail_lines(path: Path, max_lines: int, needle: Optional[str], max_bytes: int = 2_000_000):
            needle_l = needle.strip().lower() if needle and needle.strip() else None
            size = path.stat().st_size
            read_size = min(size, max_bytes)
            with path.open("rb") as f:
                if read_size < size:
                    f.seek(size - read_size)
                chunk = f.read().decode("utf-8", errors="replace")
            rows = chunk.splitlines()
            if read_size < size and rows:
                rows = rows[1:]  # drop partial first line
            if needle_l:
                rows = [ln for ln in rows if needle_l in ln.lower()]
            return rows[-max_lines:], len(rows)

        tail, total_matched = _tail_lines(target, lines, grep)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"خطا در خواندن فایل لاگ: {exc}")

    return {
        "status": "success",
        "file": safe_name,
        "total_matched": total_matched,
        "lines": tail,
    }


# ==============================================================================
# 7. MULTI-STORE APKS (10 MARKETS) & DUAL-DOMAIN SEO HUB
# ==============================================================================

_STORE_DISTRIBUTION_MATRIX = [
    {"id": "bazaar", "apk": "ibo-ts_bazar.apk", "name_fa": "کافه‌بازار", "name_en": "Cafe Bazaar", "region": "Iran", "iap_billing": "OAuth2 + Purchase Token", "crypto_isolated": True},
    {"id": "myket", "apk": "ibo-ts_myket.apk", "name_fa": "مایکت", "name_en": "Myket", "region": "Iran", "iap_billing": "RSA Public Key + API Key", "crypto_isolated": True},
    {"id": "charkhoneh", "apk": "ibo-ts_charkhoneh.apk", "name_fa": "چارخونه", "name_en": "Charkhoneh", "region": "Iran", "iap_billing": "Store IAP", "crypto_isolated": True},
    {"id": "uptodown", "apk": "ibo-ts_uptodown.apk", "name_fa": "آپتوداون", "name_en": "Uptodown", "region": "Global", "iap_billing": "Web / Crypto", "crypto_isolated": False},
    {"id": "apkpure", "apk": "ibo-ts_apkpure.apk", "name_fa": "ای‌پی‌کی‌پیور", "name_en": "APKPure", "region": "Global", "iap_billing": "Web / Crypto", "crypto_isolated": False},
    {"id": "aptoide", "apk": "ibo-ts_aptoide.apk", "name_fa": "اپتوید", "name_en": "Aptoide", "region": "Global", "iap_billing": "Web / Crypto", "crypto_isolated": False},
    {"id": "huawei", "apk": "ibo-ts_huawei.apk", "name_fa": "هواوی اپ‌گالری", "name_en": "Huawei AppGallery", "region": "Global", "iap_billing": "Huawei / Web", "crypto_isolated": True},
    {"id": "samsung", "apk": "ibo-ts_samsung.apk", "name_fa": "گلکسی استور سامسونگ", "name_en": "Samsung Galaxy Store", "region": "Global", "iap_billing": "Samsung / Web", "crypto_isolated": True},
    {"id": "xiaomi", "apk": "ibo-ts_xiaomi.apk", "name_fa": "شیائومی گت‌اپس", "name_en": "Xiaomi GetApps", "region": "Global", "iap_billing": "GetApps / Web", "crypto_isolated": True},
    {"id": "global", "apk": "ibo-ts_global.apk", "name_fa": "نسخه مستقیم جهانی", "name_en": "Global Direct Build", "region": "Global", "iap_billing": "Direct USDT + Affiliate", "crypto_isolated": False},
]


@router.get("/stores-seo")
async def get_stores_and_seo_hub(admin: User = Depends(require_admin_user)):
    """Inspects all 10 Android store APK distribution files, billing OAuth readiness, and Dual-Domain SEO assets."""
    static_dir = BACKEND_DIR / "static"
    apk_items = []
    for st in _STORE_DISTRIBUTION_MATRIX:
        fname = st["apk"]
        candidates = [static_dir / "downloads" / fname, REPO_ROOT / "android" / fname]
        found_path = next((c for c in candidates if c.exists()), None)
        apk_items.append({
            **st,
            "download_path": f"/downloads/{fname}",
            "hosted_locally": found_path is not None,
            "size_mb": round(found_path.stat().st_size / (1024 * 1024), 2) if found_path else None,
            "fallback_mode": "local_disk" if found_path else "github_releases_302",
        })

    keystore_file = REPO_ROOT / "android" / "app" / "keystore" / "ibo-ts-release.jks"

    seo_files = []
    for s_name in ["robots.txt", "sitemap.xml", "sitemap.ir.xml", "llms.txt", "llms-full.txt", "manifest.json", "sw.js"]:
        p = static_dir / s_name
        seo_files.append({
            "name": s_name,
            "exists": p.exists(),
            "size_kb": round(p.stat().st_size / 1024, 2) if p.exists() else 0.0,
        })

    return {
        "status": "success",
        "stores": apk_items,
        "signing": {
            "keystore_exists": keystore_file.exists(),
            "keystore_size_kb": round(keystore_file.stat().st_size / 1024, 2) if keystore_file.exists() else 0.0,
            "bazaar_oauth_ready": bool(
                os.getenv("BAZAAR_CLIENT_ID") and os.getenv("BAZAAR_CLIENT_SECRET") and os.getenv("BAZAAR_REFRESH_TOKEN")
            ),
            "bazaar_redirect_uri": os.getenv("BAZAAR_REDIRECT_URI", "https://ibo-ts.ir/api/v1/auth/bazaar/callback"),
            "myket_rsa_configured": bool(os.getenv("MYKET_RSA_PUBLIC_KEY")),
        },
        "seo_assets": seo_files,
        "dual_domain": {
            "com": {
                "domain": "ibo-ts.com",
                "language": "en",
                "dir": "LTR",
                "gtm_id": os.getenv("VITE_GTM_CONTAINER_ID_COM", "GTM-NKM4X3ZS"),
                "ga4_id": os.getenv("VITE_GA_MEASUREMENT_ID_COM", "G-XE3NG3M502"),
            },
            "ir": {
                "domain": "ibo-ts.ir",
                "language": "fa",
                "dir": "RTL",
                "gtm_id": os.getenv("VITE_GTM_CONTAINER_ID_IR", "GTM-5SGSGT9M"),
                "ga4_id": os.getenv("VITE_GA_MEASUREMENT_ID_IR", "G-VSQ9QVPZ1B"),
            },
        },
    }


# ==============================================================================
# 8. SIGNALS, SCANNER & LIVE PERFORMANCE INSPECTOR
# ==============================================================================

@router.get("/signals-scanner")
async def get_signals_and_scanner_hub(
    q: Optional[str] = Query(None, description="Search symbol"),
    direction: str = Query("all", description="all | LONG | SHORT | BUY | SELL"),
    limit: int = Query(60, ge=10, le=200),
    admin: User = Depends(require_admin_user),
):
    """Returns real scanner status, open/recent detected signals, and audited live trades for CMS inspection."""
    import asyncio
    from api.routes.signals_routes import get_engine_status, _load_journal_signals, _load_local_trades

    engine_status = await get_engine_status()
    journal_signals = await asyncio.to_thread(_load_journal_signals)
    live_trades = await asyncio.to_thread(_load_local_trades)

    def _matches(item: Dict[str, Any]) -> bool:
        if q and q.strip():
            sym = str(item.get("symbol", "")).lower()
            if q.strip().lower() not in sym:
                return False
        if direction != "all":
            sig_dir = str(item.get("direction") or item.get("side") or item.get("signal") or "").upper()
            if direction.upper() not in sig_dir:
                return False
        return True

    filtered_signals = [s for s in reversed(journal_signals) if _matches(s)][:limit]
    filtered_trades = [t for t in reversed(live_trades) if _matches(t)][:limit]

    closed_trades = [t for t in live_trades if "OPEN" not in str(t.get("status", "")).upper()]
    open_trades = [t for t in live_trades if "OPEN" in str(t.get("status", "")).upper()]
    wins = sum(1 for t in closed_trades if _safe_float(t.get("pnl_pct") if t.get("pnl_pct") not in (None, "") else t.get("pnl"), 0.0) > 0)
    win_rate = round((wins / len(closed_trades) * 100), 1) if closed_trades else 0.0

    return {
        "status": "success",
        "engine_status": engine_status,
        "stats": {
            "total_journal_signals": len(journal_signals),
            "total_live_trades": len(live_trades),
            "open_trades_count": len(open_trades),
            "closed_trades_count": len(closed_trades),
            "raw_win_rate_pct": win_rate,
        },
        "recent_signals": filtered_signals,
        "recent_trades": filtered_trades,
    }


# ==============================================================================
# 9. SUPER-AGENT SYSTEM (legacy endpoint aliases kept for UI compatibility)
# ==============================================================================

@router.get("/super-agent/status")
async def get_super_agent_status(admin: User = Depends(require_admin_user)):
    """Returns current real-time Super-Agent snapshot + persistent history."""
    import asyncio
    from core.super_agent_system import get_super_agent_snapshot, get_super_agent_history

    current_snapshot = await asyncio.to_thread(get_super_agent_snapshot)
    history = await asyncio.to_thread(get_super_agent_history, 24)
    return {
        "status": "success",
        "current_snapshot": current_snapshot,
        "history": history,
    }


@router.post("/super-agent/report-now")
async def trigger_super_agent_report_now(admin: User = Depends(require_admin_user)):
    """Runs Super-Agent audit/report now and attempts real Telegram send when configured."""
    import asyncio
    from core.super_agent_system import run_super_agent_report_now, get_super_agent_history

    result = await run_super_agent_report_now(force=True)
    history = await asyncio.to_thread(get_super_agent_history, 1)
    latest = history[0] if history else result.get("snapshot")
    return {
        "status": "success" if result.get("telegram_sent") else "warning",
        "telegram_sent": bool(result.get("telegram_sent")),
        "message": (
            "گزارش سوپرایجنت اجرا شد و ارسال تلگرام واقعی موفق بود."
            if result.get("telegram_sent")
            else "گزارش سوپرایجنت اجرا شد؛ ارسال تلگرام واقعی انجام نشد (توکن/چت/kill-switch را بررسی کنید). هیچ ارسال جعلی ثبت نشده است."
        ),
        "latest": latest,
    }


@router.get("/hermes-intelligence")
async def get_super_agent_legacy_status_feed(admin: User = Depends(require_admin_user)):
    """Legacy compatibility alias for older admin UI clients."""
    return await get_super_agent_status(admin)


@router.post("/hermes-pulse-now")
async def trigger_super_agent_legacy_report_now(admin: User = Depends(require_admin_user)):
    """Legacy compatibility alias for older admin UI clients."""
    return await trigger_super_agent_report_now(admin)
