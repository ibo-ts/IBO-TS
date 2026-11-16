import glob
import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

LAST_FIXES = {
    'optgroup label="صرافی‌های بین‌المللی — فیوچرز (Futures)"': 'optgroup label="International Exchanges — Futures"',
    'optgroup label="صرافی\u200cهای بین\u200cالمللی — فیوچرز (Futures)"': 'optgroup label="International Exchanges — Futures"',
    'optgroup label="صرافی‌های ایرانی — اسپات (Spot)"': 'optgroup label="Domestic Exchanges — Spot"',
    'optgroup label="صرافی\u200cهای ایرانی — اسپات (Spot)"': 'optgroup label="Domestic Exchanges — Spot"',
    'content="Signals لحظه‌ای کریپتو با نقطه ورود دقیق، Stop Loss الزامی، تارگت‌های پلکانی، اعلان فوری در اپلیکیشن و ربات تلگرام و ثبت ژورنال بدون تغییر."': 'content="Real-time algorithmic crypto signals with precision entry, strict stop-loss, multi-tier targets, instant mobile & Telegram alerts, and immutable journal logging."',
    'content="Signals لحظه\u200cای کریپتو با نقطه ورود دقیق، Stop Loss الزامی، تارگت\u200cهای پلکانی، اعلان فوری در اپلیکیشن و ربات تلگرام و ثبت ژورنال بدون تغییر."': 'content="Real-time algorithmic crypto signals with precision entry, strict stop-loss, multi-tier targets, instant mobile & Telegram alerts, and immutable journal logging."',
    'content="ربات تریدر اتوماتیک IBO-TS با اجرای سریع سفارشات، اتصال به کلیدهای API رمزنگاری شده و مدیریت خودکار پوزیشن بدون دخالت عواطف انسانی."': 'content="Automated IBO-TS trading bot with ultra-low latency execution, encrypted API key integration, and emotionless algorithmic position management."',
    'content="ربات تریدر اتوماتیک IBO-TS با اجرای سریع سفارشات، اتصال به کلیدهای API رمزنگاری شده و مدیریت خودکار پوزیشن بدون دخالت عواطف انسانی."': 'content="Automated IBO-TS trading bot with ultra-low latency execution, encrypted API key integration, and emotionless algorithmic position management."'
}

en_dirs = [
    repo_root / "backend" / "static" / "en",
    repo_root / "pages" / "en"
]

for base_dir in en_dirs:
    for p in base_dir.rglob("*.html"):
        content = p.read_text(encoding="utf-8", errors="ignore")
        orig = content
        for k, v in LAST_FIXES.items():
            content = content.replace(k, v)
        if content != orig:
            p.write_text(content, encoding="utf-8")
            print(f"Fixed residual meta/labels in {p.name}")

