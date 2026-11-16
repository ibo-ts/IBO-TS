import glob
import re
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(repo_root))

from tools.translator.memory import TranslationMemory

PERSIAN_TO_ENGLISH_REPLACEMENTS = {
    # FAQ / Index items
    "IBO-TS Quantitative Trading Platform دقیقا چگونه کار می‌کند؟": "How exactly does the IBO-TS Quantitative Trading Platform work?",
    "سامانه معاملاتی IBO-TS دقیقا چگونه کار می‌کند؟": "How exactly does the IBO-TS Quantitative Trading Platform work?",
    "سامانه معاملاتی IBO-TS دقیقا چگونه کار می\u200cکند؟": "How exactly does the IBO-TS Quantitative Trading Platform work?",
    "Profit & Loss کل دوره": "Total Cumulative Profit & Loss",
    "Sign Up جدید": "Create New Account",
    "Sign Up در سامانه IBO-TS": "Sign Up for IBO-TS",
    "Sign Up سریع با تلگرام": "Instant Telegram Sign Up",
    "Sign Up سریع با حساب تلگرام": "Instant Telegram Account Sign Up",
    "Sign Up سریع با حساب گوگل": "Instant Google Account Sign Up",
    "Signalsی": "Signals",
    "Signalsی معاملاتی زنده و کارنامه شفاف — IBO-TS": "Live Algorithmic Trading Signals & Transparent Track Record — IBO-TS",
    "Support اختصاصی 24/7": "24/7 Dedicated Support",
    "Support اختصاصی": "Dedicated Priority Support",
    "bullish trend\n و رشد پیوسته کل سرمایه": "bullish trend and consistent portfolio growth",
    "و رشد پیوسته کل سرمایه": "and consistent growth of total capital",
    "exchangesی Support‌شده": "Supported Exchanges",
    "exchangesی همکار": "partner exchanges",
    "exchangesی بین\u200cالمللی": "international exchanges",
    "exchangesی ایرانی": "domestic exchanges",
    "exchangesی متصل": "connected exchanges",
    "exchangesی مدنظر": "designated exchanges",
    "exchangesی": "exchanges",
    "آدرس Email:": "Email Address:",
    "اجرای آنی الگوریتمی": "Instant Algorithmic Execution",
    "اجرای سفارش زیر 50 میلی\u200cثانیه": "Sub-50ms Order Execution",
    "اجرای مکانیکی بدون تاخیر و احساسات": "Mechanical Execution Without Latency or Emotions",
    "ارسال کد تایید 6 رقمی به Email شما": "A 6-digit verification code will be sent to your Email",
    "اعلان چندکاناله فوری": "Instant Multi-Channel Alerts",
    "امنیت کلیدها": "API Key Defense",
    "اندروید، وب، تلگرام و Email": "Android, Web, Telegram & Email",
    "تصویر Profile": "Profile Avatar",
    "تصویر پروفایل": "Profile Avatar",
    "تغییر تصویر Profile": "Change Profile Avatar",
    "تغییر تصویر پروفایل": "Change Profile Avatar",
    "تفاوت ترید در exchangesی بین\u200cالمللی و exchangesی ایرانی چیست؟": "What is the difference between international exchanges and domestic exchanges?",
    "توضیحات کامل درخواست یا مسئله خود را بنویسید. ..": "Write full details of your request or issue...",
    "توضیحات کامل درخواست یا مسئله خود را بنویسید...": "Write full details of your request or issue...",
    "خلاصه موضوع تیکت. ..": "Summary of ticket topic...",
    "خلاصه موضوع تیکت...": "Summary of ticket topic...",
    "در صورت نیاز صرافی": "If required by exchange (Passphrase)",
    "ربات معامله\u200cگر خودکار با": "Automated Trading Bot with",
    "ربات معامله\u200cگر خودکار و اجرای الگوریتمی — IBO-TS": "Automated Trading Bot & Algorithmic Execution — IBO-TS",
    "زیر 50 میلی\u200cثانیه": "Under 50ms",
    "سازگاری پروتکل": "Protocol Compatibility",
    "سرعت موتور اجرا": "Execution Engine Latency",
    "سودآوری تجمعی استراتژی Profit & Loss:": "Cumulative Strategy Profit & Loss:",
    "سیگنال الگوریتمی با ژورنال تغییرناپذیر": "Algorithmic Signal with Immutable Journal",
    "شخصی\u200cسازی کامل قوانین معامله": "Comprehensive Customization of Trading Rules",
    "شرح ساختار تکنیکال هر سیگنال": "Technical Market Structure of Each Signal",
    "متوسط نسبت R/R": "Average R/R Ratio",
    "مثال: رضا محمدی": "e.g. John Doe",
    "مثال: رضایی": "e.g. Smith",
    "مثال: علی": "e.g. Alex",
    "مدیریت خودکار پوزیشن تا بسته شدن کامل": "Automated Position Management Until Full Closure",
    "مشخصات فنی و کامل ورود": "Technical & Complete Entry Parameters",
    "معاملاتی زنده": "Live Trading",
    "مهار حداکثر دراداون مجاز سبد": "Strict Maximum Portfolio Drawdown Control",
    "موتور اسکن و اجرای الگوریتمی Active بر روی 839 بازار به صورت لحظه\u200cای": "Real-time algorithmic scanner and execution engine active across 839 markets",
    "موتور اسکن و اجرای الگوریتمی Active بر روی 839 بازار به صورت لحظه‌ای": "Real-time algorithmic scanner and execution engine active across 839 markets",
    "نام شما. ..": "Your Name...",
    "نام شما...": "Your Name...",
    "نمایش Password": "Show Password",
    "نمایش پس\u200cفریز": "Show Passphrase",
    "نمایش کلید مخفی": "Show Secret Key",
    "همگام\u200cسازی همزمان میان exchangesی بین\u200cالمللی و داخلی": "Simultaneous Synchronization Across International and Domestic Exchanges",
    "پایش مداوم پوزیشن": "Continuous Position Monitoring",
    "ژورنال تغییرناپذیر تاریخچه": "Immutable Audit History Journal",
    "کانال\u200cهای دریافت اعلان": "Notification Delivery Channels",
    "یا Sign Up با Email و Password": "Or Sign Up with Email and Password",
    "یا ورود با Email و Password": "Or Sign In with Email and Password",
    "صرافی\u200cهای پشتیبانی\u200cشده": "Supported Exchanges",
    "صرافی های پشتیبانی شده": "Supported Exchanges",
    "کل دوره": "Total Track Record",
    "کل دوره\u200cهای معاملاتی موفق ثبت\u200cشده:": "Total Verified Successful Trading Periods:",
    "بدون بازنمایی جزئیات متغیرهای محرمانه الگوریتم.": "without exposing proprietary quantitative algorithm weights.",
    "بدون بازنمایی جزئیات متغیرهای محرمانه الگوریتم": "without exposing proprietary quantitative algorithm weights",
    "شفافیت مطلق در ارزیابی نرخ برد،": "Absolute transparency in win-rate assessment,",
    "ق در ارزیابی نرخ برد،": "transparency in win-rate assessment,",
    "بدون مجوز برداشت Withdrawal Disabled": "Withdrawal Disabled (Zero Fund Access)",
    "ثبت قطعی در ژورنال پایگاه داده": "Immutable Database Audit Journaling",
    "حداقل 1 به 2.2": "Minimum 1:2.2 R/R",
    "حفاظت سخت\u200cگیرانه از کلیدهای API": "Rigorous API Key Defense",
    "با جزئیات کامل و شفاف": "Transparent with Full Analytical Detail",
    "تارگت\u200cهای چندمرحله\u200cای واقع\u200cبینانه": "Realistic Multi-Stage Targets",
    "تاریخچه کارنامه": "Historical Track Record",
    "تحلیل دلایل صدور": "Technical Rationale & Entry Confluence",
    "بستن پنجره": "Close Window",
    "بستن پنجره ورود": "Close Modal Window"
}

def clean_all_en_pages():
    en_dirs = [
        repo_root / "backend" / "static" / "en",
        repo_root / "pages" / "en"
    ]
    
    # Store replacements in TM
    tm = TranslationMemory()
    for fa, en in PERSIAN_TO_ENGLISH_REPLACEMENTS.items():
        tm.store(fa.strip(), en.strip(), "fa", "en", category="pure_curated")

    cleaned_files = 0
    fa_regex = re.compile(r"[\u0600-\u06FF]+")

    for base_dir in en_dirs:
        for p in base_dir.rglob("*.html"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            original = content
            
            # Apply all exact dictionary replacements sorted by length
            for fa, en in sorted(PERSIAN_TO_ENGLISH_REPLACEMENTS.items(), key=lambda x: len(x[0]), reverse=True):
                content = content.replace(fa, en)
                # Also handle normal spaces vs zwnj
                fa_no_zwnj = fa.replace("\u200c", " ")
                content = content.replace(fa_no_zwnj, en)
            
            # Check for any remaining Persian attributes
            def attr_sub(m):
                attr_name = m.group(1)
                attr_quote = m.group(2)
                attr_val = m.group(3)
                if fa_regex.search(attr_val):
                    val = attr_val
                    for fa, en in sorted(PERSIAN_TO_ENGLISH_REPLACEMENTS.items(), key=lambda x: len(x[0]), reverse=True):
                        val = val.replace(fa, en).replace(fa.replace("\u200c", " "), en)
                    return f"{attr_name}={attr_quote}{val}{attr_quote}"
                return m.group(0)

            content = re.sub(r'(placeholder|aria-label|alt|title)=(["\'])(.*?)\2', attr_sub, content, flags=re.IGNORECASE)

            if content != original:
                p.write_text(content, encoding="utf-8")
                cleaned_files += 1

    print(f"Applied zero-leak replacements to {cleaned_files} English HTML files.")

if __name__ == "__main__":
    clean_all_en_pages()

