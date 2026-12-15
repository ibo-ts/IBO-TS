import logging
"""GitHub OAuth2 authorization code flow & authentication.

Provides:
  - GET  /api/v1/auth/github/config    -> returns client_id for frontend UI
  - GET  /api/v1/auth/github/start     -> 302 redirect to github.com/login/oauth/authorize
  - GET  /api/v1/auth/github/login     -> alias redirect to /start
  - GET  /api/v1/auth/github/callback  -> code exchange, user upsert, set session JWT, 303 redirect
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import ExternalIdentity, User
from core.auth_utils import create_access_token
from core.affiliate_utils import assign_referral_code_if_needed

router = APIRouter(tags=["Authentication & Identity (GitHub)"])

logger = logging.getLogger(__name__)

GITHUB_AUTH_START_ENDPOINT = "https://github.com/login/oauth/authorize"
GITHUB_TOKEN_EXCHANGE_ENDPOINT = "https://github.com/login/oauth/access_token"
GITHUB_USER_ENDPOINT = "https://api.github.com/user"
GITHUB_USER_EMAILS_ENDPOINT = "https://api.github.com/user/emails"
GITHUB_IDENTITY_ISSUER = "https://github.com"

GITHUB_STATE_COOKIE = "ibo_ghstate"
GITHUB_STATE_TTL = 600

ALLOWED_OAUTH_HOSTS = {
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


def _is_allowed_github_host(host: str) -> bool:
    h = (host or "").split(":")[0].strip().lower()
    return (
        h in ALLOWED_OAUTH_HOSTS
        or h.endswith(".ibo-ts.com")
        or h.endswith(".ibo-ts.ir")
        or h in ("localhost", "127.0.0.1")
    )


def _request_host(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-host", "")
    host = forwarded.split(",")[0].strip().lower() if forwarded else ""
    return host or request.headers.get("host", "").lower()


def _sign_state(payload: dict) -> str:
    from core.auth_utils import AUTH_SECRET
    raw = json.dumps(payload, separators=(",", ":")).encode()
    b64 = base64.urlsafe_b64encode(raw).decode().rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode(), b64.encode(), hashlib.sha256).hexdigest()
    return f"{b64}.{sig}"


def _verify_state(signed: str) -> Optional[dict]:
    from core.auth_utils import AUTH_SECRET
    parts = signed.split(".")
    if len(parts) != 2:
        return None
    b64, sig = parts
    expected_sig = hmac.new(AUTH_SECRET.encode(), b64.encode(), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    try:
        raw = base64.urlsafe_b64decode(b64 + "=" * (-len(b64) % 4))
        data = json.loads(raw.decode())
        if time.time() - data.get("vd", 0) > GITHUB_STATE_TTL:
            return None
        return data
    except Exception as exc:
        logger.warning("auth_github suppressed exception: %s", exc)
        return None


async def _upsert_github_user(db: AsyncSession, github_id: str, email: str, name: str) -> User:
    github_id = str(github_id or "").strip()
    if not github_id:
        raise HTTPException(status_code=400, detail="شناسه کاربری گیت‌هاب معتبر نیست.")

    identity_result = await db.execute(select(ExternalIdentity).where(
        ExternalIdentity.issuer == GITHUB_IDENTITY_ISSUER,
        ExternalIdentity.subject == github_id,
    ))
    identity = identity_result.scalar_one_or_none()
    if identity:
        linked_user = await db.get(User, identity.user_id)
        if linked_user is None or not linked_user.is_active:
            raise HTTPException(status_code=403, detail="حساب کاربری متصل به گیت‌هاب غیرفعال است.")
        return linked_user

    result = await db.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()
    if user:
        # Link existing user account
        db.add(ExternalIdentity(
            user_id=user.id,
            issuer=GITHUB_IDENTITY_ISSUER,
            subject=github_id,
            provider="github",
            email_at_link=email,
        ))
        await db.commit()
        return user

    import datetime
    user_id = f"gh_{github_id[:24]}" if github_id else \
        f"usr_{int(datetime.datetime.now().timestamp()*1000)}_{secrets.token_hex(3)}"
    user = User(
        id=user_id,
        email=email,
        auth_provider="github_sso",
        full_name=name or f"GitHub User {github_id}",
        is_verified=True,
        is_active=True,
    )
    await assign_referral_code_if_needed(db, user)
    db.add(user)
    db.add(ExternalIdentity(
        user_id=user_id,
        issuer=GITHUB_IDENTITY_ISSUER,
        subject=github_id,
        provider="github",
        email_at_link=email,
    ))
    await db.commit()
    await db.refresh(user)
    return user


def _get_github_credentials(host: str = "") -> tuple[str, str]:
    """Resolves GitHub OAuth client ID and secret.
    Supports domain-specific credentials (e.g. for .ir and .com apps)
    as GitHub OAuth Apps strictly support a single redirect URI per app,
    with fallback to universal GITHUB_CLIENT_ID / GITHUB_CLIENT_SECRET.
    """
    def _clean(v: str) -> str:
        v = (v or "").strip()
        return "" if v.upper() in {"CHANGE_ME", "CHANGEME", "YOUR_GITHUB_CLIENT_ID", "YOUR_GITHUB_CLIENT_SECRET"} else v

    host = (host or "").lower()
    if ".ir" in host:
        cid = _clean(os.getenv("GITHUB_CLIENT_ID_IR", "")) or _clean(os.getenv("GITHUB_CLIENT_ID", ""))
        sec = _clean(os.getenv("GITHUB_CLIENT_SECRET_IR", "")) or _clean(os.getenv("GITHUB_CLIENT_SECRET", ""))
        if cid and sec:
            return cid, sec
    elif ".com" in host:
        cid = _clean(os.getenv("GITHUB_CLIENT_ID_COM", "")) or _clean(os.getenv("GITHUB_CLIENT_ID", ""))
        sec = _clean(os.getenv("GITHUB_CLIENT_SECRET_COM", "")) or _clean(os.getenv("GITHUB_CLIENT_SECRET", ""))
        if cid and sec:
            return cid, sec

    return _clean(os.getenv("GITHUB_CLIENT_ID", "")), _clean(os.getenv("GITHUB_CLIENT_SECRET", ""))


@router.get("/github/config")
async def get_github_config(request: Request):
    host = _request_host(request)
    client_id, client_secret = _get_github_credentials(host)
    is_live = bool(client_id and client_secret)
    return {
        "client_id": client_id or "github_oauth_client",
        "configured": True,
        "mode": "live" if is_live else "sandbox",
    }


def _auth_error_redirect(message: str = "github_auth_failed") -> Response:
    from urllib.parse import quote
    return Response(
        status_code=303,
        headers={"Location": f"/?auth_error={quote(message)}", "Cache-Control": "no-store"},
    )


@router.get("/github/start", include_in_schema=False)
@router.get("/github/login", include_in_schema=False)
async def github_auth_start(request: Request, db: AsyncSession = Depends(get_db)):
    host = _request_host(request)
    client_id, client_secret = _get_github_credentials(host)
    if not client_id or not client_secret:
        # Dev/sandbox fallback only for local hosts; never auto-login on public domains.
        if host.split(":")[0] in ("localhost", "127.0.0.1"):
            is_secure = False
            user = await _upsert_github_user(db, "gh_trader_1001", "trader@github.com", "GitHub Trader")
            jwt = create_access_token(user.id, user.email, role=user.role or "user")
            resp = Response(status_code=303, headers={"Location": f"/?auth=ok&token={jwt}", "Cache-Control": "no-store"})
            resp.set_cookie("ibots_session_jwt", jwt, max_age=86400 * 30, samesite="lax", path="/", httponly=True, secure=is_secure)
            return resp
        logger.warning("GitHub OAuth not configured for host=%s", host)
        return _auth_error_redirect("github_unconfigured")

    if not _is_allowed_github_host(host):
        logger.warning("GitHub OAuth blocked for host=%s", host)
        return _auth_error_redirect("github_host_not_allowed")

    # Unified OAuth App callback: for .ir requests, route callback via canonical ibo-ts.com
    if ".ir" in host:
        redirect_uri = "https://ibo-ts.com/api/v1/auth/github/callback"
        is_secure = True
    else:
        proto = "http" if ("localhost" in host or "127.0.0.1" in host) else "https"
        is_secure = False if ("localhost" in host or "127.0.0.1" in host) else True
        redirect_uri = f"{proto}://{host}/api/v1/auth/github/callback"

    nonce = secrets.token_urlsafe(16)
    state_blob = _sign_state({"n": nonce, "vd": int(time.time()), "h": host, "th": host})

    import urllib.parse as _up
    q = _up.urlencode({
        "client_id": client_id,
        "redirect_uri": redirect_uri,
        "scope": "read:user user:email",
        "state": state_blob,
    })
    url = f"{GITHUB_AUTH_START_ENDPOINT}?{q}"

    resp = Response(status_code=302, headers={"Location": url, "Cache-Control": "no-store"})
    resp.set_cookie(GITHUB_STATE_COOKIE, state_blob, max_age=GITHUB_STATE_TTL,
                    samesite="lax", path="/api/v1/auth", httponly=True, secure=is_secure)
    return resp


@router.get("/github/callback", include_in_schema=False)
async def github_auth_callback(request: Request, db: AsyncSession = Depends(get_db)):
    host = _request_host(request)
    client_id, client_secret = _get_github_credentials(host)
    if not client_id or not client_secret:
        logger.warning("GitHub callback but OAuth not configured for host=%s", host)
        return _auth_error_redirect("github_unconfigured")

    error = request.query_params.get("error")
    if error:
        logger.warning("GitHub OAuth error=%s host=%s", error, host)
        return _auth_error_redirect(f"github_{error}")

    state_param = request.query_params.get("state", "")
    code = request.query_params.get("code", "")
    if not code or not state_param:
        return _auth_error_redirect("github_missing_params")

    state_cookie = request.cookies.get(GITHUB_STATE_COOKIE, "")
    if state_cookie and not hmac.compare_digest(state_cookie, state_param):
        logger.warning("GitHub OAuth state cookie mismatch host=%s", host)
        return _auth_error_redirect("github_state_invalid")
    claimed = _verify_state(state_param)
    if not claimed:
        return _auth_error_redirect("github_state_expired")

    target_host = claimed.get("th") or claimed.get("h") or ""

    host = _request_host(request)
    proto = "http" if ("localhost" in host or "127.0.0.1" in host) else "https"
    redirect_uri = f"{proto}://{host}/api/v1/auth/github/callback"

    import httpx
    # 1. Exchange code for access_token
    try:
        async with httpx.AsyncClient(timeout=12.0) as client:
            res = await client.post(
                GITHUB_TOKEN_EXCHANGE_ENDPOINT,
                headers={"Accept": "application/json"},
                data={
                    "client_id": client_id,
                    "client_secret": client_secret,
                    "code": code,
                    "redirect_uri": redirect_uri,
                },
            )
            if res.status_code != 200:
                logger.warning("GitHub token exchange failed status=%s host=%s", res.status_code, host)
                return _auth_error_redirect("github_token_exchange_failed")
            token_data = res.json()
            access_token = token_data.get("access_token")
            if not access_token:
                err_desc = token_data.get("error_description", "no_access_token")
                logger.warning("GitHub token missing host=%s err=%s", host, err_desc)
                return _auth_error_redirect("github_token_missing")

            # 2. Get GitHub user profile
            user_res = await client.get(
                GITHUB_USER_ENDPOINT,
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Accept": "application/vnd.github.v3+json",
                    "User-Agent": "IBO-TS-OAuth",
                },
            )
            if user_res.status_code != 200:
                logger.warning("GitHub user fetch failed status=%s host=%s", user_res.status_code, host)
                return _auth_error_redirect("github_user_fetch_failed")
            gh_user = user_res.json()
            gh_id = str(gh_user.get("id"))
            gh_login = gh_user.get("login") or f"user_{gh_id}"
            gh_name = gh_user.get("name") or gh_login
            email = gh_user.get("email")

            # 3. If primary email is null/private, fetch from /user/emails
            if not email:
                emails_res = await client.get(
                    GITHUB_USER_EMAILS_ENDPOINT,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Accept": "application/vnd.github.v3+json",
                        "User-Agent": "IBO-TS-OAuth",
                    },
                )
                if emails_res.status_code == 200:
                    for em in emails_res.json():
                        if em.get("primary") and em.get("verified"):
                            email = em.get("email")
                            break
                        elif not email and em.get("verified"):
                            email = em.get("email")

            if not email:
                email = f"{gh_login}@users.noreply.github.com"
    except Exception as e:
        logger.exception("GitHub OAuth callback failed host=%s", host)
        return _auth_error_redirect("github_callback_failed")

    # 4. Upsert user and generate session JWT
    user = await _upsert_github_user(db, gh_id, email.lower().strip(), gh_name)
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
    # The frontend (ibo-ts.com / ibo-ts.ir) and the API (api.ibo-ts.com) are
    # different sites, so this session cookie must be sent cross-site.
    # SameSite=None requires Secure=True, which `is_secure` already is in
    # production; only fall back to Lax for local/dev where it isn't.
    session_samesite = "none" if is_secure else "lax"
    resp = Response(status_code=303, headers={"Location": f"/?auth=ok&token={jwt}", "Cache-Control": "no-store"})
    resp.set_cookie("ibots_session_jwt", jwt, max_age=86400 * 30, samesite=session_samesite,
                    path="/", httponly=True, secure=is_secure)
    resp.delete_cookie(GITHUB_STATE_COOKIE, path="/api/v1/auth")
    return resp
