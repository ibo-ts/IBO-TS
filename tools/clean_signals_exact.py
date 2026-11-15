import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

files_to_clean = [
    repo_root / "backend" / "static" / "en" / "signals.html",
    repo_root / "pages" / "en" / "signals.html"
]

exact_replacements = [
    ("Financial Markets Quantitative Signals و رمزارزها", "Financial Markets Quantitative Signals & Cryptocurrencies"),
    ("در حال حاضر موقعیت بازی در این دسته‌بندی وجود ندارد؛ هسته اسکن بازار را زیر نظر دارد.",
     "Currently no open positions in this category; the scanner engine is monitoring the market."),
    ("'لحظاتی پیش'", "'Moments ago'"),
    ("فعال (OPEN)", "Active (OPEN)"),
    ("تحلیل هوشمند", "AI Analysis"),
    ("شما وارد حساب کاربری خود شده‌اید؛ اما مشاهده و دریافت سیگنال‌های فعال و باز نیازمند اشتراک معتبر است. کاربران عادی تنها می‌توانند تاریخچه معاملات بسته‌شده را بررسی نمایند.",
     "You are logged in; however, viewing active signals requires a valid subscription. Free users can only view closed trade history."),
    ("(t.direction === 'BUY' ? 'خرید' : 'فروش')", "(t.direction === 'BUY' ? 'BUY' : 'SELL')"),
    ('<td><span class="badge-buy">خرید</span></td>', '<td><span class="badge-buy">BUY</span></td>'),
    ('<td><span class="badge-sell">فروش</span></td>', '<td><span class="badge-sell">SELL</span></td>')
]

for p in files_to_clean:
    if p.exists():
        txt = p.read_text(encoding="utf-8")
        for old, new in exact_replacements:
            txt = txt.replace(old, new)
        p.write_text(txt, encoding="utf-8")
        print(f"Cleaned {p.name}")
