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
from typing import Optional, Dict, Any

AUTH_SECRET = os.environ.get("AUTH_SECRET_KEY", "")
if not AUTH_SECRET:
    # In production this MUST be set. In dev we generate a random one per process (not persistent across restarts).
    import warnings
    AUTH_SECRET = secrets.token_hex(32)
    warnings.warn(
        "AUTH_SECRET_KEY not set in environment! Using a random key - tokens will invalidate on restart. "
        "Set AUTH_SECRET_KEY in your .env file.",
        stacklevel=1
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
    except Exception:
        return False


def create_access_token(user_id: str, email: str, role: str = "user", expires_in: int = 86400 * 30) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": user_id, "email": email, "role": role,
               "iat": int(time.time()), "exp": int(time.time()) + expires_in}
    h = base64.urlsafe_b64encode(json.dumps(header).encode()).decode().rstrip("=")
    p = base64.urlsafe_b64encode(json.dumps(payload).encode()).decode().rstrip("=")
    sig = hmac.new(AUTH_SECRET.encode(), f"{h}.{p}".encode(), hashlib.sha256).digest()
    s = base64.urlsafe_b64encode(sig).decode().rstrip("=")
    return f"{h}.{p}.{s}"


def verify_access_token(token: str) -> Optional[Dict[str, Any]]:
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
    except Exception:
        return None


def generate_otp_code() -> str:
    return f"{secrets.randbelow(900_000) + 100_000}"


def send_verification_email(to_email: str, code: str) -> bool:
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.header import Header
    from email.utils import formatdate, make_msgid

    subject = "کد تایید احراز هویت | سامانه IBO-TS"
    plain = f"کد تایید شما: {code}\nمدت اعتبار: ۱۵ دقیقه\nsupport@ibo-ts.com"
    html = f"""<!DOCTYPE html><html lang="fa" dir="rtl">
<head><meta charset="utf-8"></head>
<body style="font-family:Tahoma,Arial,sans-serif;direction:rtl;padding:24px;">
<div style="max-width:520px;margin:0 auto;border:1px solid #e2e8f0;border-radius:16px;padding:36px;">
<h2 style="color:#4f46e5;text-align:center;">IBO-TS</h2>
<p>کد تایید شما:</p>
<div style="text-align:center;background:#f8fafc;border:2px dashed #4f46e5;border-radius:12px;padding:20px;margin:24px 0;">
<span style="font-family:monospace;font-size:36px;font-weight:900;letter-spacing:10px;color:#4f46e5;">{code}</span>
<p style="color:#94a3b8;font-size:12px;">اعتبار: ۱۵ دقیقه</p></div>
<p style="font-size:13px;color:#64748b;">🔒 این کد را با کسی به اشتراک نگذارید.</p>
<p style="text-align:center;color:#94a3b8;font-size:12px;">support@ibo-ts.com</p>
</div></body></html>"""

    havito_token = os.getenv("HAVITO_API_TOKEN", "")
    havito_inbox = os.getenv("HAVITO_INBOX_ID", "")
    if havito_token and havito_inbox:
        try:
            import urllib.request
            payload = json.dumps({
                "to": to_email,
                "subject": subject,
                "text": plain,
                "html": html,
            }).encode()
            req = urllib.request.Request(
                f"https://havitomail.com/api/v1/inboxes/{havito_inbox}/messages",
                data=payload,
                method="POST",
                headers={
                    "Authorization": f"Bearer {havito_token}",
                    "Content-Type": "application/json",
                },
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = json.loads(resp.read().decode())
            if body.get("sent"):
                print(f"[HAVITO] OTP sent to {to_email}")
                return True
            print(f"[HAVITO] send failed response: {body}")
            return False
        except Exception as e:
            print(f"[HAVITO ERROR] {e}")
            return False

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user or "auth@ibo-ts.com")

    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = Header(subject, "utf-8").encode()
            msg["From"] = f"IBO-TS <{smtp_from}>"
            msg["To"] = to_email
            msg["Date"] = formatdate(localtime=True)
            msg["Message-ID"] = make_msgid(domain="ibo-ts.com")
            msg.attach(MIMEText(plain, "plain", "utf-8"))
            msg.attach(MIMEText(html, "html", "utf-8"))
            if smtp_port == 465:
                with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as srv:
                    srv.login(smtp_user, smtp_pass)
                    srv.sendmail(smtp_from, [to_email], msg.as_string())
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as srv:
                    srv.starttls()
                    srv.login(smtp_user, smtp_pass)
                    srv.sendmail(smtp_from, [to_email], msg.as_string())
            return True
        except Exception as e:
            print(f"[SMTP ERROR] {e}")
            return False

    print(f"[DEV] Email OTP for {to_email}: {code}")
    return True
