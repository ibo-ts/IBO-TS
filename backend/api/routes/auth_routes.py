"""Authentication endpoints — FIXED:
 1. /google (legacy) now validates credential_token via Google tokeninfo
 2. /google/verify-credential unchanged (already correct)
 3. Admin default password removed from seed (handled separately)
"""

import asyncio
import datetime
import hashlib
import hmac
import secrets
import os
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status
from pydantic import BaseModel
from sqlalchemy import select, and_, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, EmailOtp, TelegramLink, get_utc_now, ensure_aware
from core.auth_utils import (
    hash_password, verify_password, create_access_token,
    verify_access_token, generate_otp_code, send_verification_email
)

router = APIRouter(prefix="/api/v1/auth", tags=["Authentication & Identity"])


class GoogleAuthRequest(BaseModel):
    google_id: str
    email: str
    full_name: Optional[str] = None
    credential_token: Optional[str] = None   # REQUIRED for security


class TelegramAuthRequest(BaseModel):
    """Login with Telegram: classic Login Widget payload OR Mini App initData."""
    id: Optional[int] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    username: Optional[str] = None
    photo_url: Optional[str] = None
    auth_date: Optional[int] = None
    hash: Optional[str] = None
    init_data: Optional[str] = None   # window.Telegram.WebApp.initData (Mini App mode)


class RegisterRequest(BaseModel):
    email: str
    password: str
    full_name: Optional[str] = None


class VerifyOtpRequest(BaseModel):
    email: str
    code: str


class LoginRequest(BaseModel):
    email: str
    password: str


class GoogleVerifyTokenRequest(BaseModel):
    credential: str


class AuthResponse(BaseModel):
    status: str
    token: Optional[str] = None
    user: Optional[dict] = None
    message: str


async def get_current_user(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
) -> User:
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="توکن اعتبارسنجی ارسال نشده است.")
    token = authorization.split(" ", 1)[1]
    payload = verify_access_token(token)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="توکن منقضی شده یا نامعتبر است.")
    user_id = payload.get("sub")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="حساب کاربری یافت نشد یا غیرفعال است.")
    return user


@router.get("/google/config")
async def get_google_config():
    import os
    return {"client_id": os.getenv("GOOGLE_CLIENT_ID", "")}


@router.post("/google/verify-credential", response_model=AuthResponse)
async def verify_google_credential(req: GoogleVerifyTokenRequest, db: AsyncSession = Depends(get_db)):
    """Validates Google ID Token with Google tokeninfo API — authoritative endpoint."""
    import httpx
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(f"https://oauth2.googleapis.com/tokeninfo?id_token={req.credential}")
            if res.status_code != 200:
                raise HTTPException(status_code=400, detail="اعتبارسنجی توکن گوگل ناموفق بود.")
            data = res.json()
            if data.get("email_verified") not in (True, "true", "True", "1", 1):
                raise HTTPException(status_code=400, detail="ایمیل گوگل هنوز تایید نشده است.")
            aud = str(data.get("aud") or "")
            client_id = os.getenv("GOOGLE_CLIENT_ID", "")
            if client_id and aud and aud != client_id:
                raise HTTPException(status_code=400, detail="توکن گوگل متعلق به این برنامه نیست.")
            iss = str(data.get("iss") or "")
            if iss and not iss.startswith("https://accounts.google.com"):
                raise HTTPException(status_code=400, detail="منبع توکن گوگل نامعتبر است.")
            google_id = data.get("sub", "")
            email = data.get("email", "").lower().strip()
            name = data.get("name", email.split("@")[0])
            if not email:
                raise HTTPException(status_code=400, detail="ایمیل از گوگل دریافت نشد.")
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"خطا در ارتباط با گوگل: {e}")

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        user_id = f"goog_{google_id[:24]}" if google_id else f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
        user = User(id=user_id, email=email, auth_provider="google_sso",
                    full_name=name, is_verified=True, is_active=True)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    elif not user.is_verified:
        user.is_verified = True
        await db.commit()

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role, "auth_provider": user.auth_provider},
                        message="ورود از طریق گوگل موفقیت‌آمیز بود.")


@router.post("/google", response_model=AuthResponse)
async def google_sso_login(req: GoogleAuthRequest, db: AsyncSession = Depends(get_db)):
    """FIXED: Now requires credential_token and validates via Google tokeninfo before trusting email."""
    if not req.credential_token:
        raise HTTPException(status_code=400,
                            detail="credential_token الزامی است. از Google Identity Services SDK استفاده کنید.")
    # Validate the credential_token with Google
    verify_req = GoogleVerifyTokenRequest(credential=req.credential_token)
    return await verify_google_credential(verify_req, db)


def _verify_widget_payload(data: dict) -> Optional[dict]:
    """Classic Login Widget check: HMAC-SHA256(SHA256(bot_token), data_check_string)."""
    from api.routes.telegram_routes import BOT_TOKEN
    if not BOT_TOKEN:
        return None
    try:
        tg_id = int(data.get("id") or 0)
        auth_date = int(data.get("auth_date") or 0)
        received = str(data.get("hash") or "")
        if tg_id <= 0 or auth_date <= 0 or not received:
            return None
        age = datetime.datetime.now(datetime.timezone.utc).timestamp() - auth_date
        if age > 3600 or age < -300:   # replay window + small clock skew
            return None
        fields = {k: str(v) for k, v in data.items()
                  if k not in ("hash", "init_data") and v is not None and v != ""}
        if "id" not in fields:
            return None
        dcs = "\n".join(f"{k}={fields[k]}" for k in sorted(fields))
        secret_key = hashlib.sha256(BOT_TOKEN.encode()).digest()
        calc = hmac.new(secret_key, dcs.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(calc, received):
            return None
        return {"id": str(tg_id),
                "first_name": data.get("first_name") or "",
                "last_name": data.get("last_name") or "",
                "username": data.get("username") or "",
                "photo_url": data.get("photo_url") or ""}
    except Exception:
        return None


@router.post("/telegram", response_model=AuthResponse)
async def telegram_sso_login(req: TelegramAuthRequest, db: AsyncSession = Depends(get_db)):
    """Login with Telegram (Web Login Widget payload or Mini App initData).

    First use auto-provisions a platform account bound to the Telegram id and a
    TelegramLink; later logins resolve through the existing link first (so a
    link-code binding created in the dashboard wins over the auto-provisioned
    account). role always resolves from the target account, never attacker input.
    """
    from api.routes.telegram_routes import BOT_TOKEN, verify_init_data

    if not BOT_TOKEN:
        raise HTTPException(status_code=503,
                            detail="ورود با تلگرام در حال حاضر در دسترس نیست.")

    if req.init_data:
        tg = verify_init_data(req.init_data, max_age_sec=3600)
        if not tg or not tg.get("id"):
            raise HTTPException(status_code=401,
                                detail="اطلاعات ورود تلگرام نامعتبر یا منقضی شده است.")
    else:
        tg = _verify_widget_payload(req.model_dump())
        if not tg:
            raise HTTPException(status_code=401,
                                detail="امضای تلگرام نامعتبر است. دوباره تلاش کنید.")

    tg_id = str(tg.get("id") or "")
    if not tg_id.isdigit():
        raise HTTPException(status_code=401, detail="شناسه تلگرام نامعتبر است.")

    username = str(tg.get("username") or "")[:64]
    first_name = str(tg.get("first_name") or "").strip()[:128]
    last_name = str(tg.get("last_name") or "").strip()[:128]
    photo_url = str(tg.get("photo_url") or "")
    if not photo_url.startswith("https://"):
        photo_url = ""
    full_name = f"{first_name} {last_name}".strip() or username or f"TG {tg_id}"

    link = (await db.execute(
        select(TelegramLink).where(TelegramLink.chat_id == tg_id))).scalar_one_or_none()
    user = None
    if link:
        user = (await db.execute(
            select(User).where(User.id == link.user_id))).scalar_one_or_none()
        if user and not user.is_active:
            raise HTTPException(status_code=401,
                                detail="حساب کاربری شما غیرفعال شده است. با پشتیبانی تماس بگیرید.")

    if user is None:
        user = (await db.execute(
            select(User).where(User.id == f"tg_{tg_id}"))).scalar_one_or_none()
    if user is None:
        user = User(id=f"tg_{tg_id}", email=f"tg{tg_id}@telegram.ibo-ts.com",
                    auth_provider="telegram_login", full_name=full_name,
                    password_hash=None, is_verified=True, is_active=True, role="user")
        db.add(user)
    elif user.auth_provider == "telegram_login":
        user.full_name = full_name   # auto-managed names follow the TG profile

    if link is None:
        db.add(TelegramLink(user_id=user.id, chat_id=tg_id,
                            tg_username=username or None,
                            tg_first_name=first_name or None, is_active=True))
    else:
        link.user_id = user.id
        link.tg_username = username or link.tg_username
        link.tg_first_name = first_name or link.tg_first_name
        link.is_active = True

    try:
        await db.commit()
    except IntegrityError:
        # parallel first-time login: adopt the winner's rows and bind the link
        await db.rollback()
        user = (await db.execute(
            select(User).where(User.id == f"tg_{tg_id}"))).scalar_one_or_none()
        link = (await db.execute(
            select(TelegramLink).where(TelegramLink.chat_id == tg_id))).scalar_one_or_none()
        if user is None and link is not None:
            user = (await db.execute(
                select(User).where(User.id == link.user_id))).scalar_one_or_none()
        if user is None:
            raise HTTPException(status_code=500,
                                detail="خطا در ورود با تلگرام. لطفاً دوباره تلاش کنید.")
        if link is None:
            db.add(TelegramLink(user_id=user.id, chat_id=tg_id,
                                tg_username=username or None,
                                tg_first_name=first_name or None, is_active=True))
            try:
                await db.commit()
            except IntegrityError:
                await db.rollback()   # another request bound it — fine

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email,
                              "full_name": user.full_name, "role": user.role,
                              "auth_provider": user.auth_provider,
                              "photo_url": photo_url},
                        message="ورود با تلگرام موفقیت‌آمیز بود.")


@router.post("/register", response_model=AuthResponse)
async def register_manual_email(req: RegisterRequest, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    if len(req.password) < 6:
        raise HTTPException(status_code=400, detail="رمز عبور باید حداقل ۶ کاراکتر باشد.")

    result = await db.execute(select(User).where(User.email == clean_email))
    existing = result.scalar_one_or_none()
    if existing and existing.is_verified:
        raise HTTPException(status_code=400, detail="این ایمیل قبلاً ثبت شده است. لطفاً وارد شوید.")

    if not existing:
        user_id = f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
        user = User(id=user_id, email=clean_email, auth_provider="email_manual",
                    full_name=req.full_name or clean_email.split("@")[0],
                    password_hash=hash_password(req.password), is_verified=False, is_active=True)
        db.add(user)
    else:
        existing.password_hash = hash_password(req.password)

    code = generate_otp_code()
    await db.execute(delete(EmailOtp).where(EmailOtp.email == clean_email))  # M3: one active code per email
    otp = EmailOtp(email=clean_email, code=code, is_verified=False,
                   expires_at=get_utc_now() + datetime.timedelta(minutes=15))
    db.add(otp)
    await db.commit()
    await asyncio.to_thread(send_verification_email, clean_email, code, req.full_name or "")

    return AuthResponse(status="pending_verification", message=f"کد تایید به {clean_email} ارسال شد.")


@router.post("/verify-otp", response_model=AuthResponse)
async def verify_email_otp(req: VerifyOtpRequest, db: AsyncSession = Depends(get_db)):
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

    user.is_verified = True
    await db.commit()
    await db.refresh(user)

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role},
                        message="حساب کاربری تایید و فعال شد.")


@router.post("/login", response_model=AuthResponse)
async def login_manual_email(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()

    if not user or not user.password_hash or not verify_password(user.password_hash, req.password):
        raise HTTPException(status_code=400, detail="ایمیل یا رمز عبور اشتباه است.")

    if not user.is_verified:
        code = generate_otp_code()
        await db.execute(delete(EmailOtp).where(EmailOtp.email == clean_email))  # M3: one active code per email
        otp = EmailOtp(email=clean_email, code=code, is_verified=False,
                       expires_at=get_utc_now() + datetime.timedelta(minutes=15))
        db.add(otp)
        await db.commit()
        await asyncio.to_thread(send_verification_email, clean_email, code, user.full_name or "")
        return AuthResponse(status="pending_verification",
                            user={"email": clean_email},
                            message="حساب تایید نشده است. کد جدید ارسال شد.")

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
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
