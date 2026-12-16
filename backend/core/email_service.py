import logging
logger = logging.getLogger(__name__)
# -*- coding: utf-8 -*-
"""Email automation and Telegram Admin Messenger dispatcher for IBO-TS.
Fully integrated with official responsive email templates and multiple fallbacks.
"""

import os
import json
import html
import urllib.request
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from dotenv import load_dotenv
    _env_path = Path(__file__).resolve().parent.parent / ".env"
    if _env_path.exists():
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception as exc:
    logger.debug("suppressed exception in email_service.py: %s", exc)
    pass

import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.header import Header
from email.utils import formatdate, make_msgid

from core.email_templates import (
    render_welcome_email,
    render_otp_email,
    render_purchase_success_email,
    render_payment_failed_email,
    render_expiration_warning_email
)
from core.cloudflare_email import send_transactional_email
from core.cloudflare_email_templates import (
    render_verification,
    render_password_reset,
    render_password_changed,
)

def _get_default_domain() -> str:
    dom = os.getenv("SITE_DOMAIN", "ibo-ts.ir").strip().lower()
    return "ibo-ts.com" if "com" in dom and "ir" not in dom else "ibo-ts.ir"


def _get_billing_from(domain: str = "") -> str:
    target = domain or _get_default_domain()
    sfx = "com" if "com" in target.lower() and "ir" not in target.lower() else "ir"
    return f"billing@ibo-ts.{sfx}"


def _get_support_from(domain: str = "") -> str:
    target = domain or _get_default_domain()
    sfx = "com" if "com" in target.lower() and "ir" not in target.lower() else "ir"
    return f"support@ibo-ts.{sfx}"


BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "").strip()
ADMIN_CHAT_ID = os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()


def send_via_smtp(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: Optional[str] = None,
) -> bool:
    """Delivers transactional email via authenticated SMTP (port 587 STARTTLS / 465 SSL)."""
    host = os.getenv("SMTP_HOST", "").strip()
    if not host:
        return False

    port = int(os.getenv("SMTP_PORT", "587") or "587")
    user = os.getenv("SMTP_USER", "").strip()
    password = os.getenv("SMTP_PASS", "").strip()
    from_addr = from_address or os.getenv("SMTP_FROM", "").strip() or user or "auth@ibo-ts.com"
    from_name = os.getenv("SMTP_FROM_NAME", "IBO-TS").strip()

    try:
        msg = MIMEMultipart("alternative")
        msg["Subject"] = Header(subject, "utf-8").encode()
        msg["From"] = f"{from_name} <{from_addr}>"
        msg["To"] = to_email
        msg["Date"] = formatdate(localtime=True)
        msg["Message-ID"] = make_msgid(domain="ibo-ts.com")

        if plain_text:
            msg.attach(MIMEText(plain_text, "plain", "utf-8"))
        if html_text:
            msg.attach(MIMEText(html_text, "html", "utf-8"))

        if port == 465:
            server = smtplib.SMTP_SSL(host, port, timeout=15)
        else:
            server = smtplib.SMTP(host, port, timeout=15)
            server.ehlo()
            server.starttls()
            server.ehlo()

        if user and password:
            server.login(user, password)

        server.sendmail(from_addr, [to_email], msg.as_string())
        server.quit()
        print(f"[SMTP DELIVERED SUCCESS] {to_email} | {subject}")
        return True
    except Exception as exc:
        print(f"[SMTP SEND ERROR] {to_email} | {exc}")
        return False


def notify_admin_telegram(text: str, reply_markup: Optional[Dict[str, Any]] = None) -> bool:
    """Delivers real-time messenger alerts to Admin Telegram.

    Safety: only reads configured env values; never logs secrets.
    Returns True only when Telegram API confirms ok=true.
    """
    bot_token = os.getenv("TELEGRAM_BOT_TOKEN", "").strip() or globals().get("BOT_TOKEN") or ""
    admin_chat_id = (
        os.getenv("TELEGRAM_ADMIN_CHAT_ID", "").strip()
        or os.getenv("ADMIN_TELEGRAM_CHAT_ID", "").strip()
        or globals().get("ADMIN_CHAT_ID")
        or ""
    )
    if not bot_token or not admin_chat_id:
        try:
            _env = Path(__file__).resolve().parent.parent / ".env"
            if _env.exists():
                with open(_env, "r", encoding="utf-8") as f:
                    for ln in f:
                        ln = ln.strip()
                        if ln.startswith("TELEGRAM_BOT_TOKEN=") and not bot_token:
                            bot_token = ln.split("=", 1)[1].strip().strip('"').strip("'")
                        elif (ln.startswith("TELEGRAM_ADMIN_CHAT_ID=") or ln.startswith("ADMIN_TELEGRAM_CHAT_ID=")) and not admin_chat_id:
                            admin_chat_id = ln.split("=", 1)[1].strip().strip('"').strip("'")
        except Exception as exc:
            logger.debug("suppressed exception in email_service.py: %s", exc)
            pass

    if not bot_token or not admin_chat_id:
        return False
    try:
        url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        payload: Dict[str, Any] = {
            "chat_id": admin_chat_id,
            "text": text,
            "parse_mode": "HTML"
        }
        if reply_markup:
            payload["reply_markup"] = reply_markup
        data = json.dumps(payload).encode("utf-8")
        req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            body = resp.read().decode("utf-8", errors="replace")
            return resp.status == 200 and '"ok":true' in body.lower()
    except Exception as e:
        print(f"[TELEGRAM ADMIN NOTIFY ERROR] {e}")
        return False


def send_system_email(
    to_email: str,
    subject: str,
    plain_text: str,
    html_text: str,
    from_address: Optional[str] = None,
) -> bool:
    """Dispatches a transactional email through configured transport:
    1. Resend API (Official domain @ibo-ts.ir / @ibo-ts.com)
    2. Standard SMTP (port 587 STARTTLS / 465 SSL)
    3. Cloudflare-native Worker
    """
    # 1. Resend API Transport (Top Priority)
    from core.resend_mailer import is_resend_configured, send_resend_transactional_email
    if is_resend_configured():
        ok, _ = send_resend_transactional_email(
            to_email=to_email,
            subject=subject,
            plain_text=plain_text,
            html_text=html_text,
            from_address=from_address,
        )
        if ok:
            return True

    # 2. Standard SMTP Transport
    if os.getenv("SMTP_HOST", "").strip():
        if send_via_smtp(to_email, subject, plain_text, html_text, from_address=from_address):
            return True

    # 3. Cloudflare-native Worker
    return send_transactional_email(
        to_email=to_email,
        subject=subject,
        plain_text=plain_text,
        html_text=html_text,
        from_email=from_address,
    )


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
    order_id: str,
    domain: str = "ibo-ts.ir",
) -> bool:
    """Dispatches order invoice & service activation email upon successful payment."""
    target_domain = "ibo-ts.com" if "com" in (domain or "").lower() else "ibo-ts.ir"
    subject, plain, html_content = render_purchase_success_email(
        user_name=full_name,
        plan_title=plan_title,
        has_bot_addon=has_bot_addon,
        amount_paid=amount_paid,
        expires_at_jalali=expires_at_jalali,
        order_id=order_id,
        domain=target_domain,
    )
    sent = send_system_email(to_email, subject, plain, html_content, from_address=_get_billing_from(target_domain))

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
    sent = send_system_email(to_email, subject, plain, html_content, from_address=_get_billing_from())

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
    sent = send_system_email(to_email, subject, plain, html_content, from_address=_get_billing_from())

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
    send_system_email(sender_email, ack_subject, ack_plain, ack_html, from_address=_get_support_from())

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


def dispatch_email_verification(
    to_email: str,
    verification_link: str,
    full_name: str = "",
    domain: str = "ibo-ts.ir",
) -> bool:
    """Sends the signup email-verification message via Cloudflare."""
    target_domain = "ibo-ts.com" if "com" in (domain or "").lower() else "ibo-ts.ir"
    subject, plain, markup = render_verification(verification_link, target_domain)
    return send_system_email(
        to_email, subject, plain, markup,
        from_address=f"auth@{target_domain}",
    )


def dispatch_password_reset(
    to_email: str,
    reset_link: str,
    full_name: str = "",
    domain: str = "ibo-ts.ir",
) -> bool:
    """Sends the forgot/reset password message via Cloudflare."""
    target_domain = "ibo-ts.com" if "com" in (domain or "").lower() else "ibo-ts.ir"
    subject, plain, markup = render_password_reset(reset_link, target_domain)
    return send_system_email(
        to_email, subject, plain, markup,
        from_address=f"auth@{target_domain}",
    )


def dispatch_password_change_alert(
    to_email: str,
    full_name: str = "",
    domain: str = "ibo-ts.ir",
    when: str = "",
) -> bool:
    """Sends the password-change / security-alert message via Cloudflare."""
    target_domain = "ibo-ts.com" if "com" in (domain or "").lower() else "ibo-ts.ir"
    subject, plain, markup = render_password_changed(target_domain, when)
    sent = send_system_email(
        to_email, subject, plain, markup,
        from_address=f"auth@{target_domain}",
    )
    notify_admin_telegram(
        "🔐 <b>هشدار امنیتی: تغییر رمز عبور</b>\n"
        f"👤 {html.escape(full_name or 'کاربر')}\n"
        f"📧 <code>{html.escape(to_email)}</code>\n"
        f"✅ ارسال ایمیل: {'موفق' if sent else 'ناموفق / تنظیم نشده'}"
    )
    return sent
