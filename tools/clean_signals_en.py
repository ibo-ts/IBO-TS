import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

files_to_clean = [
    repo_root / "backend" / "static" / "en" / "signals.html",
    repo_root / "pages" / "en" / "signals.html"
]

replacements = [
    ("میز معاملاتی سیگنال‌های زنده IBO-TS: نقطه ورود، حد ضرر، تارگت‌های مرحله‌ای و تاریخچه شفاف معاملات با تحلیل لحظه‌ای و آنی بازار.",
     "IBO-TS Live Signals Trading Desk: Precise entry points, stop-loss, staged targets, and transparent trade history with real-time market analytics."),
    ("سیگنال کریپتو, سیگنال فیوچرز, سیگنال اسپات, ورود و حد ضرر و تارگت, سیگنال تلگرام الگوریتمی, سیگنال زنده",
     "crypto signals, futures signals, spot signals, entry stop-loss targets, algorithmic telegram signals, live signals"),
    ("سیگنال‌های معاملاتی زنده IBO-TS", "IBO-TS Live Algorithmic Trading Signals"),
    ("ورود، حد ضرر و تارگت‌های مرحله‌ای با دلیل الگوریتمی — در اپ، وب و تلگرام",
     "Entry, stop-loss, and multi-stage targets with algorithmic rationale — on App, Web, and Telegram"),
    ("وضعیت هسته اسکن: Active و زنده", "Scanning Core Status: Active & Live"),
    ("در حال بارگذاری و تحلیل سیگنال‌های زنده...", "Loading and analyzing live trading signals..."),
    ("const dirText = isBuy ? 'خرید' : 'فروش';", "const dirText = isBuy ? 'BUY' : 'SELL';"),
    ("'💎 تاییدشده'", "'💎 Verified'"),
    ("کاربر مهمان — ورود نیاز است", "Guest User — Login Required"),
    ("بررسی جامع با JEV AI", "Inspect with JEV AI"),
    ("خرید و فعال‌سازی اشتراک", "Purchase and Activate Subscription"),
    ("سیگنال‌های معاملاتی فعال مختص مشترکین است", "Active Trading Signals are for subscribers only"),
    ("شما وارد حساب کاربری خود شده‌اید؛ اما مشاهده و دریافت سیگنال‌های فعال و باز نیازمند فعال‌سازی اشتراک است.",
     "You are logged in; however, viewing active positions requires an active subscription."),
    ("isBuy ? 'خرید' : 'فروش'", "isBuy ? 'BUY' : 'SELL'"),
    ("همین حالا", "Just now"),
    (">فعال<", ">Active<"),
    ("معاملات اخیر در حال همگام‌سازی است.", "Recent trades are synchronizing..."),
    ("تارگت (TP)", "Target (TP)"),
    ("حد ضرر", "Stop Loss (SL)"),
    ("امروز", "Today"),
    ("دیروز", "Yesterday"),
    ("2 روز پیش", "2 days ago")
]

for p in files_to_clean:
    if p.exists():
        txt = p.read_text(encoding="utf-8")
        for old, new in replacements:
            txt = txt.replace(old, new)
        p.write_text(txt, encoding="utf-8")
        print(f"Cleaned {p.name}")
