# -*- coding: utf-8 -*-
"""Email automation and Telegram Admin Messenger dispatcher for IBO-TS."""

import os
import json
import urllib.request
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formatdate, make_msgid
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception:
    pass

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "8796874455:AAHEjlrB6MQYwK1Lo3IfLuJ3XWbQHqeFKt8").strip()
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "8952731444").strip()

def notify_admin_telegram(text: str, reply_markup: Optional[Dict[str, Any]] = None) -> bool:
    """Delivers real-time messenger alerts to Admin Telegram."""
    if not BOT_TOKEN or not ADMIN_CHAT_ID:
        return False
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        payload: Dict[str, Any] = {
            "chat_id": ADMIN_CHAT_ID,
            "text": text,
            "parse_mode": "HTML"
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=8) as resp:
            return resp.status == 200
    except Exception as e:
        print(f"[TELEGRAM ADMIN NOTIFY ERROR] {e}")
        return False


def send_via_brevo_api(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_name: str = "IBO-TS Quantitative Trading",
    from_email: str = "auth@ibo-ts.com"
) -> bool:
    """Sends outbound transactional email using Brevo REST API with custom domain."""
    brevo_key = os.getenv("BREVO_API_KEY", "").strip()
    if not brevo_key:
        return False
    try:
        url = "https://api.brevo.com/v3/smtp/email"
        payload = {
            "sender": {"name": from_name, "email": from_email},
            "to": [{"email": to_email}],
            "subject": subject,
            "htmlContent": html_text,
            "textContent": plain_text
        }
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(
            url,
            data=data,
            headers={
                "api-key": brevo_key,
                "Content-Type": "application/json",
                "accept": "application/json",
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
        )
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = json.loads(resp.read().decode("utf-8"))
            msg_id = body.get("messageId")
            print(f"[BREVO EMAIL SUCCESS] Sent to {to_email} | MessageID: {msg_id}")
            return True
    except urllib.error.HTTPError as e:
        err_msg = e.read().decode("utf-8", errors="ignore")
        print(f"[BREVO HTTP ERROR] Status {e.code}: {err_msg}")
        return False
    except Exception as e:
        print(f"[BREVO EMAIL ERROR] {e}")
        return False


def send_system_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: Optional[str] = None
) -> bool:
    """Dispatches transactional email via Brevo API or configured SMTP relay with domain ibo-ts.com."""
    # 1. Primary: Brevo API with custom domain sender
    if os.getenv("BREVO_API_KEY"):
        if send_via_brevo_api(to_email, subject, plain_text, html_text, from_email=from_address or "auth@ibo-ts.com"):
            return True

    # 2. Secondary: SMTP relay

    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_from = from_address or os.getenv("SMTP_FROM", "").strip() or "support@ibo-ts.com"

    if not (smtp_host and smtp_user and smtp_pass):
        print(f"[EMAIL DEV] To: {to_email} | Subject: {subject} (SMTP not fully configured)")
        return False

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = Header(subject, "utf-8").encode()
        msg["From"] = f"IBO-TS <{smtp_from}>"
        msg["To"] = to_email
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid(domain="ibo-ts.com")
        msg.attach(MIMEText(plain_text, "plain", "utf-8"))
        msg.attach(MIMEText(html_text, "html", "utf-8"))

        if smtp_port == 465:
            with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=12) as srv:
                srv.login(smtp_user, smtp_pass)
                srv.sendmail(smtp_from, [to_email], msg.as_string())
        else:
            with smtplib.SMTP(smtp_host, smtp_port, timeout=12) as srv:
                srv.starttls()
                srv.login(smtp_user, smtp_pass)
                srv.sendmail(smtp_from, [to_email], msg.as_string())
        print(f"[EMAIL SUCCESS] Dispatched to {to_email} via {smtp_from}")
        return True
    except Exception as e:
        print(f"[EMAIL SMTP ERROR] {e}")
        return False


def dispatch_verification_otp(to_email: str, code: str, full_name: str = "") -> bool:
    """Sends 6-digit OTP verification email and mirrors to Admin Telegram Messenger."""
    subject = "کد تایید احراز هویت | سامانه IBO-TS"
    greet = f"{(full_name or '').strip()} عزیز،" if (full_name or "").strip() else "کاربر گرامی،"
    plain = f"{greet}\nکد تایید شما: {code}\nمدت اعتبار: ۱۵ دقیقه\nhttps://ibo-ts.com · support@ibo-ts.com"

    html = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;color:#1e293b;padding:24px;background:#f8fafc;border-radius:12px;max-width:540px;margin:auto;">
      <div style="text-align:center;margin-bottom:20px;">
        <h2 style="color:#4f46e5;margin:0;font-size:22px;">پلتفرم معاملاتی IBO-TS</h2>
        <span style="color:#64748b;font-size:12px;">کد یک‌بار مصرف ورود و ثبت‌نام</span>
      </div>
      <p style="font-size:14px;margin-bottom:12px;">{greet} با سلام.</p>
      <p style="font-size:13px;color:#475569;margin-bottom:18px;">کد تأیید ورود شما به سامانه به شرح زیر است. این کد به مدت ۱۵ دقیقه دارای اعتبار می‌باشد:</p>
      <div style="background:#ffffff;border:2px dashed #4f46e5;border-radius:10px;padding:16px;text-align:center;margin:16px 0;">
        <span style="font-size:32px;font-weight:900;letter-spacing:6px;color:#1e1b4b;font-family:monospace;">{code}</span>
      </div>
      <p style="font-size:12px;color:#94a3b8;margin-top:20px;text-align:center;">اگر شما این درخواست را ثبت نکرده‌اید، این پیام را نادیده بگیرید.<br>پشتیبانی: support@ibo-ts.com</p>
    </div>"""

    # 1. Dispatch outbound email via SMTP
    email_sent = send_system_email(to_email, subject, plain, html, from_address="auth@ibo-ts.com")

    # 2. Real-time push mirror to Telegram Admin Messenger
    safe_name = full_name.strip() if full_name else "کاربر جدید"
    tg_msg = (
        f"🔑 <b>کد تأیید ۶ رقمی صادر شد</b>\n\n"
        f"👤 <b>کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"🔢 <b>کد ورود:</b> <code>{code}</code>\n"
        f"⏳ <b>اعتبار:</b> ۱۵ دقیقه\n"
        f"🌐 <b>وضعیت ارسال ایمیل:</b> {'ارسال موفق' if email_sent else 'در انتظار کانفیگ یا حالت شبیه‌ساز'}"
    )
    notify_admin_telegram(tg_msg)

    return True


def dispatch_support_inquiry(
    sender_email: str,
    sender_name: str,
    subject: str,
    message: str,
    ticket_id: int
) -> bool:
    """Dispatches user support ticket to Admin Telegram Messenger with direct reply command."""
    # 1. Send automated acknowledgement email to the user
    ack_subject = f"پیام پشتیبانی دریافت شد: تیکت شماره {ticket_id}"
    ack_plain = f"کاربر گرامی {sender_name}،\n\nپیام شما با شماره تیکت {ticket_id} دریافت شد و کارشناسان پشتیبانی به زودی پاسخ خواهند داد.\n\nتیم پشتیبانی IBO-TS\nsupport@ibo-ts.com"
    ack_html = f"""<div dir="rtl" style="font-family:Tahoma,sans-serif;line-height:1.8;color:#1e293b;padding:20px;background:#f8fafc;border-radius:12px;max-width:540px;margin:auto;">
      <h3 style="color:#4f46e5;margin-top:0;">درخواست پشتیبانی IBO-TS</h3>
      <p>کاربر گرامی <b>{sender_name}</b>، با سلام.</p>
      <p>پیام شما با موضوع <b>{subject}</b> و شماره تیکت <b>#{ticket_id}</b> با موفقیت دریافت گردید. کارشناسان ما به زودی از طریق ایمیل یا پیام‌رسان با شما در ارتباط خواهند بود.</p>
      <div style="background:#ffffff;border-right:4px solid #4f46e5;padding:12px;margin:12px 0;border-radius:4px;font-size:13px;">
        <p style="margin:0;color:#64748b;">خلاصه پیام شما:</p>
        <p style="margin:4px 0 0 0;white-space:pre-wrap;">{message}</p>
      </div>
      <p style="font-size:12px;color:#94a3b8;">تیم پشتیبانی IBO-TS · support@ibo-ts.com</p>
    </div>"""
    send_system_email(sender_email, ack_subject, ack_plain, ack_html, from_address="support@ibo-ts.com")

    # 2. Push rich card to Admin Telegram Messenger
    tg_alert = (
        f"🎧 <b>پیام پشتیبانی جدید از وبسایت</b>\n\n"
        f"📌 <b>تیکت شماره:</b> #{ticket_id}\n"
        f"👤 <b>فرستنده:</b> {sender_name}\n"
        f"📧 <b>ایمیل:</b> <code>{sender_email}</code>\n"
        f"📝 <b>موضوع:</b> {subject}\n"
        f"💬 <b>متن پیام:</b>\n{message}\n\n"
        f"✍️ <b>برای پاسخ مستقیم از تلگرام:</b>\n"
        f"<code>/reply {ticket_id} متن پاسخ شما</code>"
    )
    notify_admin_telegram(tg_alert)
    return True

