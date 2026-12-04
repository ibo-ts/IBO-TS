import logging
"""Authentication utilities: Password hashing, Token generation, Email OTP.
FIXED: Removed hardcoded AUTH_SECRET fallback. Require env var.
"""

import os
import hmac
import hashlib
import secrets
import json
import base64
import time
import html as html_lib
from typing import Optional, Dict, Any, Set

AUTH_SECRET = os.environ.get("AUTH_SECRET_KEY", "")
if not AUTH_SECRET:
    raise RuntimeError(
        "AUTH_SECRET_KEY is not set in environment! "
        "Set AUTH_SECRET_KEY in backend/.env before starting the backend."
    )


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
    return f"{salt}:{key.hex()}"


def verify_password(stored_hash: str, password: str) -> bool:
    try:
        salt, key_hex = stored_hash.split(":", 1)
        candidate = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 100_000)
        return hmac.compare_digest(candidate.hex(), key_hex)
    except Exception as exc:
        logger.debug("suppressed exception in auth_utils.py: %s", exc)
        return False


# --------------------------------------------------------------------------- #
# Token state
# --------------------------------------------------------------------------- #
# Access tokens are short-lived and typed.  Refresh tokens are long-lived and
# can never be used as access tokens (the `type` claim is enforced below).
# Revocation/epoch state supports shared Redis (multi-worker/HA) with safe
# in-process fallback for dev/tests when REDIS_URL is unavailable.
import threading
logger = logging.getLogger(__name__)

_REVOKED_REFRESH_TOKENS: Set[str] = set()
_REVOKED_ACCESS_TOKENS: Dict[str, float] = {}   # token -> exp (unix ts)
_REFRESH_LOCK = threading.RLock()
_USER_TOKEN_EPOCH: Dict[str, int] = {}          # user_id -> password/token epoch
_REDIS_CLIENT = None
_REDIS_INIT_ATTEMPTED = False
_REDIS_LAST_ERROR = ""
_TOKEN_STATE_STATS = {
    "backend": "memory",
    "redis_available": False,
    "redis_errors": 0,
    "fallback_reads": 0,
    "fallback_writes": 0,
}

ACCESS_TOKEN_TTL_SECONDS = int(os.getenv("ACCESS_TOKEN_TTL_SECONDS", "86400"))      # 24h
REFRESH_TOKEN_TTL_SECONDS = int(os.getenv("REFRESH_TOKEN_TTL_SECONDS", "2592000"))  # 30d


def _mark_redis_error(exc: Exception) -> None:
    global _REDIS_LAST_ERROR
    _REDIS_LAST_ERROR = f"{type(exc).__name__}"
    _TOKEN_STATE_STATS["redis_errors"] = int(_TOKEN_STATE_STATS.get("redis_errors", 0)) + 1
    _TOKEN_STATE_STATS["redis_available"] = False
    _TOKEN_STATE_STATS["backend"] = "memory-fallback"
    logger.warning("auth token-state redis error; using memory fallback: %s", exc)


def get_token_state_health() -> Dict[str, Any]:
    r = _redis()
    return {
        "backend": "redis" if r is not None else "memory",
        "redis_configured": bool((os.getenv("REDIS_URL") or "").strip()),
        "redis_available": r is not None,
        "redis_last_error": _REDIS_LAST_ERROR,
        "revoked_access_tokens_memory": len(_REVOKED_ACCESS_TOKENS),
        "revoked_refresh_tokens_memory": len(_REVOKED_REFRESH_TOKENS),
        "user_epochs_memory": len(_USER_TOKEN_EPOCH),
        **_TOKEN_STATE_STATS,
    }


def _redis():
    global _REDIS_CLIENT, _REDIS_INIT_ATTEMPTED
    if _REDIS_CLIENT is not None:
        _TOKEN_STATE_STATS["redis_available"] = True
        _TOKEN_STATE_STATS["backend"] = "redis"
        return _REDIS_CLIENT
    if _REDIS_INIT_ATTEMPTED:
        return None
    _REDIS_INIT_ATTEMPTED = True
    url = (os.getenv("REDIS_URL") or "").strip()
    if not url:
        _TOKEN_STATE_STATS["backend"] = "memory"
        _TOKEN_STATE_STATS["redis_available"] = False
        return None
    try:
        import redis as _redis_mod
        client = _redis_mod.Redis.from_url(url, decode_responses=True, socket_connect_timeout=0.2, socket_timeout=0.2)
        client.ping()
        _REDIS_CLIENT = client
        _TOKEN_STATE_STATS["redis_available"] = True
        _TOKEN_STATE_STATS["backend"] = "redis"
    except Exception as exc:
        _mark_redis_error(exc)
        _REDIS_CLIENT = None
    return _REDIS_CLIENT


def _refresh_rev_key(token: str) -> str:
    return f"auth:refresh:revoked:{token}"


def _access_rev_key(token: str) -> str:
    return f"auth:access:revoked:{token}"


def _user_epoch_key(user_id: str) -> str:
    return f"auth:user:epoch:{user_id}"


def _prune_revoked_access() -> None:
    now = time.time()
    for token in [t for t, exp in _REVOKED_ACCESS_TOKENS.items() if exp <= now]:
        _REVOKED_ACCESS_TOKENS.pop(token, None)


def get_user_token_epoch(user_id: str) -> int:
    r = _redis()
    if r is not None:
        try:
            val = r.get(_user_epoch_key(user_id))
            if val is not None:
                return int(val)
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_reads"] = int(_TOKEN_STATE_STATS.get("fallback_reads", 0)) + 1
    with _REFRESH_LOCK:
        return int(_USER_TOKEN_EPOCH.get(user_id, 0))


def revoke_user_tokens(user_id: str) -> int:
    """Invalidates every token previously issued for this user (password change)."""
    r = _redis()
    if r is not None:
        try:
            return int(r.incr(_user_epoch_key(user_id)))
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_writes"] = int(_TOKEN_STATE_STATS.get("fallback_writes", 0)) + 1
    with _REFRESH_LOCK:
        _USER_TOKEN_EPOCH[user_id] = int(_USER_TOKEN_EPOCH.get(user_id, 0)) + 1
        return _USER_TOKEN_EPOCH[user_id]


def revoke_access_token(token: str) -> bool:
    payload = _decode_token(token)
    if not payload or payload.get("type") == "refresh":
        return False
    exp = float(payload.get("exp", 0) or 0)
    ttl = max(1, int(exp - time.time()))
    r = _redis()
    if r is not None:
        try:
            r.setex(_access_rev_key(token), ttl, "1")
            return True
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_writes"] = int(_TOKEN_STATE_STATS.get("fallback_writes", 0)) + 1
    with _REFRESH_LOCK:
        _prune_revoked_access()
        _REVOKED_ACCESS_TOKENS[token] = exp
    return True


def is_access_token_revoked(token: str) -> bool:
    r = _redis()
    if r is not None:
        try:
            return bool(r.exists(_access_rev_key(token)))
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_reads"] = int(_TOKEN_STATE_STATS.get("fallback_reads", 0)) + 1
    with _REFRESH_LOCK:
        _prune_revoked_access()
        return token in _REVOKED_ACCESS_TOKENS


def _decode_token(token: str) -> Optional[Dict[str, Any]]:
    """Signature + expiry verification only.  Type/epoch checks live in callers."""
    try:
        parts = token.strip().split(".")
        if len(parts) != 3:
            return None
        h, p, s = parts
        expected = hmac.new(AUTH_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
        received = base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))
        if not hmac.compare_digest(expected, received):
            return None
        payload = json.loads(base64.urlsafe_b64decode(p + "=" * (-len(p) % 4)).decode())
        if payload.get("exp", 0) < time.time():
            return None
        return payload
    except Exception as exc:
        logger.debug("suppressed exception in auth_utils.py: %s", exc)
        return None


def create_access_token(user_id: str, email: str, role: str = "user",
                         expires_in: Optional[int] = None) -> str:
    ttl = ACCESS_TOKEN_TTL_SECONDS if expires_in is None else int(expires_in)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id, "email": email, "role": role,
        "type": "access", "ver": get_user_token_epoch(user_id),
        "iat": int(time.time()), "exp": int(time.time()) + ttl,
    }
    h = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    p = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    s = base64.urlsafe_b64encode(sig).decode().rstrip("=")
    return f"{h}.{p}.{s}"


def create_refresh_token(user_id: str, email: str, role: str = "user",
                         expires_in: Optional[int] = None) -> str:
    """Issues a refresh token used to mint new access tokens."""
    ttl = REFRESH_TOKEN_TTL_SECONDS if expires_in is None else int(expires_in)
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": user_id, "email": email, "role": role,
        "type": "refresh", "ver": get_user_token_epoch(user_id),
        "iat": int(time.time()), "exp": int(time.time()) + ttl,
    }
    h = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    p = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    s = base64.urlsafe_b64encode(sig).decode().rstrip("=")
    return f"{h}.{p}.{s}"


def verify_refresh_token(token: str) -> Optional[Dict[str, Any]]:
    """Verifies a refresh token and ensures it has not been revoked."""
    payload = _decode_token(token)
    if not payload or payload.get("type") != "refresh":
        return None
    if is_refresh_token_revoked(token):
        return None
    if payload.get("ver", 0) < get_user_token_epoch(str(payload.get("sub") or "")):
        return None
    return payload


def rotate_refresh_token(token: str) -> Optional[Dict[str, str]]:
    """Revokes old refresh token and issues a new refresh+access token pair."""
    payload = verify_refresh_token(token)
    if not payload:
        return None
    if not revoke_refresh_token(token):
        return None
    user_id = str(payload.get("sub") or "")
    email = str(payload.get("email") or "")
    role = str(payload.get("role") or "user")
    return {
        "access_token": create_access_token(user_id, email, role=role),
        "refresh_token": create_refresh_token(user_id, email, role=role),
        "user_id": user_id,
        "email": email,
        "role": role,
    }


def revoke_refresh_token(token: str) -> bool:
    """Marks a refresh token as revoked so it can no longer mint access tokens."""
    payload = _decode_token(token)
    if not payload or payload.get("type") != "refresh":
        return False
    ttl = max(1, int(float(payload.get("exp", 0) or 0) - time.time()))
    r = _redis()
    if r is not None:
        try:
            r.setex(_refresh_rev_key(token), ttl, "1")
            return True
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_writes"] = int(_TOKEN_STATE_STATS.get("fallback_writes", 0)) + 1
    with _REFRESH_LOCK:
        _REVOKED_REFRESH_TOKENS.add(token)
    return True


def is_refresh_token_revoked(token: str) -> bool:
    r = _redis()
    if r is not None:
        try:
            return bool(r.exists(_refresh_rev_key(token)))
        except Exception as exc:
            _mark_redis_error(exc)
    _TOKEN_STATE_STATS["fallback_reads"] = int(_TOKEN_STATE_STATS.get("fallback_reads", 0)) + 1
    with _REFRESH_LOCK:
        return token in _REVOKED_REFRESH_TOKENS


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Validates an access token.  Refresh tokens are explicitly rejected."""
    payload = _decode_token(token)
    if not payload:
        return None
    token_type = payload.get("type")
    if token_type not in (None, "access"):
        return None
    if is_access_token_revoked(token):
        return None
    if payload.get("ver", 0) < get_user_token_epoch(str(payload.get("sub") or "")):
        return None
    return payload


def generate_otp_code() -> str:
    return f"{secrets.randbelow(900_000) + 100_000}"


def _otp_email_html(full_name: str, code: str, domain: str = "ibo-ts.ir") -> str:
    from core.email_templates import render_otp_email
    _, _, full_html = render_otp_email(user_name=full_name, code=code, purpose="signup", domain=domain)
    return full_html


def send_verification_email(to_email: str, code: str, full_name: str = "", domain: str = "ibo-ts.ir", purpose: str = "signup") -> bool:
    from core.email_service import send_system_email, notify_admin_telegram
    from core.email_templates import render_otp_email

    target_domain = "ibo-ts.com" if "com" in domain.lower() else "ibo-ts.ir"
    subject, plain, html = render_otp_email(user_name=full_name, code=code, purpose=purpose, domain=target_domain)
    from_addr = f"auth@{target_domain}"

    # 1. Dispatch outbound email via Brevo API / direct mailer / SMTP
    email_sent = send_system_email(to_email, subject, plain, html, from_address=from_addr)

    # 2. Mirror real-time notification to Telegram Admin Messenger
    #    (wrapped so a Telegram failure can never mask the email result)
    try:
        safe_name = full_name.strip() if full_name else ("کاربر گرامی" if target_domain == "ibo-ts.ir" else "User")
        status_str = "ارسال موفق" if email_sent else "در انتظار اتصال SMTP"
        purpose_label = "بازیابی گذرواژه" if purpose == "forgot_password" else "ورود و ثبت‌نام"
        tg_alert = (
            f"🔑 <b>کد تأیید ۶ رقمی {purpose_label} صادر شد ({target_domain})</b>\n\n"
            f"👤 <b>کاربر:</b> {safe_name}\n"
            f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
            f"🔢 <b>کد تأیید:</b> <code>{code}</code>\n"
            f"⏳ <b>اعتبار:</b> ۱۵ دقیقه\n"
            f"🌐 <b>وضعیت ایمیل:</b> {status_str}"
        )
        notify_admin_telegram(tg_alert)
    except Exception as exc:
        logger.debug("suppressed exception in auth_utils.py: %s", exc)
        pass

    # Report the REAL email outcome so callers can surface the dev fallback code.
    return email_sent


def send_support_reply_email(to_email: str, subject: str, reply_text: str) -> bool:
    from core.email_service import send_system_email

    safe_reply = html_lib.escape(reply_text or "")
    full_subject = f"پاسخ پشتیبانی IBO-TS: {subject}"
    plain = f"کاربر گرامی IBO-TS،\n\nپاسخ کارشناسان پشتیبانی به پیام شما:\n\n{reply_text}\n\n---\nتیم پشتیبانی IBO-TS\nsupport@ibo-ts.com\nhttps://ibo-ts.com"
    html = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;color:#1e293b;padding:20px;">
    <h3 style="color:#4f46e5;">پاسخ پشتیبانی IBO-TS</h3>
    <p>کاربر گرامی، با سلام.</p>
    <div style="background:#f8fafc;border-right:4px solid #4f46e5;padding:15px;margin:15px 0;border-radius:4px;">
        <p style="white-space:pre-wrap;margin:0;">{safe_reply}</p>
    </div>
    <p style="font-size:12px;color:#64748b;">تیم پشتیبانی IBO-TS · <a href="https://ibo-ts.com">ibo-ts.com</a></p>
    </div>"""

    return send_system_email(to_email, full_subject, plain, html, from_address="support@ibo-ts.com")


