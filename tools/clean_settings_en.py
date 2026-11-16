import re
from pathlib import Path

repo_root = Path(__file__).resolve().parent.parent

SETTINGS_REPLACEMENTS = [
    # DOM optgroups and placeholders
    ('<optgroup label="صرافی‌های بین‌المللی — فیوچرز (Futures)">', '<optgroup label="International Exchanges — Futures">'),
    ('<optgroup label="صرافی‌های ایرانی — اسپات (Spot)">', '<optgroup label="Iranian Exchanges — Spot">'),
    ('placeholder="API Key صرافی"', 'placeholder="Exchange API Key"'),
    ('placeholder="Secret Key صرافی"', 'placeholder="Exchange Secret Key"'),
    ('placeholder="Passphrase صرافی (اختیاری)"', 'placeholder="Exchange Passphrase (Optional)"'),
    ('aria-label="بستن پنجره"', 'aria-label="Close dialog"'),
    ('aria-label="نمایش/مخفی‌سازی"', 'aria-label="Toggle visibility"'),
    
    # Inline JS labels and toasts
    ("isIranian(id) ? 'اسپات (Spot)' : 'فیوچرز (Futures)'", "isIranian(id) ? 'Spot' : 'Futures'"),
    ("'بازار اجرا: ' + marketLabel(id)", "'Execution Market: ' + marketLabel(id)"),
    ("isIranian(id) ? '— اسپات' : '— فیوچرز'", "isIranian(id) ? '— Spot' : '— Futures'"),
    ("'چراغ ذخیره: ذخیره‌شده'", "'Save Status: Saved'"),
    ("'چراغ ذخیره: ذخیره نشده'", "'Save Status: Not Saved'"),
    ("'چراغ ذخیره: در انتظار آزمایش'", "'Save Status: Pending Test'"),
    ("'چراغ ذخیره: ناموفق'", "'Save Status: Failed'"),
    ("'چراغ ذخیره: ذخیره شد'", "'Save Status: Saved Successfully'"),
    ("'چراغ آزمایش: تایید شد'", "'Test Status: Verified'"),
    ("'چراغ آزمایش: نیازمند آزمایش'", "'Test Status: Requires Testing'"),
    ("'چراغ آزمایش: در حال آزمایش...'", "'Test Status: Testing in progress...'"),
    ("'چراغ آزمایش: اتصال تایید شد'", "'Test Status: Connection Verified'"),
    ("'چراغ آزمایش: خطا'", "'Test Status: Error'"),
    ("'وضعیت: کلید ' + saved.exchange_id + ' در Vault ذخیره شده'", "'Status: Key for ' + saved.exchange_id + ' is stored in Vault'"),
    ("'وضعیت: کلیدی برای صرافی ' + id + ' در Vault ذخیره نشده'", "'Status: No key stored for exchange ' + id + ' in Vault'"),
    ("'کلیدی برای این صرافی متصل نشده است.'", "'No API key connected for this exchange.'"),
    ("'مانده قابل خواندن نیست: '", "'Balance unreadable: '"),
    ("'دریافت پروفایل ناموفق بود: '", "'Profile fetch failed: '"),
    ("'فعال'", "'Active'"),
    ("'غیرفعال'", "'Inactive'"),
    ("'نامشخص'", "'Unknown'"),
    ("' روز'", "' days'"),
    ("فعال (شامل ربات)", "Active (Bot Included)"),
    ("اتصال صرافی نیازمند اشتراک فعال و افزونه ربات است", "Exchange connection requires an active subscription and bot add-on"),
    ("برای اتصال کلیدهای صرافی و استفاده از ربات تریدر الگوریتمی، لطفاً اشتراک خود را فعال کنید.", "To connect exchange keys and use the algorithmic trading bot, please activate your subscription."),
    ("مشاهده پلن‌ها و خرید اشتراک", "View Plans & Subscribe"),
    ("ربات فعال است", "Bot is Active"),
    ("شروع ربات و تبدیل 100% به USDT", "Start Bot & Convert 100% to USDT"),
    ("'وضعیت ربات: فعال — در حال پایش بازار و اجرای معاملات'", "'Bot Status: Active — Monitoring market and executing orders'"),
    ("'وضعیت ربات: متوقف.'", "'Bot Status: Stopped.'"),
    ("'وضعیت ربات: فعال. '", "'Bot Status: Active. '"),
    ("'وضعیت ربات: خطا — '", "'Bot Status: Error — '"),
    ("'وضعیت: اتصال به ' + id + ' با موفقیت آزمایش شد'", "'Status: Connection to ' + id + ' tested successfully'"),
    ("'وضعیت: کلیدها با موفقیت ذخیره و تایید شدند'", "'Status: Keys tested, verified and saved successfully'"),
    ("'وضعیت: آزمایش ناموفق — '", "'Status: Test failed — '"),
    ("'وضعیت: خطا — '", "'Status: Error — '"),
    ("'لطفاً API Key و Secret Key را وارد کنید.'", "'Please enter API Key and Secret Key.'"),
    ("'اتصال به صرافی با موفقیت آزمایش شد.'", "'Exchange connection tested successfully.'"),
    ("'کلیدها آزمایش، ذخیره و مانده حساب به USDT نمایش داده شد.'", "'Keys tested, saved, and account balance displayed in USDT.'"),
    ("'ربات با موفقیت فعال شد.'", "'Trading bot activated successfully.'"),
    ("'ربات متوقف شد.'", "'Trading bot stopped.'"),
    ("'شروع ربات ناموفق: '", "'Bot startup failed: '"),
    ("'نیازمند اشتراک فعال'", "'Active Subscription Required'"),
    ("'نیازمند فعال‌سازی افزونه ربات'", "'Bot Add-on Required'"),
    ("'شما اشتراک سیگنال‌ها را دارید و می‌توانید سیگنال‌ها را از تمامی بسترها دریافت فرمایید. برای اتصال صرافی و اجرای خودکار ربات، افزونه ربات را فعال کنید.'",
     "'You have an active signals subscription. To connect your exchange and run automated trading, please activate the bot add-on.'"),
    ("'برای اتصال کلیدهای صرافی و آزمایش دسترسی، داشتن اشتراک فعال در سامانه الزامی است.'",
     "'An active platform subscription is required to connect exchange keys and test access.'"),
    ("'برای فعال‌سازی و اجرای ربات معامله‌گر، داشتن اشتراک فعال در سامانه الزامی است.'",
     "'An active platform subscription is required to run the automated trading bot.'"),
    ("'اشتراک VIP فعال'", "'VIP Subscription Active'"),
    ("'نیازمند اشتراک VIP'", "'VIP Subscription Required'"),
    ("'متصل به حساب @'", "'Connected to @'"),
    ("'تنظیمات اطلاع‌رسانی با موفقیت ذخیره شد.'", "'Notification settings saved successfully.'"),
    ("'خطا در ذخیره تنظیمات اطلاع‌رسانی'", "'Error saving notification settings'"),
    ("'پوش‌نوتیفیکیشن استاندارد PWA فعال و توکن با موفقیت در سرور ثبت شد.'", "'PWA standard push notifications enabled and token registered.'"),
    ("'پوش‌نوتیفیکیشن مرورگر فعال شد.'", "'Browser push notifications enabled.'"),
    ("'مجوز نوتیفیکیشن مرورگر رد شد.'", "'Browser notification permission was denied.'"),
    ("'خطا در فعال‌سازی نوتیفیکیشن: '", "'Error enabling notifications: '")
]

targets = [
    repo_root / "backend" / "static" / "en" / "settings.html",
    repo_root / "pages" / "en" / "settings.html"
]

for t in targets:
    if t.exists():
        content = t.read_text(encoding="utf-8")
        for old, new in SETTINGS_REPLACEMENTS:
            content = content.replace(old, new)
        t.write_text(content, encoding="utf-8")
        print(f"Applied clean translations to {t}")
