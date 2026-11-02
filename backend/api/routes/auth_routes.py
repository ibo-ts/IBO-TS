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
import time
import json
import base64
import re
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status
from fastapi import Request, Response
from pydantic import BaseModel
from sqlalchemy import select, and_, delete
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import User, EmailOtp, TelegramLink, TelegramLoginSession, get_utc_now, ensure_aware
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


class ResendOtpRequest(BaseModel):
    email: str


class AuthResponse(BaseModel):
    status: str
    token: Optional[str] = None
    user: Optional[dict] = None
    message: str
    dev_otp: Optional[str] = None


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


GOOGLE_AUTH_START_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_EXCHANGE_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_TOKENINFO_ENDPOINT = "https://oauth2.googleapis.com/tokeninfo"

# Hosts allowed to be OAuth redirect origins (mirror included for Iran access)
def _request_host(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-host", "")
    host = forwarded.split(",")[0].strip().lower() if forwarded else ""
    return host or request.headers.get("host", "").lower()


GOOGLE_OAUTH_REDIRECT_HOSTS = {"ibo-ts.com", "landing.ibo-ts.com"}
GOOGLE_STATE_COOKIE = "ibo_gstate"
GOOGLE_PKCE_COOKIE = "ibo_gpkce"
GOOGLE_STATE_TTL = 600  # seconds


def _sign_state(payload: dict) -> str:
    """Small signed state blob (nonce + issue time), keyed by AUTH_SECRET_KEY."""
    from core.auth_utils import AUTH_SECRET
    raw = json.dumps(payload, separators=(",", ":")).encode()
    b64 = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode(), b64.encode(), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def _verify_state(blob: str) -> dict:
    from core.auth_utils import AUTH_SECRET
    try:
        b64, sig = blob.rsplit(".", 1)
        raw = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
        expected = hmac.new(AUTH_SECRET.encode(), b64.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return {}
        payload = json.loads(raw)
        if int(payload.get("vd", 0)) + GOOGLE_STATE_TTL < time.time():
            return {}
        return payload
    except Exception:
        return {}


async def _verify_google_id_token(id_token: str) -> dict:
    """Authoritative verification of a Google ID token (shared by GIS + code flow).
    Raises HTTPException on any failure; returns normalized claims."""
    import httpx
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    if not client_id:
        raise HTTPException(status_code=503, detail="احراز هویت گوگل هنوز پیکربندی نشده است.")
    try:
        async with httpx.AsyncClient(timeout=8.0) as client:
            res = await client.get(
                GOOGLE_TOKENINFO_ENDPOINT, params={"id_token": id_token})
            if res.status_code != 200:
                raise HTTPException(status_code=400, detail="اعتبارسنجی توکن گوگل ناموفق بود.")
            data = res.json()
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"خطا در ارتباط با گوگل: {e}")

    if data.get("email_verified") not in (True, "true", "True", "1", 1):
        raise HTTPException(status_code=400, detail="ایمیل گوگل هنوز تایید نشده است.")
    aud = str(data.get("aud") or "")
    if aud != client_id:
        raise HTTPException(status_code=400, detail="توکن گوگل متعلق به این برنامه نیست.")
    iss = str(data.get("iss") or "")
    if not iss.startswith("https://accounts.google.com"):
        raise HTTPException(status_code=400, detail="منبع توکن گوگل نامعتبر است.")
    try:
        exp = int(data.get("exp") or 0)
        if exp <= time.time():
            raise HTTPException(status_code=400, detail="توکن گوگل منقضی شده است.")
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(status_code=400, detail="توکن گوگل نامعتبر است.")
    email = (data.get("email") or "").lower().strip()
    if not email:
        raise HTTPException(status_code=400, detail="ایمیل از گوگل دریافت نشده است.")
    data["email_normalized"] = email
    return data


@router.get("/google/config")
async def get_google_config():
    return {"client_id": os.getenv("GOOGLE_CLIENT_ID", "")}


@router.post("/google/verify-credential", response_model=AuthResponse)
async def verify_google_credential(req: GoogleVerifyTokenRequest, db: AsyncSession = Depends(get_db)):
    """Validates Google ID Token via the shared authoritative verifier."""
    data = await _verify_google_id_token(req.credential)

    google_id = data.get("sub", "")
    email = data.get("email_normalized", "")
    name = data.get("name") or email.split("@")[0]

    user = await _upsert_google_user(db, google_id, email, name)

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role, "auth_provider": user.auth_provider},
                        message="ورود از طریق گوگل موفقیت‌آمیز بود.")


async def _upsert_google_user(db: AsyncSession, google_id: str, email: str, name: str) -> User:
    """Find-or-create the local user behind a verified Google identity."""
    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if not user:
        user_id = f"goog_{google_id[:24]}" if google_id else \
            f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
        user = User(id=user_id, email=email, auth_provider="google_sso",
                    full_name=name, is_verified=True, is_active=True)
        db.add(user)
        await db.commit()
        await db.refresh(user)
    elif not user.is_active:
        raise HTTPException(status_code=403, detail="این حساب کاربری غیرفعال است.")
    elif not user.is_verified:
        user.is_verified = True
        await db.commit()
    return user


@router.post("/google", response_model=AuthResponse)
async def google_sso_login(req: GoogleAuthRequest, db: AsyncSession = Depends(get_db)):
    """FIXED: Now requires credential_token and validates via Google tokeninfo before trusting email."""
    if not req.credential_token:
        raise HTTPException(status_code=400,
                            detail="credential_token الزامی است. از Google Identity Services SDK استفاده کنید.")
    # Validate the credential_token with Google
    verify_req = GoogleVerifyTokenRequest(credential=req.credential_token)
    return await verify_google_credential(verify_req, db)


# ==================== OAUTH 2.0 AUTHORIZATION CODE FLOW (with client secret) ====================

@router.get("/google/start", include_in_schema=False)
async def google_auth_start(request: Request):
    """Begin the OAuth2 Authorization Code flow: 302 -> accounts.google.com.
    State (nonce) is HMAC-signed and also mirrored into an HttpOnly cookie so
    callback can prove the handshake was initiated by THIS server."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="احراز هویت گوگل پیکربندی نشده است.")

    host = _request_host(request)
    if host not in GOOGLE_OAUTH_REDIRECT_HOSTS:
        raise HTTPException(status_code=400, detail="دامنه مجاز برای ورود گوگل نیست.")

    nonce = secrets.token_urlsafe(16)
    code_verifier = secrets.token_urlsafe(48)
    state_blob = _sign_state({"n": nonce, "vd": int(time.time())})

    import base64 as _b64, urllib.parse as _up
    challenge_digest = hashlib.sha256(code_verifier.encode()).digest()
    code_challenge = _b64.urlsafe_b64encode(challenge_digest).decode().rstrip("=")

    redirect_uri = f"https://{host}/api/v1/auth/google/callback"
    q = _up.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "response_type": "code",
        "scope": "openid email profile",
        "state": state_blob,
        "code_challenge": code_challenge,
        "code_challenge_method": "S256",
        "prompt": "select_account",
    })
    url = f"{GOOGLE_AUTH_START_ENDPOINT}?{q}"

    resp = Response(status_code=302, headers={"Location": url, "Cache-Control": "no-store"})
    # State + PKCE verifier live in HttpOnly cookies; JS never sees them.
    resp.set_cookie(GOOGLE_STATE_COOKIE, state_blob, max_age=GOOGLE_STATE_TTL,
                    samesite="lax", path="/api/v1/auth", httponly=True, secure=True)
    resp.set_cookie(GOOGLE_PKCE_COOKIE, code_verifier, max_age=GOOGLE_STATE_TTL,
                    samesite="lax", path="/api/v1/auth", httponly=True, secure=True)
    return resp


@router.get("/google/callback", include_in_schema=False)
async def google_auth_callback(request: Request, db: AsyncSession = Depends(get_db)):
    """Code -> token exchange -> verify id_token -> session JWT cookie -> redirect."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="احراز هویت گوگل پیکربندی نشده است.")

    error = request.query_params.get("error")
    if error:
        raise HTTPException(status_code=400, detail=f" GOOGLE_ERR: {error}")

    state_param = request.query_params.get("state", "")
    code = request.query_params.get("code", "")
    if not code or not state_param:
        raise HTTPException(status_code=400, detail="پارامترهای برگشتی از گوگل کامل نیست.")

    state_cookie = request.cookies.get(GOOGLE_STATE_COOKIE, "")
    if not state_cookie or not hmac.compare_digest(state_cookie, state_param):
        raise HTTPException(status_code=403, detail="فاصله امنیتی مرورگر (state) نامعتبر است.")
    claimed = _verify_state(state_param)
    if not claimed:
        raise HTTPException(status_code=403, detail="فاصله امنیتی مرورگر منقضی یا دستکاری‌شده است.")

    host = _request_host(request)
    if host not in GOOGLE_OAUTH_REDIRECT_HOSTS:
        raise HTTPException(status_code=400, detail="دامنه مجاز برای ورود گوگل نیست.")
    redirect_uri = f"https://{host}/api/v1/auth/google/callback"

    code_verifier = request.cookies.get(GOOGLE_PKCE_COOKIE, "")
    if not code_verifier:
        raise HTTPException(status_code=403, detail="فاصله امنیتی PKCE از دست رفت است.")

    import httpx
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(GOOGLE_TOKEN_EXCHANGE_ENDPOINT, data={
                "code": code,
                "client_id": client_id,
                "client_secret": client_secret,
                "redirect_uri": redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": code_verifier,
            })
    except Exception:
        raise HTTPException(status_code=400, detail="وسیله تبادل رمز با گوگل برقرار نشد.")
    if res.status_code != 200:
        raise HTTPException(status_code=400, detail="تبادل کد گوگل ناموفق بود.")
    tok = res.json()
    id_token = tok.get("id_token", "")
    if not id_token:
        raise HTTPException(status_code=400, detail="id_token از گوگل دریافت نشد.")

    ident = await _verify_google_id_token(id_token)
    user = await _upsert_google_user(db, ident.get("sub", ""), ident["email_normalized"],
                                     ident.get("name") or ident["email_normalized"].split("@")[0])

    jwt = create_access_token(user.id, user.email, role=user.role or "user")
    resp = Response(status_code=303, headers={"Location": "/?auth=ok", "Cache-Control": "no-store"})
    resp.set_cookie("ibots_session_jwt", jwt, max_age=86400*30, samesite="lax",
                    path="/", httponly=True, secure=True)
    # one-time use cookies are consumed
    resp.delete_cookie(GOOGLE_STATE_COOKIE, path="/api/v1/auth")
    resp.delete_cookie(GOOGLE_PKCE_COOKIE, path="/api/v1/auth")
    return resp


@router.get("/session-resolve", response_model=AuthResponse)
async def resolve_session_cookie(request: Request, db: AsyncSession = Depends(get_db)):
    """Mints a frontend JWT from the HttpOnly session cookie set by the OAuth
    callback (redirect flow return on mirror host). Cookie-only exchange."""
    jwt_cookie = request.cookies.get("ibots_session_jwt", "")
    if not jwt_cookie:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="نشست ورود گوگل یافت نشد.")
    pwd_payload = verify_access_token(jwt_cookie)
    user_id = pwd_payload.get("sub") if pwd_payload else None
    if not user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="نشست ورود گوگل منقضی شده است.")
    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="حساب کاربری یافت نشد یا غیرفعال است.")
    token = create_access_token(user.id, user.email, role=user.role or "user")
    return AuthResponse(status="success", token=token,
                        user={"id": user.id, "email": user.email, "full_name": user.full_name,
                              "role": user.role, "auth_provider": user.auth_provider},
                        message="نشست گوگل به توکن سامانه ترجمه شد.")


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


async def provision_or_login_telegram_user(db: AsyncSession, tg: dict) -> tuple:
    """Provisions or updates a user from verified Telegram data, binds TelegramLink,
    sends welcome notification, and returns (user, token, photo_url)."""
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
        user.full_name = full_name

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
                await db.rollback()

    try:
        import asyncio
        import html as _html
        from api.routes.telegram_routes import _send, _app_markup, _subscription_status
        safe_name = _html.escape(user.full_name or "کاربر گرامی")
        sub = await _subscription_status(db, user.id)
        is_sub = bool(sub.get("active"))
        if is_sub:
            welcome_msg = (
                f"👋 سلام <b>{safe_name}</b> عزیز، خوش آمدید!\n\n"
                "✅ احراز هویت حساب شما در <b>IBO-TS</b> با موفقیت انجام شد.\n"
                "💎 اشتراک VIP شما فعال است؛ برای عضویت در کانال خصوصی سیگنال‌ها از دکمه زیر استفاده فرمایید:"
            )
        else:
            welcome_msg = (
                f"👋 سلام <b>{safe_name}</b> عزیز، خوش آمدید!\n\n"
                "✅ ورود شما به سامانه <b>IBO-TS</b> با موفقیت انجام شد.\n"
                "🔒 کانال سیگنال‌ها کاملاً خصوصی بوده و پس از فعال‌سازی اشتراک VIP در دسترس قرار می‌گیرد."
            )
        asyncio.create_task(_send(tg_id, welcome_msg, _app_markup(is_subscribed=is_sub)))
    except Exception:
        pass

    token = create_access_token(user.id, user.email, role=user.role or "user")
    return user, token, photo_url


@router.post("/telegram/request-session")
async def request_telegram_login_session(db: AsyncSession = Depends(get_db)):
    """Creates a short-lived login session for web/app Telegram bot deep-link authentication."""
    from api.routes.telegram_routes import BOT_TOKEN, BOT_USERNAME
    if not BOT_TOKEN:
        raise HTTPException(status_code=503, detail="ورود با تلگرام در حال حاضر در دسترس نیست.")
    bot_name = (BOT_USERNAME or "IBOTradingSignalsBot").replace("@", "")
    sess_token = "tg_sess_" + secrets.token_urlsafe(16)
    expires_at = get_utc_now() + datetime.timedelta(minutes=5)
    sess = TelegramLoginSession(token=sess_token, expires_at=expires_at, status="pending")
    db.add(sess)
    await db.commit()
    deep_link = f"https://t.me/{bot_name}?start=login_{sess_token}"
    tg_link = f"tg://resolve?domain={bot_name}&start=login_{sess_token}"
    return {
        "status": "success",
        "token": sess_token,
        "bot_username": bot_name,
        "deep_link": deep_link,
        "tg_link": tg_link
    }


@router.get("/telegram/check-session")
async def check_telegram_login_session(token: str, db: AsyncSession = Depends(get_db)):
    """Polls status of a Telegram login session."""
    if not token:
        raise HTTPException(status_code=400, detail="توکن الزامی است.")
    sess = (await db.execute(
        select(TelegramLoginSession).where(TelegramLoginSession.token == token))).scalar_one_or_none()
    if not sess:
        return {"status": "not_found"}
    if ensure_aware(sess.expires_at) < get_utc_now():
        sess.status = "expired"
        await db.commit()
        return {"status": "expired"}
    if sess.status == "authenticated" and sess.jwt_token:
        user = (await db.execute(
            select(User).where(User.id == sess.user_id))).scalar_one_or_none()
        return {
            "status": "authenticated",
            "token": sess.jwt_token,
            "user": {
                "id": user.id if user else sess.user_id,
                "email": user.email if user else "",
                "full_name": user.full_name if user else "",
                "role": user.role if user else "user"
            }
        }
    return {"status": "pending"}


@router.post("/telegram", response_model=AuthResponse)
async def telegram_sso_login(req: TelegramAuthRequest, db: AsyncSession = Depends(get_db)):
    """Login with Telegram (Web Login Widget payload or Mini App initData)."""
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

    user, token, photo_url = await provision_or_login_telegram_user(db, tg)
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
    sent = await asyncio.to_thread(send_verification_email, clean_email, code, req.full_name or "")
    if sent:
        msg = f"کد تایید به {clean_email} ارسال شد."
        dev_code = None
    else:
        msg = f"کد تایید تستی: {code} (تنظیمات سرور SMTP در فایل .env تعریف نشده است)"
        dev_code = code

    return AuthResponse(status="pending_verification", message=msg, dev_otp=dev_code)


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


@router.post("/resend-otp", response_model=AuthResponse)
async def resend_email_otp(req: ResendOtpRequest, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(status_code=404, detail="کاربری با این ایمیل یافت نشد.")
    if user.is_verified:
        raise HTTPException(status_code=400, detail="این حساب قبلاً تایید شده است. لطفاً وارد شوید.")

    code = generate_otp_code()
    await db.execute(delete(EmailOtp).where(EmailOtp.email == clean_email))
    otp = EmailOtp(email=clean_email, code=code, is_verified=False,
                   expires_at=get_utc_now() + datetime.timedelta(minutes=15))
    db.add(otp)
    await db.commit()
    sent = await asyncio.to_thread(send_verification_email, clean_email, code, user.full_name or "")
    if sent:
        msg = f"کد تایید جدید به {clean_email} ارسال شد."
        dev_code = None
    else:
        msg = f"کد تایید جدید تستی: {code} (تنظیمات سرور SMTP در فایل .env تعریف نشده است)"
        dev_code = code

    return AuthResponse(status="pending_verification", message=msg, dev_otp=dev_code)


@router.post("/login", response_model=AuthResponse)
async def login_manual_email(req: LoginRequest, db: AsyncSession = Depends(get_db)):
    clean_email = req.email.lower().strip()
    result = await db.execute(select(User).where(User.email == clean_email))
    user = result.scalar_one_or_none()

    # Account lockout check
    if user and user.locked_until and user.locked_until > get_utc_now():
        raise HTTPException(
            status_code=403,
            detail=f"حساب به دلیل تلاش‌های مکرر قفل شده است. تا {user.locked_until.strftime('%H:%M')} قابل ورود نیست.",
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
        code = generate_otp_code()
        await db.execute(delete(EmailOtp).where(EmailOtp.email == clean_email))  # M3: one active code per email
        otp = EmailOtp(email=clean_email, code=code, is_verified=False,
                       expires_at=get_utc_now() + datetime.timedelta(minutes=15))
        db.add(otp)
        await db.commit()
        sent = await asyncio.to_thread(send_verification_email, clean_email, code, user.full_name or "")
        if sent:
            msg = "حساب تایید نشده است. کد جدید ارسال شد."
            dev_code = None
        else:
            msg = f"حساب تایید نشده است. کد تایید تستی: {code} (تنظیمات سرور SMTP تعریف نشده است)"
            dev_code = code
        return AuthResponse(status="pending_verification",
                            user={"email": clean_email},
                            message=msg,
                            dev_otp=dev_code)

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
        raise HTTPException(status_code=400, detail="نام باید حداکثر ۱۲۸ کاراکتر باشد")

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
        raise HTTPException(status_code=400, detail="رمز عبور جدید باید حداقل ۸ کاراکتر باشد")
    if len(new_pw) > 128:
        raise HTTPException(status_code=400, detail="رمز عبور جدید باید حداکثر ۱۲۸ کاراکتر باشد")
    if new_pw.strip() == (payload.current_password or "").strip() and payload.current_password:
        raise HTTPException(status_code=400, detail="رمز جدید نباید با رمز فعلی یکسان باشد")

    if getattr(current_user, "password_hash", None):
        if not verify_password(current_user.password_hash, payload.current_password or ""):
            raise HTTPException(status_code=400, detail="رمز عبور فعلی نادرست است")

    current_user.password_hash = hash_password(new_pw)
    await db.commit()
    return {"status": "success", "message": "رمز عبور با موفقیت تغییر کرد"}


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
    except Exception:
        raise HTTPException(status_code=400, detail="تصویر ارسالی قابل خواندن نیست")
    if not raw:
        raise HTTPException(status_code=400, detail="تصویر ارسالی خالی است")
    if len(raw) > _MAX_AVATAR_BYTES:
        raise HTTPException(status_code=413, detail="حجم تصویر نباید بیشتر از ۲ مگابایت باشد")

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
    except Exception:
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
