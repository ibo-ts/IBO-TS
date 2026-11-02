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


def _otp_email_html(full_name: str, code: str) -> str:
    """Official IBO-TS OTP email: logo, name greeting, motion ticker, app buttons."""
    import html as _html
    name = (full_name or "").strip()
    greet = f"سلام {_html.escape(name)} عزیز،" if name else "سلام،"
    base = "https://ibo-ts.com"
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"></head>
<body style="margin:0;padding:24px 12px;background:#F1F5F9;font-family:Vazirmatn,Tahoma,Arial,sans-serif;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#F1F5F9;">
<tr><td align="center">
<table role="presentation" width="540" cellpadding="0" cellspacing="0" style="max-width:540px;width:100%;background:#FFFFFF;border-radius:18px;overflow:hidden;border:1px solid #E2E8F0;">
<tr><td style="font-size:0;line-height:0;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0"><tr>
<td height="6" style="background:#4F46E5;font-size:0;line-height:0;">&nbsp;</td>
<td height="6" style="background:#3B82F6;font-size:0;line-height:0;">&nbsp;</td>
<td height="6" style="background:#10B981;font-size:0;line-height:0;">&nbsp;</td>
<td height="6" style="background:#F59E0B;font-size:0;line-height:0;">&nbsp;</td>
<td height="6" style="background:#EC4899;font-size:0;line-height:0;">&nbsp;</td>
</tr></table>
</td></tr>
<tr><td align="center" style="padding:28px 28px 6px 28px;">
<img src="{base}/static/email/logo.png" width="56" height="56" alt="IBO-TS" style="border-radius:14px;display:block;">
<div style="font-size:22px;font-weight:900;color:#0F172A;margin-top:10px;">IBO‑TS</div>
<div style="font-size:12px;color:#64748B;margin-top:2px;">سامانه سیگنال و ربات معاملاتی هوشمند</div>
</td></tr>
<tr><td style="padding:18px 30px 4px 30px;">
<div style="font-size:15px;font-weight:700;color:#0F172A;">{greet}</div>
<div style="font-size:13.5px;color:#475569;line-height:1.9;margin-top:6px;">برای تکمیل ورود به حساب، کد زیر را وارد کنید:</div>
</td></tr>
<tr><td align="center" style="padding:14px 30px 6px 30px;">
<div style="background:#F8FAFC;border:2px dashed #4F46E5;border-radius:14px;padding:18px 10px;">
<span style="font-family:'JetBrains Mono',Consolas,monospace;font-size:34px;font-weight:900;letter-spacing:12px;color:#4F46E5;">{code}</span>
<div style="font-size:11.5px;color:#94A3B8;margin-top:8px;">مدت اعتبار کد: ۱۵ دقیقه</div>
</div>
</td></tr>
<tr><td style="padding:10px 30px 4px 30px;">
<div style="background:#FFFBEB;border:1px solid #FDE68A;border-radius:10px;padding:10px 12px;font-size:12px;color:#92400E;">
🔒 این کد محرمانه است و هرگز آن را با کسی به اشتراک نگذارید؛ تیم IBO‑TS هیچ‌گاه کد را از شما درخواست نمی‌کند.
</div>
</td></tr>
<tr><td align="center" style="padding:16px 30px 8px 30px;">
<table role="presentation" cellpadding="0" cellspacing="0"><tr>
<td style="padding:0 6px;">
<a href="{base}" style="display:inline-block;background:#4F46E5;color:#FFFFFF;text-decoration:none;font-weight:800;font-size:13.5px;padding:12px 22px;border-radius:12px;">ورود به داشبورد</a>
</td>
<td style="padding:0 6px;">
<a href="{base}/download/ibo-ts-trader.apk" style="display:inline-block;background:#0F172A;color:#FFFFFF;text-decoration:none;font-weight:800;font-size:13.5px;padding:12px 22px;border-radius:12px;">دانلود اپ اندروید</a>
</td>
</tr></table>
</td></tr>
<tr><td align="center" style="padding:10px 24px 2px 24px;">
<img src="{base}/static/email/exchanges-ticker.gif" width="100%" alt="صرافی‌های پشتیبانی‌شده" style="max-width:492px;width:100%;border-radius:12px;display:block;">
</td></tr>
<tr><td align="center" style="padding:14px 28px 26px 28px;font-size:11.5px;color:#94A3B8;line-height:1.9;">
اگر شما درخواست این ایمیل را نداده‌اید، این پیام را نادیده بگیرید.<br>
پشتیبانی: <a href="mailto:support@ibo-ts.com" style="color:#4F46E5;text-decoration:none;">support@ibo-ts.com</a> · ibo-ts.com<br>
© IBO‑TS — تمام حقوق محفوظ است.
</td></tr>
</table>
</td></tr>
</table>
</body>
</html>"""


def send_verification_email(to_email: str, code: str, full_name: str = "") -> bool:
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.header import Header
    from email.utils import formatdate, make_msgid

    subject = "کد تایید احراز هویت | سامانه IBO-TS"
    greet = f"{(full_name or '').strip()} عزیز،" if (full_name or "").strip() else ""
    plain = f"{greet}\nکد تایید شما: {code}\nمدت اعتبار: ۱۵ دقیقه\nhttps://ibo-ts.com · support@ibo-ts.com"
    html = _otp_email_html(full_name, code)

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

    print(f"[DEV] Email OTP for {to_email}: {code} (SMTP unconfigured or failed)")
    return False


def send_support_reply_email(to_email: str, subject: str, reply_text: str) -> bool:
    import smtplib
    from email.mime.multipart import MIMEMultipart
    from email.mime.text import MIMEText
    from email.header import Header
    from email.utils import formatdate, make_msgid

    full_subject = f"پاسخ پشتیبانی IBO-TS: {subject}"
    plain = f"کاربر گرامی IBO-TS،\n\nپاسخ کارشناسان پشتیبانی به پیام شما:\n\n{reply_text}\n\n---\nتیم پشتیبانی IBO-TS\nsupport@ibo-ts.com\nhttps://ibo-ts.com"
    html = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;color:#1e293b;padding:20px;">
    <h3 style="color:#4f46e5;">پاسخ پشتیبانی IBO-TS</h3>
    <p>کاربر گرامی، با سلام.</p>
    <div style="background:#f8fafc;border-right:4px solid #4f46e5;padding:15px;margin:15px 0;border-radius:4px;">
        <p style="white-space:pre-wrap;margin:0;">{reply_text}</p>
    </div>
    <p style="font-size:12px;color:#64748b;">تیم پشتیبانی IBO-TS · <a href="https://ibo-ts.com">ibo-ts.com</a></p>
    </div>"""

    smtp_host = os.getenv("SMTP_HOST", "")
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "")
    smtp_pass = os.getenv("SMTP_PASS", "")
    smtp_from = os.getenv("SMTP_FROM", smtp_user or "support@ibo-ts.com")

    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = Header(full_subject, "utf-8").encode()
            msg["From"] = f"IBO-TS Support <{smtp_from}>"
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
            print(f"[SUPPORT SMTP ERROR] {e}")
            return False
    print(f"[DEV] Support reply for {to_email}: {reply_text[:50]}...")
    return True

