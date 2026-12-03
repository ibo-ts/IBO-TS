import logging
"""Authentication endpoints — email OTP registration/login, JWT dependency,
profile/password/avatar management.

Google OAuth flows live in api.routes.auth_google; Telegram login flows live in
api.routes.auth_telegram. Their routers are re-exported here so app.py only has
to include this one router.
"""

import asyncio
import datetime
import secrets
import os
import re
import time
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, Header, status
from pydantic import BaseModel
from sqlalchemy import select, and_, delete
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, EmailOtp, get_utc_now, ensure_aware
from core.auth_utils import (
    hash_password, verify_password, create_access_token,
    verify_access_token, generate_otp_code, send_verification_email,
    create_refresh_token, verify_refresh_token, revoke_refresh_token,
    rotate_refresh_token,
    revoke_access_token, revoke_user_tokens,
)
from api.middleware.rate_limiter import rate_limit
from core.managed_auth import SupabaseVerifier
from core.managed_auth.provisioning import resolve_external_user, ExternalIdentityError
from core.affiliate_utils import assign_referral_code_if_needed, link_referred_user

# Sub-routers (no prefix of their own; this router supplies /api/v1/auth)
from api.routes.auth_google import router as google_router
from api.routes.auth_telegram import router as telegram_router

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Identity"])
router.include_router(google_router)
router.include_router(telegram_router)

# Re-exports so existing imports keep working:
#   from api.routes.auth_routes import provision_or_login_telegram_user
from api.routes.auth_telegram import provision_or_login_telegram_user  # noqa: F401,E402


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None
    ref: Optional[str] = None
    referral_code: Optional[str] = None


class VerifyOtpRequest(BaseModel):
    email: str
    code: str


class LoginRequest(BaseModel):
    email: str
    password: str


class ResendOtpRequest(BaseModel):
    email: str


class AuthResponse(BaseModel):
    status: str
    token: Optional[str] = None
    refresh_token: Optional[str] = None
    user: Optional[dict] = None
    message: str
    dev_otp: Optional[str] = None


async def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> User:
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
    elif request and request.cookies.get("ibots_session_jwt"):
        token = request.cookies.get("ibots_session_jwt")

    if not token:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="توکن اعتبارسنجی ارسال نشده است.")
    payload = verify_access_token(token)
    # Optional managed-auth bridge: Supabase tokens are accepted only when
    # explicitly enabled and only for an already-linked internal user.
    if not payload and os.getenv("SUPABASE_AUTH_ENABLED", "false").lower() in ("1", "true", "yes"):
        try:
            identity = await asyncio.to_thread(SupabaseVerifier().verify, token)
            user = await resolve_external_user(db, identity, allow_provision=False)
            if user:
                await db.commit()
                return user
        except (ValueError, ExternalIdentityError, OSError):
            pass
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="توکن منقضی شده یا نامعتبر است.")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="User not found or inactive.")
    return user


async def get_current_user_optional(
    request: Request,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> Optional[User]:
    """Like get_current_user but returns None instead of raising when no token is present."""
    token = None
    if authorization and authorization.startswith("Bearer "):
        token = authorization.split(" ", 1)[1]
    elif request and request.cookies.get("ibots_session_jwt"):
        token = request.cookies.get("ibots_session_jwt")

    if not token:
        return None
    payload = verify_access_token(token)
    if not payload and os.getenv("SUPABASE_AUTH_ENABLED", "false").lower() in ("1", "true", "yes"):
        try:
            identity = await asyncio.to_thread(SupabaseVerifier().verify, token)
            user = await resolve_external_user(db, identity, allow_provision=False)
            if user:
                await db.commit()
                return user
        except (ValueError, ExternalIdentityError, OSError):
            pass
    if not payload:
        return None
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        return None
    return user


async def _issue_email_otp(db: AsyncSession, email: str, full_name: str = "", domain: str = "ibo-ts.ir", purpose: str = "signup") -> tuple:
    """Create a fresh email OTP (replacing any prior code) and send it.
    Returns (message, dev_code) — dev_code is only set when SMTP failed."""
    code = generate_otp_code()
    await db.execute(delete(EmailOtp).where(EmailOtp.email == email))  # M3: one active code per email
    otp = EmailOtp(email=email, code=code, is_verified=False,
                   expires_at=get_utc_now() + datetime.timedelta(minutes=15))
    db.add(otp)
    await db.commit()
    sent = await asyncio.to_thread(send_verification_email, email, code, full_name, domain, purpose)
    app_env = os.getenv("APP_ENV", "production").lower()
    allow_dev_otp = (app_env not in ("production", "prod")) and (os.getenv("DEV_DEBUG_OTP", "false").lower() in ("true", "1"))
    if sent:
        return f"کد تایید به {email} ارسال شد.", None
    if allow_dev_otp:
        return f"کد تایید تستی: {code} (تنظیمات سرور SMTP در فایل .env تعریف نشده است)", code
    return f"کد تایید به {email} ارسال شد. لطفاً پوشه اینباکس یا اسپم را بررسی فرمایید.", None


class ForgotPasswordRequest(BaseModel):
    email: str


class ResetPasswordRequest(BaseModel):
    email: str
    code: str
    new_password: str


@router.post("/forgot-password", response_model=AuthResponse)
@rate_limit("auth_forgot_password", "3/minute")
async def forgot_password_request(req: ForgotPasswordRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()
    target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
    if not user:
        return AuthResponse(status="pending_verification", message=f"اگر این ایمیل در سامانه ثبت شده باشد، کد تایید ارسال گردید.")

    msg, dev_code = await _issue_email_otp(db, clean_email, user.full_name or "", domain=target_domain, purpose="forgot_password")
    return AuthResponse(status="pending_verification", message=msg, dev_otp=dev_code)


@router.post("/reset-password", response_model=AuthResponse)
@rate_limit("auth_reset_password", "5/minute")
async def reset_password_with_otp(req: ResetPasswordRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    if len(req.new_password) < 6:
        raise HTTPException(status_code=400, detail="رمز عبور باید حداقل 6 کاراکتر باشد.")
    now = get_utc_now()
    result = await db.execute(
        select(EmailOtp).where(and_(
            EmailOtp.email == clean_email,
            EmailOtp.code == req.code.strip(),
            EmailOtp.is_verified == False,
            EmailOtp.expires_at > now
        )).order_by(EmailOtp.id.desc()).limit(1)
    )
    otp = result.scalars().first()
    if not otp:
        raise HTTPException(status_code=400, detail="کد تایید نامعتبر یا منقضی شده است.")

    otp.is_verified = True
    res_user = await db.execute(select(User).where(User.email == clean_email))
    user = res_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد.")

    user.password_hash = hash_password(req.new_password)
    was_unverified = not bool(user.is_verified)
    user.is_verified = True
    if not user.referral_code:
        await assign_referral_code_if_needed(db, user)
    await db.commit()
    await db.refresh(user)

    if was_unverified and user.email:
        try:
            import asyncio
            from core.email_service import dispatch_welcome_email
            target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
            asyncio.create_task(asyncio.to_thread(
                dispatch_welcome_email,
                to_email=user.email,
                full_name=user.full_name or "",
                domain=target_domain,
            ))
        except Exception as exc:
            logger.warning("welcome email dispatch failed for %s: %s", user.email, exc)

    # Password reset invalidates every token issued before this moment.
    revoke_user_tokens(user.id)
    token = create_access_token(user.id, user.email, role=user.role or "user")
    refresh = create_refresh_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token, refresh_token=refresh,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role},
                        message="رمز عبور با موفقیت بازنشانی شد و وارد حساب شدید.")


@router.post("/register", response_model=AuthResponse)
@rate_limit("auth_register", "3/minute")
async def register_manual_email(req: RegisterRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="رمز عبور باید حداقل 6 کاراکتر باشد.")

    result = await db.execute(select(User).where(User.email == clean_email))
    existing = result.scalar_one_or_none()
    if existing and existing.is_verified:
        # Prevent account enumeration: return generic pending response.
        return AuthResponse(status="pending_verification", message="اگر اطلاعات وارد شده معتبر باشد، کد تایید ارسال خواهد شد.")

    if not existing:
        user_id = f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
        user = User(id=user_id, email=clean_email, auth_provider="email_manual",
                    full_name=req.full_name or clean_email.split("@")[0],
                    password_hash=hash_password(req.password), is_verified=False, is_active=True)
        await assign_referral_code_if_needed(db, user)

        incoming_ref = (
            req.ref or req.referral_code or
            request.query_params.get("ref") or
            request.cookies.get("ibo_ref") or
            request.headers.get("x-referral-code")
        )
        if incoming_ref:
            await link_referred_user(db, user, incoming_ref)

        db.add(user)
    else:
        existing.password_hash = hash_password(req.password)
        if not existing.referral_code:
            await assign_referral_code_if_needed(db, existing)
        incoming_ref = (
            req.ref or req.referral_code or
            request.query_params.get("ref") or
            request.cookies.get("ibo_ref") or
            request.headers.get("x-referral-code")
        )
        if incoming_ref and not existing.referred_by_code:
            await link_referred_user(db, existing, incoming_ref)

    target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
    msg, dev_code = await _issue_email_otp(db, clean_email, req.full_name or "", domain=target_domain)
    return AuthResponse(status="pending_verification", message=msg, dev_otp=dev_code)


@router.post("/verify-otp", response_model=AuthResponse)
@rate_limit("auth_otp_verify", "5/minute")
async def verify_email_otp(req: VerifyOtpRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    now = get_utc_now()
    result = await db.execute(
        select(EmailOtp).where(and_(
            EmailOtp.email == clean_email,
            EmailOtp.code == req.code.strip(),
            EmailOtp.is_verified == False,
            EmailOtp.expires_at > now
        )).order_by(EmailOtp.id.desc()).limit(1)
    )
    otp = result.scalars().first()
    if not otp:
        raise HTTPException(status_code=400, detail="کد تایید نامعتبر یا منقضی شده است.")

    otp.is_verified = True
    res_user = await db.execute(select(User).where(User.email == clean_email))
    user = res_user.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربر یافت نشد.")

    was_unverified = not bool(user.is_verified)
    user.is_verified = True
    if not user.referral_code:
        await assign_referral_code_if_needed(db, user)
    await db.commit()
    await db.refresh(user)

    if was_unverified and user.email:
        try:
            import asyncio
            from core.email_service import dispatch_welcome_email
            target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
            asyncio.create_task(asyncio.to_thread(
                dispatch_welcome_email,
                to_email=user.email,
                full_name=user.full_name or "",
                domain=target_domain,
            ))
        except Exception as exc:
            logger.warning("welcome email dispatch failed for %s: %s", user.email, exc)

    token = create_access_token(user.id, user.email, role=user.role or "user")
    refresh = create_refresh_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token, refresh_token=refresh,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role},
                        message="حساب کاربری تایید و فعال شد.")


class RefreshTokenRequest(BaseModel):
    refresh_token: str


@router.post("/refresh", response_model=AuthResponse)
@rate_limit("auth_refresh", "30/minute")
async def refresh_access_token(req: RefreshTokenRequest, request: Request, db: AsyncSession = Depends(get_db)):
    """Rotates refresh token and mints a fresh access token."""
    rotated = rotate_refresh_token(req.refresh_token)
    if not rotated:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="توکن تازه‌سازی نامعتبر یا منقضی شده است.",
        )
    result = await db.execute(select(User).where(User.id == rotated["user_id"]))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="User not found or inactive.")
    return AuthResponse(
        status="success",
        token=rotated["access_token"],
        refresh_token=rotated["refresh_token"],
        user={"id": user.id, "email": user.email, "full_name": user.full_name, "role": user.role},
        message="توکن دسترسی تازه‌سازی شد.",
    )


@router.post("/revoke", response_model=AuthResponse)
@rate_limit("auth_revoke", "10/minute")
async def revoke_token(req: RefreshTokenRequest, request: Request):
    """Revokes a refresh token so it can no longer mint access tokens."""
    revoked = revoke_refresh_token(req.refresh_token)
    return AuthResponse(
        status="success" if revoked else "error",
        message="توکن تازه‌سازی لغو شد." if revoked else "توکن قابل ل_go شدن نبود.",
    )


@router.post("/resend-otp", response_model=AuthResponse)
@rate_limit("auth_resend_otp", "3/10minutes")
async def resend_email_otp(req: ResendOtpRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()
    target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
    if not user or user.is_verified:
        # Generic response to prevent account enumeration.
        return AuthResponse(status="pending_verification", message="اگر حسابی با این ایمیل وجود داشته باشد، کد تایید ارسال خواهد شد.")

    msg, dev_code = await _issue_email_otp(db, clean_email, user.full_name or "", domain=target_domain)
    return AuthResponse(status="pending_verification", message="کد تایید جدید " + msg, dev_otp=dev_code)


@router.post("/login", response_model=AuthResponse)
@rate_limit("auth_login", "5/minute")
async def login_manual_email(req: LoginRequest, request: Request, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()

    # Account lockout check
    if user and user.locked_until and ensure_aware(user.locked_until) > get_utc_now():
        locked_time = ensure_aware(user.locked_until).strftime('%H:%M')
        raise HTTPException(
            status_code=403,
            detail=f"حساب به دلیل تلاش‌های مکرر قفل شده است. تا {locked_time} قابل ورود نیست.",
        )

    if not user or not user.password_hash or not verify_password(user.password_hash, req.password):
        # Increment failed attempts and lock if threshold reached
        if user:
            user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
            if user.failed_login_attempts >= 5:
                from datetime import timedelta as _timedelta
                user.locked_until = get_utc_now() + _timedelta(minutes=15)
            await db.commit()
        raise HTTPException(status_code=400, detail="ایمیل یا رمز عبور اشتباه است.")

    # Successful login: reset failed attempts
    user.failed_login_attempts = 0
    user.locked_until = None
    await db.commit()

    if not user.is_verified:
        target_domain = "ibo-ts.com" if "com" in (request.headers.get("host") or "").lower() else "ibo-ts.ir"
        otp_msg, dev_code = await _issue_email_otp(db, clean_email, user.full_name or "", domain=target_domain)
        return AuthResponse(status="pending_verification",
                            user={"email": clean_email},
                            message=f"حساب تایید نشده است. {otp_msg}",
                            dev_otp=dev_code)

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,
                            detail="حساب کاربری غیرفعال است. با پشتیبانی تماس بگیرید.")

    token = create_access_token(user.id, user.email, role=user.role or "user")
    refresh = create_refresh_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token, refresh_token=refresh,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role, "auth_provider": user.auth_provider},
                        message="ورود موفقیت‌آمیز.")


@router.get("/me")
async def get_my_profile(current_user: User = Depends(get_current_user), db: AsyncSession = Depends(get_db)):
    from core.vault.models import Subscription, UserTradingSettings, UserExchangeCredential
    now = get_utc_now()

    res_sub = await db.execute(
        select(Subscription).where(and_(
            Subscription.user_id == current_user.id,
            Subscription.payment_status == "active",
            Subscription.expires_at > now
        )).order_by(Subscription.expires_at.desc())
    )
    active_sub = res_sub.scalar_one_or_none()
    sub_info = None
    if active_sub:
        delta = ensure_aware(active_sub.expires_at) - now
        secs = max(0, int(delta.total_seconds()))
        sub_info = {
            "id": active_sub.id,
            "plan_code": active_sub.plan_code,
            "plan_title": active_sub.plan_title,
            "has_bot_addon": active_sub.has_bot_addon,
            "expires_at": active_sub.expires_at.isoformat(),
            "days_left": round(secs / 86400, 1),
            "payment_status": "active",
        }

    res_creds = await db.execute(
        select(UserExchangeCredential).where(UserExchangeCredential.user_id == current_user.id)
    )
    creds = res_creds.scalars().all()

    res_settings = await db.execute(
        select(UserTradingSettings).where(UserTradingSettings.user_id == current_user.id)
    )
    settings = res_settings.scalar_one_or_none()

    return {
        "status": "success",
        "user": {
            "id": current_user.id,
            "email": current_user.email,
            "full_name": current_user.full_name,
            "first_name": getattr(current_user, "first_name", None) or None,
            "last_name": getattr(current_user, "last_name", None) or None,
            "avatar_url": getattr(current_user, "avatar_url", None) or None,
            "role": current_user.role,
            "auth_provider": current_user.auth_provider,
            "is_verified": current_user.is_verified,
            "created_at": current_user.created_at.isoformat(),
        },
        "subscription": sub_info,
        "connected_exchanges": [
            {"exchange_id": c.exchange_id, "label": c.label, "is_active": c.is_active}
            for c in creds
        ],
        "trading_settings": {
            "bot_enabled": settings.bot_enabled if settings else False,
            "capital_allocation_pct": settings.capital_allocation_pct if settings else 1,
            "exchange_id": settings.exchange_id if settings else "nobitex",
            "market_type": settings.market_type if settings else "futures",
        },
    }


# ==================== PROFILE (name / avatar / password) ====================
_AVATARS_DIR = Path(__file__).resolve().parents[2] / "static" / "assets" / "avatars"
_PUBLIC_API_BASE = os.getenv("PUBLIC_API_BASE", "https://api.ibo-ts.com").rstrip("/")
_MAX_AVATAR_BYTES = 2 * 1024 * 1024
_IMG_EXTS = {"image/png": "png", "image/jpeg": "jpg", "image/jpg": "jpg", "image/webp": "webp"}


def _avatar_public_url(filename: str) -> str:
    return f"{_PUBLIC_API_BASE}/static/assets/avatars/{filename}"


def _safe_filename(user_id: str, ext: str) -> str:
    safe = re.sub(r"[^A-Za-z0-9_-]", "_", user_id)[:80] or "user"
    return f"{safe}.{ext}"


def _profile_dict(user: User) -> dict:
    return {
        "id": user.id,
        "email": user.email,
        "full_name": user.full_name,
        "first_name": getattr(user, "first_name", None) or None,
        "last_name": getattr(user, "last_name", None) or None,
        "avatar_url": getattr(user, "avatar_url", None) or None,
        "role": user.role,
        "auth_provider": user.auth_provider,
        "is_verified": user.is_verified,
        "created_at": user.created_at.isoformat(),
    }


class ProfileUpdateRequest(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None


class PasswordChangeRequest(BaseModel):
    current_password: Optional[str] = None
    new_password: str


class AvatarUploadRequest(BaseModel):
    image_base64: str
    content_type: Optional[str] = None


@router.patch("/me/profile")
async def update_my_profile(
    payload: ProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    first = (payload.first_name or "").strip()
    last = (payload.last_name or "").strip()
    if len(first) > 128 or len(last) > 128:
        raise HTTPException(status_code=400, detail="نام باید حداکثر 128 کاراکتر باشد")

    setattr(current_user, "first_name", first or None)
    setattr(current_user, "last_name", last or None)
    parts = [p for p in (first, last) if p]
    if parts:
        current_user.full_name = " ".join(parts) or current_user.full_name
    await db.commit()
    await db.refresh(current_user)
    return {"status": "success", "user": _profile_dict(current_user)}


@router.post("/me/password")
async def change_my_password(
    payload: PasswordChangeRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    new_pw = payload.new_password or ""
    if len(new_pw) < 8:
        raise HTTPException(status_code=400, detail="رمز عبور جدید باید حداقل 8 کاراکتر باشد")
    if len(new_pw) > 128:
        raise HTTPException(status_code=400, detail="رمز عبور جدید باید حداکثر 128 کاراکتر باشد")
    if new_pw.strip() == (payload.current_password or "").strip() and payload.current_password:
        raise HTTPException(status_code=400, detail="رمز جدید نباید با رمز فعلی یکسان باشد")

    if getattr(current_user, "password_hash", None):
        if not verify_password(current_user.password_hash, payload.current_password or ""):
            raise HTTPException(status_code=400, detail="رمز عبور فعلی نادرست است")

    current_user.password_hash = hash_password(new_pw)
    await db.commit()

    # Security notification is sent through the Cloudflare-native transport.
    # A failure never blocks the password change itself.
    try:
        from core.email_service import dispatch_password_change_alert

        dispatch_password_change_alert(
            current_user.email,
            full_name=current_user.full_name or "",
            domain=os.getenv("SITE_DOMAIN", "ibo-ts.ir"),
        )
    except Exception as exc:
        logger.warning("password change alert failed for %s: %s", current_user.email, exc)

    # Invalidate every token issued with the old password, then issue a fresh
    # pair so the caller that performed the change stays signed in.
    revoke_user_tokens(current_user.id)
    new_access = create_access_token(current_user.id, current_user.email, role=current_user.role or "user")
    new_refresh = create_refresh_token(current_user.id, current_user.email, role=current_user.role or "user")
    return {
        "status": "success",
        "message": "رمز عبور با موفقیت تغییر کرد",
        "token": new_access,
        "refresh_token": new_refresh,
    }


@router.post("/me/avatar")
async def upload_my_avatar(
    payload: AvatarUploadRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    import io
    import base64 as b64mod

    raw_b64 = (payload.image_base64 or "").strip()
    if "," in raw_b64 and raw_b64[:64].lower().startswith("data:"):
        header, raw_b64 = raw_b64.split(",", 1)
        ctype = header.split(";", 1)[0].split(":", 1)[1].lower()
    else:
        ctype = (payload.content_type or "").strip().lower()
    if ctype not in _IMG_EXTS:
        raise HTTPException(status_code=400, detail="فرمت تصویر باید PNG، JPG یا WebP باشد")

    try:
        raw = b64mod.b64decode(raw_b64, validate=False)
    except Exception as exc:
        logger.debug("avatar base64 decode failed for %s: %s", current_user.id, exc)
        raise HTTPException(status_code=400, detail="تصویر ارسالی قابل خواندن نیست")
    if not raw:
        raise HTTPException(status_code=400, detail="تصویر ارسالی خالی است")
    if len(raw) > _MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="حجم تصویر نباید بیشتر از 2 مگابایت باشد")

    try:
        from PIL import Image
        img = Image.open(io.BytesIO(raw))
        img.load()
        img = img.convert("RGBA")
        w, h = img.size
        if w < 1 or h < 1:
            raise ValueError("empty image")
        side = min(w, h)
        left = (w - side) // 2
        top = (h - side) // 2
        img = img.crop((left, top, left + side, top + side)).resize((256, 256), Image.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="PNG", optimize=True)
        png_bytes = buf.getvalue()
    except HTTPException:
        raise
    except Exception as exc:
        logger.debug("avatar image processing failed for %s: %s", current_user.id, exc)
        raise HTTPException(status_code=400, detail="تصویر نامعتبر است (فقط PNG/JPG/WebP)")

    _AVATARS_DIR.mkdir(parents=True, exist_ok=True)
    filename = _safe_filename(current_user.id, "png")
    (_AVATARS_DIR / filename).write_bytes(png_bytes)

    url = f"{_avatar_public_url(filename)}?v={int(time.time())}"
    setattr(current_user, "avatar_url", url)
    await db.commit()
    await db.refresh(current_user)
    return {"status": "success", "avatar_url": url}


@router.delete("/me/avatar")
async def delete_my_avatar(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    filename = _safe_filename(current_user.id, "png")
    try:
        (_AVATARS_DIR / filename).unlink(missing_ok=True)
    except TypeError:
        p = _AVATARS_DIR / filename
        if p.exists():
            p.unlink()
    setattr(current_user, "avatar_url", None)
    await db.commit()
    return {"status": "success"}


class LogoutRequest(BaseModel):
    refresh_token: Optional[str] = None


@router.post("/logout")
async def logout(
    request: Request,
    payload: Optional[LogoutRequest] = None,
    authorization: Optional[str] = Header(None),
):
    """Revokes presented tokens and clears session cookie."""
    from fastapi.responses import JSONResponse

    if authorization and authorization.startswith("Bearer "):
        revoke_access_token(authorization.split(" ", 1)[1])
    if payload and payload.refresh_token:
        revoke_refresh_token(payload.refresh_token)

    response = JSONResponse({"status": "success", "message": "خروج با موفقیت انجام شد."})
    host = (request.headers.get("x-forwarded-host") or request.headers.get("host") or "").lower()
    secure = not ("localhost" in host or "127.0.0.1" in host)
    response.delete_cookie("ibots_session_jwt", path="/", secure=secure, samesite="lax")
    return response


class AccountDeleteRequest(BaseModel):
    password: Optional[str] = None
    confirmation: Optional[str] = None


async def _execute_account_deletion(
    current_user: User,
    db: AsyncSession,
    payload: Optional[AccountDeleteRequest],
    authorization: Optional[str],
):
    from sqlalchemy import update
    from core.vault.models import (
        UserExchangeCredential,
        VaultAuditLog,
        Subscription,
        UserTradingSettings,
        SupportMessage,
        ExternalIdentity,
        TelegramLink,
        TelegramLinkCode,
        UserNotificationSettings,
        TelegramLoginSession,
        PushSubscription,
        AffiliateReferral,
        AffiliatePayout,
    )

    if (current_user.role or "").lower() == "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="حساب مدیر سیستم از طریق بخش خودکار قابل حذف نیست.",
        )

    if getattr(current_user, "password_hash", None):
        pwd = (payload.password if payload else None) or ""
        if not pwd or not verify_password(current_user.password_hash, pwd):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="برای حذف دائمی حساب، وارد کردن رمز عبور فعلی صحیح الزامی است.",
            )
    else:
        conf = ((payload.confirmation if payload else None) or "").strip().upper()
        if conf != "DELETE":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="برای تایید حذف حساب، عبارت DELETE را ارسال کنید.",
            )

    user_id = current_user.id
    user_email = current_user.email

    # Clean up all dependent tables explicitly so both SQLite and PostgreSQL succeed cleanly
    await db.execute(update(SupportMessage).where(SupportMessage.user_id == user_id).values(user_id=None))
    await db.execute(update(AffiliateReferral).where(AffiliateReferral.referred_user_id == user_id).values(referred_user_id=None))

    for model in (
        UserExchangeCredential,
        VaultAuditLog,
        Subscription,
        UserTradingSettings,
        ExternalIdentity,
        TelegramLink,
        TelegramLinkCode,
        UserNotificationSettings,
        TelegramLoginSession,
        PushSubscription,
        AffiliatePayout,
    ):
        await db.execute(delete(model).where(model.user_id == user_id))

    await db.execute(delete(AffiliateReferral).where(AffiliateReferral.referrer_user_id == user_id))
    if user_email:
        await db.execute(delete(EmailOtp).where(EmailOtp.email == user_email))

    await db.execute(delete(User).where(User.id == user_id))
    await db.commit()

    # Remove stored avatar file if present
    try:
        avatar_path = _AVATARS_DIR / _safe_filename(user_id, "png")
        if avatar_path.exists():
            avatar_path.unlink()
    except Exception as exc:
        logger.warning("avatar cleanup failed for %s: %s", user_id, exc)

    # Revoke active JWTs
    revoke_user_tokens(user_id)
    if authorization and authorization.startswith("Bearer "):
        revoke_access_token(authorization.split(" ", 1)[1])

    return {
        "status": "success",
        "message": "حساب کاربری و تمامی کلیدها و داده‌های مرتبط با آن به‌صورت دائمی حذف شدند.",
    }


@router.delete("/me")
async def delete_my_account(
    payload: Optional[AccountDeleteRequest] = None,
    authorization: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Permanently deletes the authenticated user account and all associated data (store privacy compliance)."""
    return await _execute_account_deletion(current_user, db, payload, authorization)


@router.post("/me/delete")
async def delete_my_account_post(
    payload: Optional[AccountDeleteRequest] = None,
    authorization: Optional[str] = Header(None),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """POST alias for permanent account deletion (for clients/proxies that drop DELETE bodies)."""
    return await _execute_account_deletion(current_user, db, payload, authorization)
