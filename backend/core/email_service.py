# -*- coding: utf-8 -*-
"""Email automation and Telegram Admin Messenger dispatcher for IBO-TS.
Fully integrated with official responsive email templates and multiple fallbacks.
"""

import os
import json
import html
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

from core.email_templates import (
    render_welcome_email,
    render_otp_email,
    render_purchase_success_email,
    render_payment_failed_email,
    render_expiration_warning_email
)
from core.direct_mailer import deliver_mail_directly

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()
if not BOT_TOKEN or not ADMIN_CHAT_ID:
    raise RuntimeError("TELEGRAM_BOT_TOKEN and TELEGRAM_ADMIN_CHAT_ID must be set")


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
    from_name: str = "IBO-TS Official",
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
    """Dispatches transactional email via Brevo REST API, autonomous direct mailer, or fallback SMTP."""
    sender_addr = from_address or "auth@ibo-ts.ir"

    # 1. Primary High-Reliability: Brevo Outbound REST API (Port 443 HTTPS)
    try:
        if send_via_brevo_api(
            to_email=to_email,
            subject=subject,
            plain_text=plain_text,
            html_text=html_text,
            from_name="IBO-TS Official",
            from_email=sender_addr
        ):
            print(f"[BREVO EMAIL SUCCESS] Dispatched to {to_email} via Brevo API ({sender_addr})")
            return True
    except Exception as e:
        print(f"[BREVO DISPATCH ATTEMPT FAILED] {e}")

    # 2. Secondary: Autonomous Dedicated Direct Mailer (Port 25 from IP 107.181.112.47)
    delivered, detail = deliver_mail_directly(
        to_email=to_email,
        subject=subject,
        plain_text=plain_text,
        html_text=html_text,
        from_address=sender_addr,
        from_name="IBO Trading System"
    )
    if delivered:
        print(f"[AUTONOMOUS EMAIL SUCCESS] Dispatched to {to_email} via dedicated IP 107.181.112.47 ({detail})")
        return True

    # 3. Tertiary: SMTP relay (if explicitly configured)
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_pass = os.getenv("SMTP_PASS", "").strip()
    smtp_from = sender_addr

    if smtp_host and smtp_user and smtp_pass:
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = Header(subject, "utf-8").encode()
            msg["From"] = f"IBO-TS <{smtp_from}>"
            msg["To"] = to_email
            msg["Date"] = formatdate(localtime=True)
            domain_part = sender_addr.split("@")[-1] if "@" in sender_addr else "ibo-ts.ir"
            msg["Message-ID"] = make_msgid(domain=domain_part)
            msg["List-Unsubscribe"] = f"<mailto:unsubscribe@{domain_part}?subject=unsubscribe>"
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
            print(f"[EMAIL SUCCESS] Dispatched to {to_email} via SMTP relay")
            return True
        except Exception as e:
            print(f"[SMTP DISPATCH ERROR] {e}")

    # Fallback log for development / simulated queue
    print(f"[EMAIL DEV QUEUE] To: {to_email} | Subject: {subject} | Sender: {smtp_from} | Reason: {detail}")
    return False


# ==============================================================================
# Dispatchers with Template Binding & Real-Time Telegram Mirroring
# ==============================================================================

def dispatch_welcome_email(to_email: str, full_name: str = "", domain: str = "ibo-ts.ir") -> bool:
    """Dispatches welcome onboarding email to newly registered users in FA (ir) or EN (com)."""
    target_domain = "ibo-ts.com" if "com" in domain.lower() else "ibo-ts.ir"
    subject, plain, html_content = render_welcome_email(user_name=full_name, email=to_email, domain=target_domain)
    from_addr = f"auth@{target_domain}"
    sent = send_system_email(to_email, subject, plain, html_content, from_address=from_addr)
    
    safe_name = full_name.strip() if full_name else ("کاربر جدید" if target_domain == "ibo-ts.ir" else "New Member")
    tg_msg = (
        f"🎉 <b>ثبت‌نام جدید و ارسال ایمیل خوش‌آمدگویی ({target_domain})</b>\n\n"
        f"👤 <b>نام کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"🌐 <b>وضعیت ایمیل:</b> {'ارسال موفق' if sent else 'ثبت در صف اتومیشن'}"
    )
    notify_admin_telegram(tg_msg)
    return True


def dispatch_verification_otp(to_email: str, code: str, full_name: str = "", purpose: str = "signup", domain: str = "ibo-ts.ir") -> bool:
    """Sends 6-digit OTP email in FA (ir) or EN (com) and mirrors to Telegram."""
    target_domain = "ibo-ts.com" if "com" in domain.lower() else "ibo-ts.ir"
    subject, plain, html_content = render_otp_email(user_name=full_name, code=code, purpose=purpose, domain=target_domain)
    from_addr = f"auth@{target_domain}"
    sent = send_system_email(to_email, subject, plain, html_content, from_address=from_addr)

    safe_name = full_name.strip() if full_name else ("کاربر گرامی" if target_domain == "ibo-ts.ir" else "User")
    purpose_titles = {
        "signup": "عضویت و ورود",
        "forgot_password": "بازیابی رمز عبور",
        "edit_password": "تغییر رمز عبور"
    }
    purpose_label = purpose_titles.get(purpose, "احراز هویت")

    tg_msg = (
        f"🔐 <b>کد تایید ۶ رقمی صادر شد ({purpose_label} - {target_domain})</b>\n\n"
        f"👤 <b>کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"🔢 <b>کد ورود:</b> <code>{code}</code>\n"
        f"⏳ <b>اعتبار:</b> ۱۵ دقیقه\n"
        f"🌐 <b>وضعیت ارسال ایمیل:</b> {'ارسال موفق' if sent else 'حالت شبکه‌ای / صف پشتیبان'}"
    )
    notify_admin_telegram(tg_msg)
    return True
    notify_admin_telegram(tg_msg)
    return True


def dispatch_purchase_success_email(
    to_email: str,
    full_name: str,
    plan_title: str,
    has_bot_addon: bool,
    amount_paid: str,
    expires_at_jalali: str,
    order_id: str
) -> bool:
    """Dispatches order invoice & service activation email upon successful payment."""
    subject, plain, html_content = render_purchase_success_email(
        user_name=full_name,
        plan_title=plan_title,
        has_bot_addon=has_bot_addon,
        amount_paid=amount_paid,
        expires_at_jalali=expires_at_jalali,
        order_id=order_id
    )
    sent = send_system_email(to_email, subject, plain, html_content, from_address="billing@ibo-ts.com")

    safe_name = full_name.strip() if full_name else "کاربر ویژه"
    tg_msg = (
        f"💰 <b>پرداخت موفق و صدور فاکتور اشتراک</b>\n\n"
        f"👤 <b>کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"💎 <b>پلن:</b> {plan_title}\n"
        f"🤖 <b>افزونه ربات:</b> {'فعال' if has_bot_addon else 'غیرفعال'}\n"
        f"💵 <b>مبلغ:</b> {amount_paid}\n"
        f"📅 <b>انقضا:</b> {expires_at_jalali}\n"
        f"🔖 <b>شناسه سفارش:</b> <code>{order_id}</code>\n"
        f"🌐 <b>وضعیت ایمیل:</b> {'ارسال شد' if sent else 'ثبت شد'}"
    )
    notify_admin_telegram(tg_msg)
    return True


def dispatch_payment_failed_email(
    to_email: str,
    full_name: str,
    plan_title: str,
    error_reason: str,
    retry_url: str = ""
) -> bool:
    """Dispatches transactional error warning email when a payment cannot be verified."""
    subject, plain, html_content = render_payment_failed_email(
        user_name=full_name,
        plan_title=plan_title,
        error_reason=error_reason,
        retry_url=retry_url
    )
    sent = send_system_email(to_email, subject, plain, html_content, from_address="billing@ibo-ts.com")

    safe_name = full_name.strip() if full_name else "کاربر گرامی"
    tg_msg = (
        f"⚠️ <b>خطا در پرداخت یا عدم تایید تراکنش</b>\n\n"
        f"👤 <b>کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"💎 <b>پلن درخواستی:</b> {plan_title}\n"
        f"❌ <b>علت:</b> {error_reason}\n"
        f"🌐 <b>وضعیت ایمیل:</b> {'ارسال شد' if sent else 'ثبت شد'}"
    )
    notify_admin_telegram(tg_msg)
    return True


def dispatch_expiration_warning_email(
    to_email: str,
    full_name: str,
    plan_title: str,
    days_left: int,
    expires_at_jalali: str,
    renew_url: str = ""
) -> bool:
    """Dispatches subscription expiration alert email (5, 4, 3, 2, or 1 days left)."""
    subject, plain, html_content = render_expiration_warning_email(
        user_name=full_name,
        plan_title=plan_title,
        days_left=days_left,
        expires_at_jalali=expires_at_jalali,
        renew_url=renew_url
    )
    sent = send_system_email(to_email, subject, plain, html_content, from_address="billing@ibo-ts.com")

    safe_name = full_name.strip() if full_name else "کاربر گرامی"
    tg_msg = (
        f"⏰ <b>هشدار پایان اشتراک ({days_left} روز باقی‌مانده)</b>\n\n"
        f"👤 <b>کاربر:</b> {safe_name}\n"
        f"📧 <b>ایمیل:</b> <code>{to_email}</code>\n"
        f"💎 <b>پلن:</b> {plan_title}\n"
        f"📅 <b>تاریخ اتمام:</b> {expires_at_jalali}\n"
        f"🌐 <b>وضعیت ایمیل:</b> {'ارسال شد' if sent else 'ثبت شد'}"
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
    """Dispatches user support ticket acknowledgement and alerts Admin Telegram."""
    ack_subject = f"پیام پشتیبانی دریافت شد: تیکت شماره {ticket_id} | IBO-TS"
    ack_plain = f"کاربر گرامی {sender_name}،\nپیام شما با شماره تیکت #{ticket_id} دریافت شد و کارشناسان پشتیبانی به زودی پاسخ خواهند داد.\n\nتیم پشتیبانی IBO-TS\nsupport@ibo-ts.com"
    ack_html = f"""<div dir="rtl" style="font-family:'Vazirmatn',Tahoma,sans-serif;line-height:1.8;color:#1e293b;padding:24px;background:#f8fafc;border-radius:14px;max-width:540px;margin:auto;border:1px solid #e2e8f0;">
      <h3 style="color:#4f46e5;margin-top:0;">درخواست پشتیبانی IBO-TS</h3>
      <p>کاربر گرامی <b>{html.escape(sender_name)}</b>، با سلام.</p>
      <p>پیام شما با موضوع <b>{html.escape(subject)}</b> و شماره تیکت <b>#{ticket_id}</b> با موفقیت دریافت گردید. کارشناسان ما به زودی از طریق ایمیل یا پیام‌رسان با شما در ارتباط خواهند بود.</p>
      <div style="background:#ffffff;border-right:4px solid #4f46e5;padding:12px;margin:12px 0;border-radius:6px;font-size:13px;">
        <p style="margin:0;color:#64748b;">خلاصه پیام شما:</p>
        <p style="margin:4px 0 0 0;white-space:pre-wrap;">{html.escape(message)}</p>
      </div>
      <p style="font-size:12px;color:#94a3b8;margin-bottom:0;">تیم پشتیبانی IBO-TS &bull; support@ibo-ts.com</p>
    </div>"""
    send_system_email(sender_email, ack_subject, ack_plain, ack_html, from_address="support@ibo-ts.com")

    tg_alert = (
        f"🎧 <b>پیام پشتیبانی جدید از وبسایت</b>\n\n"
        f"📌 <b>تیکت شماره:</b> #{ticket_id}\n"
        f"👤 <b>فرستنده:</b> {sender_name}\n"
        f"📧 <b>ایمیل:</b> <code>{sender_email}</code>\n"
        f"📍 <b>موضوع:</b> {subject}\n"
        f"💬 <b>متن پیام:</b>\n{message}\n\n"
        f"✍️ <b>برای پاسخ مستقیم از تلگرام:</b>\n"
        f"<code>/reply {ticket_id} متن پاسخ شما</code>"
    )
    notify_admin_telegram(tg_alert)
    return True
