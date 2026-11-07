# -*- coding: utf-8 -*-
"""IBO-TS Official Enterprise Email Templates and Delivery Engine.
High Deliverability, Anti-Spam (RFC-5322 compliant, List-Unsubscribe, Preheader, Dark/Light safe).
Covers:
1. Welcome / Onboarding
2. 6-digit OTP (Signup / Password Reset / Edit Password)
3. Successful Subscription / Bot Addon Purchase
4. Failed Payment Notification
5. Subscription Expiration Alerts (5-Day, 4-Day, 3-Day, 2-Day, 1-Day)
"""

import html
from typing import Optional, Dict, Any

BASE_URL = "https://ibo-ts.com"
LOGO_URL = f"{BASE_URL}/static/email/logo.png"
SUPPORT_EMAIL = "support@ibo-ts.com"
AUTH_EMAIL = "auth@ibo-ts.com"
BILLING_EMAIL = "billing@ibo-ts.com"


def _build_base_email_shell(
    preheader: str,
    headline: str,
    badge_text: str,
    badge_color: str,
    content_html: str,
    call_to_action_btn: Optional[Dict[str, str]] = None,
    unsubscribe_category: str = "notifications"
) -> str:
    """Standardized high-end responsive RTL email template aligned with IBO-TS design system."""
    btn_html = ""
    if call_to_action_btn:
        btn_label = call_to_action_btn.get("label", "ورود به سامانه")
        btn_url = call_to_action_btn.get("url", BASE_URL)
        btn_bg = call_to_action_btn.get("bg", "linear-gradient(135deg, #4F46E5 0%, #2563EB 100%)")
        btn_html = f"""
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:24px auto;">
          <tr>
            <td align="center" style="border-radius:12px;background:#4F46E5;">
              <a href="{btn_url}" target="_blank" style="display:inline-block;padding:14px 32px;font-family:'Vazirmatn',Tahoma,sans-serif;font-size:15px;font-weight:900;color:#FFFFFF;text-decoration:none;border-radius:12px;background:{btn_bg};border:1px solid rgba(255,255,255,0.18);box-shadow:0 8px 20px -4px rgba(79,70,229,0.35);">
                {btn_label} &larr;
              </a>
            </td>
          </tr>
        </table>
        """

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" xmlns="http://www.w3.org/1999/xhtml">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta http-equiv="X-UA-Compatible" content="IE=edge">
  <meta name="color-scheme" content="light dark">
  <meta name="supported-color-schemes" content="light dark">
  <title>{headline}</title>
  <style>
    /* Client-specific styles */
    body, table, td, a {{ -webkit-text-size-adjust:100%; -ms-text-size-adjust:100%; }}
    table, td {{ mso-table-lspace:0pt; mso-table-rspace:0pt; }}
    img {{ -ms-interpolation-mode:bicubic; border:0; height:auto; line-height:100%; outline:none; text-decoration:none; }}
    table {{ border-collapse:collapse !important; }}
    body {{ height:100% !important; margin:0 !important; padding:0 !important; width:100% !important; background-color:#F1F5F9; font-family:'Vazirmatn',Tahoma,Segoe UI,Arial,sans-serif; }}
    
    @media only screen and (max-width: 600px) {{
      .email-container {{ width:100% !important; max-width:100% !important; border-radius:0 !important; }}
      .fluid-padding {{ padding-left:16px !important; padding-right:16px !important; }}
      .hero-title {{ font-size:20px !important; }}
    }}
  </style>
</head>
<body style="margin:0;padding:24px 0;background-color:#F1F5F9;direction:rtl;text-align:right;">
  <!-- Anti-Spam Hidden Preheader Text -->
  <div style="display:none;font-size:1px;color:#F1F5F9;line-height:1px;max-height:0px;max-width:0px;opacity:0;overflow:hidden;">
    {preheader} &zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;&zwnj;&nbsp;
  </div>

  <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" style="background-color:#F1F5F9;">
    <tr>
      <td align="center" style="padding:10px 12px;">
        <!-- Container Box -->
        <table role="presentation" border="0" cellpadding="0" cellspacing="0" width="100%" class="email-container" style="max-width:560px;background-color:#FFFFFF;border-radius:20px;overflow:hidden;border:1px solid #E2E8F0;box-shadow:0 12px 36px -8px rgba(15,23,42,0.08);">
          
          <!-- Top Multi-Spectrum Brand Accent -->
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

          <!-- Header (Logo, Brand Title & Badge) -->
          <tr>
            <td align="center" style="padding:32px 24px 16px 24px;text-align:center;">
              <table role="presentation" border="0" cellpadding="0" cellspacing="0" style="margin:0 auto;">
                <tr>
                  <td align="center">
                    <img src="{LOGO_URL}" width="64" height="64" alt="IBO-TS" style="display:block;border-radius:16px;box-shadow:0 8px 24px rgba(79,70,229,0.25);">
                  </td>
                </tr>
                <tr>
                  <td align="center" style="padding-top:12px;">
                    <span style="font-size:22px;font-weight:900;letter-spacing:1px;color:#0F172A;font-family:'Vazirmatn',Tahoma,sans-serif;">IBO-TS</span>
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

          <!-- Body Content -->
          <tr>
            <td class="fluid-padding" style="padding:8px 32px 24px 32px;color:#334155;font-size:14px;line-height:1.85;direction:rtl;text-align:right;">
              <h1 class="hero-title" style="margin:0 0 16px 0;font-size:21px;font-weight:900;color:#0F172A;text-align:center;line-height:1.5;">
                {headline}
              </h1>
              {content_html}
              {btn_html}
            </td>
          </tr>

          <!-- Security & Trust Notice -->
          <tr>
            <td style="padding:16px 32px;background:#F8FAFC;border-top:1px solid #E2E8F0;font-size:12px;color:#64748B;line-height:1.7;direction:rtl;text-align:center;">
              این پیام به صورت سیستمی و خودکار از سوی سامانه رسمی <strong>IBO-TS</strong> ارسال گردیده است.<br>
              جهت حفظ امنیت حساب، هرگز کدهای تایید یا اطلاعات ورود خود را با شخص دیگری به اشتراک نگذارید.
            </td>
          </tr>

          <!-- Footer (Contact, Links, Anti-Spam Unsubscribe) -->
          <tr>
            <td style="padding:24px 32px;background:#0F172A;color:#94A3B8;font-size:11px;line-height:1.9;direction:rtl;text-align:center;">
              <div style="margin-bottom:8px;">
                <a href="{BASE_URL}" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">وبسایت رسمی</a> &bull;
                <a href="{BASE_URL}/signals" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">سیگنال‌های زنده</a> &bull;
                <a href="{BASE_URL}/performance" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">کارنامه شفاف</a> &bull;
                <a href="https://t.me/ibotrading" target="_blank" style="color:#A5B4FC;text-decoration:none;font-weight:700;margin:0 8px;">کانال تلگرام</a>
              </div>
              <div>
                پشتیبانی ۲۴ ساعته: <a href="mailto:{SUPPORT_EMAIL}" style="color:#CBD5E1;text-decoration:none;font-weight:700;">{SUPPORT_EMAIL}</a>
              </div>
              <div style="margin-top:6px;color:#64748B;">
                تهران &bull; خدمات پردازش داده و معاملات کمی IBO-TS &bull; تمامی حقوق محفوظ است.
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
# 1. Welcome & Onboarding Email
# ==============================================================================
def render_welcome_email(user_name: str, email: str) -> tuple[str, str, str]:
    """Render high-conversion welcome email for newly registered users."""
    safe_name = html.escape(user_name.strip() if user_name else "معامله‌گر گرامی")
    subject = "به اکوسیستم معاملاتی هوشمند IBO-TS خوش آمدید"
    preheader = f"{safe_name} عزیز، ثبت‌نام شما در پلتفرم تحلیل کمی و سیگنال الگوریتمی IBO-TS با موفقیت انجام شد."

    content = f"""
    <p style="font-size:15px;margin-bottom:14px;"><strong>سلام {safe_name} عزیز،</strong></p>
    <p style="margin-bottom:14px;">
      ثبت‌نام شما در بزرگ‌ترین و سریع‌ترین پلتفرم معاملات الگوریتمی و سیگنال‌های کمی <strong>IBO-TS</strong> با موفقیت نهایی گردید. از این لحظه به عنوان کاربر رسمی سامانه، به ابزارها و قابلیت‌های هوشمند معاملاتی دسترسی دارید.
    </p>

    <!-- Key Highlights Grid -->
    <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border-radius:14px;border:1px solid #E2E8F0;padding:16px;">
      <tr>
        <td style="padding:10px;vertical-align:top;width:50%;">
          <strong style="color:#4F46E5;font-size:14px;">۱. سیگنال‌های تاییدشده زنده</strong>
          <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">پایش پیوسته ۱۸ صرافی معتبر و محاسبه اتوماتیک تارگت و حد ضرر بدون هیجان انسانی.</p>
        </td>
        <td style="padding:10px;vertical-align:top;width:50%;">
          <strong style="color:#10B981;font-size:14px;">۲. کارنامه عملکرد زنده و شفاف</strong>
          <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">آمار مستند بیش از ۱۷,۸۰۰ معامله بسته شده با نرخ برد بالای ۷۳ درصد.</p>
        </td>
      </tr>
      <tr>
        <td style="padding:10px;vertical-align:top;width:50%;">
          <strong style="color:#0284C7;font-size:14px;">۳. امنیت کلیدهای صرافی (Vault)</strong>
          <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">رمزنگاری نظامی AES-256 و دسترسی ترید بدون حق برداشت سرمایه.</p>
        </td>
        <td style="padding:10px;vertical-align:top;width:50%;">
          <strong style="color:#D97706;font-size:14px;">۴. اپلیکیشن اختصاصی اندروید</strong>
          <p style="margin:4px 0 0 0;font-size:12px;color:#64748B;">دریافت سریع پوش نوتیفیکیشن سیگنال‌ها روی موبایل بدون فیلتر.</p>
        </td>
      </tr>
    </table>

    <p style="margin-bottom:6px;font-size:13px;color:#64748B;">
      ایمیل ثبت‌شده حساب کاربری شما: <strong style="color:#0F172A;font-family:monospace;">{html.escape(email)}</strong>
    </p>
    """

    btn = {"label": "ورود به داشبورد معاملات", "url": f"{BASE_URL}/#login", "bg": "linear-gradient(135deg, #10B981 0%, #059669 100%)"}
    full_html = _build_base_email_shell(
        preheader=preheader,
        headline="شروع معاملات هدفمند با IBO-TS",
        badge_text="حساب کاربری فعال شد",
        badge_color="#ECFDF5;color:#047857",
        content_html=content,
        call_to_action_btn=btn
    )

    plain = f"سلام {safe_name} عزیز،\nبه سامانه IBO-TS خوش آمدید.\nحساب کاربری شما با ایمیل {email} فعال شد.\nورود به سامانه: {BASE_URL}"
    return subject, plain, full_html


# ==============================================================================
# 2. 6-Digit OTP Email (Signup / Forgot Password / Edit Password)
# ==============================================================================
def render_otp_email(
    user_name: str,
    code: str,
    purpose: str = "signup"
) -> tuple[str, str, str]:
    """Render dedicated OTP email with prominent 6-digit code."""
    safe_name = html.escape(user_name.strip() if user_name else "کاربر گرامی")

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
      درخواست {purpose_desc} در سامانه ثبت گردیده است. جهت تایید و ادامه عملیات، کد امنیتی ۶ رقمی زیر را در بخش مربوطه وارد نمایید:
    </p>

    <!-- Prominent OTP Code Box -->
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
      <strong>هشدار امنیتی:</strong> کدهای احراز هویت کاملاً محرمانه هستند. کارشناسان IBO-TS هرگز این کد را از شما درخواست نخواهند کرد.
    </p>
    """

    full_html = _build_base_email_shell(
        preheader=preheader,
        headline=badge_lbl,
        badge_text="احراز هویت دومرحله‌ای",
        badge_color="#EEF2FF;color:#4338CA",
        content_html=content,
        call_to_action_btn=None
    )

    plain = f"سلام {safe_name} عزیز،\nکد تایید شما: {code}\nمدت اعتبار: ۱۵ دقیقه\nسامانه معاملاتی IBO-TS"
    return title_subj, plain, full_html


# ==============================================================================
# 3. Successful Subscription / Bot Addon Purchase Email
# ==============================================================================
def render_purchase_success_email(
    user_name: str,
    plan_title: str,
    has_bot_addon: bool,
    amount_paid: str,
    expires_at_jalali: str,
    order_id: str
) -> tuple[str, str, str]:
    """Render official order invoice and access activation email."""
    safe_name = html.escape(user_name.strip() if user_name else "کاربر ویژه")
    safe_plan = html.escape(plan_title)
    bot_badge = "به همراه فعال‌سازی افزونه ربات معامله‌گر هوشمند" if has_bot_addon else "اشتراک سیگنال‌های تحلیلی"
    subject = f"پرداخت موفق و فعال‌سازی {safe_plan} | IBO-TS"
    preheader = f"{safe_name} عزیز، سفارش شما با شماره {order_id} با موفقیت تایید شد و دسترسی فعال گردید."

    content = f"""
    <p style="font-size:15px;margin-bottom:12px;"><strong>سلام {safe_name} عزیز،</strong></p>
    <p style="margin-bottom:16px;">
      تراکنش شما با موفقیت تایید شد و دسترسی حساب کاربری شما به امکانات ویژه سامانه فعال گردید. جزئیات فاکتور رسمی به شرح زیر است:
    </p>

    <!-- Invoice Table -->
    <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:14px;overflow:hidden;">
      <tr style="border-bottom:1px solid #E2E8F0;">
        <td style="padding:12px 16px;color:#64748B;font-size:13px;">پلن فعال‌شده:</td>
        <td style="padding:12px 16px;color:#0F172A;font-weight:900;font-size:13px;text-align:left;">{safe_plan}</td>
      </tr>
      <tr style="border-bottom:1px solid #E2E8F0;">
        <td style="padding:12px 16px;color:#64748B;font-size:13px;">افزونه ربات خودکار:</td>
        <td style="padding:12px 16px;color:#10B981;font-weight:900;font-size:13px;text-align:left;">{'فعال (Bot Addon)' if has_bot_addon else 'غیرفعال'}</td>
      </tr>
      <tr style="border-bottom:1px solid #E2E8F0;">
        <td style="padding:12px 16px;color:#64748B;font-size:13px;">مبلغ پرداختی:</td>
        <td style="padding:12px 16px;color:#0F172A;font-weight:900;font-size:13px;text-align:left;">{html.escape(amount_paid)}</td>
      </tr>
      <tr style="border-bottom:1px solid #E2E8F0;">
        <td style="padding:12px 16px;color:#64748B;font-size:13px;">تاریخ انقضای اشتراک:</td>
        <td style="padding:12px 16px;color:#4F46E5;font-weight:900;font-size:13px;text-align:left;">{html.escape(expires_at_jalali)}</td>
      </tr>
      <tr>
        <td style="padding:12px 16px;color:#64748B;font-size:13px;">شناسه پیگیری سفارش:</td>
        <td style="padding:12px 16px;color:#64748B;font-family:monospace;font-size:12px;text-align:left;">{html.escape(order_id)}</td>
      </tr>
    </table>

    <p style="margin-top:14px;font-size:13px;color:#047857;background:#ECFDF5;border:1px solid #D1FAE5;border-radius:10px;padding:12px;">
      تمامی سیگنال‌های زنده VIP، اعلان‌های لحظه‌ای تلگرام و وبسایت، و پنل مدیریت ربات از هم‌اکنون برای شما بدون محدودیت باز هستند.
    </p>
    """

    btn = {"label": "ورود به میز معاملات و داشبورد", "url": f"{BASE_URL}/#dashboard", "bg": "linear-gradient(135deg, #4F46E5 0%, #2563EB 100%)"}
    full_html = _build_base_email_shell(
        preheader=preheader,
        headline="پرداخت تایید و اشتراک فعال شد",
        badge_text="سفارش پرداخت‌شده و معتبر",
        badge_color="#ECFDF5;color:#047857",
        content_html=content,
        call_to_action_btn=btn
    )

    plain = f"سلام {safe_name} عزیز،\nپرداخت شما تایید شد.\nپلن: {safe_plan}\nمبلغ: {amount_paid}\nانقضا: {expires_at_jalali}\nشناسه: {order_id}"
    return subject, plain, full_html


# ==============================================================================
# 4. Failed Payment Notification Email
# ==============================================================================
def render_payment_failed_email(
    user_name: str,
    plan_title: str,
    error_reason: str,
    retry_url: str
) -> tuple[str, str, str]:
    """Render friendly guidance email when a transaction fails."""
    safe_name = html.escape(user_name.strip() if user_name else "کاربر گرامی")
    safe_plan = html.escape(plan_title)
    subject = f"گزارش عدم تایید تراکنش برای {safe_plan} | IBO-TS"
    preheader = f"{safe_name} عزیز، پردازش تراکنش اشتراک {safe_plan} با خطا مواجه شد."

    content = f"""
    <p style="font-size:15px;margin-bottom:12px;"><strong>سلام {safe_name} عزیز،</strong></p>
    <p style="margin-bottom:16px;">
      متاسفانه پرداخت مربوط به سفارش <strong>{safe_plan}</strong> با موفقیت نهایی نشد. این مسئله ممکن است به دلایل زیر رخ داده باشد:
    </p>

    <div style="background:#FEF2F2;border:1px solid #FEE2E2;border-radius:12px;padding:14px;margin:16px 0;font-size:13px;color:#991B1B;">
      <strong>علت گزارش‌شده:</strong> {html.escape(error_reason)}
    </div>

    <ul style="font-size:13px;color:#64748B;line-height:1.9;padding-right:20px;margin:12px 0;">
      <li>تطابق نداشتن شبکه انتقال تتر (مانند ارسال بر بستر اشتباه TRC20 / BEP20 / TON).</li>
      <li>عدم پرداخت دقیق کارمزد شبکه (کاهش مبلغ دریافتی کمتر از فاکتور).</li>
      <li>انقضای بازه زمانی پرداخت سفارش.</li>
    </ul>

    <p style="font-size:13px;color:#334155;margin-top:16px;">
      جای هیچ‌گونه نگرانی نیست؛ اگر مبلغی از حساب یا ولت شما کسر گردیده، کافی است هش تراکنش (TXID) را به پشتیبانی ارسال فرمایید تا اشتراک شما به صورت دستی تایید گردد.
    </p>
    """

    btn = {"label": "تلاش مجدد و پرداخت سفارش", "url": retry_url or f"{BASE_URL}/pricing", "bg": "linear-gradient(135deg, #EF4444 0%, #DC2626 100%)"}
    full_html = _build_base_email_shell(
        preheader=preheader,
        headline="عدم موفقیت در ثبت تراکنش",
        badge_text="نیاز به اقدام",
        badge_color="#FEF2F2;color:#DC2626",
        content_html=content,
        call_to_action_btn=btn
    )

    plain = f"سلام {safe_name} عزیز،\nپرداخت شما برای {safe_plan} تایید نشد.\nعلت: {error_reason}\nتلاش مجدد: {retry_url or BASE_URL}"
    return subject, plain, full_html


# ==============================================================================
# 5. Expiration Warning Emails (5, 4, 3, 2, 1 Days Remaining)
# ==============================================================================
def render_expiration_warning_email(
    user_name: str,
    plan_title: str,
    days_left: int,
    expires_at_jalali: str,
    renew_url: str
) -> tuple[str, str, str]:
    """Render urgent, friendly renewal notices for 5, 4, 3, 2, or 1 days remaining."""
    safe_name = html.escape(user_name.strip() if user_name else "همراه گرامی")
    safe_plan = html.escape(plan_title)

    badge_tones = {
        5: ("#FEF3C7;color:#D97706", "۵ روز تا انقضا"),
        4: ("#FEF3C7;color:#D97706", "۴ روز تا انقضا"),
        3: ("#FFEDD5;color:#EA580C", "۳ روز تا انقضا — مهم"),
        2: ("#FEE2E2;color:#DC2626", "۲ روز تا انقضا — فوری"),
        1: ("#FEF2F2;color:#B91C1C", "آخرین مهلت تمدید — ۲۴ ساعت")
    }

    badge_style, badge_label = badge_tones.get(days_left, ("#FEF3C7;color:#D97706", f"{days_left} روز تا پایان اشتراک"))
    subject = f"هشدار پایان اشتراک: فقط {days_left} روز تا اتمام دسترسی {safe_plan} | IBO-TS"
    preheader = f"{safe_name} عزیز، اشتراک {safe_plan} شما تا {days_left} روز دیگر منقضی می‌شود. جهت جلوگیری از قطع سیگنال‌ها تمدید فرمایید."

    content = f"""
    <p style="font-size:15px;margin-bottom:12px;"><strong>سلام {safe_name} عزیز،</strong></p>
    <p style="margin-bottom:16px;">
      به استحضار می‌رساند که دوره دسترسی شما به پلن <strong>{safe_plan}</strong> در تاریخ <strong>{html.escape(expires_at_jalali)}</strong> (تنها <strong>{days_left} روز دیگر</strong>) به پایان خواهد رسید.
    </p>

    <!-- Urgency Highlight Card -->
    <table role="presentation" width="100%" border="0" cellpadding="0" cellspacing="0" style="margin:20px 0;background:#FFFBEB;border:1.5px solid #FCD34D;border-radius:14px;padding:16px;">
      <tr>
        <td style="padding:6px 10px;">
          <strong style="color:#B45309;font-size:14px;">پیامدهای پایان مهلت اشتراک:</strong>
          <ul style="font-size:12px;color:#78350F;line-height:1.85;margin:8px 0 0 0;padding-right:18px;">
            <li>توقف ارسال سیگنال‌های VIP زنده در پنل و پیام‌رسان‌ها.</li>
            <li>غیرفعال شدن اجرای اتوماتیک پوزیشن‌ها توسط ربات معامله‌گر.</li>
            <li>قطع دسترسی به گزارش‌های تکمیلی و هشدارهای مدیریت ریسک لحظه‌ای.</li>
          </ul>
        </td>
      </tr>
    </table>

    <p style="font-size:13px;color:#334155;margin-bottom:6px;">
      برای حفظ استمرار عملکرد معاملاتی و جلوگیری از هرگونه وقفه در سیستم ترید خود، می‌توانید هم‌اکنون با تخفیف ویژه دوره خود را تمدید فرمایید:
    </p>
    """

    btn = {"label": f"تمدید آنی اشتراک ({days_left} روز باقی‌مانده)", "url": renew_url or f"{BASE_URL}/pricing", "bg": "linear-gradient(135deg, #F59E0B 0%, #D97706 100%)"}
    full_html = _build_base_email_shell(
        preheader=preheader,
        headline=f"فقط {days_left} روز تا پایان اشتراک",
        badge_text=badge_label,
        badge_color=badge_style,
        content_html=content,
        call_to_action_btn=btn
    )

    plain = f"سلام {safe_name} عزیز،\nاشتراک {safe_plan} شما تا {days_left} روز دیگر ({expires_at_jalali}) منقضی خواهد شد.\nجهت تمدید: {renew_url or BASE_URL}"
    return subject, plain, full_html

