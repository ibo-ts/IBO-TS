# -*- coding: utf-8 -*-
"""IBO-TS Official Enterprise Email Template System & React-Matched UI Engine.

Meticulously engineered to mirror the modern Light-Theme UI of IBO-TS:
  - Clean Institutional Light Theme (White #FFFFFF, Slate-50 #F8FAFC, Slate-100 #F1F5F9)
  - Precise Slate Borders (#E2E8F0, #CBD5E1) and Crisp Typography (#0F172A, #334155, #64748B)
  - Brand Cyan/Blue Accents (#0284C7 brand-600, #0EA5E9 brand-500, #E0F2FE brand-100, #F0F9FF brand-50)
  - Emerald Profit Accent (#059669 / #10B981), Amber Notice (#D97706 / #F59E0B), Crimson Alert (#DC2626 / #EF4444)
  - Typography: Vazirmatn for Persian (RTL), Inter / Plus Jakarta Sans for English (LTR), JetBrains Mono for Numbers/OTPs
  - 100% Email Client Compatibility (Gmail Web/iOS/Android, Apple Mail, Outlook MSO, Yahoo)
  - Multi-Domain Sync:
      * ibo-ts.ir  (Primary Iran Edition, Persian RTL)
      * ibo-ts.com (Global Edition, English LTR)

Templates Included:
  1. Welcome & Onboarding
  2. 6-digit VIP OTP (Signup / Password Reset / Edit Password)
  3. Successful Subscription / Auto-Trader Bot Addon Purchase Invoice
  4. Failed Payment Alert & Recovery
  5. Subscription Expiration Countdown Warning (5, 4, 3, 2, 1 Days)
  6. Password Changed Security Alert
"""

from __future__ import annotations

import html
from typing import Optional, Dict, Any, Tuple

DOMAINS_CONFIG = {
    "ibo-ts.ir": {
        "base_url": "https://ibo-ts.ir",
        "support_email": "support@ibo-ts.ir",
        "auth_email": "auth@ibo-ts.ir",
        "billing_email": "billing@ibo-ts.ir",
        "lang": "fa",
        "locale": "fa-IR",
        "dir": "rtl",
        "font_family": "'Vazirmatn', -apple-system, BlinkMacSystemFont, Tahoma, 'Segoe UI', Arial, sans-serif",
        "edition_name": "نسخه رسمی ایران",
        "alt_edition_name": "ibo-ts.com (Global Edition)",
        "alt_url": "https://ibo-ts.com",
    },
    "ibo-ts.com": {
        "base_url": "https://ibo-ts.com",
        "support_email": "support@ibo-ts.com",
        "auth_email": "auth@ibo-ts.com",
        "billing_email": "billing@ibo-ts.com",
        "lang": "en",
        "locale": "en-US",
        "dir": "ltr",
        "font_family": "'Inter', 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif",
        "edition_name": "Global Edition",
        "alt_edition_name": "ibo-ts.ir (نسخه ایران)",
        "alt_url": "https://ibo-ts.ir",
    },
}

LOGO_URL = "https://ibo-ts.com/assets/ibots_logo_transparent.png"
MONO_FONT = "'JetBrains Mono', 'SF Mono', Consolas, Monaco, monospace"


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
    domain: str = "ibo-ts.ir",
) -> str:
    """Standardized high-end responsive email shell in clean Light UI matching React frontend."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    align_text = "right" if is_rtl else "left"
    base_url = cfg["base_url"]

    btn_html = ""
    if call_to_action_btn:
        default_label = "ورود به سامانه معاملات" if is_rtl else "Open Trading Dashboard"
        btn_label = call_to_action_btn.get("label", default_label)
        btn_url = call_to_action_btn.get("url", base_url)
        btn_bg = call_to_action_btn.get("bg", "#0284C7")
        arrow = "&larr;" if is_rtl else "&rarr;"
        btn_html = f"""
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:26px auto 6px auto;">
          <tr>
            <td align="center" style="border-radius:12px;background:#0284C7;">
              <!--[if mso]>
              <v:roundrect xmlns:v="urn:schemas-microsoft-com:vml" xmlns:w="urn:schemas-microsoft-com:office:word" href="{btn_url}" style="height:46px;v-text-anchor:middle;width:250px;" arcsize="26%" stroke="f" fillcolor="#0284C7">
              <w:anchorlock/>
              <center style="color:#ffffff;font-family:{cfg['font_family']};font-size:14px;font-weight:800;">{btn_label} {arrow}</center>
              </v:roundrect>
              <![endif]-->
              <!--[if !mso]><!-->
              <a href="{btn_url}" target="_blank" rel="noopener noreferrer" style="display:inline-block;padding:13px 32px;font-family:{cfg['font_family']};font-size:14px;font-weight:800;color:#FFFFFF !important;text-decoration:none;border-radius:12px;background:{btn_bg};border:1px solid rgba(0,0,0,0.06);box-shadow:0 4px 14px rgba(2,132,199,0.35);letter-spacing:0.2px;">
                {btn_label} <span style="display:inline-block;margin-right:5px;margin-left:5px;">{arrow}</span>
              </a>
              <!--<![endif]-->
            </td>
          </tr>
        </table>
        """

    footer_security = (
        "این پیام به صورت سیستمی و رمزنگاری‌شده از سامانه <strong>IBO-TS</strong> ارسال گردیده است.<br>"
        "جهت حفظ امنیت دارایی و حساب، کدهای یک‌بار مصرف و اطلاعات حساب خود را هرگز در اختیار شخص دیگری قرار ندهید."
    ) if is_rtl else (
        "This message was generated automatically by the official <strong>IBO-TS</strong> platform.<br>"
        "For your security, never share one-time authentication codes or credentials with anyone."
    )

    footer_links = (
        f'<a href="{base_url}" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">پورتال اختصاصی</a> &bull; '
        f'<a href="{base_url}/#signals" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">سیگنال‌های زنده</a> &bull; '
        f'<a href="{base_url}/#performance" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">کارنامه شفاف</a> &bull; '
        f'<a href="https://t.me/ibotrading" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">کانال تلگرام</a>'
    ) if is_rtl else (
        f'<a href="{base_url}" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">Official Portal</a> &bull; '
        f'<a href="{base_url}/#signals" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">Live Signals</a> &bull; '
        f'<a href="{base_url}/#performance" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">Performance Audit</a> &bull; '
        f'<a href="https://t.me/ibotrading" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;margin:0 10px;">Telegram</a>'
    )

    footer_domains = (
        f'شبکه دامنه‌های رسمی پلتفرم: '
        f'<a href="https://ibo-ts.ir" target="_blank" style="display:inline-block;background:#FFFFFF;padding:3px 10px;border-radius:6px;border:1px solid #CBD5E1;color:#0284C7;text-decoration:none;font-weight:800;font-family:{MONO_FONT};margin:2px 4px;">ibo-ts.ir (ایران)</a> '
        f'<a href="https://ibo-ts.com" target="_blank" style="display:inline-block;background:#FFFFFF;padding:3px 10px;border-radius:6px;border:1px solid #CBD5E1;color:#64748B;text-decoration:none;font-weight:800;font-family:{MONO_FONT};margin:2px 4px;">ibo-ts.com (Global)</a>'
    ) if is_rtl else (
        f'Verified Infrastructure Domains: '
        f'<a href="https://ibo-ts.com" target="_blank" style="display:inline-block;background:#FFFFFF;padding:3px 10px;border-radius:6px;border:1px solid #CBD5E1;color:#0284C7;text-decoration:none;font-weight:800;font-family:{MONO_FONT};margin:2px 4px;">ibo-ts.com (Global)</a> '
        f'<a href="https://ibo-ts.ir" target="_blank" style="display:inline-block;background:#FFFFFF;padding:3px 10px;border-radius:6px;border:1px solid #CBD5E1;color:#64748B;text-decoration:none;font-weight:800;font-family:{MONO_FONT};margin:2px 4px;">ibo-ts.ir (Iran)</a>'
    )

    support_label = "پشتیبانی شبانه‌روزی:" if is_rtl else "24/7 Dedicated Support:"
    telegram_label = "تلگرام:" if is_rtl else "Telegram:"
    telegram_support = (
        '<a href="https://t.me/ibots_support_bot" target="_blank" style="color:#0284C7;text-decoration:none;font-weight:700;">@ibots_support_bot</a>'
    )
    copyright_notice = (
        "تمامی حقوق محفوظ است &bull; سامانه معاملات کمی و پردازش الگوریتمی IBO-TS"
        if is_rtl
        else "All rights reserved &bull; IBO-TS Quantitative Trading Technologies"
    )

    return f"""<!DOCTYPE html>
<html lang="{cfg['lang']}" dir="{cfg['dir']}" xmlns="http://www.w3.org/1999/xhtml" xmlns:v="urn:schemas-microsoft-com:vml" xmlns:o="urn:schemas-microsoft-com:office:office">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <meta name="color-scheme" content="light">
  <meta name="supported-color-schemes" content="light">
  <title>{html.escape(headline)}</title>
  
  <!--[if mso]>
  <noscript>
    <xml>
      <o:OfficeDocumentSettings>
        <o:PixelsPerInch>96</o:PixelsPerInch>
      </o:OfficeDocumentSettings>
    </xml>
  </noscript>
  <![endif]-->

  <!-- Official Web Fonts: Vazirmatn for FA, Inter & Plus Jakarta Sans for EN, JetBrains Mono for Code -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;500;600;700;800;900&family=Inter:wght@400;500;600;700;800;900&family=Plus+Jakarta+Sans:wght@500;600;700;800;900&family=JetBrains+Mono:wght@500;600;700;800&display=swap" rel="stylesheet">

  <style>
    /* Reset & Clean Light Rendering */
    body, table, td, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
    table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
    img {{ -ms-interpolation-mode:bicubic; border:0; height:auto; line-height:100%; outline:none; text-decoration:none; }}
    table {{ border-collapse:collapse !important; }}
    body {{
      height:100% !important;
      margin:0 !important;
      padding:0 !important;
      width:100% !important;
      background-color:#F8FAFC !important;
      color:#334155;
      font-family:{cfg['font_family']};
    }}
    
    /* Responsive Breakpoints */
    @media only screen and (max-width: 620px) {{
      .email-container {{ width:100% !important; max-width:100% !important; border-radius:0 !important; border-left:none !important; border-right:none !important; }}
      .fluid-padding {{ padding-left:18px !important; padding-right:18px !important; }}
      .hero-title {{ font-size:20px !important; line-height:1.4 !important; }}
      .grid-stack-col {{ display:block !important; width:100% !important; box-sizing:border-box !important; margin-bottom:12px !important; }}
      .otp-digits {{ font-size:32px !important; letter-spacing:8px !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:28px 0;background-color:#F8FAFC;direction:{cfg['dir']};text-align:{align_text};">
  
  <!-- Preheader Hidden Text -->
  <div style="display:none;font-size:1px;color:#F8FAFC;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;mso-hide:all;">
    {preheader} &zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;
  </div>

  <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color:#F8FAFC;">
    <tr>
      <td align="center" style="padding:10px 12px;">
        
        <!-- Main Card Container: Pure White, Rounded-2xl, Subtle Slate Border & Soft Shadow -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" class="email-container" style="max-width:580px;background-color:#FFFFFF;border-radius:20px;overflow:hidden;border:1px solid #E2E8F0;box-shadow:0 12px 35px -8px rgba(15,23,42,0.06), 0 0 1px 1px rgba(15,23,42,0.02);">
          
          <!-- Top Cyber Line Accent (matching React app's gradient header) -->
          <tr>
            <td style="font-size:0;line-height:0;height:4px;background:linear-gradient(90deg, #0284C7 0%, #4F46E5 35%, #10B981 70%, #F59E0B 100%);">
              &nbsp;
            </td>
          </tr>

          <!-- Header & Branding (Light Mode matching Header.tsx) -->
          <tr>
            <td align="center" style="padding:32px 24px 18px 24px;text-align:center;background:#FAFCFE;border-bottom:1px solid #F1F5F9;">
              <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:0 auto;">
                <tr>
                  <td align="center">
                    <!-- Crisp Logo Badge Frame matching React Header.tsx -->
                    <div style="width:52px;height:52px;border-radius:16px;background:#F0F9FF;border:1px solid #BAE6FD;box-shadow:0 2px 8px rgba(2,132,199,0.08);margin:0 auto;padding:4px;box-sizing:border-box;">
                      <img src="{LOGO_URL}" width="42" height="42" alt="IBO-TS Logo" style="display:block;border-radius:12px;margin:0 auto;">
                    </div>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:12px;">
                    <span style="font-size:22px;font-weight:900;letter-spacing:-0.5px;color:#0F172A;font-family:'Inter', sans-serif;">IBO-TS</span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:3px;">
                    <span style="font-size:10px;font-weight:800;letter-spacing:1.5px;color:#0284C7;text-transform:uppercase;font-family:{MONO_FONT};">
                      QUANTITATIVE TRADING INTELLIGENCE
                    </span>
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:14px;">
                    <!-- Badge Pill matching React badge pills -->
                    <span style="display:inline-block;padding:4px 14px;border-radius:999px;font-size:12px;font-weight:800;letter-spacing:0.2px;{badge_color}">
                      <span style="display:inline-block;margin-right:4px;margin-left:4px;font-size:8px;vertical-align:middle;">●</span>
                      {badge_text}
                    </span>
                  </td>
                </tr>
              </table>
            </td>
          </tr>

          <!-- Hero Headline & Core Body Content -->
          <tr>
            <td class="fluid-padding" style="padding:24px 34px 28px 34px;color:#334155;font-size:14px;line-height:1.85;direction:{cfg['dir']};text-align:{align_text};">
              <h1 class="hero-title" style="margin:0 0 16px 0;font-size:20px;font-weight:900;color:#0F172A;text-align:center;line-height:1.45;letter-spacing:-0.2px;">
                {headline}
              </h1>
              {content_html}
              {btn_html}
            </td>
          </tr>

          <!-- Security Notice Strip -->
          <tr>
            <td style="padding:14px 34px;background:#F8FAFC;border-top:1px solid #E2E8F0;border-bottom:1px solid #E2E8F0;font-size:12px;color:#64748B;line-height:1.75;direction:{cfg['dir']};text-align:center;">
              {footer_security}
            </td>
          </tr>

          <!-- Institutional Footer matching Footer.tsx -->
          <tr>
            <td style="padding:26px 34px 28px 34px;background:#FAFCFE;color:#64748B;font-size:11px;line-height:2.0;direction:{cfg['dir']};text-align:center;">
              <div style="margin-bottom:10px;">
                {footer_links}
              </div>
              <div style="margin-bottom:10px;">
                {footer_domains}
              </div>
              <div style="margin-bottom:6px;color:#64748B;">
                {support_label} <a href="mailto:{cfg['support_email']}" style="color:#0F172A;text-decoration:none;font-weight:700;font-family:{MONO_FONT};">{cfg['support_email']}</a> &bull; {telegram_label} {telegram_support}
              </div>
              <div style="margin-top:8px;color:#94A3B8;font-size:10px;font-family:{MONO_FONT};">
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
def render_welcome_email(
    user_name: str, email: str, domain: str = "ibo-ts.ir"
) -> Tuple[str, str, str]:
    """Render welcome onboarding email for ibo-ts.ir (FA) or ibo-ts.com (EN)."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("معامله‌گر گرامی" if is_rtl else "Valued Trader")
    )
    safe_email = html.escape(email)

    if is_rtl:
        subject = "به اکوسیستم معاملات الگوریتمی IBO-TS خوش آمدید"
        preheader = f"{safe_name} عزیز، ثبت‌نام و فعال‌سازی حساب شما در پلتفرم معاملات هوشمند IBO-TS با موفقیت انجام شد."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          ثبت‌نام شما در پلتفرم معاملات کمی و ربات‌های اتوتریدر هوشمند <strong>IBO-TS</strong> با موفقیت نهایی گردید. از این پس به موتور تحلیل بازار، سیگنال‌های بلادرنگ و کارنامه تاییدشده دسترسی دارید.
        </p>

        <!-- Feature Grid Cards in Light Theme -->
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:18px 0;">
          <tr>
            <td class="grid-stack-col" width="48%" style="padding:14px;background:#F0F9FF;border:1px solid #BAE6FD;border-radius:14px;vertical-align:top;">
              <div style="color:#0284C7;font-size:13px;font-weight:900;margin-bottom:4px;">
                ⚡ ۱. سیگنال‌های تاییدشده زنده
              </div>
              <div style="color:#475569;font-size:12px;line-height:1.6;">
                پایش لحظه‌ای ۱۸ صرافی معتبر جهانی و ایرانی با محاسبه خودکار نقاط ورود، حد سود و حد ضرر پویا.
              </div>
            </td>
            <td width="4%" style="font-size:0;">&nbsp;</td>
            <td class="grid-stack-col" width="48%" style="padding:14px;background:#ECFDF5;border:1px solid #A7F3D0;border-radius:14px;vertical-align:top;">
              <div style="color:#059669;font-size:13px;font-weight:900;margin-bottom:4px;">
                📈 ۲. کارنامه عملکرد و شارپ ۱۲.۸۲
              </div>
              <div style="color:#475569;font-size:12px;line-height:1.6;">
                آمار مستند بیش از ۳۸,۰۰۰ معامله بسته با بازدهی سود تجمعی و شفافیت کامل معاملاتی.
              </div>
            </td>
          </tr>
        </table>

        <!-- Account Info Box -->
        <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:12px 16px;margin:16px 0;font-size:13px;color:#64748B;">
          ایمیل تاییدشده حساب کاربری: <span style="color:#0284C7;font-family:{MONO_FONT};font-weight:800;direction:ltr;unicode-bidi:embed;display:inline-block;">{safe_email}</span>
        </div>
        """
        btn = {
            "label": "ورود به میز معاملات",
            "url": f"{cfg['base_url']}/#dashboard",
            "bg": "#0284C7",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="شروع معاملات هدفمند با IBO-TS",
            badge_text="حساب کاربری فعال شد",
            badge_color="background:#ECFDF5;color:#059669;border:1px solid #A7F3D0;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"به اکوسیستم معاملاتی IBO-TS خوش آمدید.\n"
            f"حساب شما با ایمیل {email} فعال شد.\n"
            f"ورود به داشبورد: {cfg['base_url']}/#dashboard"
        )
    else:
        subject = "Welcome to IBO-TS Quantitative Trading Platform"
        preheader = f"Welcome {safe_name}, your account on the IBO-TS Algorithmic Platform is now active."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          Your registration on the <strong>IBO-TS</strong> Algorithmic Trading Intelligence platform is complete. You now have full access to our quantitative signal engine, automated execution, and verified track records.
        </p>

        <!-- Feature Grid Cards in Light Theme -->
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:18px 0;">
          <tr>
            <td class="grid-stack-col" width="48%" style="padding:14px;background:#F0F9FF;border:1px solid #BAE6FD;border-radius:14px;vertical-align:top;">
              <div style="color:#0284C7;font-size:13px;font-weight:900;margin-bottom:4px;">
                ⚡ 1. Real-Time Vetted Signals
              </div>
              <div style="color:#475569;font-size:12px;line-height:1.6;">
                Continuous low-latency monitoring across 18 major exchanges with automated TP/SL targets.
              </div>
            </td>
            <td width="4%" style="font-size:0;">&nbsp;</td>
            <td class="grid-stack-col" width="48%" style="padding:14px;background:#ECFDF5;border:1px solid #A7F3D0;border-radius:14px;vertical-align:top;">
              <div style="color:#059669;font-size:13px;font-weight:900;margin-bottom:4px;">
                📈 2. 12.82 Sharpe Ratio Audit
              </div>
              <div style="color:#475569;font-size:12px;line-height:1.6;">
                Over 38,000 documented closed trades with proven algorithmic edge and verified alpha.
              </div>
            </td>
          </tr>
        </table>

        <!-- Account Info Box -->
        <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:12px 16px;margin:16px 0;font-size:13px;color:#64748B;">
          Registered Account Email: <span style="color:#0284C7;font-family:{MONO_FONT};font-weight:800;">{safe_email}</span>
        </div>
        """
        btn = {
            "label": "Open Trading Dashboard",
            "url": f"{cfg['base_url']}/#dashboard",
            "bg": "#0284C7",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="Welcome to Quantitative Trading",
            badge_text="Account Activated",
            badge_color="background:#ECFDF5;color:#059669;border:1px solid #A7F3D0;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Welcome to IBO-TS Quantitative Trading Platform.\n"
            f"Your account is active for {email}.\n"
            f"Dashboard: {cfg['base_url']}/#dashboard"
        )

    return subject, plain, full_html


# ==============================================================================
# 2. 6-Digit VIP OTP Verification Email (Multi-Domain)
# ==============================================================================
def render_otp_email(
    user_name: str,
    code: str,
    purpose: str = "signup",
    domain: str = "ibo-ts.ir",
) -> Tuple[str, str, str]:
    """Render dedicated OTP verification email matching React AuthModal OTP mode."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "Valued User")
    )
    safe_code = html.escape(code.strip())

    if is_rtl:
        purpose_map = {
            "signup": (
                "تایید ثبت‌نام در سامانه IBO-TS",
                "کد احراز هویت ثبت‌نام",
                "تکمیل فرایند ثبت‌نام و فعال‌سازی حساب کاربری",
            ),
            "forgot_password": (
                "بازیابی گذرواژه حساب IBO-TS",
                "کد امنیتی بازیابی رمز عبور",
                "تعیین گذرواژه جدید و بازیابی دسترسی به سامانه",
            ),
            "edit_password": (
                "تغییر گذرواژه حساب IBO-TS",
                "کد تایید تغییر رمز عبور",
                "تایید تغییر گذرواژه امنیتی حساب کاربری",
            ),
        }
        title_subj, badge_lbl, purpose_desc = purpose_map.get(
            purpose, purpose_map["signup"]
        )
        preheader = f"کد تایید امنیتی شما: {safe_code} — دارای اعتبار ۱۵ دقیقه‌ای جهت {purpose_desc}."

        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          درخواست معتبر جهت <strong>{purpose_desc}</strong> در سامانه ثبت گردید. لطفاً کد امنیتی یک‌بار مصرف زیر را در فرم مربوطه وارد نمایید:
        </p>

        <!-- Light Theme OTP Display matching AuthModal.tsx -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:380px;">
          <tr>
            <td align="center" style="background:#F0F9FF;border:2px dashed #0284C7;border-radius:16px;padding:22px 16px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:1.5px;color:#0284C7;text-transform:uppercase;font-family:{MONO_FONT};margin-bottom:8px;">
                SECURITY AUTHENTICATION CODE
              </div>
              <div class="otp-digits" style="font-family:{MONO_FONT};font-size:40px;font-weight:900;letter-spacing:12px;color:#0284C7;text-indent:12px;direction:ltr;unicode-bidi:embed;">
                {safe_code}
              </div>
              <div style="margin-top:12px;">
                <span style="display:inline-block;padding:4px 14px;border-radius:999px;font-size:11px;font-weight:700;color:#64748B;background:#FFFFFF;border:1px solid #CBD5E1;">
                  ⏳ مدت اعتبار: ۱۵ دقیقه
                </span>
              </div>
            </td>
          </tr>
        </table>

        <!-- Security Warning Box in Light Mode -->
        <div style="margin-top:18px;padding:12px 16px;background:#FEF2F2;border:1px solid #FECACA;border-radius:12px;color:#991B1B;font-size:12px;line-height:1.7;">
          <strong>هشدار ایمنی:</strong> این کد کاملاً محرمانه است. کارشناسان و ربات‌های پشتیبانی IBO-TS تحت هیچ شرایطی این کد را از شما درخواست نخواهند کرد.
        </div>
        """
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=badge_lbl,
            badge_text="احراز هویت دومرحله‌ای",
            badge_color="background:#F0F9FF;color:#0284C7;border:1px solid #BAE6FD;",
            content_html=content,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"کد تایید ۶ رقمی شما: {safe_code}\n"
            f"مدت اعتبار: ۱۵ دقیقه\n"
            f"سامانه هوشمند IBO-TS"
        )
    else:
        purpose_map = {
            "signup": (
                "Verify your IBO-TS Registration",
                "Authentication Code",
                "completing your account registration",
            ),
            "forgot_password": (
                "Reset your IBO-TS Password",
                "Password Reset Code",
                "resetting your account password",
            ),
            "edit_password": (
                "Change your IBO-TS Password",
                "Security Code",
                "authorizing your password change",
            ),
        }
        title_subj, badge_lbl, purpose_desc = purpose_map.get(
            purpose, purpose_map["signup"]
        )
        preheader = f"Your verification code: {safe_code} — Valid for 15 minutes for {purpose_desc}."

        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          A request for <strong>{purpose_desc}</strong> has been received. Please enter the following 6-digit verification code to complete the operation:
        </p>

        <!-- Light Theme OTP Display matching AuthModal.tsx -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:380px;">
          <tr>
            <td align="center" style="background:#F0F9FF;border:2px dashed #0284C7;border-radius:16px;padding:22px 16px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:1.5px;color:#0284C7;text-transform:uppercase;font-family:{MONO_FONT};margin-bottom:8px;">
                SECURITY AUTHENTICATION CODE
              </div>
              <div class="otp-digits" style="font-family:{MONO_FONT};font-size:40px;font-weight:900;letter-spacing:12px;color:#0284C7;text-indent:12px;direction:ltr;unicode-bidi:embed;">
                {safe_code}
              </div>
              <div style="margin-top:12px;">
                <span style="display:inline-block;padding:4px 14px;border-radius:999px;font-size:11px;font-weight:700;color:#64748B;background:#FFFFFF;border:1px solid #CBD5E1;">
                  ⏳ Valid for: 15 minutes
                </span>
              </div>
            </td>
          </tr>
        </table>

        <!-- Security Warning Box in Light Mode -->
        <div style="margin-top:18px;padding:12px 16px;background:#FEF2F2;border:1px solid #FECACA;border-radius:12px;color:#991B1B;font-size:12px;line-height:1.7;">
          <strong>Security Notice:</strong> This code is strictly confidential. IBO-TS engineers and support staff will never ask for this code.
        </div>
        """
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=badge_lbl,
            badge_text="Two-Factor Security",
            badge_color="background:#F0F9FF;color:#0284C7;border:1px solid #BAE6FD;",
            content_html=content,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Your verification code: {safe_code}\n"
            f"Expires in: 15 minutes\n"
            f"IBO-TS Platform"
        )

    return title_subj, plain, full_html


# ==============================================================================
# 3. Successful Subscription / Bot Addon Purchase Invoice Email (Multi-Domain)
# ==============================================================================
def render_purchase_success_email(
    user_name: str,
    plan_title: str,
    has_bot_addon: bool,
    amount_paid: str,
    expires_at_jalali: str,
    order_id: str,
    domain: str = "ibo-ts.ir",
) -> Tuple[str, str, str]:
    """Render verified purchase confirmation invoice matching PricingView.tsx."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "VIP Member")
    )
    safe_plan = html.escape(plan_title)
    safe_amount = html.escape(amount_paid)
    safe_order_id = html.escape(order_id)
    safe_expires = html.escape(expires_at_jalali)

    bot_status_badge = (
        '<span style="color:#059669;font-weight:800;">✓ فعال شد (اتوتریدر هوشمند ۱۸ صرافی)</span>'
        if has_bot_addon
        else '<span style="color:#64748B;">شامل سیگنال‌های زنده</span>'
    ) if is_rtl else (
        '<span style="color:#059669;font-weight:800;">✓ Active (18 Exchanges Auto-Trader)</span>'
        if has_bot_addon
        else '<span style="color:#64748B;">Live Signals Included</span>'
    )

    if is_rtl:
        subject = f"پرداخت موفق و فعال‌سازی اشتراک {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، سفارش #{safe_order_id} با موفقیت تایید و دسترسی شما فعال گردید."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          تراکنش شما با موفقیت پردازش شد و اشتراک <strong>{safe_plan}</strong> برای حساب کاربری شما فعال گردید. صورت‌حساب رسمی تراکنش به شرح زیر است:
        </p>

        <!-- Invoice Card matching PricingView.tsx -->
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:18px 0;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;overflow:hidden;box-shadow:0 2px 8px rgba(15,23,42,0.03);">
          <tr>
            <td style="padding:12px 18px;border-bottom:1px solid #E2E8F0;background:#F8FAFC;color:#0F172A;font-weight:800;font-size:13px;" colspan="2">
              🧾 مشخصات صورت‌حساب رسمی تراکنش
            </td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;width:35%;">پلن خریداری‌شده:</td>
            <td style="padding:12px 18px;color:#0F172A;border-bottom:1px solid #F1F5F9;font-weight:800;font-size:14px;">{safe_plan}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">مبلغ پرداختی:</td>
            <td style="padding:12px 18px;color:#059669;border-bottom:1px solid #F1F5F9;font-weight:800;font-size:15px;font-family:{MONO_FONT};direction:ltr;unicode-bidi:embed;display:inline-block;">{safe_amount}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">شناسه رهگیری سفارش:</td>
            <td style="padding:12px 18px;color:#0284C7;border-bottom:1px solid #F1F5F9;font-family:{MONO_FONT};font-size:13px;direction:ltr;unicode-bidi:embed;display:inline-block;">#{safe_order_id}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">تاریخ پایان اعتبار:</td>
            <td style="padding:12px 18px;color:#0F172A;border-bottom:1px solid #F1F5F9;font-weight:700;font-size:13px;">{safe_expires}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;font-size:13px;">وضعیت ربات اتوتریدر:</td>
            <td style="padding:12px 18px;font-size:13px;">{bot_status_badge}</td>
          </tr>
        </table>
        """
        btn = {
            "label": "ورود به میز معاملات و اتصال صرافی",
            "url": f"{cfg['base_url']}/#dashboard",
            "bg": "#0284C7",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="اشتراک شما با موفقیت فعال شد",
            badge_text="سفارش پرداخت‌شده و معتبر",
            badge_color="background:#ECFDF5;color:#059669;border:1px solid #A7F3D0;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"سفارش #{order_id} برای {plan_title} با موفقیت تایید شد.\n"
            f"مبلغ: {amount_paid}\n"
            f"اعتبار تا: {expires_at_jalali}\n"
            f"داشبورد: {cfg['base_url']}/#dashboard"
        )
    else:
        subject = f"Order Confirmed: {safe_plan} Activated | IBO-TS"
        preheader = f"Hello {safe_name}, your order #{safe_order_id} has been verified and activated."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          Your payment was processed successfully and your access to <strong>{safe_plan}</strong> has been activated. Here are the official invoice details:
        </p>

        <!-- Invoice Card matching PricingView.tsx -->
        <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:18px 0;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:14px;overflow:hidden;box-shadow:0 2px 8px rgba(15,23,42,0.03);">
          <tr>
            <td style="padding:12px 18px;border-bottom:1px solid #E2E8F0;background:#F8FAFC;color:#0F172A;font-weight:800;font-size:13px;" colspan="2">
              🧾 Official Transaction Receipt
            </td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;width:35%;">Plan Tier:</td>
            <td style="padding:12px 18px;color:#0F172A;border-bottom:1px solid #F1F5F9;font-weight:800;font-size:14px;">{safe_plan}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">Amount Paid:</td>
            <td style="padding:12px 18px;color:#059669;border-bottom:1px solid #F1F5F9;font-weight:800;font-size:15px;font-family:{MONO_FONT};">{safe_amount}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">Order Tracking ID:</td>
            <td style="padding:12px 18px;color:#0284C7;border-bottom:1px solid #F1F5F9;font-family:{MONO_FONT};font-size:13px;">#{safe_order_id}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;border-bottom:1px solid #F1F5F9;font-size:13px;">Expiry Date:</td>
            <td style="padding:12px 18px;color:#0F172A;border-bottom:1px solid #F1F5F9;font-weight:700;font-size:13px;">{safe_expires}</td>
          </tr>
          <tr>
            <td style="padding:12px 18px;color:#64748B;font-size:13px;">Auto-Trader Bot:</td>
            <td style="padding:12px 18px;font-size:13px;">{bot_status_badge}</td>
          </tr>
        </table>
        """
        btn = {
            "label": "Open Trading Desk & Connect Exchanges",
            "url": f"{cfg['base_url']}/#dashboard",
            "bg": "#0284C7",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="Subscription Successfully Activated",
            badge_text="Order Verified & Paid",
            badge_color="background:#ECFDF5;color:#059669;border:1px solid #A7F3D0;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Your order #{order_id} for {plan_title} has been confirmed.\n"
            f"Amount: {amount_paid}\n"
            f"Expires: {expires_at_jalali}\n"
            f"Dashboard: {cfg['base_url']}/#dashboard"
        )

    return subject, plain, full_html


# ==============================================================================
# 4. Failed Payment Alert & Recovery Email (Multi-Domain)
# ==============================================================================
def render_payment_failed_email(
    user_name: str,
    plan_title: str,
    error_reason: str,
    retry_url: str,
    domain: str = "ibo-ts.ir",
) -> Tuple[str, str, str]:
    """Render payment incomplete / failure alert."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "Valued Trader")
    )
    safe_plan = html.escape(plan_title)
    safe_reason = html.escape(error_reason)

    if is_rtl:
        subject = f"عدم موفقیت در ثبت تراکنش برای {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، پردازش تراکنش اشتراک {safe_plan} با خطا مواجه شد."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          پرداخت مربوط به سفارش اشتراک <strong>{safe_plan}</strong> در درگاه پردازش با خطا مواجه شد و وجهی از حساب شما کسر نگردیده است (یا در صورت کسر، طی ۷۲ ساعت از سوی شبکه بانکی بازگشت خواهد خورد).
        </p>

        <!-- Error Card in Light Theme -->
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:14px;padding:16px;margin:18px 0;">
          <div style="color:#DC2626;font-weight:800;font-size:13px;margin-bottom:6px;">
            ⚠️ علت عدم تایید تراکنش:
          </div>
          <div style="color:#991B1B;font-size:13px;line-height:1.7;">
            {safe_reason}
          </div>
        </div>
        """
        btn = {
            "label": "تلاش مجدد و نهایی‌سازی پرداخت",
            "url": retry_url or f"{cfg['base_url']}/#pricing",
            "bg": "#DC2626",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="عدم موفقیت در تکمیل تراکنش",
            badge_text="نیاز به اقدام",
            badge_color="background:#FEF2F2;color:#DC2626;border:1px solid #FECACA;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"پرداخت اشتراک {plan_title} ناموفق بود.\n"
            f"علت: {error_reason}\n"
            f"تلاش مجدد: {retry_url or cfg['base_url'] + '/#pricing'}"
        )
    else:
        subject = f"Payment Incomplete for {safe_plan} | IBO-TS"
        preheader = f"Hello {safe_name}, the transaction for your {safe_plan} subscription could not be completed."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          We were unable to process the payment for your <strong>{safe_plan}</strong> order. If funds were debited by your financial provider, they will be automatically reversed.
        </p>

        <!-- Error Card in Light Theme -->
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:14px;padding:16px;margin:18px 0;">
          <div style="color:#DC2626;font-weight:800;font-size:13px;margin-bottom:6px;">
            ⚠️ Processing Issue:
          </div>
          <div style="color:#991B1B;font-size:13px;line-height:1.7;">
            {safe_reason}
          </div>
        </div>
        """
        btn = {
            "label": "Retry Payment Now",
            "url": retry_url or f"{cfg['base_url']}/#pricing",
            "bg": "#DC2626",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="Payment Processing Unsuccessful",
            badge_text="Action Required",
            badge_color="background:#FEF2F2;color:#DC2626;border:1px solid #FECACA;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Payment for {plan_title} failed.\n"
            f"Reason: {error_reason}\n"
            f"Retry: {retry_url or cfg['base_url'] + '/#pricing'}"
        )

    return subject, plain, full_html


# ==============================================================================
# 5. Subscription Expiration Warning Email (Multi-Domain)
# ==============================================================================
def render_expiration_warning_email(
    user_name: str,
    plan_title: str,
    days_left: int,
    expires_at_jalali: str,
    renew_url: str,
    domain: str = "ibo-ts.ir",
) -> Tuple[str, str, str]:
    """Render countdown subscription expiration alert (5, 4, 3, 2, 1 days)."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("معامله‌گر گرامی" if is_rtl else "Valued Member")
    )
    safe_plan = html.escape(plan_title)
    safe_expires = html.escape(expires_at_jalali)

    if is_rtl:
        day_word = "روز"
        subject = f"هشدار پایان اشتراک: فقط {days_left} {day_word} تا اتمام {safe_plan} | IBO-TS"
        preheader = f"{safe_name} عزیز، دسترسی شما به سیگنال‌ها و اتوتریدر {safe_plan} تا {days_left} {day_word} دیگر منقضی می‌گردد."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          به اطلاع می‌رساند اعتبار پلن معاملاتی <strong>{safe_plan}</strong> شما در تاریخ <strong>{safe_expires}</strong> به پایان می‌رسد. جهت جلوگیری از قطع سیگنال‌های زنده و توقف سفارش‌های اتوتریدر، نسبت به تمدید دوره اقدام نمایید.
        </p>

        <!-- Countdown Amber Card matching React pricing discount badges -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:380px;">
          <tr>
            <td align="center" style="background:#FFFBEB;border:1.5px solid #FCD34D;border-radius:16px;padding:22px 16px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:1.5px;color:#D97706;text-transform:uppercase;font-family:{MONO_FONT};margin-bottom:6px;">
                TIME REMAINING UNTIL EXPIRATION
              </div>
              <div style="font-family:{MONO_FONT};font-size:42px;font-weight:900;color:#D97706;">
                {days_left}
              </div>
              <div style="font-size:13px;font-weight:800;color:#92400E;margin-top:2px;">
                {day_word} دیگر تا پایان اعتبار
              </div>
            </td>
          </tr>
        </table>
        """
        btn = {
            "label": f"تمدید آنی اشتراک ({days_left} روز باقی‌مانده)",
            "url": renew_url or f"{cfg['base_url']}/#pricing",
            "bg": "#D97706",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=f"تنها {days_left} روز تا پایان اشتراک",
            badge_text=f"انقضا در {days_left} روز",
            badge_color="background:#FFFBEB;color:#D97706;border:1px solid #FCD34D;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"اشتراک {plan_title} شما تا {days_left} روز دیگر ({expires_at_jalali}) منقضی خواهد شد.\n"
            f"تمدید: {renew_url or cfg['base_url'] + '/#pricing'}"
        )
    else:
        subject = f"Subscription Notice: {days_left} Days Remaining for {safe_plan} | IBO-TS"
        preheader = f"Hello {safe_name}, your {safe_plan} access will expire in {days_left} days."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          This is a notification that your <strong>{safe_plan}</strong> subscription will end on <strong>{safe_expires}</strong>. Renew your plan today to maintain uninterrupted access to institutional signals and auto-trader execution.
        </p>

        <!-- Countdown Amber Card matching React pricing discount badges -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="margin:20px auto;max-width:380px;">
          <tr>
            <td align="center" style="background:#FFFBEB;border:1.5px solid #FCD34D;border-radius:16px;padding:22px 16px;">
              <div style="font-size:11px;font-weight:800;letter-spacing:1.5px;color:#D97706;text-transform:uppercase;font-family:{MONO_FONT};margin-bottom:6px;">
                TIME REMAINING UNTIL EXPIRATION
              </div>
              <div style="font-family:{MONO_FONT};font-size:42px;font-weight:900;color:#D97706;">
                {days_left}
              </div>
              <div style="font-size:13px;font-weight:800;color:#92400E;margin-top:2px;">
                Days Remaining
              </div>
            </td>
          </tr>
        </table>
        """
        btn = {
            "label": f"Renew Subscription ({days_left} Days Left)",
            "url": renew_url or f"{cfg['base_url']}/#pricing",
            "bg": "#D97706",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline=f"{days_left} Days Remaining on Your Plan",
            badge_text=f"Expiring in {days_left} Days",
            badge_color="background:#FFFBEB;color:#D97706;border:1px solid #FCD34D;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Your {plan_title} subscription expires in {days_left} days ({expires_at_jalali}).\n"
            f"Renew: {renew_url or cfg['base_url'] + '/#pricing'}"
        )

    return subject, plain, full_html


# ==============================================================================
# 6. Password Changed Security Alert Email (Multi-Domain)
# ==============================================================================
def render_password_changed_security_email(
    user_name: str,
    domain: str = "ibo-ts.ir",
    when: str = "",
) -> Tuple[str, str, str]:
    """Render instant security notification when account password was updated."""
    cfg = _resolve_domain_config(domain)
    is_rtl = cfg["dir"] == "rtl"
    safe_name = html.escape(
        user_name.strip() if user_name else ("کاربر گرامی" if is_rtl else "Valued User")
    )
    safe_when = html.escape(when or ("به‌تازگی" if is_rtl else "Recently"))

    if is_rtl:
        subject = "هشدار امنیتی: گذرواژه حساب IBO-TS شما تغییر یافت"
        preheader = f"{safe_name} عزیز، گذرواژه حساب شما در {safe_when} با موفقیت به‌روزرسانی گردید."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>سلام {safe_name} عزیز،</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          گذرواژه حساب کاربری شما در تاریخ و زمان <strong>{safe_when}</strong> با موفقیت به‌روزرسانی شد. اگر این عملیات توسط شخص شما صورت گرفته است، نیاز به اقدام دیگری نیست.
        </p>

        <!-- Red Alert Card in Light Theme -->
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:14px;padding:16px;margin:18px 0;">
          <div style="color:#DC2626;font-weight:800;font-size:13px;margin-bottom:6px;">
            🚨 آیا این تغییر توسط شما انجام نشده است؟
          </div>
          <div style="color:#991B1B;font-size:13px;line-height:1.7;">
            اگر شخصاً اقدام به تغییر رمز عبور نکرده‌اید، حساب شما ممکن است به خطر افتاده باشد. فوراً از طریق دکمه زیر نسبت به بازیابی گذرواژه اقدام نموده و کلیدهای API صرافی خود را لغو کنید.
          </div>
        </div>
        """
        btn = {
            "label": "بازیابی فوری گذرواژه و گزارش امنیتی",
            "url": f"{cfg['base_url']}/#reset-password",
            "bg": "#DC2626",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="هشدار امنیتی: تغییر رمز عبور",
            badge_text="عملیات امنیتی حساب",
            badge_color="background:#FEF2F2;color:#DC2626;border:1px solid #FECACA;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.ir",
        )
        plain = (
            f"سلام {safe_name} عزیز،\n"
            f"رمز عبور شما در {safe_when} تغییر یافت.\n"
            f"اگر این کار توسط شما نبوده، سریعاً رمز خود را بازنشانی کنید:\n"
            f"{cfg['base_url']}/#reset-password"
        )
    else:
        subject = "Security Alert: Your IBO-TS Password Was Changed"
        preheader = f"Hello {safe_name}, your account password was changed at {safe_when}."
        content = f"""
        <p style="font-size:15px;margin-bottom:12px;color:#0F172A;">
          <strong>Hello {safe_name},</strong>
        </p>
        <p style="margin-bottom:16px;color:#475569;">
          The password for your IBO-TS account was successfully updated at <strong>{safe_when}</strong>. If you made this change, no further action is required.
        </p>

        <!-- Red Alert Card in Light Theme -->
        <div style="background:#FEF2F2;border:1px solid #FECACA;border-radius:14px;padding:16px;margin:18px 0;">
          <div style="color:#DC2626;font-weight:800;font-size:13px;margin-bottom:6px;">
            🚨 Didn't authorize this change?
          </div>
          <div style="color:#991B1B;font-size:13px;line-height:1.7;">
            If you did not perform this update, your credentials may be compromised. Please reset your password immediately and revoke all exchange API credentials.
          </div>
        </div>
        """
        btn = {
            "label": "Reset Password & Secure Account",
            "url": f"{cfg['base_url']}/#reset-password",
            "bg": "#DC2626",
        }
        full_html = _build_base_email_shell(
            preheader=preheader,
            headline="Security Alert: Password Changed",
            badge_text="Account Security Action",
            badge_color="background:#FEF2F2;color:#DC2626;border:1px solid #FECACA;",
            content_html=content,
            call_to_action_btn=btn,
            domain="ibo-ts.com",
        )
        plain = (
            f"Hello {safe_name},\n"
            f"Your password was changed at {safe_when}.\n"
            f"If not you, reset immediately:\n"
            f"{cfg['base_url']}/#reset-password"
        )

    return subject, plain, full_html
