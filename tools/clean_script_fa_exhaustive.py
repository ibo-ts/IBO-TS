import re
import sys
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

# Complete dictionary of all residual Persian strings found in JavaScript across all pages
ALL_SCRIPT_TRANSLATIONS = {
    # HTML comments
    "<!-- 1. نماد معاملاتی -->": "<!-- 1. Trading Symbol -->",
    "<!-- 2. نوع معامله -->": "<!-- 2. Trade Type -->",
    "<!-- 3. قیمت ورود -->": "<!-- 3. Entry Price -->",
    "<!-- 4. قیمت خروج -->": "<!-- 4. Exit Price -->",
    "<!-- 5. نتیجه نهایی -->": "<!-- 5. Outcome -->",
    "<!-- 6. سود / زیان -->": "<!-- 6. Profit / Loss -->",
    "<!-- 7. زمان خروج -->": "<!-- 7. Exit Time -->",

    # Signals
    "<td class=\"mono\">همین حالا</td>": "<td class=\"mono\">Just now</td>",
    "همین حالا": "Just now",
    "تحلیل هوشمند": "AI Analytics",
    "سیگنال‌های معاملاتی Active مختص مشترکین است": "Active Trading Signals Reserved for Subscribers",
    "سیگنال‌های معاملاتی فعال مختص مشترکین است": "Active Trading Signals Reserved for Subscribers",
    "BUY و Active‌سازی اشتراک": "Upgrade & Activate Subscription",
    "خرید و فعال‌سازی اشتراک": "Upgrade & Activate Subscription",
    "شما وارد حساب کاربری خود شده‌اید؛ اما مشاهده و دریافت سیگنال‌های Active و باز نیازمند اشتراک معتبر است. کاربران عادی تنها می‌توانند تاریخچه معاملات بسته‌شده را بررسی نمایند.": "You are signed in; however, viewing real-time active signals requires an active subscription tier. Free users can audit closed trade history.",
    "شما وارد حساب کاربری خود شده‌اید؛ اما مشاهده و دریافت سیگنال‌های فعال و باز نیازمند اشتراک معتبر است. کاربران عادی تنها می‌توانند تاریخچه معاملات بسته‌شده را بررسی نمایند.": "You are signed in; however, viewing real-time active signals requires an active subscription tier. Free users can audit closed trade history.",

    # Support
    "پیام شما با Successfulیت ثبت و به تیم پشتیبانی تحویل داده شد. شماره پیگیری شما در سیستم ثبت گردید.": "Your message was successfully submitted to support. Your tracking ticket has been recorded.",
    "پیام شما با موفقیت ثبت و به تیم پشتیبانی تحویل داده شد. شماره پیگیری شما در سیستم ثبت گردید.": "Your message was successfully submitted to support. Your tracking ticket has been recorded.",

    # Performance
    "بدون معامله": "No Trades",
    "تعداد ترید": "Trade Count",
    "خطا در ارتباط با سرور": "Server Connection Error",
    "بهبودی": "Recovery",
    "معاملات سودده": "Winning Trades",
    "تولید هوش مصنوعی تایید شده (Gemini)": "Verified AI Generated (Gemini)",
    "کنترل افت": "Drawdown Control",
    "سودده": "Profitable",
    "سطح متوازن (B)": "Balanced Tier (B)",
    "سود و زیان": "Profit & Loss",
    "سطح الماس (S)": "Diamond Tier (S)",
    "مشاهده ژورنال روزنامه‌ای": "View Daily Journal",
    "میزان افت": "Drawdown Depth",
    "سطح مشکوک (C)": "Caution Tier (C)",
    "در جریان": "In Progress",
    "نرخ برد": "Win Rate",
    "شارپ": "Sharpe",
    "گزارش قطعی راستی‌آزمایی‌شده (Ground Truth)": "Ground Truth Verified Audit",
    "معاملات Stop Loss": "Stop Loss Trades",
    "در حال ارتباط با موتور گزارش‌گیری...": "Connecting to Reporting Engine...",
    "Profitableی": "Profitable",
    "ثبات": "Stability",
    "1 ساعت اخیر": "Past 1 Hour",
    "پایداری": "Consistency",
    "بدون معامله در بازه": "No Trades in Interval",
    "سطح عالی (A)": "Superior Tier (A)",
    "IBO-TS کارنامه واقعی و تحلیلی معاملات الگوریتمی کوانتومی پلتفرم IBO-TS با نرخ برد و سود و زیان قطعی": "IBO-TS verified track record and quantitative algorithmic performance with definitive win rate and PnL",
    "پاسخ پیش‌فرض محاسباتی": "Baseline Quantitative Output",
    "بازده تجمعی": "Cumulative Return",
    "سیگنال‌های باز": "Open Signals",
    "تاریخ دوره:": "Period Date:",

    # Pricing
    "<li>دسترسی کامل به سیگنال‌های زنده</li>": "<li>Full Access to Live Trading Signals</li>",
    "<li>دسترسی کامل به سیگنال‌های زنده و هشدارها</li>": "<li>Full Access to Live Signals & Alerts</li>",
    "تومان": "TOMAN",
    "افتتاحیه — 40% تخفیف طلایی": "Launch Offer — 40% VIP Discount",
    "اشتراک هفتگی پایه (افتتاحیه)": "Weekly Starter Plan (Launch)",
    "محبوب‌ترین": "Most Popular",
    "اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)": "Annual Institutional & Wealth Plan (Launch)",
    "کافه بازار": "Cafe Bazaar",
    "مایکت": "Myket",
    "اشتراک 1 ماهه طلایی VIP (افتتاحیه)": "1-Month VIP Gold Plan (Launch)",
    "انتخاب و پرداخت": "Select & Pay",
    "شامل اتصال مستقیم ربات اتوتریدر خودکار": "Includes Direct Algorithmic Autotrader Integration",
    "شامل اتصال مستقیم ربات اتوتریدر (+$5)": "Includes Direct Autotrader Integration (+$5)",
    "شامل مستقیم ربات معامله‌گر خودکار مایکت": "Includes Myket Automated Trading Bot",
    "پس از تأیید تراکنش": "Upon Transaction Confirmation",
    "روز اعتبار کامل سرویس": "Days Full Service Validity",
    "روز اعتبار": "Days Validity",
    "افتتاحیه — 15% تخفیف": "Launch Offer — 15% Discount",
    "اشتراک 3 ماهه کوانتوم (افتتاحیه)": "3-Month Quantum Plan (Launch)",
    "اشتراک 6 ماهه الماس دایموند (افتتاحیه)": "6-Month Diamond Plan (Launch)",
    "افتتاحیه — 25% تخفیف": "Launch Offer — 25% Discount",
    "+ ربات": "+ Bot",
    "افتتاحیه — محبوب‌ترین": "Launch Offer — Most Popular",
    "مدت": "Duration",

    # Settings
    "غیرActive": "Inactive",
    "غیرفعال": "Inactive",
    "اتصال به صرافی با Successfulیت آزمایش شد.": "Exchange connection verified successfully.",
    "اتصال به صرافی با موفقیت آزمایش شد.": "Exchange connection verified successfully.",
    "ربات با Successfulیت Active شد.": "Trading bot successfully activated.",
    "ربات با موفقیت فعال شد.": "Trading bot successfully activated.",
    "چراغ آزمایش: ذخیره‌شده": "Test Status: Saved",
    "نیازمند Active‌سازی افزونه ربات": "Requires Bot Add-on Activation",
    "نیازمند فعال‌سازی افزونه ربات": "Requires Bot Add-on Activation",
    "خطا در Active‌سازی نوتیفیکیشن:": "Notification activation error:",
    "خطا در فعال‌سازی نوتیفیکیشن:": "Notification activation error:",
    "چراغ ذخیره: ذخیره نشده": "Save Status: Not Saved",
    "حساب فیوچرز؛ مانده به USDT نگهداری می‌شود.": "Futures account; balance maintained in USDT.",
    "افزونه ربات": "Bot Add-on",
    "وضعیت: خطا —": "Status: Error —",
    "دریافت پروفایل Failed بود:": "Failed to fetch profile:",
    "وضعیت ربات: Active.": "Bot Status: Active.",
    "وضعیت ربات: فعال.": "Bot Status: Active.",
    "پوش‌نوتیفیکیشن استاندارد PWA Active و توکن با Successfulیت در سرور ثبت شد.": "Standard PWA push notification active and token registered.",
    "پوش‌نوتیفیکیشن مرورگر Active شد.": "Browser push notifications enabled.",
    "پوش‌نوتیفیکیشن مرورگر فعال شد.": "Browser push notifications enabled.",
    "مجوز نوتیفیکیشن مرورگر رد شد.": "Browser notification permission denied.",
    "چراغ ذخیره: ذخیره‌شده": "Save Status: Saved",
    "حساب اسپات": "Spot Account",
    "چراغ ذخیره: Failed": "Save Status: Failed",
    "چراغ آزمایش: تایید شد": "Test Status: Verified",
    "شروع ربات Failed:": "Bot start failed:",
    "کلیدها آزمایش، ذخیره و مانده حساب به USDT نمایش داده شد.": "Keys verified, saved, and USDT balance displayed.",
    "هشدار تبدیل:": "Conversion Alert:",
    "برای اتصال کلیدهای صرافی و Active‌سازی ربات، تهیه Active Subscription در سامانه الزامی است.": "Connecting exchange API keys requires an active platform subscription.",
    "ارزش‌گذاری": "Valuation",
    "آزمایش/ذخیره Failed:": "Test/Save failed:",
    "برای اتصال کلیدهای صرافی و استفاده از ربات تریدر الگوریتمی خودکار، ابتدا باید Active Subscription به همراه افزونه ربات تهیه فرمایید.": "To connect exchange keys and enable automated trading, an active subscription with bot add-on is required.",
    "در حال آزمایش و شروع...": "Testing & Initializing...",
    "مشاهده پلن‌ها و BUY اشتراک": "View Plans & Subscribe",
    "— به‌روزرسانی:": "— Updated:",
    "چراغ آزمایش: تاییدشده": "Test Status: Verified",
    "وضعیت: کلیدی برای صرافی": "Status: No key for exchange",
    "BUY و Active‌سازی افزونه ربات [15 تتر]": "Activate Bot Add-on [15 USDT]",
    "خرید و فعال‌سازی افزونه ربات [15 تتر]": "Activate Bot Add-on [15 USDT]",
    "همه دارایی‌های آزاد از قبل USDT بودند.": "All available assets were already held in USDT.",
    "وضعیت ربات: Active — در حال پایش بازار و اجرای معاملات.": "Bot Status: Active — Monitoring market and executing orders.",
    "وضعیت ربات: فعال — در حال پایش بازار و اجرای معاملات.": "Bot Status: Active — Monitoring market and executing orders.",
    "چراغ آزمایش: در حال آزمایش...": "Test Status: Testing...",
    "برای اتصال کلیدهای صرافی و آزمایش دسترسی، داشتن Active Subscription در سامانه الزامی است.": "An active subscription is required to connect and test exchange keys.",
    "ربات متوقف شد.": "Bot stopped.",
    "متصل به حساب @": "Connected to account @",
    "اشتراک VIP Active": "VIP Subscription Active",
    "اشتراک VIP فعال": "VIP Subscription Active",
    "حساب فیوچرز": "Futures Account",
    "وضعیت: کلید": "Status: Key",
    "لطفاً API Key و Secret Key را وارد کنید.": "Please enter both API Key and Secret Key.",
    "Active (شامل شده در پلن)": "Active (Included in plan)",
    "فعال (شامل شده در پلن)": "Active (Included in plan)",
    "چراغ ذخیره: Pending آزمایش": "Save Status: Awaiting Test",
    "برای Active‌سازی و اجرای ربات معامله‌گر، داشتن Active Subscription در سامانه الزامی است.": "An active subscription is required to run the automated bot.",
    "برای فعال‌سازی و اجرای ربات معامله‌گر، داشتن Active Subscription در سامانه الزامی است.": "An active subscription is required to run the automated bot.",
    "وضعیت: آزمایش Failed —": "Status: Test Failed —",
    "و آخرین آزمایش Successful بوده است.": "and the latest test was successful.",
    "چراغ ذخیره: ذخیره شد": "Save Status: Saved",
    "با Successfulیت آزمایش شد. برای ذخیره نهایی «آزمایش و ذخیره» را بزنید.": "Tested successfully. Click 'Test & Save' for final confirmation.",
    "با موفقیت آزمایش شد. برای ذخیره نهایی «آزمایش و ذخیره» را بزنید.": "Tested successfully. Click 'Test & Save' for final confirmation.",
    "چراغ آزمایش: خطا": "Test Status: Error",
    "دارایی به USDT تبدیل شد.": "Assets converted to USDT.",
    "سیاست تبدیل 100% به USDT اجرا شد.": "100% USDT allocation policy applied.",
    ". برای آزمایش دوباره دکمه را بزنید.": ". Click button to re-test.",
    "ربات Active است": "Bot is Active",
    "ربات فعال است": "Bot is Active",
    "وضعیت ربات: خطا —": "Bot Status: Error —",
    "شروع ربات و تبدیل 100% به USDT": "Start Bot & Convert 100% to USDT",
    "دارایی در": "Assets on",
    "وضعیت: کلیدها با Successfulیت ذخیره و تایید شدند.": "Status: Keys verified and securely saved.",
    "وضعیت: کلیدها با موفقیت ذخیره و تایید شدند.": "Status: Keys verified and securely saved.",
    "تنظیمات اطلاع‌رسانی با Successfulیت ذخیره شد.": "Notification settings saved successfully.",
    "تنظیمات اطلاع‌رسانی با موفقیت ذخیره شد.": "Notification settings saved successfully.",
    "مانده قابل خواندن نیست:": "Balance unreadable:",
    "تبدیل 100% دارایی‌ها به USDT Failed بود.": "Failed to convert 100% assets to USDT.",
    "نامشخص": "Unknown",
    "کلیدی برای این صرافی متصل نشده است.": "No key configured for this exchange.",
    "چراغ آزمایش: اتصال تایید شد": "Test Status: Connection Verified",
    "اتصال صرافی نیازمند Active Subscription و افزونه ربات است": "Exchange integration requires an active subscription and bot add-on",
    "خطای صرافی": "Exchange Error",
    "در Vault ذخیره نشده است.": "Not saved in Vault.",
    "وضعیت: اتصال به": "Status: Connected to",
    "نیازمند اشتراک VIP": "Requires VIP Subscription",
    "نیازمند Active Subscription": "Requires Active Subscription",
    "نیازمند اشتراک فعال": "Requires Active Subscription",
    "چراغ آزمایش: نیازمند آزمایش": "Test Status: Requires Test",
    "در Vault ذخیره شده است": "Saved in Vault",
    "وضعیت ربات: متوقف.": "Bot Status: Stopped.",
    "خطا در Save Settings اطلاع‌رسانی": "Error saving notification settings",
    "خطا در ذخیره تنظیمات اطلاع‌رسانی": "Error saving notification settings",
}

def clean_all_script_fa():
    en_dirs = [
        repo_root / "backend" / "static" / "en",
        repo_root / "pages" / "en",
        repo_root / "pages" / "static" / "en"
    ]

    total_files = 0
    for ed in en_dirs:
        if not ed.exists():
            continue
        for p in ed.rglob("*.html"):
            content = p.read_text(encoding="utf-8", errors="ignore")
            orig = content
            
            for fa, en in sorted(ALL_SCRIPT_TRANSLATIONS.items(), key=lambda x: len(x[0]), reverse=True):
                content = content.replace(fa, en)
                fa_no_z = fa.replace("\u200c", "")
                fa_sp_z = fa.replace("\u200c", " ")
                content = content.replace(fa_no_z, en).replace(fa_sp_z, en)

            if content != orig:
                p.write_text(content, encoding="utf-8")
                total_files += 1

    print(f"Purged residual Persian in scripts across {total_files} files.")

if __name__ == "__main__":
    clean_all_script_fa()
