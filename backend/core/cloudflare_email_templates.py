# -*- coding: utf-8 -*-
"""Localized renderers for the three Cloudflare-native transactional emails.

Templates live in ``backend/email_templates/`` and are rendered with simple,
explicit placeholders — no template engine and no external service.
"""

from __future__ import annotations

import html
from pathlib import Path
from typing import Dict, Tuple

_TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "email_templates"

_STRINGS: Dict[str, Dict[str, str]] = {
    "fa": {
        "brand": "IBO-TS",
        "verification_title": "تأیید آدرس ایمیل",
        "verification_greeting": "خوش آمدید به IBO-TS",
        "verification_body": "برای تکمیل ثبتنام و فعالسازی حساب کاربری خود، روی دکمه زیر کلیک کنید.",
        "verification_button": "تأیید آدرس ایمیل",
        "verification_note": "اگر این درخواست از سوی شما نبوده است، این ایمیل را نادیده بگیرید. لینک تا ۲۴ ساعت اعتبار دارد.",
        "reset_title": "بازنشانی رمز عبور",
        "reset_greeting": "درخواست بازنشانی رمز عبور",
        "reset_body": "درخوای برای بازنشانی رمز عبور حساب شما دریافت شد. برای تعیین رمز جدید روی دکمه زیر کلیک کنید.",
        "reset_button": "بازنشانی رمز عبور",
        "reset_note": "اگر شما این درخواست را ثبت نکردهاید، رمز عبور شما تغییری نکرده است.",
        "changed_title": "هشدار امنیتی: تغییر رمز عبور",
        "changed_greeting": "رمز عبور شما تغییر یافت",
        "changed_body": "رمز عبور حساب کاربری شما با موفقیت تغییر یافت.",
        "changed_alert": "اگر این تغییر توسط خود شما انجام نشده است، بلافاصله رمز عبور خود را بازنشانی کرده و با پشتیبانی تماس بگیرید.",
        "footer": "این یک ایمیل سیستمی خودکار است؛ لطفاً به آن پاسخ ندهید. © IBO-TS",
        "font": "Vazirmatn,Tahoma,Arial,sans-serif",
        "dir": "rtl",
        "lang": "fa-IR",
    },
    "en": {
        "brand": "IBO-TS",
        "verification_title": "Verify your email address",
        "verification_greeting": "Welcome to IBO-TS",
        "verification_body": "Click the button below to complete your registration and activate your account.",
        "verification_button": "Verify email address",
        "verification_note": "If you did not request this, ignore this email. The link is valid for 24 hours.",
        "reset_title": "Reset your password",
        "reset_greeting": "Password reset requested",
        "reset_body": "We received a request to reset your password. Click the button below to choose a new one.",
        "reset_button": "Reset password",
        "reset_note": "If you did not make this request, your password has not been changed.",
        "changed_title": "Security alert: your password was changed",
        "changed_greeting": "Your password was changed",
        "changed_body": "The password of your IBO-TS account has been changed successfully.",
        "changed_alert": "If you did not make this change, reset your password immediately and contact support.",
        "footer": "This is an automated system email; please do not reply. © IBO-TS",
        "font": "Inter,Arial,sans-serif",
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
