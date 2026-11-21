# -*- coding: utf-8 -*-
"""Localized renderers for the three Cloudflare-native transactional emails.

Templates live in ``backend/email_templates/`` and are rendered with simple,
explicit placeholders — matching the luxury IBO-TS dark trading terminal aesthetic.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Dict, Tuple

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "email_templates"

_STRINGS: Dict[str, Dict[str, str]] = {
    "fa": {
        "brand": "IBO-TS",
        "verification_title": "تأیید نشانی ایمیل در سامانه IBO-TS",
        "verification_greeting": "خوش آمدید به پلتفرم معاملات هوشمند IBO-TS",
        "verification_body": "برای تکمیل ثبت‌نام و فعال‌سازی دسترسی به موتور سیگنال و ابزارهای معاملاتی، روی دکمه زیر کلیک نمایید:",
        "verification_button": "تأیید نشانی ایمیل و فعال‌سازی حساب",
        "verification_note": "اگر این درخواست از سوی شما ثبت نشده است، این پیام را نادیده بگیرید. پیوند فوق به مدت ۲۴ ساعت دارای اعتبار است.",
        "reset_title": "بازیابی گذرواژه حساب کاربری | IBO-TS",
        "reset_greeting": "درخواست بازیابی گذرواژه",
        "reset_body": "درخواستی برای بازنشانی گذرواژه حساب شما دریافت گردید. جهت تعریف گذرواژه جدید روی دکمه زیر کلیک کنید:",
        "reset_button": "تعیین گذرواژه جدید",
        "reset_note": "اگر شما این درخواست را ثبت نکرده‌اید، گذرواژه شما تغییری نکرده و حسابتان در امنیت کامل است.",
        "changed_title": "هشدار امنیتی: گذرواژه شما تغییر یافت",
        "changed_greeting": "گذرواژه حساب شما با موفقیت تغییر یافت",
        "changed_body": "گذرواژه حساب کاربری شما در سامانه معاملات هوشمند IBO-TS به‌روزرسانی شد.",
        "changed_alert": "اگر این تغییر توسط شما انجام نشده است، بلافاصله گذرواژه خود را بازنشانی کرده و با پشتیبانی تماس بگیرید.",
        "footer": "این یک پیام سیستمی خودکار و رمزنگاری‌شده است؛ لطفاً به آن پاسخ ندهید. © 2026 IBO-TS Quantitative Trading Technologies",
        "font": "'Vazirmatn', -apple-system, BlinkMacSystemFont, Tahoma, Arial, sans-serif",
        "dir": "rtl",
        "lang": "fa-IR",
    },
    "en": {
        "brand": "IBO-TS",
        "verification_title": "Verify your email address | IBO-TS",
        "verification_greeting": "Welcome to IBO-TS Quantitative Platform",
        "verification_body": "Click the button below to complete your registration and activate your quantitative trading account:",
        "verification_button": "Verify Email Address & Activate",
        "verification_note": "If you did not request this registration, you can safely ignore this email. The link expires in 24 hours.",
        "reset_title": "Reset your account password | IBO-TS",
        "reset_greeting": "Password Reset Requested",
        "reset_body": "We received a request to reset your password. Click the button below to choose a new secure password:",
        "reset_button": "Reset Account Password",
        "reset_note": "If you did not make this request, your password remains unchanged and your account is secure.",
        "changed_title": "Security Alert: Your password was changed",
        "changed_greeting": "Your password has been changed",
        "changed_body": "The password for your IBO-TS trading account has been successfully updated.",
        "changed_alert": "If you did not authorize this change, please reset your password immediately and contact support.",
        "footer": "This is an automated system email; please do not reply. © 2026 IBO-TS Quantitative Trading Technologies",
        "font": "'Inter', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "dir": "ltr",
        "lang": "en-US",
    },
}


def _load(name: str, suffix: str) -> str:
    return (_TEMPLATE_DIR / f"{name}.{suffix}").read_text(encoding="utf-8")


def _render(name: str, domain: str, **extra: str) -> Tuple[str, str, str]:
    lang = "en" if "com" in (domain or "").lower() else "fa"
    s = dict(_STRINGS[lang])
    s.update({k: html.escape(str(v), quote=True) for k, v in extra.items()})

    prefix = "changed_" if "changed" in name else ("reset_" if "reset" in name else "verification_")
    s["title"] = s.get(f"{prefix}title", "")
    s["greeting"] = s.get(f"{prefix}greeting", "")
    s["body"] = s.get(f"{prefix}body", "")
    s["alert"] = s.get(f"{prefix}alert", "")
    s["button"] = s.get(f"{prefix}button", "")
    s["button_label"] = s["button"]
    s["note"] = s.get(f"{prefix}note", "")

    subject = s["title"]
    text = _load(name, "txt").format(**s)
    markup = _load(name, "html").format(**s)
    return subject, text, markup


def render_verification(link: str, domain: str = "ibo-ts.ir") -> Tuple[str, str, str]:
    return _render("verification", domain, link=link)


def render_password_reset(link: str, domain: str = "ibo-ts.ir") -> Tuple[str, str, str]:
    return _render("password_reset", domain, link=link)


def render_password_changed(domain: str = "ibo-ts.ir", when: str = "") -> Tuple[str, str, str]:
    return _render("password_changed", domain, when=when)
