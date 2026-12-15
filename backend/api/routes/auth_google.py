import logging
"""Google OAuth / SSO endpoints — extracted from auth_routes.py (fix: module split).

Contains:
  - Google Identity Services credential verification (tokeninfo)
  - OAuth 2.0 Authorization Code flow with PKCE + signed state cookies
  - /session-resolve (HttpOnly session cookie -> frontend JWT)

The router has NO prefix; it is included by auth_routes.router which already
sets prefix="/api/v1/auth", so route paths here are relative.
"""

import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import ExternalIdentity, User
from core.auth_utils import create_access_token, verify_access_token
from core.affiliate_utils import assign_referral_code_if_needed

router = APIRouter(tags=["Authentication & Identity"])

logger = logging.getLogger(__name__)


class GoogleAuthRequest(BaseModel):
    google_id: str
    email: str
    full_name: Optional[str] = None
    credential_token: Optional[str] = None   # REQUIRED for security


class GoogleVerifyTokenRequest(BaseModel):
    credential: str


class AuthResponse(BaseModel):
    status: str
    token: Optional[str] = None
    user: Optional[dict] = None
    message: str
    dev_otp: Optional[str] = None


GOOGLE_AUTH_START_ENDPOINT = "https://accounts.google.com/o/oauth2/v2/auth"
GOOGLE_TOKEN_EXCHANGE_ENDPOINT = "https://oauth2.googleapis.com/token"
GOOGLE_TOKENINFO_ENDPOINT = "https://oauth2.googleapis.com/tokeninfo"
GOOGLE_IDENTITY_ISSUER = "https://accounts.google.com"

# Hosts allowed to be OAuth redirect origins (mirror included for Iran access)
def _request_host(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-host", "")
    host = forwarded.split(",")[0].strip().lower() if forwarded else ""
    return host or request.headers.get("host", "").lower()


GOOGLE_OAUTH_REDIRECT_HOSTS = {
    "ibo-ts.ir",
    "www.ibo-ts.ir",
    "api.ibo-ts.ir",
    "landing.ibo-ts.ir",
    "ibo-ts.com",
    "www.ibo-ts.com",
    "api.ibo-ts.com",
    "landing.ibo-ts.com",
    "localhost:3001",
    "127.0.0.1:3001",
    "localhost:80",
    "127.0.0.1:80",
    "localhost",
    "127.0.0.1"
}


def _is_allowed_google_host(host: str) -> bool:
    h = (host or "").split(":")[0].strip().lower()
    return (
        h in GOOGLE_OAUTH_REDIRECT_HOSTS
        or h.endswith(".ibo-ts.com")
        or h.endswith(".ibo-ts.ir")
        or h in ("localhost", "127.0.0.1")
    )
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
    except Exception as exc:
        logger.warning("auth_google suppressed exception: %s", exc)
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
    except Exception as exc:
        logger.warning("auth_google suppressed exception: %s", exc)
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


@router.post("/google/link")
async def link_google_credential(
    req: GoogleVerifyTokenRequest,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
):
    """Link a verified Google subject to the already authenticated IBO-TS user."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is required.")
    payload = verify_access_token(authorization.split(" ", 1)[1])
    user_id = str((payload or {}).get("sub") or "")
    user = await db.get(User, user_id)
    if not user or not user.is_active:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication is invalid.")

    data = await _verify_google_id_token(req.credential)
    google_id = str(data.get("sub") or "").strip()
    if not google_id:
        raise HTTPException(status_code=400, detail="Google user identity is missing.")
    result = await db.execute(select(ExternalIdentity).where(
        ExternalIdentity.issuer == GOOGLE_IDENTITY_ISSUER,
        ExternalIdentity.subject == google_id,
    ))
    existing = result.scalar_one_or_none()
    if existing and existing.user_id != user.id:
        raise HTTPException(status_code=409, detail="This Google identity is already linked to another account.")
    if not existing:
        db.add(ExternalIdentity(
            user_id=user.id,
            issuer=GOOGLE_IDENTITY_ISSUER,
            subject=google_id,
            provider="google",
            email_at_link=data.get("email_normalized"),
        ))
        await db.commit()
    return {"status": "success", "message": "Google identity linked."}


async def _upsert_google_user(db: AsyncSession, google_id: str, email: str, name: str) -> User:
    """Find-or-create the local user behind a verified Google identity."""
    google_id = str(google_id or "").strip()
    if not google_id:
        raise HTTPException(status_code=400, detail="Google user identity is missing.")

    identity_result = await db.execute(select(ExternalIdentity).where(
        ExternalIdentity.issuer == GOOGLE_IDENTITY_ISSUER,
        ExternalIdentity.subject == google_id,
    ))
    identity = identity_result.scalar_one_or_none()
    if identity:
        linked_user = await db.get(User, identity.user_id)
        if linked_user is None or not linked_user.is_active:
            raise HTTPException(status_code=403, detail="Linked Google account is unavailable.")
        return linked_user

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user:
        if not user.is_active:
            raise HTTPException(status_code=403, detail="این حساب کاربری غیرفعال است.")

        # If this user is already linked to another distinct Google subject, reject collision
        existing_link_res = await db.execute(select(ExternalIdentity).where(
            ExternalIdentity.user_id == user.id,
            ExternalIdentity.issuer == GOOGLE_IDENTITY_ISSUER,
        ))
        existing_link = existing_link_res.scalar_one_or_none()
        if existing_link and existing_link.subject != google_id:
            raise HTTPException(
                status_code=409,
                detail="This email already belongs to an IBO-TS account; explicit Google linking is required.",
            )

        if not user.is_verified:
            user.is_verified = True
        await assign_referral_code_if_needed(db, user)

        if not existing_link:
            db.add(ExternalIdentity(
                user_id=user.id,
                issuer=GOOGLE_IDENTITY_ISSUER,
                subject=google_id,
                provider="google",
                email_at_link=email,
            ))
        await db.commit()
        await db.refresh(user)
        return user

    import datetime
    user_id = f"goog_{google_id[:24]}" if google_id else \
        f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
    user = User(id=user_id, email=email, auth_provider="google_sso",
                full_name=name, is_verified=True, is_active=True)
    await assign_referral_code_if_needed(db, user)
    db.add(user)
    db.add(ExternalIdentity(
        user_id=user_id,
        issuer=GOOGLE_IDENTITY_ISSUER,
        subject=google_id,
        provider="google",
        email_at_link=email,
    ))
    await db.commit()
    await db.refresh(user)
    return user


@router.post("/google", response_model=AuthResponse)
async def google_sso_login(req: GoogleAuthRequest, db: AsyncSession = Depends(get_db)):
    """Now requires credential_token and validates via Google tokeninfo before trusting email."""
    if not req.credential_token:
        raise HTTPException(status_code=400,
                            detail="credential_token الزامی است. از Google Identity Services SDK استفاده کنید.")
    # Validate the credential_token with Google
    verify_req = GoogleVerifyTokenRequest(credential=req.credential_token)
    return await verify_google_credential(verify_req, db)


# ==================== OAUTH 2.0 AUTHORIZATION CODE FLOW (with client secret) ====================

@router.get("/google/start", include_in_schema=False)
@router.get("/google/login", include_in_schema=False)
async def google_auth_start(request: Request):
    """Begin the OAuth2 Authorization Code flow: 302 -> accounts.google.com.
    State (nonce) is HMAC-signed and also mirrored into an HttpOnly cookie so
    callback can prove the handshake was initiated by THIS server.
    For .ir requests, redirect_uri routes through the canonical registered domain
    (ibo-ts.com) to comply with Google Cloud Console allowed origin policies."""
    client_id = os.getenv("GOOGLE_CLIENT_ID", "")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET", "")
    if not client_id or not client_secret:
        raise HTTPException(status_code=503, detail="احراز هویت گوگل پیکربندی نشده است.")

    host = _request_host(request)
    if not _is_allowed_google_host(host):
        raise HTTPException(status_code=400, detail="دامنه مجاز برای ورود گوگل نیست.")

    nonce = secrets.token_urlsafe(16)
    code_verifier = secrets.token_urlsafe(48)
    state_blob = _sign_state({"n": nonce, "vd": int(time.time()), "th": host, "cv": code_verifier})

    import base64 as _b64, urllib.parse as _up
    challenge_digest = hashlib.sha256(code_verifier.encode()).digest()
    code_challenge = _b64.urlsafe_b64encode(challenge_digest).decode().rstrip("=")

    # If initiated on .ir, route callback via ibo-ts.com (Google Cloud restricts .ir TLD)
    if ".ir" in host:
        redirect_uri = "https://ibo-ts.com/api/v1/auth/google/callback"
        is_secure = True
    else:
        proto = "http" if ("localhost" in host or "127.0.0.1" in host) else "https"
        is_secure = False if ("localhost" in host or "127.0.0.1" in host) else True
        redirect_uri = f"{proto}://{host}/api/v1/auth/google/callback"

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
                    samesite="lax", path="/api/v1/auth", httponly=True, secure=is_secure)
    resp.set_cookie(GOOGLE_PKCE_COOKIE, code_verifier, max_age=GOOGLE_STATE_TTL,
                    samesite="lax", path="/api/v1/auth", httponly=True, secure=is_secure)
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

    claimed = _verify_state(state_param)
    if not claimed:
        raise HTTPException(status_code=403, detail="فاصله امنیتی مرورگر منقضی یا دستکاری‌شده است.")

    target_host = claimed.get("th") or ""
    state_cookie = request.cookies.get(GOOGLE_STATE_COOKIE, "")
    if state_cookie and not hmac.compare_digest(state_cookie, state_param):
        raise HTTPException(status_code=403, detail="فاصله امنیتی مرورگر (state) نامعتبر است.")

    host = _request_host(request)
    if not _is_allowed_google_host(host):
        raise HTTPException(status_code=400, detail="دامنه مجاز برای ورود گوگل نیست.")
    proto = "http" if ("localhost" in host or "127.0.0.1" in host) else "https"
    redirect_uri = f"{proto}://{host}/api/v1/auth/google/callback"

    code_verifier = request.cookies.get(GOOGLE_PKCE_COOKIE, "") or claimed.get("cv", "")
    if not code_verifier:
        raise HTTPException(status_code=403, detail="فاصله امنیتی PKCE از دست رفته است.")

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
    except Exception as exc:
        logger.warning("auth_google suppressed exception: %s", exc)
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

    # If the login was initiated on .ir, hand over session to .ir domain
    if target_host and ".ir" in target_host and target_host != host:
        ticket = _sign_state({"jwt": jwt, "u": user.id, "vd": int(time.time())})
        return Response(
            status_code=303,
            headers={
                "Location": f"https://{target_host}/api/v1/auth/sso-bridge?ticket={ticket}",
                "Cache-Control": "no-store"
            }
        )

    is_secure = False if ("localhost" in host or "127.0.0.1" in host) else True
    # Cross-site cookie: api.ibo-ts.com is a different site from the frontend
    # domains, so SameSite=None (+ the Secure flag it requires) is needed in
    # production for the browser to send it back at all.
    session_samesite = "none" if is_secure else "lax"
    resp = Response(status_code=303, headers={"Location": f"/?auth=ok&token={jwt}", "Cache-Control": "no-store"})
    resp.set_cookie("ibots_session_jwt", jwt, max_age=86400*30, samesite=session_samesite,
                    path="/", httponly=True, secure=is_secure)
    # one-time use cookies are consumed
    resp.delete_cookie(GOOGLE_STATE_COOKIE, path="/api/v1/auth")
    resp.delete_cookie(GOOGLE_PKCE_COOKIE, path="/api/v1/auth")
    return resp


@router.get("/sso-bridge", include_in_schema=False)
async def sso_bridge(request: Request, ticket: str = ""):
    """Receives cross-domain SSO handover ticket (e.g. from ibo-ts.com to ibo-ts.ir).
    Validates cryptographic signature, plants the session cookie on target domain, and redirects to frontend.
    """
    if not ticket:
        raise HTTPException(status_code=400, detail="بلیت احراز هویت ارائه نشده است.")
    claimed = _verify_state(ticket)
    if not claimed:
        raise HTTPException(status_code=403, detail="بلیت احراز هویت منقضی یا نامعتبر است.")

    jwt = claimed.get("jwt")
    if not jwt:
        raise HTTPException(status_code=400, detail="توکن احراز هویت در بلیت یافت نشد.")

    host = _request_host(request)
    is_secure = False if ("localhost" in host or "127.0.0.1" in host) else True

    resp = Response(
        status_code=303,
        headers={"Location": f"/?auth=ok&token={jwt}", "Cache-Control": "no-store"}
    )
    resp.set_cookie(
        "ibots_session_jwt",
        jwt,
        max_age=86400 * 30,
        samesite="lax",
        path="/",
        httponly=True,
        secure=is_secure
    )
    return resp


@router.get("/session-resolve", response_model=AuthResponse)
async def resolve_session_cookie(request: Request, response: Response, db: AsyncSession = Depends(get_db)):
    """Mints a frontend JWT from the HttpOnly session cookie set by the OAuth
    callback (redirect flow return on mirror host). Cookie-only exchange."""
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate"
    jwt_cookie = request.cookies.get("ibots_session_jwt", "")
    # This endpoint is called optimistically by the SPA on every guest page load
    # to detect an OAuth redirect return. A missing/expired cookie is a normal
    # guest state, not an error: return 200 with token=null so the browser
    # console stays clean and monitoring is not flooded with 401s.
    if not jwt_cookie:
        return AuthResponse(status="no_session", token=None,
                            message="نشست ورود گوگل یافت نشد.")
    pwd_payload = verify_access_token(jwt_cookie)
    user_id = pwd_payload.get("sub") if pwd_payload else None
    if not user_id:
        return AuthResponse(status="no_session", token=None,
                            message="نشست ورود گوگل منقضی شده است.")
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
