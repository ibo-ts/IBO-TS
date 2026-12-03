import logging
"""Admin Users, Troubleshooting & Subscription Lifecycle Router for IBO-TS.

Provides ultra-flexible enterprise user management:
  - Searchable, multi-filter platform user directory with automated anomaly detection
  - Complete 360-degree user dossier (profile, subscriptions, vault credentials, bots,
    external OAuth links, Telegram bindings, OTP/email delivery logs, audit logs, affiliate)
  - Direct field-by-field editor, manual user creation, brute-force unlock, password reset,
    session revocation, OAuth/Telegram unlinking, credential verification/cleanup
  - Flexible subscription gifting, extension, bot-addon toggling, and status control
"""

import secrets
import datetime
from typing import Any, Dict, List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.auth_utils import hash_password, revoke_user_tokens
from core.vault.crypto import decrypt_secret, mask_secret
from core.vault.database import get_db
from core.vault.models import (
    AffiliatePayout,
    AffiliateReferral,
    EmailOtp,
    ExternalIdentity,
    OutboundEmailLog,
    Subscription,
    SupportMessage,
    TelegramLink,
    User,
    UserExchangeCredential,
    UserNotificationSettings,
    UserTradingSettings,
    VaultAuditLog,
    ensure_aware,
    get_utc_now,
)
from core.vault.service import VaultService
from api.routes.admin_routes import require_admin_user

router = APIRouter(prefix="/api/v1/admin/users", tags=["Admin Users & Troubleshooting"])
logger = logging.getLogger(__name__)



# ==============================================================================
# SHARED DIAGNOSTIC & HELPER LOGIC
# ==============================================================================

def _detect_user_issues(
    user: User,
    subs: List[Subscription],
    creds: List[UserExchangeCredential],
    trading_settings: List[UserTradingSettings],
    failed_emails_count: int,
    now: datetime.datetime,
) -> List[Dict[str, Any]]:
    """Detects actionable account, subscription, bot, and email delivery issues."""
    issues: List[Dict[str, Any]] = []

    locked_until = ensure_aware(user.locked_until)
    if (locked_until and locked_until > now) or (user.failed_login_attempts or 0) >= 5:
        issues.append({
            "code": "account_locked",
            "severity": "critical",
            "title_fa": "حساب قفل شده (خطای ورود مکرر)",
            "title_en": "Account Locked (Brute-Force)",
            "description_fa": f"تعداد تلاش ناموفق: {user.failed_login_attempts or 0}. کاربر امکان ورود ندارد.",
            "fix_action": "unlock",
            "fix_label_fa": "رفع قفل آنی",
            "fix_label_en": "Unlock Account",
        })

    if not user.is_active:
        issues.append({
            "code": "account_disabled",
            "severity": "critical",
            "title_fa": "حساب غیرفعال / مسدود شده",
            "title_en": "Account Suspended",
            "description_fa": "وضعیت کاربر غیرفعال (is_active=false) است و اجازه ورود ندارد.",
            "fix_action": "activate",
            "fix_label_fa": "فعال‌سازی حساب",
            "fix_label_en": "Activate",
        })

    if not user.is_verified:
        issues.append({
            "code": "unverified_email",
            "severity": "warning",
            "title_fa": "ایمیل تایید نشده",
            "title_en": "Unverified Email",
            "description_fa": "کاربر هنوز کد تایید ایمیل را ثبت نکرده است.",
            "fix_action": "verify_email",
            "fix_label_fa": "تایید دستی ایمیل",
            "fix_label_en": "Force Verify",
        })

    active_subs = [
        s for s in subs
        if s.payment_status == "active" and (ensure_aware(s.expires_at) or now) > now
    ]
    has_active_bot_addon = any(bool(s.has_bot_addon) for s in active_subs)
    active_creds = [c for c in creds if c.is_active]
    active_bots = [ts for ts in trading_settings if ts.bot_enabled]

    if active_bots and not has_active_bot_addon:
        issues.append({
            "code": "bot_without_addon",
            "severity": "critical",
            "title_fa": "ربات روشن ولی فاقد اشتراک افزونه ربات",
            "title_en": "Bot Enabled Without Addon",
            "description_fa": "تنظیمات ربات کاربر فعال است اما اشتراک فعال با افزونه اتوترید ندارد؛ ربات معامله باز نمی‌کند.",
            "fix_action": "grant_sub",
            "fix_label_fa": "اعطای/تمدید افزونه ربات",
            "fix_label_en": "Grant Bot Addon",
        })

    if active_bots and not active_creds:
        issues.append({
            "code": "bot_without_exchange",
            "severity": "warning",
            "title_fa": "ربات روشن ولی فاقد کلید صرافی فعال",
            "title_en": "Bot Enabled Without Exchange Key",
            "description_fa": "کاربر ربات را روشن کرده اما API صرافی فعالی در خزانه ثبت نکرده است.",
            "fix_action": None,
            "fix_label_fa": None,
            "fix_label_en": None,
        })

    # Verify vault decryption integrity
    corrupted_creds = []
    for c in creds:
        try:
            decrypt_secret(c.encrypted_api_key)
            decrypt_secret(c.encrypted_secret_key)
        except Exception as exc:
            logger.debug("suppressed exception in admin_users_routes.py: %s", exc)
            corrupted_creds.append(c.exchange_id)
    if corrupted_creds:
        issues.append({
            "code": "corrupted_credential",
            "severity": "critical",
            "title_fa": "خطای رمزگشایی کلید صرافی در خزانه",
            "title_en": "Vault Decryption Error",
            "description_fa": f"کلیدهای صرافی ({', '.join(corrupted_creds)}) قابل رمزگشایی نیستند؛ احتمالاً نیاز به ثبت مجدد دارند.",
            "fix_action": None,
            "fix_label_fa": None,
            "fix_label_en": None,
        })

    if failed_emails_count > 0:
        issues.append({
            "code": "email_delivery_failed",
            "severity": "warning",
            "title_fa": f"خطا در ارسال ایمیل ({failed_emails_count} مورد ناموفق)",
            "title_en": f"Email Delivery Failures ({failed_emails_count})",
            "description_fa": "ایمیل‌های سیستمی یا OTP اخیر به این آدرس با خطای ارسال مواجه شده‌اند.",
            "fix_action": None,
            "fix_label_fa": None,
            "fix_label_en": None,
        })

    if user.auth_provider == "email_manual" and not user.password_hash:
        issues.append({
            "code": "missing_password_manual",
            "severity": "info",
            "title_fa": "کاربر فاقد رمز عبور ثبت‌شده",
            "title_en": "No Password Hash Set",
            "description_fa": "نوع عضویت دستی است اما رمز عبور ندارد؛ تنها با کد OTP یا تنظیم رمز جدید می‌تواند وارد شود.",
            "fix_action": "reset_password",
            "fix_label_fa": "تنظیم رمز عبور جدید",
            "fix_label_en": "Set Password",
        })

    return issues


async def _record_admin_audit(
    db: AsyncSession,
    user_id: str,
    action: str,
    details: str,
    admin_email: str,
    exchange_id: Optional[str] = None,
) -> None:
    db.add(VaultAuditLog(
        user_id=user_id,
        exchange_id=exchange_id,
        action=action,
        details=f"[ADMIN:{admin_email}] {details}",
    ))


# ==============================================================================
# REQUEST SCHEMAS
# ==============================================================================

class AdminCreateUserRequest(BaseModel):
    email: str = Field(..., min_length=5, max_length=255)
    full_name: Optional[str] = Field(None, max_length=255)
    password: Optional[str] = Field(None, min_length=8, max_length=128)
    role: str = Field("user", pattern="^(user|admin)$")
    is_verified: bool = True
    is_active: bool = True
    auth_provider: str = "admin_created"
    grant_plan_code: Optional[str] = None
    grant_days: Optional[int] = Field(None, ge=1, le=3650)
    grant_bot_addon: bool = False


class AdminUpdateUserRequest(BaseModel):
    email: Optional[str] = Field(None, min_length=5, max_length=255)
    full_name: Optional[str] = Field(None, max_length=255)
    first_name: Optional[str] = Field(None, max_length=128)
    last_name: Optional[str] = Field(None, max_length=128)
    role: Optional[str] = Field(None, pattern="^(user|admin)$")
    is_verified: Optional[bool] = None
    is_active: Optional[bool] = None
    auth_provider: Optional[str] = Field(None, max_length=50)
    referral_code: Optional[str] = Field(None, max_length=16)
    referred_by_code: Optional[str] = Field(None, max_length=16)
    payout_wallet_address: Optional[str] = Field(None, max_length=255)
    payout_wallet_currency: Optional[str] = Field(None, max_length=30)
    payout_wallet_network: Optional[str] = Field(None, max_length=50)


class UserAdminActionRequest(BaseModel):
    action: str = Field(
        ...,
        description="unlock | activate | verify_email | toggle_active | reset_password | revoke_sessions | unlink_identity | unlink_telegram | toggle_bot | test_credential | toggle_credential | delete_credential",
    )
    new_password: Optional[str] = Field(None, min_length=8, max_length=128)
    target_id: Optional[int] = None
    exchange_id: Optional[str] = None
    label: Optional[str] = "Primary"
    value: Optional[bool] = None


class GrantSubscriptionRequest(BaseModel):
    plan_code: str = Field("1m", max_length=20)
    plan_title: Optional[str] = Field(None, max_length=100)
    duration_days: int = Field(30, ge=1, le=3650)
    has_bot_addon: bool = False
    payment_method: str = Field("admin_grant", max_length=50)
    price_usdt: str = "0.0"
    price_toman: int = Field(0, ge=0)
    tx_hash: Optional[str] = Field(None, max_length=255)


class PatchSubscriptionRequest(BaseModel):
    extend_days: Optional[int] = Field(None, ge=-365, le=3650)
    has_bot_addon: Optional[bool] = None
    payment_status: Optional[str] = Field(None, pattern="^(active|pending|expired|cancelled)$")
    expires_at: Optional[str] = None


# ==============================================================================
# ENDPOINTS
# ==============================================================================

@router.get("")
async def list_platform_users(
    q: Optional[str] = Query(None, description="Search email, ID, full_name, referral_code"),
    role: str = Query("all", description="all | user | admin"),
    verified: str = Query("all", description="all | yes | no"),
    active: str = Query("all", description="all | yes | no"),
    locked: str = Query("all", description="all | yes | no"),
    sub_status: str = Query("all", description="all | active | expired | none"),
    bot_enabled: str = Query("all", description="all | yes | no"),
    has_issues: str = Query("all", description="all | yes"),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Comprehensive searchable & filterable directory of all platform users with issue flags."""
    now = get_utc_now()
    stmt = select(User).order_by(desc(User.created_at))

    if q and q.strip():
        like = f"%{q.strip()}%"
        stmt = stmt.where(or_(
            User.email.ilike(like),
            User.id.ilike(like),
            User.full_name.ilike(like),
            User.referral_code.ilike(like),
            User.referred_by_code.ilike(like),
            User.payout_wallet_address.ilike(like),
        ))

    if role in ("user", "admin"):
        stmt = stmt.where(User.role == role)
    if verified == "yes":
        stmt = stmt.where(User.is_verified == True)
    elif verified == "no":
        stmt = stmt.where(User.is_verified == False)
    if active == "yes":
        stmt = stmt.where(User.is_active == True)
    elif active == "no":
        stmt = stmt.where(User.is_active == False)

    all_matching_users = (await db.execute(stmt)).scalars().all()
    if not all_matching_users:
        return {
            "status": "success",
            "total": 0,
            "page": page,
            "page_size": page_size,
            "summary": {
                "total_users": 0,
                "locked_users": 0,
                "active_subs": 0,
                "active_bots": 0,
                "users_with_issues": 0,
            },
            "users": [],
        }

    user_ids = [u.id for u in all_matching_users]
    user_emails = [u.email.lower() for u in all_matching_users if u.email]

    # Batch load related records cleanly
    subs_rows = (await db.execute(
        select(Subscription).where(Subscription.user_id.in_(user_ids))
    )).scalars().all()
    subs_by_user: Dict[str, List[Subscription]] = {}
    for s in subs_rows:
        subs_by_user.setdefault(s.user_id, []).append(s)

    creds_rows = (await db.execute(
        select(UserExchangeCredential).where(UserExchangeCredential.user_id.in_(user_ids))
    )).scalars().all()
    creds_by_user: Dict[str, List[UserExchangeCredential]] = {}
    for c in creds_rows:
        creds_by_user.setdefault(c.user_id, []).append(c)

    ts_rows = (await db.execute(
        select(UserTradingSettings).where(UserTradingSettings.user_id.in_(user_ids))
    )).scalars().all()
    ts_by_user: Dict[str, List[UserTradingSettings]] = {}
    for t in ts_rows:
        ts_by_user.setdefault(t.user_id, []).append(t)

    tg_rows = (await db.execute(
        select(TelegramLink).where(TelegramLink.user_id.in_(user_ids), TelegramLink.is_active == True)
    )).scalars().all()
    tg_by_user: Dict[str, List[TelegramLink]] = {}
    for tg in tg_rows:
        tg_by_user.setdefault(tg.user_id, []).append(tg)

    failed_email_counts: Dict[str, int] = {}
    if user_emails:
        fe_rows = (await db.execute(
            select(OutboundEmailLog.recipient_email, func.count(OutboundEmailLog.id))
            .where(
                func.lower(OutboundEmailLog.recipient_email).in_(user_emails),
                OutboundEmailLog.status == "failed",
            )
            .group_by(OutboundEmailLog.recipient_email)
        )).all()
        for em, cnt in fe_rows:
            if em:
                failed_email_counts[em.lower()] = int(cnt or 0)

    enriched = []
    locked_total = 0
    active_subs_total = 0
    active_bots_total = 0
    issues_total = 0

    for u in all_matching_users:
        u_subs = subs_by_user.get(u.id, [])
        u_creds = creds_by_user.get(u.id, [])
        u_ts = ts_by_user.get(u.id, [])
        u_tg = tg_by_user.get(u.id, [])
        fe_count = failed_email_counts.get((u.email or "").lower(), 0)

        active_subs = [
            s for s in u_subs
            if s.payment_status == "active" and (ensure_aware(s.expires_at) or now) > now
        ]
        latest_sub = sorted(u_subs, key=lambda x: ensure_aware(x.expires_at) or now, reverse=True)[0] if u_subs else None
        computed_sub_state = "active" if active_subs else ("expired" if u_subs else "none")
        is_bot_on = any(ts.bot_enabled for ts in u_ts)
        locked_until = ensure_aware(u.locked_until)
        is_locked = bool((locked_until and locked_until > now) or (u.failed_login_attempts or 0) >= 5)

        issues = _detect_user_issues(u, u_subs, u_creds, u_ts, fe_count, now)

        if is_locked:
            locked_total += 1
        if active_subs:
            active_subs_total += 1
        if is_bot_on:
            active_bots_total += 1
        if issues:
            issues_total += 1

        # Apply secondary filters
        if locked == "yes" and not is_locked:
            continue
        if locked == "no" and is_locked:
            continue
        if sub_status in ("active", "expired", "none") and computed_sub_state != sub_status:
            continue
        if bot_enabled == "yes" and not is_bot_on:
            continue
        if bot_enabled == "no" and is_bot_on:
            continue
        if has_issues == "yes" and not issues:
            continue

        enriched.append({
            "id": u.id,
            "email": u.email,
            "full_name": u.full_name,
            "auth_provider": u.auth_provider,
            "role": u.role,
            "is_verified": bool(u.is_verified),
            "is_active": bool(u.is_active),
            "is_locked": is_locked,
            "failed_login_attempts": u.failed_login_attempts or 0,
            "referral_code": u.referral_code,
            "referred_by_code": u.referred_by_code,
            "subscription_status": computed_sub_state,
            "active_plan_title": active_subs[0].plan_title if active_subs else (latest_sub.plan_title if latest_sub else None),
            "has_bot_addon": any(s.has_bot_addon for s in active_subs),
            "sub_expires_at": (active_subs[0].expires_at if active_subs else (latest_sub.expires_at if latest_sub else None)),
            "bot_enabled": is_bot_on,
            "active_exchanges_count": len([c for c in u_creds if c.is_active]),
            "telegram_linked": bool(u_tg),
            "telegram_username": u_tg[0].tg_username if u_tg else None,
            "issues_count": len(issues),
            "issues": issues,
            "created_at": u.created_at.isoformat() if u.created_at else None,
        })

    # Convert datetimes safely for JSON
    for item in enriched:
        if item["sub_expires_at"] is not None:
            item["sub_expires_at"] = item["sub_expires_at"].isoformat()

    total_filtered = len(enriched)
    start = (page - 1) * page_size
    paginated = enriched[start:start + page_size]

    return {
        "status": "success",
        "total": total_filtered,
        "page": page,
        "page_size": page_size,
        "summary": {
            "total_users": len(all_matching_users),
            "locked_users": locked_total,
            "active_subs": active_subs_total,
            "active_bots": active_bots_total,
            "users_with_issues": issues_total,
        },
        "users": paginated,
    }


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_platform_user(
    req: AdminCreateUserRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Allows superadmin to manually provision a new user account (with optional initial plan)."""
    clean_email = req.email.lower().strip()
    existing = (await db.execute(select(User).where(func.lower(User.email) == clean_email))).scalar_one_or_none()
    if existing:
        raise HTTPException(status_code=409, detail="کاربری با این ایمیل از قبل در سامانه ثبت شده است.")

    user_id = f"usr_adm_{secrets.token_hex(6)}"
    ref_code = f"IBO-{secrets.token_hex(3).upper()}"
    new_user = User(
        id=user_id,
        email=clean_email,
        full_name=req.full_name,
        password_hash=hash_password(req.password) if req.password else None,
        role=req.role,
        is_verified=req.is_verified,
        is_active=req.is_active,
        auth_provider=req.auth_provider,
        referral_code=ref_code,
    )
    db.add(new_user)

    if req.grant_days and req.grant_days > 0:
        now = get_utc_now()
        db.add(Subscription(
            user_id=user_id,
            plan_code=req.grant_plan_code or f"{req.grant_days}d",
            plan_title=f"اشتراک مدیریتی ({req.grant_days} روزه)",
            has_bot_addon=req.grant_bot_addon,
            price_usdt="0.0",
            price_toman=0,
            payment_method="admin_grant",
            payment_status="active",
            starts_at=now,
            expires_at=now + datetime.timedelta(days=req.grant_days),
        ))

    await _record_admin_audit(db, user_id, "CREATE", f"Admin manually provisioned account {clean_email} (role={req.role})", admin.email)
    await db.commit()

    return {
        "status": "success",
        "message": f"حساب کاربری «{clean_email}» با موفقیت ایجاد شد.",
        "user": {"id": user_id, "email": clean_email, "role": req.role, "referral_code": ref_code},
    }


@router.get("/{user_id}/dossier")
async def get_full_user_dossier(
    user_id: str,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Returns a complete 360-degree diagnostic and management dossier for any user."""
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر یافت نشد.")

    now = get_utc_now()

    subs = (await db.execute(
        select(Subscription).where(Subscription.user_id == user_id).order_by(desc(Subscription.created_at))
    )).scalars().all()

    creds = (await db.execute(
        select(UserExchangeCredential).where(UserExchangeCredential.user_id == user_id).order_by(desc(UserExchangeCredential.updated_at))
    )).scalars().all()

    trading_settings = (await db.execute(
        select(UserTradingSettings).where(UserTradingSettings.user_id == user_id)
    )).scalars().all()

    identities = (await db.execute(
        select(ExternalIdentity).where(ExternalIdentity.user_id == user_id)
    )).scalars().all()

    tg_links = (await db.execute(
        select(TelegramLink).where(TelegramLink.user_id == user_id)
    )).scalars().all()

    notif_settings = (await db.execute(
        select(UserNotificationSettings).where(UserNotificationSettings.user_id == user_id)
    )).scalar_one_or_none()

    audits = (await db.execute(
        select(VaultAuditLog).where(VaultAuditLog.user_id == user_id).order_by(desc(VaultAuditLog.timestamp)).limit(40)
    )).scalars().all()

    email_logs = (await db.execute(
        select(OutboundEmailLog)
        .where(func.lower(OutboundEmailLog.recipient_email) == (user.email or "").lower())
        .order_by(desc(OutboundEmailLog.created_at))
        .limit(25)
    )).scalars().all()

    otps = (await db.execute(
        select(EmailOtp)
        .where(func.lower(EmailOtp.email) == (user.email or "").lower())
        .order_by(desc(EmailOtp.created_at))
        .limit(10)
    )).scalars().all()

    tickets = (await db.execute(
        select(SupportMessage)
        .where(or_(SupportMessage.user_id == user_id, func.lower(SupportMessage.sender_email) == (user.email or "").lower()))
        .order_by(desc(SupportMessage.created_at))
        .limit(20)
    )).scalars().all()

    referrals = (await db.execute(
        select(AffiliateReferral).where(AffiliateReferral.referrer_user_id == user_id).order_by(desc(AffiliateReferral.created_at)).limit(30)
    )).scalars().all()

    payouts = (await db.execute(
        select(AffiliatePayout).where(AffiliatePayout.user_id == user_id).order_by(desc(AffiliatePayout.created_at))
    )).scalars().all()

    failed_email_count = sum(1 for e in email_logs if e.status == "failed")
    issues = _detect_user_issues(user, subs, creds, trading_settings, failed_email_count, now)

    creds_out = []
    for c in creds:
        decrypt_ok = True
        masked_api = "***"
        try:
            raw_api = decrypt_secret(c.encrypted_api_key)
            decrypt_secret(c.encrypted_secret_key)
            masked_api = mask_secret(raw_api)
        except Exception as exc:
            logger.debug("suppressed exception in admin_users_routes.py: %s", exc)
            decrypt_ok = False
        creds_out.append({
            "id": c.id,
            "exchange_id": c.exchange_id,
            "label": c.label,
            "api_key_masked": masked_api,
            "has_passphrase": bool(c.encrypted_passphrase),
            "testnet": bool(c.testnet),
            "is_active": bool(c.is_active),
            "decrypt_ok": decrypt_ok,
            "last_verified_at": c.last_verified_at.isoformat() if c.last_verified_at else None,
            "updated_at": c.updated_at.isoformat() if c.updated_at else None,
        })

    total_earned = sum(float(r.commission_amount_usdt or 0.0) for r in referrals if r.status == "converted")
    total_paid = sum(float(p.amount_usdt or 0.0) for p in payouts if p.status == "completed")

    locked_until = ensure_aware(user.locked_until)
    return {
        "status": "success",
        "user": {
            "id": user.id,
            "email": user.email,
            "full_name": user.full_name,
            "first_name": user.first_name,
            "last_name": user.last_name,
            "avatar_url": user.avatar_url,
            "auth_provider": user.auth_provider,
            "role": user.role,
            "is_verified": bool(user.is_verified),
            "is_active": bool(user.is_active),
            "has_password": bool(user.password_hash),
            "failed_login_attempts": user.failed_login_attempts or 0,
            "locked_until": locked_until.isoformat() if locked_until else None,
            "is_locked": bool((locked_until and locked_until > now) or (user.failed_login_attempts or 0) >= 5),
            "referral_code": user.referral_code,
            "referred_by_code": user.referred_by_code,
            "payout_wallet_address": user.payout_wallet_address,
            "payout_wallet_currency": user.payout_wallet_currency,
            "payout_wallet_network": user.payout_wallet_network,
            "created_at": user.created_at.isoformat() if user.created_at else None,
            "updated_at": user.updated_at.isoformat() if user.updated_at else None,
        },
        "issues": issues,
        "subscriptions": [
            {
                "id": s.id,
                "plan_code": s.plan_code,
                "plan_title": s.plan_title,
                "has_bot_addon": bool(s.has_bot_addon),
                "price_usdt": s.price_usdt,
                "price_toman": s.price_toman,
                "payment_method": s.payment_method,
                "tx_hash": s.tx_hash,
                "payment_status": s.payment_status,
                "starts_at": s.starts_at.isoformat() if s.starts_at else None,
                "expires_at": s.expires_at.isoformat() if s.expires_at else None,
                "is_currently_valid": bool(s.payment_status == "active" and (ensure_aware(s.expires_at) or now) > now),
            }
            for s in subs
        ],
        "credentials": creds_out,
        "trading_settings": [
            {
                "id": ts.id,
                "exchange_id": ts.exchange_id,
                "bot_enabled": bool(ts.bot_enabled),
                "capital_allocation_pct": ts.capital_allocation_pct,
                "market_type": ts.market_type,
                "auto_convert_to_usdt": bool(ts.auto_convert_to_usdt),
                "updated_at": ts.updated_at.isoformat() if ts.updated_at else None,
            }
            for ts in trading_settings
        ],
        "external_identities": [
            {
                "id": ei.id,
                "provider": ei.provider,
                "issuer": ei.issuer,
                "subject_preview": ei.subject[:12] + "..." if len(ei.subject or "") > 12 else ei.subject,
                "email_at_link": ei.email_at_link,
                "created_at": ei.created_at.isoformat() if ei.created_at else None,
                "last_seen_at": ei.last_seen_at.isoformat() if ei.last_seen_at else None,
            }
            for ei in identities
        ],
        "telegram_links": [
            {
                "id": tl.id,
                "chat_id": tl.chat_id,
                "tg_username": tl.tg_username,
                "tg_first_name": tl.tg_first_name,
                "is_active": bool(tl.is_active),
                "last_sent_at": tl.last_sent_at.isoformat() if tl.last_sent_at else None,
            }
            for tl in tg_links
        ],
        "notification_settings": {
            "tg_channel_enabled": bool(notif_settings.tg_channel_enabled),
            "tg_bot_enabled": bool(notif_settings.tg_bot_enabled),
            "push_enabled": bool(notif_settings.push_enabled),
            "min_confidence": notif_settings.min_confidence,
            "market_filter": notif_settings.market_filter,
        } if notif_settings else None,
        "audit_logs": [
            {
                "id": a.id,
                "action": a.action,
                "exchange_id": a.exchange_id,
                "details": a.details,
                "ip_address": a.ip_address,
                "timestamp": a.timestamp.isoformat() if a.timestamp else None,
            }
            for a in audits
        ],
        "email_logs": [
            {
                "id": e.id,
                "email_type": e.email_type,
                "sender_email": e.sender_email,
                "subject": e.subject,
                "status": e.status,
                "delivery_channel": e.delivery_channel,
                "error_detail": e.error_detail,
                "created_at": e.created_at.isoformat() if e.created_at else None,
            }
            for e in email_logs
        ],
        "recent_otps": [
            {
                "id": o.id,
                "is_verified": bool(o.is_verified),
                "code_hint": (o.code[:2] + "****") if o.code and len(o.code) >= 2 else "******",
                "expires_at": o.expires_at.isoformat() if o.expires_at else None,
                "created_at": o.created_at.isoformat() if o.created_at else None,
            }
            for o in otps
        ],
        "support_tickets": [
            {
                "id": t.id,
                "subject": t.subject,
                "status": t.status,
                "message": t.message,
                "reply_text": t.reply_text,
                "created_at": t.created_at.isoformat() if t.created_at else None,
            }
            for t in tickets
        ],
        "affiliate": {
            "total_earned_usdt": round(total_earned, 2),
            "total_paid_usdt": round(total_paid, 2),
            "pending_balance_usdt": round(max(0.0, total_earned - total_paid), 2),
            "referrals_count": len(referrals),
            "conversions_count": sum(1 for r in referrals if r.status == "converted"),
        },
    }


@router.put("/{user_id}")
async def update_platform_user(
    user_id: str,
    req: AdminUpdateUserRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Flexible user field editor with uniqueness validation and self-lockout guard."""
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر یافت نشد.")

    # Self-lockout safety guard
    if user.id == admin.id:
        if req.role is not None and req.role != "admin":
            raise HTTPException(status_code=400, detail="نمی‌توانید نقش مدیر ارشد خود را تنزل دهید.")
        if req.is_active is False:
            raise HTTPException(status_code=400, detail="نمی‌توانید حساب فعال فعلی خود را غیرفعال کنید.")

    changed_fields: List[str] = []

    if req.email is not None:
        clean_email = req.email.lower().strip()
        if clean_email != (user.email or "").lower():
            dup = (await db.execute(select(User).where(func.lower(User.email) == clean_email, User.id != user_id))).scalar_one_or_none()
            if dup:
                raise HTTPException(status_code=409, detail="این ایمیل قبلاً توسط کاربر دیگری ثبت شده است.")
            user.email = clean_email
            changed_fields.append("email")

    if req.referral_code is not None:
        clean_ref = req.referral_code.strip().upper()
        if clean_ref and clean_ref != (user.referral_code or ""):
            dup_ref = (await db.execute(select(User).where(User.referral_code == clean_ref, User.id != user_id))).scalar_one_or_none()
            if dup_ref:
                raise HTTPException(status_code=409, detail="این کد معرف قبلاً تخصیص یافته است.")
            user.referral_code = clean_ref
            changed_fields.append("referral_code")

    for field in [
        "full_name", "first_name", "last_name", "role", "is_verified", "is_active",
        "auth_provider", "referred_by_code", "payout_wallet_address",
        "payout_wallet_currency", "payout_wallet_network",
    ]:
        val = getattr(req, field)
        if val is not None and getattr(user, field) != val:
            setattr(user, field, val)
            changed_fields.append(field)

    if changed_fields:
        await _record_admin_audit(db, user.id, "UPDATE", f"Updated user fields: {', '.join(changed_fields)}", admin.email)
        await db.commit()

    return {
        "status": "success",
        "message": f"اطلاعات کاربر «{user.email}» با موفقیت به‌روزرسانی شد.",
        "changed_fields": changed_fields,
    }


@router.post("/{user_id}/actions")
async def execute_user_admin_action(
    user_id: str,
    req: UserAdminActionRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Executes targeted troubleshooting, security, and bot actions on a user account."""
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر مورد نظر یافت نشد.")

    act = req.action

    if act == "unlock":
        user.failed_login_attempts = 0
        user.locked_until = None
        await _record_admin_audit(db, user.id, "UPDATE", "Unlocked account and cleared failed login attempts", admin.email)
        await db.commit()
        return {"status": "success", "message": "قفل حساب کاربری رفع و خطاهای ورود صفر شد."}

    elif act == "activate":
        user.is_active = True
        await _record_admin_audit(db, user.id, "UPDATE", "Activated suspended account", admin.email)
        await db.commit()
        return {"status": "success", "message": "حساب کاربری با موفقیت فعال شد."}

    elif act == "verify_email":
        user.is_verified = True
        await _record_admin_audit(db, user.id, "UPDATE", "Force-verified user email address", admin.email)
        await db.commit()
        return {"status": "success", "message": "ایمیل کاربر به صورت دستی تایید شد."}

    elif act == "toggle_active":
        if user.id == admin.id and user.is_active:
            raise HTTPException(status_code=400, detail="نمی‌توانید حساب مدیر خود را غیرفعال کنید.")
        user.is_active = not bool(user.is_active) if req.value is None else bool(req.value)
        await _record_admin_audit(db, user.id, "UPDATE", f"Set is_active={user.is_active}", admin.email)
        await db.commit()
        return {"status": "success", "message": f"وضعیت حساب به «{'فعال' if user.is_active else 'غیرفعال'}» تغییر یافت."}

    elif act == "reset_password":
        if not req.new_password or len(req.new_password) < 8:
            raise HTTPException(status_code=400, detail="رمز عبور جدید باید حداقل ۸ کاراکتر باشد.")
        user.password_hash = hash_password(req.new_password)
        user.failed_login_attempts = 0
        user.locked_until = None
        revoke_user_tokens(user.id)
        await _record_admin_audit(db, user.id, "UPDATE", "Admin reset user password and revoked old JWT sessions", admin.email)
        await db.commit()
        return {"status": "success", "message": "رمز عبور جدید تنظیم شد و تمام نشست‌های قبلی کاربر باطل گردید."}

    elif act == "revoke_sessions":
        epoch = revoke_user_tokens(user.id)
        await _record_admin_audit(db, user.id, "UPDATE", f"Revoked all active user JWT tokens (epoch={epoch})", admin.email)
        await db.commit()
        return {"status": "success", "message": "تمامی توکن‌ها و نشست‌های فعال کاربر باطل شدند."}

    elif act == "unlink_identity":
        if not req.target_id:
            raise HTTPException(status_code=400, detail="شناسه هویت (target_id) الزامی است.")
        ei = (await db.execute(select(ExternalIdentity).where(ExternalIdentity.id == req.target_id, ExternalIdentity.user_id == user.id))).scalar_one_or_none()
        if not ei:
            raise HTTPException(status_code=404, detail="هویت متصل یافت نشد.")
        prov = ei.provider
        await db.delete(ei)
        await _record_admin_audit(db, user.id, "DELETE", f"Unlinked external identity provider={prov}", admin.email)
        await db.commit()
        return {"status": "success", "message": f"اتصال احراز هویت ({prov}) حذف شد."}

    elif act == "unlink_telegram":
        if not req.target_id:
            raise HTTPException(status_code=400, detail="شناسه اتصال تلگرام الزامی است.")
        tl = (await db.execute(select(TelegramLink).where(TelegramLink.id == req.target_id, TelegramLink.user_id == user.id))).scalar_one_or_none()
        if not tl:
            raise HTTPException(status_code=404, detail="اتصال تلگرام یافت نشد.")
        chat_id = tl.chat_id
        await db.delete(tl)
        await _record_admin_audit(db, user.id, "DELETE", f"Unlinked Telegram chat_id={chat_id}", admin.email)
        await db.commit()
        return {"status": "success", "message": f"اتصال تلگرام ({chat_id}) با موفقیت حذف شد."}

    elif act == "toggle_bot":
        stmt = select(UserTradingSettings).where(UserTradingSettings.user_id == user.id)
        if req.target_id:
            stmt = stmt.where(UserTradingSettings.id == req.target_id)
        elif req.exchange_id:
            stmt = stmt.where(UserTradingSettings.exchange_id == req.exchange_id)
        ts = (await db.execute(stmt)).scalar_one_or_none()
        if not ts:
            raise HTTPException(status_code=404, detail="تنظیمات ربات برای کاربر یافت نشد.")
        ts.bot_enabled = not bool(ts.bot_enabled) if req.value is None else bool(req.value)
        await _record_admin_audit(db, user.id, "UPDATE", f"Toggled bot_enabled={ts.bot_enabled} on {ts.exchange_id}", admin.email, exchange_id=ts.exchange_id)
        await db.commit()
        return {"status": "success", "message": f"وضعیت ربات در {ts.exchange_id} به «{'روشن' if ts.bot_enabled else 'خاموش'}» تغییر یافت."}

    elif act == "test_credential":
        if not req.exchange_id:
            raise HTTPException(status_code=400, detail="نام صرافی الزامی است.")
        try:
            res = await VaultService.test_and_verify_credential(db, user.id, req.exchange_id, req.label or "Primary")
            await _record_admin_audit(db, user.id, "VERIFY", f"Admin verified exchange credential on {req.exchange_id}: OK", admin.email, exchange_id=req.exchange_id)
            await db.commit()
            return {"status": "success", "message": f"اتصال به صرافی {req.exchange_id} برقرار و تایید شد.", "details": res}
        except Exception as exc:
            return {"status": "error", "message": f"خطا در اتصال به {req.exchange_id}: {str(exc)}"}

    elif act == "toggle_credential":
        if not req.target_id:
            raise HTTPException(status_code=400, detail="شناسه کلید صرافی الزامی است.")
        cred = (await db.execute(select(UserExchangeCredential).where(UserExchangeCredential.id == req.target_id, UserExchangeCredential.user_id == user.id))).scalar_one_or_none()
        if not cred:
            raise HTTPException(status_code=404, detail="کلید صرافی یافت نشد.")
        cred.is_active = not bool(cred.is_active) if req.value is None else bool(req.value)
        await _record_admin_audit(db, user.id, "UPDATE", f"Set credential is_active={cred.is_active} on {cred.exchange_id}", admin.email, exchange_id=cred.exchange_id)
        await db.commit()
        return {"status": "success", "message": f"وضعیت کلید صرافی {cred.exchange_id} تغییر یافت."}

    elif act == "delete_credential":
        if not req.target_id:
            raise HTTPException(status_code=400, detail="شناسه کلید صرافی الزامی است.")
        cred = (await db.execute(select(UserExchangeCredential).where(UserExchangeCredential.id == req.target_id, UserExchangeCredential.user_id == user.id))).scalar_one_or_none()
        if not cred:
            raise HTTPException(status_code=404, detail="کلید صرافی یافت نشد.")
        ex_name = cred.exchange_id
        await db.delete(cred)
        await _record_admin_audit(db, user.id, "DELETE", f"Admin deleted credential {ex_name} ({cred.label})", admin.email, exchange_id=ex_name)
        await db.commit()
        return {"status": "success", "message": f"کلید صرافی {ex_name} حذف شد."}

    raise HTTPException(status_code=400, detail=f"عملیات نامعتبر: {act}")


@router.post("/{user_id}/subscriptions")
async def grant_user_subscription(
    user_id: str,
    req: GrantSubscriptionRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Grants a new active subscription (gift/manual/promo) directly to a user."""
    user = (await db.execute(select(User).where(User.id == user_id))).scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد.")

    now = get_utc_now()
    expires = now + datetime.timedelta(days=req.duration_days)
    title = req.plan_title or f"اشتراک تخصیصی ({req.duration_days} روزه)"

    sub = Subscription(
        user_id=user.id,
        plan_code=req.plan_code,
        plan_title=title,
        has_bot_addon=req.has_bot_addon,
        price_usdt=req.price_usdt,
        price_toman=req.price_toman,
        payment_method=req.payment_method,
        tx_hash=req.tx_hash,
        payment_status="active",
        starts_at=now,
        expires_at=expires,
    )
    db.add(sub)
    await _record_admin_audit(
        db,
        user.id,
        "CREATE",
        f"Granted subscription ({req.plan_code}, {req.duration_days}d, bot_addon={req.has_bot_addon})",
        admin.email,
    )
    await db.commit()
    await db.refresh(sub)

    return {
        "status": "success",
        "message": f"اشتراک {req.duration_days} روزه برای «{user.email}» با موفقیت ثبت و فعال شد.",
        "subscription_id": sub.id,
        "expires_at": sub.expires_at.isoformat(),
    }


@router.patch("/subscriptions/{sub_id}")
async def patch_subscription(
    sub_id: int,
    req: PatchSubscriptionRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Modifies an existing subscription: extend days, toggle bot addon, or change status."""
    sub = (await db.execute(select(Subscription).where(Subscription.id == sub_id))).scalar_one_or_none()
    if not sub:
        raise HTTPException(status_code=404, detail="اشتراک مورد نظر یافت نشد.")

    now = get_utc_now()
    changes: List[str] = []

    if req.extend_days is not None and req.extend_days != 0:
        base_dt = ensure_aware(sub.expires_at) or now
        if base_dt < now and req.extend_days > 0:
            base_dt = now
        sub.expires_at = base_dt + datetime.timedelta(days=req.extend_days)
        changes.append(f"extend_days={req.extend_days}")

    if req.expires_at is not None:
        try:
            parsed = datetime.datetime.fromisoformat(req.expires_at.replace("Z", "+00:00"))
            sub.expires_at = ensure_aware(parsed)
            changes.append(f"expires_at={req.expires_at}")
        except Exception as exc:
            raise HTTPException(status_code=400, detail=f"فرمت تاریخ انقضا نامعتبر است: {exc}")

    if req.has_bot_addon is not None and sub.has_bot_addon != req.has_bot_addon:
        sub.has_bot_addon = req.has_bot_addon
        changes.append(f"has_bot_addon={req.has_bot_addon}")

    if req.payment_status is not None and sub.payment_status != req.payment_status:
        sub.payment_status = req.payment_status
        changes.append(f"payment_status={req.payment_status}")

    if changes:
        await _record_admin_audit(
            db,
            sub.user_id,
            "UPDATE",
            f"Modified subscription #{sub.id}: {', '.join(changes)}",
            admin.email,
        )
        await db.commit()

    return {
        "status": "success",
        "message": f"تغییرات اشتراک #{sub.id} با موفقیت ذخیره شد.",
        "subscription": {
            "id": sub.id,
            "payment_status": sub.payment_status,
            "has_bot_addon": bool(sub.has_bot_addon),
            "expires_at": sub.expires_at.isoformat() if sub.expires_at else None,
        },
    }


class BulkUsersActionRequest(BaseModel):
    user_ids: List[str] = Field(..., min_length=1, max_length=100)
    action: str = Field(..., pattern="^(unlock|verify_email|activate|suspend)$")


@router.post("/bulk-action")
async def bulk_users_action(
    req: BulkUsersActionRequest,
    admin: User = Depends(require_admin_user),
    db: AsyncSession = Depends(get_db),
):
    """Executes safe bulk administrative actions across multiple selected users."""
    users = (await db.execute(select(User).where(User.id.in_(req.user_ids)))).scalars().all()
    if not users:
        raise HTTPException(status_code=404, detail="هیچ کاربری با شناسه‌های ارسال‌شده یافت نشد.")

    updated_count = 0
    skipped_self = False

    for u in users:
        if req.action == "unlock":
            u.failed_login_attempts = 0
            u.locked_until = None
            updated_count += 1
        elif req.action == "verify_email":
            u.is_verified = True
            updated_count += 1
        elif req.action == "activate":
            u.is_active = True
            updated_count += 1
        elif req.action == "suspend":
            if u.id == admin.id:
                skipped_self = True
                continue
            u.is_active = False
            updated_count += 1

        await _record_admin_audit(db, u.id, "UPDATE", f"Bulk admin action: {req.action}", admin.email)

    await db.commit()
    extra = " (حساب مدیر فعلی برای جلوگیری از قفل‌شدن مستثنی شد)" if skipped_self else ""
    return {
        "status": "success",
        "message": f"عملیات گروهی ({req.action}) روی {updated_count} کاربر اعمال شد.{extra}",
        "updated_count": updated_count,
    }
