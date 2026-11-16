import json
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

# High precision dictionary mapping Persian JS UI strings to English
JS_TRANSLATIONS = {
    # Common status / badges
    "خرید": "BUY",
    "فروش": "SELL",
    "💎 تاییدشده": "💎 Verified",
    "فعال": "Active",
    "فعال (OPEN)": "Active (OPEN)",
    "لحظاتی پیش": "Just now",
    "امروز": "Today",
    "دیروز": "Yesterday",
    "پریروز": "2 days ago",
    "سودآور": "Profitable",
    "حد ضرر": "Stop Loss",
    "موفق": "Successful",
    "در انتظار": "Pending",
    "منقضی": "Expired",
    "ناموفق": "Failed",
    "لغو شده": "Cancelled",
    "تارگت (TP)": "Target (TP)",
    "استاپ (SL)": "Stop (SL)",
    "معاملات اخیر در حال همگام‌سازی است.": "Recent trades are synchronizing...",
    "در حال اتصال به تلگرام...": "Connecting to Telegram...",
    "امکان اتصال به سرور تلگرام وجود ندارد.": "Unable to connect to Telegram server.",
    "ربات تلگرام باز شد؛ لطفاً دکمه START را بزنید.": "Telegram bot opened; please tap START button.",
    "منتظر START در تلگرام (کلیک برای باز کردن)": "Waiting for START in Telegram (click to open)",
    "ورود با حساب تلگرام با موفقیت انجام شد. خوش آمدید!": "Telegram account sign in successful. Welcome!",
    "خطا در اتصال به تلگرام.": "Telegram connection error.",

    # Dashboard
    "سود تجمعی (%)": "Cumulative Profit (%)",
    "مهمان (جهت اتصال وارد شوید)": "Guest (Sign in to connect)",
    "بدون اشتراک": "No Active Subscription",
    "نیاز به ورود": "Authentication Required",
    "— (نیاز به ورود)": "— (Sign in required)",
    "اشتراک فعال": "Active Subscription",
    "کاربر گرامی": "Dear Trader",
    "معامله واقعی": "Live Trading",
    "اشتراک تهیه نشده": "No Subscription",
    "باقی‌مانده:": "Remaining:",
    "بدون اشتراک فعال": "No Active Subscription",
    "بر مبنای": "Based on",
    "— (صرافی متصل نیست)": "— (Exchange not connected)",

    # Settings
    "اسپات (Spot)": "Spot Market",
    "فیوچرز (Futures)": "Futures Market",
    "بازار اجرا: ": "Execution Market: ",
    "— اسپات": "— Spot",
    "— فیوچرز": "— Futures",
    "کلید مخفی": "Secret Key",
    "پس‌فریز": "Passphrase",
    "کلید API": "API Key",
    "آزمایش اتصال": "Test Connection",
    "اتصال موفق": "Connection Successful",
    "خطا در اتصال": "Connection Error",
    "ذخیره تنظیمات": "Save Settings",
    "تنظیمات با موفقیت ذخیره شد.": "Settings saved successfully.",
    "در حال بررسی کلیدها...": "Verifying API keys...",
    "کلیدها معتبر هستند.": "API keys are valid.",
    "در حال ذخیره...": "Saving...",
    "در حال تجزیه و تحلیل...": "Analyzing in progress...",

    # Signals
    "سیگنال جدید": "New Signal",
    "وضعیت سیگنال": "Signal Status",
    "بسته شده": "Closed",
    "تارگت 1": "Target 1",
    "تارگت 2": "Target 2",
    "تارگت 3": "Target 3",

    # Support
    "در حال ارسال...": "Sending...",
    "خطا در ثبت تیکت. لطفاً دوباره تلاش فرمایید یا از طریق ربات تلگرام پیام دهید.": "Error submitting ticket. Please try again or reach out via Telegram.",
    "پیام شما دریافت شد و برای کارشناس پشتیبانی ارسال گردید.": "Your message has been received and routed to support.",
    "ثبت تیکت و ارسال به واحد پشتیبانی": "Submit Ticket to Support",

    # Titles & Meta in scripts / JSON-LD
    "درباره IBO-TS": "About IBO-TS",
    "راهنمای IBO-TS برای هوش مصنوعی": "IBO-TS AI Documentation & Guide",
    "IBO-TS معامله‌گر هوشمند": "IBO-TS Intelligent Trading Engine",
    "آپدیت‌ها چطور ارائه می‌شوند؟": "How are software updates delivered?",
    "نسخه PWA چیست و چه فرقی با APK دارد؟": "What is the PWA version and how does it differ from APK?",
    "در استورها آپدیت خودکار است؛ در نصب مستقیم، اعلام نسخه جدید در همین صفحه انجام می‌شود.": "App store releases update automatically; direct installs notify on this page.",
    "سیگنال لحظه‌ای، اتصال امن به 18 صرافی، ربات معامله‌گر خودکار، مدیریت ریسک 1% تا 100%، مینی‌اپ تلگرام": "Real-time signals, secure 18-exchange integration, automated bot, 1%-100% risk management, Telegram Mini App",
    "فقط یک بار گزینه «نصب برنامه‌های ناشناس» را برای مرورگر خود فعال می‌کنید. فایل از سرور رسمی ibo-ts.com می‌آید؛ پس از نصب برای امنیت بیشتر، همان مجوز را غیرفعال کنید.": "Enable install from unknown sources once in your browser. The file originates from official ibo-ts.com servers; disable the permission after install for enhanced security.",
    "برای نصب مستقیم APK چه مجوزی لازم است؟": "What permissions are required for direct APK installation?",
    "از کافه بازار، مایکت یا دانلود مستقیم فایل رسمی از همین صفحه. هر وقت لینک استور به‌صورت رسمی فعال شود، دکمه همان استور در همین صفحه نمایش داده می‌شود.": "Download directly from this page or verified marketplace links as they become available.",
    "اپلیکیشن IBO-TS از کجا دانلود می‌شود؟": "Where can the IBO-TS application be downloaded?",
    "نسخه وب نصب‌شدنی [PWA] بدون APK از گزینه «افزودن به صفحه اصلی» مرورگر نصب می‌شود و امکانات همین اپ را دارد؛ APK نسخه بومی اندروید با اعلان‌های سیستمی است.": "The Progressive Web App (PWA) installs via Add to Home Screen with identical features; APK provides native Android system push notifications.",
    "آیا اپلیکیشن رایگان است؟": "Is the application free to use?",
    "بله؛ دانلود، نصب و استفاده از داشبورد رایگان است. نمایش سیگنال‌های زنده مخصوص دارندگان اشتراک فعال است.": "Yes; downloading, installing, and accessing dashboard features is free. Real-time signals require an active subscription tier.",

    # FAQ
    "پرداخت کریپتو چطور انجام می‌شود؟": "How are cryptocurrency payments processed?",
    "در اپ/داشبورد گزینه اتصال صرافی؛ کلید API بدون مجوز برداشت را بسازید و ثبت کنید. برای معاملات نیازی به مجوز برداشت سرمایه نیست و مجوزی دریافت نمی‌شود.": "Navigate to Exchange Connect; generate and submit API keys with Withdrawal Disabled. Trade execution never requires fund withdrawal access.",
    "حداقل مقدار را از صفحه تعرفه بردارید؛ به یکی از سه آدرس رسمی USDT (TRC20 / BEP20 / TON) واریز کنید و tx_hash را در داشبورد ثبت کنید. اعتبارسنجی روی بلاکچین انجام می‌گیرد و سپس اشتراک فعال می‌شود.": "Select your plan on the pricing page, transfer USDT on TRC20, BEP20, or TON, and submit your tx_hash. Instant on-chain verification activates your tier immediately.",
    "هم به دلیل اشتراک فعال نبودن، و هم به این دلیل صادقانه: اگر سیگنال تازه‌ی امروزی وجود نداشته باشد، به‌جای داده‌های نمایشی، خالی بودن واقعی دیده می‌شود.": "Either your subscription is inactive, or real market conditions have not yielded high-probability setups—we prioritize genuine trade execution over simulated placeholders.",
    "چطور در IBO-TS ثبت‌نام کنم؟": "How do I create an account on IBO-TS?",
    "پلن‌های 1 هفته، 1 ماه، 3 ماه، 6 ماه و 1 سال که قیمت‌های به‌روز آن دقیقاً از سرور خوانده می‌شود. هر پلن دسترسی اضافه سیگنال و افزونه ربات دارد.": "Flexible plans spanning 1 week, 1 month, 3 months, 6 months, and 1 year fetched dynamically from the server with full bot and signal features.",
    "چرا برخی بخش‌های سیگنال خالی می‌بینم؟": "Why do some signal sections appear empty?",
    "اشتراک‌ها چه پلن‌هایی دارند؟": "What subscription tiers are available?",
    "با ایمیل و کد تأیید، حساب گوگل یا حساب تلگرام — هر سه مسیر لحظه‌ای باز است. ثبت‌نام رایگان است.": "Sign up via Email verification code, Google OAuth, or Telegram account—all paths are instant and free.",
    "آیا ربات بدون اجازه من معامله می‌کند؟": "Does the bot trade without my authorization?",
    "چطور صرافی خود را به IBO-TS وصل کنم؟": "How do I link my exchange account to IBO-TS?",
    "نه؛ فقط وقتی خودتان از داخل Vault صرافی را وصل کنید و ربات را فعال نمایید اجرا می‌شود، و همیشه درون محدوده‌ی ریسکی که خودتان تعیین کرده‌اید باقی می‌ماند.": "No; trades execute only when you connect via Vault and toggle active execution, strictly within the custom risk boundaries you establish.",

    # Index
    "نسخه 2.3.2: تثبیت نسخه، بازسازی پایپ‌لاین CI/CD و بهبود پایداری استقرار": "v2.3.2: Version stabilization, CI/CD pipeline overhaul, and deployment hardening",
    "سامانه معاملاتی IBO-TS چیست و چه مزایایی دارد؟": "What is the IBO-TS Trading System and what are its core advantages?",
    "API Key Defenseی API کاربران چگونه تضمین می‌شود؟": "How is user API key security guaranteed?",
    "IBO-TS | سیگنال معاملاتی و ربات تریدر هوشمند 18 صرافی": "IBO-TS | Algorithmic Trading Signals & Automated Bot for 18 Exchanges",
    "IBO-TS ارائه‌دهنده سیستم‌های انحصاری معاملات الگوریتمی و سیگنال‌های بازارهای مالی برای 18 صرافی": "IBO-TS: Proprietary quantitative algorithmic trading systems & market signals across 18 major exchanges",
    "IBO-TS Trader Platform: سیگنال الگوریتمی و اجرای خودکار معاملات در 18 صرافی با مدیریت ریسک": "IBO-TS Trader Platform: Algorithmic signals and automated order execution across 18 exchanges with institutional risk management",
    "IBO-TS: سیگنال‌های دقیق ارز دیجیتال و اجرای خودکار معاملات با اتصال امن API به 18 صرافی. مدیریت سرمایه و ریسک هوشمند.": "IBO-TS: High-precision cryptocurrency quantitative signals and automated execution via encrypted API across 18 exchanges.",
    "کلیدهای API با استاندارد رمزنگاری پیشرفته سخت‌افزاری AES-256 ذخیره می‌شوند. سیستم صرفاً به مجوز معامله (Trade) نیاز دارد و فاقد هرگونه دسترسی برداشت وجه (Withdrawal) است.": "API keys are encrypted using defense-grade AES-256. The system exclusively requests Trade permissions with zero withdrawal capabilities."
}

def clean_js_in_en_pages():
    en_dirs = [
        repo_root / "backend" / "static" / "en",
        repo_root / "pages" / "en",
        repo_root / "pages" / "static" / "en"
    ]

    total_replaced = 0
    for ed in en_dirs:
        if not ed.exists():
            continue
        for p in ed.rglob("*.html"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            orig = content
            
            for fa, en in sorted(JS_TRANSLATIONS.items(), key=lambda x: len(x[0]), reverse=True):
                content = content.replace(fa, en)
                # also handle non-breaking space variants
                fa_var = fa.replace("\u200c", "")
                fa_var2 = fa.replace("\u200c", " ")
                content = content.replace(fa_var, en).replace(fa_var2, en)

            if content != orig:
                p.write_text(content, encoding="utf-8")
                total_replaced += 1
                print(f"Cleaned JS script Persian text in {p.name}")

    print(f"Finished cleaning JS text in {total_replaced} English HTML files.")

if __name__ == "__main__":
    clean_js_in_en_pages()
