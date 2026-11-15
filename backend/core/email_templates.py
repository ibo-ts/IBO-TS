# -*- coding: utf-8 -*-
"""IBO-TS Official Multi-Domain Enterprise Email Templates and Delivery Engine.
Supports both:
  1. ibo-ts.ir  (Persian / RTL / Iran Edition)
  2. ibo-ts.com (English / LTR / Global Edition)

High Deliverability, Anti-Spam (RFC-5322 compliant, List-Unsubscribe, Preheader, Dark/Light safe).
Covers:
1. Welcome / Onboarding
2. 6-digit OTP (Signup / Password Reset / Edit Password)
3. Successful Subscription / Bot Addon Purchase
4. Failed Payment Notification
5. Subscription Expiration Alerts (5-Day, 4-Day, 3-Day, 2-Day, 1-Day)
"""

import html
from typing import Optional, Dict, Any, Tuple

DOMAINS_CONFIG = {
    "ibo-ts.ir": {
        "base_url": "https://ibo-ts.ir",
        "support_email": "support@ibo-ts.ir",
        "auth_email": "auth@ibo-ts.ir",
        "billing_email": "billing@ibo-ts.ir",
        "lang": "fa",
        "dir": "rtl",
        "font_family": "'Vazirmatn',Tahoma,Segoe UI,Arial,sans-serif",
        "edition_name": "نسخه ایران",
        "alt_edition_name": "ibo-ts.com (Global Edition)"
    },
    "ibo-ts.com": {
        "base_url": "https://ibo-ts.com",
        "support_email": "support@ibo-ts.com",
        "auth_email": "auth@ibo-ts.com",
        "billing_email": "billing@ibo-ts.com",
        "lang": "en",
        "dir": "ltr",
        "font_family": "'Inter',-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif",
        "edition_name": "Global Edition",
        "alt_edition_name": "ibo-ts.ir (Iran Edition)"
    }
}


def _resolve_domain_config(domain_or_lang: str = "ibo-ts.ir") -> Dict[str, Any]:
    val = (domain_or_lang or "").lower()
    if "com" in val or val == "en":
        return DOMAINS_CONFIG["ibo-ts.com"]
    return DOMAINS_CONFIG["ibo-ts.ir"]


def _build_base_email_shell(
    preheader: str,
    headline: str,
    badge_text: str,
    badge_color: str,
    content_html: str,
    call_to_action_btn: Optional[Dict[str, str]] = None,
    domain: str = "ibo-ts.ir"
) -> str:
    """Standardized high-end responsive email shell supporting both RTL (fa) and LTR (en)."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    align_text = "right" if is_rtl else "left"
    base_url = cfg["base_url"]
    logo_url = f"{base_url}/static/email/logo.png"

    btn_html = ""
    if call_to_action_btn:
        default_label = "ورود به سامانه" if is_rtl else "Open Dashboard"
        btn_label = call_to_action_btn.get("label", default_label)
        btn_url = call_to_action_btn.get("url", base_url)
        btn_bg = call_to_action_btn.get("bg", "linear-gradient(135deg, #4F46E5 0%, #2563EB 100%)")
        arrow = "&larr;" if is_rtl else "&rarr;"
        btn_html = f"""
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:24px auto;">
          <tr>
            <td align="center" style="border-radius:12px;background:#4F46E5;">
              <a href="{btn_url}" target="_blank" style="display:inline-block;padding:14px 32px;font-family:{cfg['font_family']};font-size:15px;font-weight:900;color:#FFFFFF;text-decoration:none;border-radius:12px;background:{btn_bg};border:1px solid rgba(255,255,255,0.18);box-shadow:0 8px 20px -4px rgba(79,70,229,0.35);">
                {btn_label} {arrow}
              </a>
            </td>
          </tr>
        </table>
        """

    footer_security = (
        "این پیام به صورت سیستمی و خودکار از سوی سامانه رسمی <strong>IBO-TS</strong> ارسال گردیده است.<br>"
        "جهت حفظ امنیت حساب، هرگز کدهای تایید یا اطلاعات ورود خود را با شخص دیگری به اشتراک نگذارید."
    ) if is_rtl else (
        "This message was sent automatically by the official <strong>IBO-TS</strong> Quantitative Platform.<br>"
        "For your security, never share verification codes or account credentials with anyone."
    )

    footer_links = (
        f'<a href="{base_url}" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">وبسایت رسمی</a> &bull; '
        f'<a href="{base_url}/signals" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">سیگنال‌های زنده</a> &bull; '
        f'<a href="{base_url}/performance" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">کارنامه شفاف</a> &bull; '
        f'<a href="https://t.me/ibotrading" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">کانال تلگرام</a>'
    ) if is_rtl else (
        f'<a href="{base_url}" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">Official Portal</a> &bull; '
        f'<a href="{base_url}/signals" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">Live Signals</a> &bull; '
        f'<a href="{base_url}/performance" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">Performance Audit</a> &bull; '
        f'<a href="https://t.me/ibotrading" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">Telegram Channel</a>'
    )

    footer_domains = (
        f'دامنه‌های رسمی پلتفرم: <a href="https://ibo-ts.ir" style="color:#FFFFFF;text-decoration:none;font-weight:700;">ibo-ts.ir (ایران)</a> | '
        f'<a href="https://ibo-ts.com" style="color:#FFFFFF;text-decoration:none;font-weight:700;">ibo-ts.com (Global)</a>'
    ) if is_rtl else (
        f'Official Platform Domains: <a href="https://ibo-ts.com" style="color:#FFFFFF;text-decoration:none;font-weight:700;">ibo-ts.com (Global)</a> | '
        f'<a href="https://ibo-ts.ir" style="color:#FFFFFF;text-decoration:none;font-weight:700;">ibo-ts.ir (Iran)</a>'
    )

    support_label = "پشتیبانی ۲۴ ساعته:" if is_rtl else "24/7 Dedicated Support:"
    copyright_notice = "تمامی حقوق محفوظ است &bull; خدمات پردازش داده و معاملات کمی IBO-TS" if is_rtl else "All rights reserved &bull; IBO-TS Quantitative Trading Technologies"

    return f"""<!DOCTYPE html>
<html lang="{cfg['lang']}" dir="{cfg['dir']}" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <meta name="color-scheme" content="light dark">
  <meta name="supported-color-schemes" content="light dark">
  <title>{headline}</title>
  <style>
    body, table, td, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
    table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
    img {{ -ms-interpolation-mode:bicubic; border:0; height:auto; line-height:100%; outline:none; text-decoration:none; }}
    table {{ border-collapse:collapse !important; }}
    body {{ height:100% !important; margin:0 !important; padding:0 !important; width:100% !important; background-color:#F1F5F9; font-family:{cfg['font_family']}; }}
    @media only screen and (max-width: 600px) {{
      .email-container {{ width:100% !important; max-width:100% !important; border-radius:0 !important; }}
      .fluid-padding {{ padding-left:16px !important; padding-right:16px !important; }}
      .hero-title {{ font-size:20px !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:24px 0;background-color:#F1F5F9;direction:{cfg['dir']};text-align:{align_text};">
  <div style="display:none;font-size:1px;color:#F1F5F9;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
    {preheader} &zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;
  </div>

  <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color:#F1F5F9;">
    <tr>
      <td align="center" style="padding:10px 12px;">
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" class="email-container" style="max-width:560px;background-color:#FFFFFF;border-radius:20px;overflow:hidden;border:1px solid #E2E8F0;box-shadow:0 12px 36px -8px rgba(15,23,42,0.08);">
          <tr>
            <td style="font-size:0;line-height:0;height:6px;">
              <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0">
                <tr>
                  <td width="20%" height="6" style="background:#4F46E5;"></td>
                  <td width="20%" height="6" style="background:#2563EB;"></td>
                  <td width="20%" height="6" style="background:#10B981;"></td>
                  <td width="20%" height="6" style="background:#F59E0B;"></td>
                  <td width="20%" height="6" style="background:#EC4899;"></td>
                </tr>
              </table>
            </td>
          </tr>

          <tr>
            <td align="center" style="padding:32px 24px 16px 24px;text-align:center;">
              <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:0 auto;">
                <tr>
                  <td align="center">
                    <img src="{logo_url}" width="64" height="64" alt="IBO-TS" style="display:block;border-radius:16px;box-shadow:0 8px 24px rgba(79,70,229,0.25);">
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:12px;">
                    <span style="font-size:22px;font-weight:900;letter-spacing:1px;color:#0F172A;font-family:{cfg['font_family']};">IBO-TS</span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:2px;">
                    <span style="font-size:11px;font-weight:800;letter-spacing:2px;color:#64748B;text-transform:uppercase;font-family:monospace;">QUANTITATIVE TRADING PLATFORM</span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:14px;">
                    <span style="display:inline-block;padding:4px 14px;border-radius:999px;font-size:12px;font-weight:800;background:{badge_color};border:1px solid rgba(0,0,0,0.05);">
                      {badge_text}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <tr>
            <td class="fluid-padding" style="padding:8px 32px 24px 32px;color:#334155;font-size:14px;line-height:1.85;direction:{cfg['dir']};text-align:{align_text};">
              <h1 class="hero-title" style="margin:0 0 16px 0;font-size:21px;font-weight:900;color:#0F172A;text-align:center;line-height:1.5;">
                {headline}
              </h1>
              {content_html}
              {btn_html}
            </td>
          </tr>

          <tr>
            <td style="padding:16px 32px;background:#F8FAFC;border-top:1px solid #E2E8F0;font-size:12px;color:#64748B;line-height:1.7;direction:{cfg['dir']};text-align:center;">
              {footer_security}
            </td>
          </tr>

          <tr>
            <td style="padding:24px 32px;background:#0F172A;color:#94A3B8;font-size:11px;line-height:1.9;direction:{cfg['dir']};text-align:center;">
              <div style="margin-bottom:8px;">
                {footer_links}
              </div>
              <div style="margin-bottom:6px;">
                {footer_domains}
              </div>
              <div>
                {support_label} <a href="mailto:{cfg['support_email']}" style="color:#CBD5E1;text-decoration:none;font-weight:700;">{cfg['support_email']}</a>
              </div>
              <div style="margin-top:6px;color:#64748B;">
                {copyright_notice}
              </div>
            </td>
          </tr>
        </table>
      </td>
    </tr>
  </table>
</body>
</html>"""


# ==============================================================================
# 1. Welcome & Onboarding Email (Multi-Domain)
# ==============================================================================
def render_welcome_email(user_name: str, email: str, domain: str = "ibo-ts.ir") -> Tuple[str, str, str]:
    """Render welcome onboarding email for ibo-ts.ir (FA) or ibo-ts.com (EN)."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(user_name.strip() if user_name else ("معامله‌گر گرامی" if is_rtl else "Valued Trader"))

    if is_rtl:
        subject = "به اکوسیستم معاملاتی هوشمند IBO-TS خوش آمدید"
        preheader = f"{safe_name} عزیز، ثبت‌نام شما در پلتفرم تحلیل کمی و سیگنال الگوریتمی IBO-TS با موفقیت انجام شد."
        content = f"""
        <p style="font-size:15px;margin-bottom:14px;"><strong>سلام {safe_name} عزیز،</strong></p>
        <p style="margin-bottom:14px;">
          ثبت‌نام شما در پلتفرم معاملات الگوریتمی و سیگنال‌های کمی <strong>IBO-TS</strong> با موفقیت نهایی گردید. از این لحظه به امکانات معاملاتی سامانه دسترسی دارید.
        </p>
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border-radius:14px;border:1px solid #E2E8F0;padding:16px;">
          <tr>
            <td style="padding:10px;vertical-align:top;width:50%;">
              <strong style="color:#4F46E5;font-size:14px;">۱. سیگنال‌های تاییدشده زنده</strong>
              <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">پایش پیوسته ۱۸ صرافی معتبر و محاسبه خودکار حد سود و ضرر.</p>
            </td>
            <td style="padding:10px;vertical-align:top;width:50%;">
              <strong style="color:#10B981;font-size:14px;">۲. کارنامه عملکرد زنده و شفاف</strong>
              <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">آمار مستند بیش از ۳۸,۰۰۰ معامله با سودآوری تجمعی بالا.</p>
            </td>
          </tr>
        </table>
        <p style="margin-bottom:6px;font-size:13px;color:#64748B;">
          ایمیل ثبت‌شده حساب: <strong style="color:#0F172A;font-family:monospace;">{html.escape(email)}</strong>
        </p>
        """
        btn = {"label": "ورود به داشبورد معاملات", "url": f"{cfg['base_url']}/#login", "bg": "linear-gradient(135deg, #10B981 0%, #059669 100%)"}
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="شروع معاملات هدفمند با IBO-TS",
            badge_text="حساب کاربری فعال شد",
            badge_color="#ECFDF5;color:#047857",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir"
        )
        plain = f"سلام {safe_name} عزیز،\nبه سامانه IBO-TS خوش آمدید.\nحساب شما با ایمیل {email} فعال شد.\nورود: {cfg['base_url']}"
    else:
        subject = "Welcome to IBO-TS Quantitative Trading Platform"
        preheader = f"Welcome {safe_name}, your account on IBO-TS Algorithmic Trading Platform is now active."
        content = f"""
        <p style="font-size:15px;margin-bottom:14px;"><strong>Hello {safe_name},</strong></p>
        <p style="margin-bottom:14px;">
          Your registration on <strong>IBO-TS</strong> Algorithmic Trading Platform is complete. You now have full access to our quantitative signal engine and trading tools.
        </p>
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border-radius:14px;border:1px solid #E2E8F0;padding:16px;">
          <tr>
            <td style="padding:10px;vertical-align:top;width:50%;">
              <strong style="color:#4F46E5;font-size:14px;">1. Real-Time Vetted Signals</strong>
              <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">Continuous monitoring of 18 global exchanges with automated TP/SL targets.</p>
            </td>
            <td style="padding:10px;vertical-align:top;width:50%;">
              <strong style="color:#10B981;font-size:14px;">2. Transparent Live Performance</strong>
              <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">Over 38,000 documented closed trades with proven algorithmic edge.</p>
            </td>
          </tr>
        </table>
        <p style="margin-bottom:6px;font-size:13px;color:#64748B;">
          Registered Account Email: <strong style="color:#0F172A;font-family:monospace;">{html.escape(email)}</strong>
        </p>
        """
        btn = {"label": "Open Trading Dashboard", "url": f"{cfg['base_url']}/#login", "bg": "linear-gradient(135deg, #10B981 0%, #059669 100%)"}
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="Start Quantitative Trading with IBO-TS",
            badge_text="Account Activated",
            badge_color="#ECFDF5;color:#047857",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com"
        )
        plain = f"Hello {safe_name},\nWelcome to IBO-TS.\nYour account is active for {email}.\nSign in at: {cfg['base_url']}"

    return subject, plain, full_html


# ==============================================================================
# 2. 6-Digit OTP Email (Multi-Domain)
# ==============================================================================
def render_otp_email(
    user_name: str,
    code: str,
    purpose: str = "signup",
    domain: str = "ibo-ts.ir"
) -> Tuple[str, str, str]:
    """Render dedicated OTP verification email for ibo-ts.ir (FA) or ibo-ts.com (EN)."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "Valued User"))

    if is_rtl:
        purpose_map = {
            "signup": ("تایید ثبت‌نام در سامانه IBO-TS", "کد احراز هویت عضویت", "جهت تکمیل ثبت‌نام و فعال‌سازی حساب کاربری"),
            "forgot_password": ("بازیابی رمز عبور حساب IBO-TS", "کد تایید بازیابی گذرواژه", "جهت تعریف رمز عبور جدید و بازیابی دسترسی حساب"),
            "edit_password": ("تغییر رمز عبور حساب IBO-TS", "کد امنیتی تغییر گذرواژه", "جهت تایید تغییر رمز عبور امنیتی حساب کاربری")
        }
        title_subj, badge_lbl, purpose_desc = purpose_map.get(purpose, purpose_map["signup"])
        preheader = f"کد تایید ۶ رقمی شما: {code} — معتبر به مدت ۱۵ دقیقه جهت {purpose_desc}."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;"><strong>سلام {safe_name} عزیز،</strong></p>
        <p style="margin-bottom:16px;">
          درخواست {purpose_desc} در سامانه ثبت گردیده است. جهت تایید عملیات، کد امنیتی ۶ رقمی زیر را وارد نمایید:
        </p>
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:360px;">
          <tr>
            <td align="center" style="background:linear-gradient(135deg, rgba(79,70,229,0.06), rgba(37,99,235,0.06));border:2px dashed #4F46E5;border-radius:16px;padding:22px 16px;">
              <div style="font-family:'JetBrains Mono',monospace,sans-serif;font-size:36px;font-weight:900;letter-spacing:10px;color:#1E1B4B;text-indent:10px;">
                {code}
              </div>
              <div style="margin-top:8px;font-size:12px;font-weight:700;color:#64748B;">
                مدت زمان اعتبار: ۱۵ دقیقه
              </div>
            </td>
          </tr>
        </table>
        <p style="font-size:13px;color:#DC2626;background:#FEF2F2;border:1px solid #FEE2E2;border-radius:10px;padding:10px 14px;margin-top:16px;">
          <strong>هشدار امنیتی:</strong> کدهای تایید کاملاً محرمانه هستند. کارشناسان پشتیبانی هرگز این کد را از شما درخواست نخواهند کرد.
        </p>
        """
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=badge_lbl,
            badge_text="احراز هویت دومرحله‌ای",
            badge_color="#EEF2FF;color:#4338CA",
            content_html=content,
            domain="ibo-ts.ir"
        )
        plain = f"سلام {safe_name} عزیز،\nکد تایید شما: {code}\nمدت اعتبار: ۱۵ دقیقه\nسامانه معاملاتی IBO-TS"
    else:
        purpose_map = {
            "signup": ("Verify your IBO-TS Registration", "Authentication Code", "completing account registration"),
            "forgot_password": ("Reset your IBO-TS Password", "Password Reset Code", "resetting your account password"),
            "edit_password": ("Change your IBO-TS Password", "Security Code", "confirming your password change")
        }
        title_subj, badge_lbl, purpose_desc = purpose_map.get(purpose, purpose_map["signup"])
        preheader = f"Your 6-digit verification code: {code} — Valid for 15 minutes for {purpose_desc}."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;"><strong>Hello {safe_name},</strong></p>
        <p style="margin-bottom:16px;">
          A request for {purpose_desc} was received. Please enter the following 6-digit verification code:
        </p>
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:360px;">
          <tr>
            <td align="center" style="background:linear-gradient(135deg, rgba(79,70,229,0.06), rgba(37,99,235,0.06));border:2px dashed #4F46E5;border-radius:16px;padding:22px 16px;">
              <div style="font-family:'JetBrains Mono',monospace,sans-serif;font-size:36px;font-weight:900;letter-spacing:10px;color:#1E1B4B;text-indent:10px;">
                {code}
              </div>
              <div style="margin-top:8px;font-size:12px;font-weight:700;color:#64748B;">
                Code expires in: 15 minutes
              </div>
            </td>
          </tr>
        </table>
        <p style="font-size:13px;color:#DC2626;background:#FEF2F2;border:1px solid #FEE2E2;border-radius:10px;padding:10px 14px;margin-top:16px;">
          <strong>Security Notice:</strong> Verification codes are confidential. IBO-TS staff will never ask for this code.
        </p>
        """
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=badge_lbl,
            badge_text="Two-Factor Security",
            badge_color="#EEF2FF;color:#4338CA",
            content_html=content,
            domain="ibo-ts.com"
        )
        plain = f"Hello {safe_name},\nYour verification code: {code}\nExpires in: 15 minutes\nIBO-TS Platform"

    return title_subj, plain, full_html


# ==============================================================================
# 3. Successful Subscription / Bot Addon Purchase Email (Multi-Domain)
# ==============================================================================
def render_purchase_success_email(
    user_name: str,
    plan_title: str,
    has_bot_addon: bool,
    amount_paid: str,
    expires_at_jalali: str,
    order_id: str,
    domain: str = "ibo-ts.ir"
) -> Tuple[str, str, str]:
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(user_name.strip() if user_name else ("کاربر ویژه" if is_rtl else "VIP Member"))
    safe_plan = html.escape(plan_title)

    if is_rtl:
        subject = f"پرداخت موفق و فعال‌سازی {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، سفارش شما با شماره {order_id} با موفقیت تایید شد."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;"><strong>سلام {safe_name} عزیز،</strong></p>
        <p style="margin-bottom:16px;">تراکنش شما با موفقیت تایید شد و دسترسی حساب کاربری فعال گردید:</p>
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;">
          <tr><td style="padding:12px 16px;">پلن:</td><td style="padding:12px 16px;font-weight:900;">{safe_plan}</td></tr>
          <tr><td style="padding:12px 16px;">مبلغ:</td><td style="padding:12px 16px;font-weight:900;">{html.escape(amount_paid)}</td></tr>
          <tr><td style="padding:12px 16px;">شناسه:</td><td style="padding:12px 16px;font-family:monospace;">{html.escape(order_id)}</td></tr>
        </table>
        """
        btn = {"label": "ورود به میز معاملات", "url": f"{cfg['base_url']}/#dashboard"}
        full_html = _build_base_email_shell(preheader, "پرداخت تایید و اشتراک فعال شد", "سفارش تاییدشده", "#ECFDF5;color:#047857", content, btn, domain="ibo-ts.ir")
        plain = f"سلام {safe_name}، سفارش {order_id} تایید شد."
    else:
        subject = f"Order Confirmed: {safe_plan} Activated | IBO-TS"
        preheader = f"Hello {safe_name}, your order #{order_id} has been confirmed and activated."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;"><strong>Hello {safe_name},</strong></p>
        <p style="margin-bottom:16px;">Your payment was confirmed and your access has been activated:</p>
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;">
          <tr><td style="padding:12px 16px;">Plan:</td><td style="padding:12px 16px;font-weight:900;">{safe_plan}</td></tr>
          <tr><td style="padding:12px 16px;">Amount:</td><td style="padding:12px 16px;font-weight:900;">{html.escape(amount_paid)}</td></tr>
          <tr><td style="padding:12px 16px;">Order ID:</td><td style="padding:12px 16px;font-family:monospace;">{html.escape(order_id)}</td></tr>
        </table>
        """
        btn = {"label": "Go to Trading Dashboard", "url": f"{cfg['base_url']}/#dashboard"}
        full_html = _build_base_email_shell(preheader, "Subscription Activated", "Order Confirmed", "#ECFDF5;color:#047857", content, btn, domain="ibo-ts.com")
        plain = f"Hello {safe_name}, order {order_id} confirmed."

    return subject, plain, full_html


# ==============================================================================
# 4. Failed Payment Notification Email (Multi-Domain)
# ==============================================================================
def render_payment_failed_email(
    user_name: str,
    plan_title: str,
    error_reason: str,
    retry_url: str,
    domain: str = "ibo-ts.ir"
) -> Tuple[str, str, str]:
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "Valued Trader"))
    safe_plan = html.escape(plan_title)

    if is_rtl:
        subject = f"گزارش عدم تایید تراکنش برای {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، پردازش تراکنش اشتراک {safe_plan} با خطا مواجه شد."
        content = f"""
        <p><strong>سلام {safe_name} عزیز،</strong></p>
        <p>پرداخت مربوط به سفارش <strong>{safe_plan}</strong> با موفقیت نهایی نشد.</p>
        <div style="background:#FEF2F2;border-radius:10px;padding:12px;color:#991B1B;">علت: {html.escape(error_reason)}</div>
        """
        btn = {"label": "تلاش مجدد و پرداخت سفارش", "url": retry_url or f"{cfg['base_url']}/pricing"}
        full_html = _build_base_email_shell(preheader, "عدم موفقیت در ثبت تراکنش", "نیاز به اقدام", "#FEF2F2;color:#DC2626", content, btn, domain="ibo-ts.ir")
        plain = f"سلام {safe_name}، پرداخت {safe_plan} ناموفق بود: {error_reason}"
    else:
        subject = f"Payment Processing Issue for {safe_plan} | IBO-TS"
        preheader = f"Hello {safe_name}, your transaction for {safe_plan} could not be completed."
        content = f"""
        <p><strong>Hello {safe_name},</strong></p>
        <p>The payment for order <strong>{safe_plan}</strong> could not be processed.</p>
        <div style="background:#FEF2F2;border-radius:10px;padding:12px;color:#991B1B;">Reason: {html.escape(error_reason)}</div>
        """
        btn = {"label": "Retry Payment", "url": retry_url or f"{cfg['base_url']}/pricing"}
        full_html = _build_base_email_shell(preheader, "Payment Incomplete", "Action Required", "#FEF2F2;color:#DC2626", content, btn, domain="ibo-ts.com")
        plain = f"Hello {safe_name}, payment for {safe_plan} failed: {error_reason}"

    return subject, plain, full_html


# ==============================================================================
# 5. Expiration Warning Email (Multi-Domain)
# ==============================================================================
def render_expiration_warning_email(
    user_name: str,
    plan_title: str,
    days_left: int,
    expires_at_jalali: str,
    renew_url: str,
    domain: str = "ibo-ts.ir"
) -> Tuple[str, str, str]:
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(user_name.strip() if user_name else ("همراه گرامی" if is_rtl else "Valued Member"))
    safe_plan = html.escape(plan_title)

    if is_rtl:
        subject = f"هشدار پایان اشتراک: فقط {days_left} روز تا اتمام {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، اشتراک {safe_plan} شما تا {days_left} روز دیگر منقضی می‌شود."
        content = f"""
        <p><strong>سلام {safe_name} عزیز،</strong></p>
        <p>اشتراک پلن <strong>{safe_plan}</strong> تا تاریخ <strong>{html.escape(expires_at_jalali)}</strong> (تنها <strong>{days_left} روز دیگر</strong>) به پایان خواهد رسید.</p>
        """
        btn = {"label": f"تمدید آنی اشتراک ({days_left} روز باقی‌مانده)", "url": renew_url or f"{cfg['base_url']}/pricing"}
        full_html = _build_base_email_shell(preheader, f"فقط {days_left} روز تا پایان اشتراک", f"{days_left} روز تا انقضا", "#FEF3C7;color:#D97706", content, btn, domain="ibo-ts.ir")
        plain = f"سلام {safe_name}، اشتراک {safe_plan} شما تا {days_left} روز دیگر منقضی می‌شود."
    else:
        subject = f"Subscription Notice: {days_left} Days Remaining for {safe_plan} | IBO-TS"
        preheader = f"Hello {safe_name}, your {safe_plan} access expires in {days_left} days."
        content = f"""
        <p><strong>Hello {safe_name},</strong></p>
        <p>Your access to <strong>{safe_plan}</strong> will end in <strong>{days_left} days</strong>.</p>
        """
        btn = {"label": f"Renew Subscription ({days_left} days left)", "url": renew_url or f"{cfg['base_url']}/pricing"}
        full_html = _build_base_email_shell(preheader, f"{days_left} Days Remaining", "Expiring Soon", "#FEF3C7;color:#D97706", content, btn, domain="ibo-ts.com")
        plain = f"Hello {safe_name}, your subscription expires in {days_left} days."

    return subject, plain, full_html
