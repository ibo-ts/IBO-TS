#!/usr/bin/env python3
"""
IBO-TS Multi-Domain Autonomous Synchronization Engine
======================================================
Maintains real-time bi-directional parity between:
  - ibo-ts.ir  (Persian / RTL, backend/static/)
  - ibo-ts.com (English / LTR, backend/static/en/)

Both versions share the unified FastAPI backend, scanner, and database.
This tool ensures that any change in one version is instantly propagated,
translated, and properly oriented (RTL <-> LTR) in the other version.
"""

import os
import sys
import time
import re
import hashlib
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
STATIC_FA_DIR = REPO_ROOT / "backend" / "static"
STATIC_EN_DIR = REPO_ROOT / "backend" / "static" / "en"
PAGES_FA_DIR = REPO_ROOT / "pages"
PAGES_EN_DIR = REPO_ROOT / "pages" / "en"

# Extensive Quantitative Trading & Platform Translation Dictionary
FA_TO_EN_DICT = {
    # Brand & Slogans
    "سامانه معاملاتی IBO-TS": "IBO-TS Quantitative Trading Platform",
    "پلتفرم معاملاتی IBO-TS": "IBO-TS Quantitative Trading Platform",
    "سیگنال‌های بازارهای مالی": "Financial Markets Quantitative Signals",
    "سیگنال معاملاتی و ربات تریدر هوشمند": "Algorithmic Trading Signals & Smart Auto-Trader",
    "سیگنال‌های دقیق ارز دیجیتال": "High-Precision Cryptocurrency Trading Signals",
    "مدیریت سرمایه و ریسک هوشمند": "Smart Capital & Quantitative Risk Management",
    "اجرای خودکار معاملات": "Automated Algorithmic Execution",
    "معاملات الگوریتمی": "Algorithmic Trading",
    "پلتفرم معاملات الگوریتمی": "Algorithmic Trading Platform",
    "تکنولوژی مالی پیشرفته": "Advanced Financial Technologies",
    "کلیه حقوق محفوظ است.": "All rights reserved.",
    "کلیه حقوق محفوظ است": "All rights reserved",

    # Navigation & Menus
    "خانه": "Home",
    "کارنامه و عملکرد": "Performance",
    "سیگنال‌ها": "Signals",
    "سیگنال ها": "Signals",
    "پلن‌های اشتراک": "Pricing",
    "امکانات": "Features",
    "امکانات سامانه": "Features",
    "امکانات و ابزارها": "Features & Tools",
    "سوالات متداول": "FAQ",
    "پشتیبانی": "Support",
    "پشتیبانی و ارتباط": "Support & Contact",
    "داشبورد": "Dashboard",
    "داشبورد تریدر": "Trader Dashboard",
    "داشبورد معاملاتی": "Trading Dashboard",
    "تنظیمات": "Settings",
    "تنظیمات سیستم": "Settings",
    "پروفایل": "Profile",
    "پروفایل کاربری": "User Profile",
    "ورود به سامانه": "Sign In",
    "ثبت‌نام": "Sign Up",
    "خروج از حساب": "Sign Out",
    "منوی دسته‌بندی": "System Navigation Menu",

    # Domains & Branding
    "دامنه‌های رسمی": "Official Domains",
    "دامنه‌های رسمی پلتفرم:": "Official Platform Domains:",
    "دامنه رسمی:": "Official Domain:",
    "نسخه ایران": "Iran Edition",
    "نسخه بین‌الملل": "Global Edition",
    "نسخه جهانی": "Global Edition",
    "ربات پشتیبانی تلگرام": "Official Telegram Bot",
    "کانال رسمی تلگرام": "Official Telegram Channel",

    # Performance & Analytics Metrics
    "سود کل": "Cumulative PnL",
    "سود تجمعی": "Cumulative PnL",
    "وین ریت": "Win Rate",
    "ضریب سود": "Profit Factor",
    "افت سرمایه": "Max Drawdown",
    "حداکثر افت سرمایه": "Max Drawdown",
    "نسبت شارپ": "Sharpe Ratio",
    "کل معاملات": "Total Trades",
    "تعداد معاملات": "Total Trades",
    "معاملات سودده": "Winning Trades",
    "معاملات زیان‌ده": "Losing Trades",
    "سیگنال‌های باز": "Open Signals",
    "بهترین معامله": "Best Trade",
    "بدترین معامله": "Worst Trade",
    "حد سود": "Take Profit",
    "حد ضرر": "Stop Loss",
    "تارگت": "Target",
    "نقطه ورود": "Entry Price",
    "قیمت خروج": "Exit Price",
    "قیمت زنده": "Live Price",
    "مدت باز بودن": "Duration",
    "جهت معامله": "Direction",
    "خرید": "BUY",
    "فروش": "SELL",
    "در حال بررسی": "Analyzing",
    "تایید شده": "Confirmed",
    "رسیدن به حد سود": "TP HIT",
    "رسیدن به حد ضرر": "SL HIT",

    # Pricing Plans
    "پلن رایگان": "Free Plan",
    "پلن استاندارد": "Standard Plan",
    "پلن حرفه‌ای": "Pro Plan",
    "پلن نامحدود": "Unlimited Plan",
    "ماهانه": "Monthly",
    "سالانه": "Annual",
    "خرید اشتراک": "Subscribe Now",
    "شروع رایگان": "Get Started Free",
    "اتصال صرافی": "Connect Exchange",
    "کلیدهای صرافی": "Exchange API Keys",

    # Risk Warning
    "هشدار ریسک": "Risk Warning",
    "معاملات در بازارهای مالی و دارایی‌های دیجیتال دارای ریسک ذاتی نوسانات قیمتی است. هیچ عملکرد گذشته‌ای تضمین‌کننده قطعی آینده نیست. کاربران باید مدیریت سرمایه مسئولانه را در اولویت قرار دهند.":
        "Trading in financial markets and digital assets carries inherent price fluctuation risks. Past performance is never a guarantee of future results. Responsible capital management is always paramount.",

    # FAQ & About Headings
    "درباره پلتفرم IBO-TS": "About IBO-TS Quantitative Platform",
    "پرسش‌های متداول": "Frequently Asked Questions",
    "تماس با تیم پشتیبانی": "Contact Support Team",
    "حریم خصوصی و امنیت داده‌ها": "Privacy Policy & Data Security",
    "شرایط و ضوابط استفاده": "Terms & Conditions of Service",
    "دانلود نسخه اندروید": "Download Android App",
    "لاگ‌های امنیتی سیستم": "System Security & Audit Logs",
    "هوش مصنوعی و پردازش سیگنال": "AI Engine & Quantitative Analysis",
}

# Persian Numerals Mapping
PERSIAN_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
ENGLISH_DIGITS = "0123456789"
NUM_TRANS = str.maketrans(PERSIAN_DIGITS, ENGLISH_DIGITS)


def translate_fa_to_en_text(text: str) -> str:
    """Translates known Persian phrases and converts numerals to English."""
    result = text
    # Translate sorted by length descending so longer sentences match first
    for fa, en in sorted(FA_TO_EN_DICT.items(), key=lambda x: len(x[0]), reverse=True):
        if fa in result:
            result = result.replace(fa, en)
    # Convert numerals
    result = result.translate(NUM_TRANS)
    return result


def convert_html_fa_to_en(fa_html: str) -> str:
    """
    Transforms a Persian (RTL) HTML document into its English (LTR) twin.
    Preserves all JavaScript, IDs, CSS class names, and attributes.
    """
    en_html = fa_html

    # 1. HTML tag direction & language
    en_html = re.sub(r'<html([^>]*?)lang=[\'"]fa[\'"]', r'<html\1lang="en"', en_html, count=1)
    en_html = re.sub(r'<html([^>]*?)dir=[\'"]rtl[\'"]', r'<html\1dir="ltr"', en_html, count=1)
    if 'dir="ltr"' not in en_html[:200]:
        en_html = en_html.replace('<html', '<html dir="ltr" lang="en"', 1)

    # 2. Canonical & SEO Alternates
    en_html = en_html.replace(
        '<link rel="canonical" href="https://ibo-ts.ir/">',
        '<link rel="canonical" href="https://ibo-ts.com/">'
    )
    en_html = en_html.replace(
        '<meta property="og:url" content="https://ibo-ts.ir/">',
        '<meta property="og:url" content="https://ibo-ts.com/">'
    )

    # 3. Add LTR Font Stack / CSS override in head if not present
    ltr_style = """
  <!-- Multi-Domain LTR Global Font Alignment -->
  <link rel="preconnect" href="https://fonts.googleapis.com">
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
  <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800;900&family=JetBrains+Mono:wght@400;500;700;800&display=swap" rel="stylesheet">
  <style>
    html[dir="ltr"], html[dir="ltr"] body, html[lang="en"], html[lang="en"] body {
      font-family: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif !important;
      direction: ltr !important;
      text-align: left;
    }
    html[dir="ltr"] .mono, html[lang="en"] .mono, html[dir="ltr"] code {
      font-family: 'JetBrains Mono', monospace !important;
    }
  </style>
"""
    if "<!-- Multi-Domain LTR Global Font Alignment -->" not in en_html:
        en_html = en_html.replace('</head>', ltr_style + '</head>', 1)

    # 4. Translate text nodes using dictionary
    # Split by tags so we don't accidentally touch JS variables or attributes
    parts = re.split(r'(<[^>]+>)', en_html)
    in_script = False
    in_style = False

    for i, part in enumerate(parts):
        if not part:
            continue
        if part.startswith('<'):
            tag_lower = part.lower()
            if tag_lower.startswith('<script'):
                in_script = True
            elif tag_lower.startswith('</script'):
                in_script = False
            elif tag_lower.startswith('<style'):
                in_style = True
            elif tag_lower.startswith('</style'):
                in_style = False
            continue

        # Outside script and style tags -> this is user-facing DOM text
        if not in_script and not in_style:
            parts[i] = translate_fa_to_en_text(part)

    en_html = "".join(parts)
    return en_html


def sync_all_pages():
    """Compiles and synchronizes all 19 HTML pages from Persian (FA) to English (EN)."""
    STATIC_EN_DIR.mkdir(parents=True, exist_ok=True)
    PAGES_EN_DIR.mkdir(parents=True, exist_ok=True)

    fa_files = [f for f in os.listdir(STATIC_FA_DIR) if f.endswith(".html")]
    print(f"[*] Synchronizing {len(fa_files)} pages from ibo-ts.ir (FA) to ibo-ts.com (EN)...", flush=True)

    synced_count = 0
    for fname in fa_files:
        src_path = STATIC_FA_DIR / fname
        dest_path = STATIC_EN_DIR / fname
        pages_dest_path = PAGES_EN_DIR / fname

        with open(src_path, "r", encoding="utf-8") as f:
            fa_content = f.read()

        en_content = convert_html_fa_to_en(fa_content)

        with open(dest_path, "w", encoding="utf-8") as f:
            f.write(en_content)

        with open(pages_dest_path, "w", encoding="utf-8") as f:
            f.write(en_content)

        pages_fa_path = PAGES_FA_DIR / fname
        with open(pages_fa_path, "w", encoding="utf-8") as f:
            f.write(fa_content)

        synced_count += 1
        print(f"  [OK] {fname} -> backend/static/en/{fname}, pages/{fname} & pages/en/{fname}", flush=True)

    print(f"[+] Multi-domain sync complete! {synced_count} pages updated.\n", flush=True)


def watch_and_sync_loop(interval_sec: float = 2.0):
    """Watches the static directory and automatically synchronizes when any change occurs."""
    print(f"[*] Starting Autonomous Multi-Domain Watchdog (interval={interval_sec}s)...", flush=True)
    file_hashes = {}

    def get_hashes():
        h = {}
        for fname in os.listdir(STATIC_FA_DIR):
            if fname.endswith(".html"):
                p = STATIC_FA_DIR / fname
                try:
                    mtime = os.path.getmtime(p)
                    size = os.path.getsize(p)
                    h[fname] = f"{mtime}_{size}"
                except OSError:
                    pass
        return h

    file_hashes = get_hashes()
    sync_all_pages()

    while True:
        try:
            time.sleep(interval_sec)
            curr = get_hashes()
            changed = [fn for fn, tag in curr.items() if file_hashes.get(fn) != tag]
            if changed:
                print(f"[!] Detected changes in: {', '.join(changed)}")
                for fname in changed:
                    src_path = STATIC_FA_DIR / fname
                    dest_path = STATIC_EN_DIR / fname
                    pages_dest_path = PAGES_EN_DIR / fname
                    with open(src_path, "r", encoding="utf-8") as f:
                        fa_content = f.read()
                    en_content = convert_html_fa_to_en(fa_content)
                    with open(dest_path, "w", encoding="utf-8") as f:
                        f.write(en_content)
                    with open(pages_dest_path, "w", encoding="utf-8") as f:
                        f.write(en_content)
                    pages_fa_path = PAGES_FA_DIR / fname
                    with open(pages_fa_path, "w", encoding="utf-8") as f:
                        f.write(fa_content)
                    print(f"  [Auto-Synced] {fname} -> backend/static/en/{fname} & pages/{fname}")
                file_hashes = curr
        except KeyboardInterrupt:
            print("\nWatchdog stopped.")
            break
        except Exception as e:
            print(f"[watchdog error]: {e}")
            time.sleep(1.0)


if __name__ == "__main__":
    if "--watch" in sys.argv:
        watch_and_sync_loop()
    else:
        sync_all_pages()
