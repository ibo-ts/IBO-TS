"""
Cafe Bazaar OAuth2 Authorization-Code Flow
-------------------------------------------
Step 1  (admin browser):  GET /api/v1/auth/bazaar/connect
        → Returns the Bazaar authorize URL.  Open it in a browser and approve.

Step 2  (Bazaar redirect): GET /api/v1/auth/bazaar/callback?code=<CODE>
        → Exchanges the code for access_token + refresh_token.
        → Saves BAZAAR_REFRESH_TOKEN into backend/.env automatically.
        → Shows a simple HTML success/error page (no frontend required).

Environment variables required (set before Step 1):
    BAZAAR_CLIENT_ID      – from Bazaar Developer Portal → Developer API
    BAZAAR_CLIENT_SECRET  – same
    BAZAAR_REDIRECT_URI   – must match what is registered in Bazaar portal
                            default: https://ibo-ts.ir/api/v1/auth/bazaar/callback
"""

import os
import re
import httpx
from pathlib import Path
from fastapi import APIRouter, Request, Depends
from fastapi.responses import HTMLResponse, JSONResponse

from core.auth_utils import verify_access_token
from api.routes.auth_routes import get_current_user
from api.routes.admin_routes import require_admin_user as require_admin

router = APIRouter(prefix="/api/v1/auth/bazaar", tags=["bazaar-oauth"])

_BAZAAR_TOKEN_URL = "https://pardakht.cafebazaar.ir/devapi/v2/auth/token/"
_BAZAAR_AUTH_URL  = "https://pardakht.cafebazaar.ir/devapi/v2/auth/authorize/"


def _env_path() -> Path:
    """Resolve the backend/.env file path regardless of CWD."""
    here = Path(__file__).resolve()
    # Walk up: routes/ → api/ → backend/
    return here.parent.parent.parent / ".env"


def _get_redirect_uri() -> str:
    return os.getenv(
        "BAZAAR_REDIRECT_URI",
        "https://ibo-ts.ir/api/v1/auth/bazaar/callback"
    )


def _save_refresh_token(refresh_token: str) -> bool:
    """
    Persist BAZAAR_REFRESH_TOKEN in backend/.env.
    - If the key already exists → replaces the value.
    - If it doesn't exist → appends it after BAZAAR_CLIENT_SECRET line.
    Returns True on success.
    """
    env_file = _env_path()
    if not env_file.exists():
        return False

    content = env_file.read_text(encoding="utf-8")

    new_line = f"BAZAAR_REFRESH_TOKEN={refresh_token}"
    pattern  = re.compile(r"^BAZAAR_REFRESH_TOKEN=.*$", re.MULTILINE)

    if pattern.search(content):
        content = pattern.sub(new_line, content)
    else:
        # Insert right after BAZAAR_CLIENT_SECRET line (or at end)
        insert_after = re.compile(r"(BAZAAR_CLIENT_SECRET=.*)", re.MULTILINE)
        if insert_after.search(content):
            content = insert_after.sub(r"\1\n" + new_line, content, count=1)
        else:
            content = content.rstrip("\n") + "\n" + new_line + "\n"

    env_file.write_text(content, encoding="utf-8")
    return True


# ─────────────────────────────────────────────────────────────────────────────
# Step 1 — Admin triggers the OAuth flow
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/connect")
async def bazaar_connect(current_user=Depends(require_admin)):
    """
    Admin-only. Returns the Bazaar authorization URL to open in a browser.
    After the user approves, Bazaar redirects to /callback with ?code=...
    """
    client_id    = os.getenv("BAZAAR_CLIENT_ID", "")
    redirect_uri = _get_redirect_uri()

    if not client_id:
        return JSONResponse(
            status_code=503,
            content={"error": "BAZAAR_CLIENT_ID not configured in .env"}
        )

    auth_url = (
        f"{_BAZAAR_AUTH_URL}"
        f"?response_type=code"
        f"&access_type=offline"
        f"&redirect_uri={redirect_uri}"
        f"&client_id={client_id}"
    )

    return JSONResponse({
        "action": "open_this_url_in_browser",
        "auth_url": auth_url,
        "redirect_uri_registered_in_panel": redirect_uri,
        "note": (
            "Open auth_url in a browser while logged in to Cafe Bazaar developer account. "
            "After approval, the callback endpoint will auto-save the refresh_token to .env."
        )
    })


# ─────────────────────────────────────────────────────────────────────────────
# Step 2 — Bazaar redirects here after developer approval
# ─────────────────────────────────────────────────────────────────────────────
@router.get("/callback", response_class=HTMLResponse)
async def bazaar_callback(request: Request, code: str = "", error: str = ""):
    """
    Receives the authorization code from Cafe Bazaar, exchanges it for
    access_token + refresh_token, and persists the refresh_token in .env.
    No authentication required — this is called by Bazaar's servers.
    """

    def _html(title: str, body: str, ok: bool) -> HTMLResponse:
        color = "#22c55e" if ok else "#ef4444"
        icon  = "✅" if ok else "❌"
        html = f"""<!DOCTYPE html>
<html dir="rtl" lang="fa">
<head><meta charset="utf-8">
<title>{title}</title>
<style>
  body{{font-family:Vazirmatn,Arial,sans-serif;background:#0f172a;color:#e2e8f0;
       display:flex;align-items:center;justify-content:center;min-height:100vh;margin:0}}
  .card{{background:#1e293b;border:1px solid #334155;border-radius:16px;padding:40px;
         max-width:520px;text-align:center;box-shadow:0 20px 60px #0005}}
  h1{{color:{color};font-size:2rem;margin-bottom:12px}}{icon}
  p{{color:#94a3b8;line-height:1.7}}
  code{{background:#0f172a;padding:4px 8px;border-radius:6px;color:#38bdf8;font-size:.85rem}}
</style>
</head>
<body><div class="card">
  <h1>{icon} {title}</h1>
  <p>{body}</p>
</div></body></html>"""
        return HTMLResponse(content=html, status_code=200)

    # ── Error from Bazaar ──
    if error or not code:
        msg = error or "کد تأیید از کافه‌بازار دریافت نشد."
        return _html("خطا در اتصال کافه‌بازار", f"پیام: <code>{msg}</code>", ok=False)

    client_id     = os.getenv("BAZAAR_CLIENT_ID", "")
    client_secret = os.getenv("BAZAAR_CLIENT_SECRET", "")
    redirect_uri  = _get_redirect_uri()

    if not client_id or not client_secret:
        return _html(
            "پیکربندی ناقص",
            "متغیرهای <code>BAZAAR_CLIENT_ID</code> و <code>BAZAAR_CLIENT_SECRET</code> "
            "در فایل <code>.env</code> تنظیم نشده‌اند.",
            ok=False
        )

    # ── Exchange code for tokens ──
    try:
        async with httpx.AsyncClient(timeout=15.0) as client:
            token_resp = await client.post(
                _BAZAAR_TOKEN_URL,
                data={
                    "grant_type":    "authorization_code",
                    "code":          code,
                    "client_id":     client_id,
                    "client_secret": client_secret,
                    "redirect_uri":  redirect_uri,
                },
            )
    except Exception as exc:
        return _html("خطای شبکه", f"اتصال به کافه‌بازار ناموفق: <code>{exc}</code>", ok=False)

    if token_resp.status_code != 200:
        return _html(
            "پاسخ نامعتبر کافه‌بازار",
            f"HTTP {token_resp.status_code}: <code>{token_resp.text[:300]}</code>",
            ok=False
        )

    payload       = token_resp.json()
    refresh_token = payload.get("refresh_token", "")
    access_token  = payload.get("access_token",  "")

    if not refresh_token:
        return _html(
            "توکن دریافت نشد",
            f"پاسخ کافه‌بازار فاقد <code>refresh_token</code> است: "
            f"<code>{str(payload)[:300]}</code>",
            ok=False
        )

    # ── Persist refresh_token in .env ──
    saved = _save_refresh_token(refresh_token)

    # Also update the in-process environment so the running server uses it
    # immediately without a restart.
    os.environ["BAZAAR_REFRESH_TOKEN"] = refresh_token

    if saved:
        return _html(
            "اتصال موفق!",
            "توکن بازار با موفقیت ذخیره شد.<br>"
            "سرور اکنون می‌تواند خریدهای کافه‌بازار را بدون راه‌اندازی مجدد تأیید کند.<br><br>"
            f"<small>access_token (۱ ساعته): <code>{access_token[:20]}…</code></small>",
            ok=True
        )
    else:
        return _html(
            "توکن دریافت شد — ذخیره دستی لازم است",
            f"فایل <code>.env</code> یافت نشد. مقدار زیر را دستی اضافه کنید:<br><br>"
            f"<code>BAZAAR_REFRESH_TOKEN={refresh_token}</code>",
            ok=False
        )
