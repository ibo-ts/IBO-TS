"""
Admin Live Logs API & UI Router
Provides authenticated access to live latest_details.py execution, live streaming status,
and serves the /adminlogs interactive dashboard.
"""

import os
import hmac
import hashlib
import secrets
import base64
from pathlib import Path
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Header, status, Request
from fastapi.responses import JSONResponse, FileResponse
from fastapi.security import HTTPBasic, HTTPBasicCredentials
from pydantic import BaseModel

from core.admin_logs_service import execute_latest_details
from api.routes.auth_routes import get_current_user, get_current_user_optional
from core.vault.models import User

router = APIRouter(tags=["Admin Live Logs"])
security = HTTPBasic(auto_error=False)

# Configured Master Credentials for Admin Logs — env vars ONLY, no fallbacks.
# Validation is lazy: a missing configuration disables this router (503) instead
# of crashing the whole backend at import time.
MASTER_ADMIN_USER = os.getenv("ADMIN_LOGS_USER", "")
MASTER_ADMIN_PASS = os.getenv("ADMIN_LOGS_PASS", "")
SECRET_SALT = os.getenv("AUTH_SECRET_KEY", "")


def _admin_config_ready() -> bool:
    return bool(MASTER_ADMIN_USER and MASTER_ADMIN_PASS and SECRET_SALT)


def _require_admin_config() -> None:
    if not _admin_config_ready():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Admin logs are not configured (ADMIN_LOGS_USER/ADMIN_LOGS_PASS/AUTH_SECRET_KEY).",
        )

BASE_DIR = Path(__file__).resolve().parent.parent.parent
STATIC_DIR = BASE_DIR / "static"


def generate_admin_token() -> str:
    """Generates a secure HMAC authentication token for adminlogs session."""
    _require_admin_config()
    payload = f"{MASTER_ADMIN_USER}:{MASTER_ADMIN_PASS}"
    sig = hmac.new(SECRET_SALT.encode("utf-8"), payload.encode("utf-8"), hashlib.sha256).hexdigest()
    raw = f"{MASTER_ADMIN_USER}|{sig}"
    return base64.urlsafe_b64encode(raw.encode("utf-8")).decode("utf-8")


def verify_admin_token(token: str) -> bool:
    """Verifies HMAC authentication token."""
    if not _admin_config_ready():
        return False
    try:
        raw = base64.urlsafe_b64decode(token.encode("utf-8")).decode("utf-8")
        parts = raw.split("|")
        if len(parts) != 2:
            return False
        user, sig = parts[0], parts[1]
        if not secrets.compare_digest(user, MASTER_ADMIN_USER):
            return False
        expected = hmac.new(
            SECRET_SALT.encode("utf-8"),
            f"{MASTER_ADMIN_USER}:{MASTER_ADMIN_PASS}".encode("utf-8"),
            hashlib.sha256
        ).hexdigest()
        return secrets.compare_digest(sig, expected)
    except Exception:
        return False


def verify_credentials(
    credentials: Optional[HTTPBasicCredentials] = Depends(security),
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
) -> bool:
    """
    Validates either HTTP Basic Auth or Bearer / X-Admin-Token against MASTER_ADMIN_USER & PASS.
    """
    _require_admin_config()

    # 1. Check HTTP Basic
    if credentials:
        user_ok = secrets.compare_digest(credentials.username, MASTER_ADMIN_USER)
        pass_ok = secrets.compare_digest(credentials.password, MASTER_ADMIN_PASS)
        if user_ok and pass_ok:
            return True

    # 2. Check X-Admin-Token
    if x_admin_token and verify_admin_token(x_admin_token):
        return True

    # 3. Check Authorization header (Bearer or custom token)
    if authorization:
        if authorization.startswith("Bearer "):
            token = authorization[7:].strip()
            if verify_admin_token(token):
                return True
        elif authorization.startswith("Basic "):
            try:
                b64_str = authorization[6:].strip()
                decoded = base64.b64decode(b64_str).decode("utf-8")
                u, p = decoded.split(":", 1)
                if secrets.compare_digest(u, MASTER_ADMIN_USER) and secrets.compare_digest(p, MASTER_ADMIN_PASS):
                    return True
            except Exception:
                pass

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Dastrasi gheyr-e mojaz: Shenaseh ya Ramz-e oboor eshtebah ast.",
        headers={"WWW-Authenticate": 'Basic realm="IBO-TS Admin Logs"'},
    )


class AuthLoginRequest(BaseModel):
    username: str
    password: str


@router.post("/api/v1/admin/logs/auth")
async def login_admin_logs(
    req: AuthLoginRequest,
    current_user: User = Depends(get_current_user),
):
    """Authenticates the standard JWT admin session and issues a session token
    scoped to the admin-logs UI. Requires a valid Bearer JWT with role == admin."""
    if current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Dastasi gheyr-e mojaz."
        )

    token = generate_admin_token()
    return {
        "success": True,
        "token": token,
        "username": current_user.email,
        "message": "Vorood ba movaffaghiat anjam shod. Khosh amadid!",
    }


@router.get("/api/v1/admin/logs/live")
async def get_live_logs(
    force: bool = False,
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Returns the live terminal output and running status of latest_details.py.
    Requires EITHER a valid JWT with role == admin OR a scoped admin-logs session token."""
    # Allow the scoped admin-logs session token (issued by /api/v1/admin/logs/auth)
    # as an alternative to the standard admin JWT.
    if x_admin_token and verify_admin_token(x_admin_token):
        pass
    elif authorization and authorization.startswith("Bearer ") and verify_admin_token(authorization[7:].strip()):
        pass
    elif current_user is not None and current_user.role == "admin":
        pass
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dastasi gheyr-e mojaz.")
    data = execute_latest_details(force=force)
    return data


@router.post("/api/v1/admin/logs/rerun")
async def rerun_live_logs(
    authorization: Optional[str] = Header(None),
    x_admin_token: Optional[str] = Header(None),
    current_user: Optional[User] = Depends(get_current_user_optional),
):
    """Forces an immediate re-execution of latest_details.py and returns fresh output.
    Requires EITHER a valid JWT with role == admin OR a scoped admin-logs session token."""
    if x_admin_token and verify_admin_token(x_admin_token):
        pass
    elif authorization and authorization.startswith("Bearer ") and verify_admin_token(authorization[7:].strip()):
        pass
    elif current_user is not None and current_user.role == "admin":
        pass
    else:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Dastasi gheyr-e mojaz.")
    data = execute_latest_details(force=True)
    return data


@router.api_route("/adminlogs", methods=["GET", "HEAD"], include_in_schema=False)
@router.api_route("/adminlogs/", methods=["GET", "HEAD"], include_in_schema=False)
async def serve_admin_logs_page(request: Request):
    """Serves the interactive Admin Logs UI."""
    page_path = STATIC_DIR / "adminlogs.html"
    if page_path.exists():
        return FileResponse(
            str(page_path),
            media_type="text/html; charset=utf-8",
            headers={
                "Cache-Control": "no-cache, no-store, must-revalidate",
                "Pragma": "no-cache",
                "Expires": "0",
            }
        )
    return JSONResponse(status_code=404, content={"error": "adminlogs.html not found"})
