# فهرست 1 — باگ‌ها و ریسک‌های شناخته‌شده یا نامزد بررسی

**وضعیت این سند:** یافته‌های اولیه مبتنی بر بررسی‌های قبلی مخزن و Commitهای مشخص. هیچ‌کدام بدون بازبینی روی HEAD فعلی، بررسی Diff کامل و تست بازتولیدپذیر، باگ قطعی یا وضعیت FAIL محسوب نمی‌شوند.

## الزام پیش از استفاده
- ابتدا Branch و HEAD فعلی را ثبت کن.
- Commitهای ذکرشده را دوباره Fetch کن و Diff کامل را بخوان.
- بررسی 24 ساعت اخیر را دقیقاً برای 2026-11-14 17:30 UTC تا 2026-11-15 17:30 UTC انجام بده.
- تعداد Commitهای این بازه را از نتایج کامل و Pagination استخراج کن. گزارش عددی قبلی قابل اتکا به‌عنوان شمارش قطعی 24 ساعت نیست.
- اگر کد تغییر کرده یا Commit در شاخه دیگری است، این سند را به‌روز کن و منشأ هر نتیجه را بنویس.

---

## R-01 — پرداخت و افزونه ربات: ناسازگاری احتمالی مبلغ و حق دسترسی
**Commit مرجع:** `bc710bc3c9036bc1d6aadec75cf4425cf221aea4`
**فایل گزارش‌شده:** `backend/api/routes/subscription_routes.py`
**ریسک:** تغییر قیمت افزونه و مقادیر پیش‌فرض `has_bot_addon` ممکن است باعث فعال‌شدن ناخواسته افزونه یا اختلاف مبلغ دریافتی با حق دسترسی شود.

مواردی که باید در نسخه فعلی راستی‌آزمایی شوند:
- تغییر گزارش‌شده `addon_price_usdt` از 15 به 5.
- تغییر پیش‌فرض `has_bot_addon` در چند Request از False به True.
- محاسبه `verify_crypto_payment` با جمع `plan.base_price_usdt + (plan.bot_addon_price_usdt or 5)` و بررسی اینکه آیا انتخاب واقعی کاربر در مبلغ لحاظ می‌شود.
- ثبت `has_bot_addon=True` در مسیرهای Crypto و Store.
- اضافه‌شدن عنوان افزونه به `plan_title` در همه حالت‌ها.
- مسیر Store: مقایسه `price_usdt` و `price_toman` با مبلغ نهایی و Entitlement ثبت‌شده.

**تست‌ها:** خرید پلن بدون افزونه، خرید با افزونه، مبلغ اشتباه، callback تکراری، پرداخت ناقص، پرداخت ناموفق، اختلاف ارز/واحد، بازگشت وجه، تمدید و ارتقا. فقط Sandbox/Mock؛ هیچ پرداخت واقعی بدون مجوز.

## R-02 — جهت‌دهی RTL/LTR و زبان صفحات
**Commit مرجع:** `370ec871e553268adf0c4c0e3f122ba24cfc7b27`
**ریسک:** تغییر Selectorهای CSS به `html[dir="rtl"]` و `html[lang="fa"]` در کنار قواعد `direction:ltr!important;text-align:left` ممکن است چیدمان فارسی را برعکس یا ناسازگار کند.

**تست‌ها:** صفحات فارسی و انگلیسی، موبایل/دسکتاپ، فرم‌ها، منو، جدول، نمودار، مودال، اعداد، متن ترکیبی، زبان صفحه و تغییر Locale. computed styles و Screenshot در هر دو زبان ثبت شود.

## R-03 — بارگذاری Chart.js با defer
**Commit مرجع:** `0fb67c8a87b5bda7d8a67da71b4930498a68e74b`
**ریسک:** تغییر اسکریپت Chart.js به `defer` ممکن است ترتیب بارگذاری و اجرای کد مصرف‌کننده را دچار Race Condition کند.

**تست‌ها:** ترتیب Scriptها، خطاهای Console، بارگذاری سرد و گرم، اینترنت کند، صفحات دارای نمودار، fallback در نبود کتابخانه و چند نمودار هم‌زمان.

## R-04 — حذف ابزار Audit دارایی‌های Static
**Commit مرجع:** `168043a5b581abc66d04aa5548afc181799ac3a4`
**مسیر گزارش‌شده:** `tools/audit_static_assets.py`
**ریسک:** حذف ابزار بررسی broken static assets و localhost URL ممکن است Regression Check را حذف کرده باشد.

**تست‌ها:** بررسی وجود جایگزین، ارجاعات به فایل‌های حذف‌شده، مسیرهای Static، لینک localhost در Build/Production، CI و اسکریپت‌های مستندات.

## R-05 — پوشش ناقص زیرپوشه‌ها در Translator
**مسیر گزارش‌شده:** `tools/translator/sync_daemon.py`
**ریسک نامزد:** استفاده از `os.listdir` ممکن است فقط فایل‌های سطح اول را پوشش دهد و HTMLهای زیرپوشه‌ها از چرخه ترجمه جا بمانند.

**تست‌ها:** ساختار چندسطحی Fixture، فایل‌های تکراری، Symlink، مسیرهای Unicode، فایل‌های بزرگ و محدودیت‌های مجاز. فقط در محیط آزمایشی و بدون بازنویسی Source.

## R-06 — دو موتور ترجمه و مسیر اجرایی مبهم
**مسیرهای گزارش‌شده:**
- `tools/translator/deep_engine.py`
- `tools/translator/engine.py`
- `tools/translator/sync_daemon.py`
- `tools/translator/runner.py`

**ریسک نامزد:** اتصال و نقش `DeepHybridTranslator` و موتور مبتنی بر واژگان/N-gram ممکن است روشن نباشد؛ احتمال اختلاف خروجی، حافظه یا مسیر اجرا.

**تست‌ها:** رسم Call Graph، شناسایی Entry Point، مقایسه خروجی روی Corpus آزمایشی، تعیین منبع حقیقت ترجمه و تست Idempotency.

## R-07 — Git automation در Translator
**مسیر گزارش‌شده:** `tools/translator/runner.py`
**ریسک:** اجرای خودکار Git add/commit/push به `origin/main` ممکن است فایل نامرتبط، فایل موقت، Secret یا تغییرات کاربر را منتشر کند.

**تست‌ها:** Dirty Working Tree، فایل Untracked، تغییر هم‌زمان کاربر، Secret Fixture، اجرای دوباره، قطع شبکه و Push ردشده. هیچ Push واقعی در این ممیزی مجاز نیست.

## R-08 — Android Product Flavors
**مسیر گزارش‌شده:** `android/app/build.gradle`
**ریسک:** دو Flavor با مقصدهای `IR` و `COM` ممکن است در Package ID، دامنه، امضا، Deep Link یا خروجی APK ناسازگار باشند.

**تست‌ها:** Build جداگانه هر Flavor، Package ID، App Label، Signing Config، WebView URL، assetlinks، Intent Filters، Deep Links، target SDK و نصب/ارتقای نسخه. Build فقط در محیط کنترل‌شده و بدون انتشار.

## R-09 — داده عملکرد و PNL
**ریسک نامزد:** احتمال اختلاط داده واقعی با مقدار نمونه، پایه یا Hard-coded در کارت‌ها و نمودارهای عملکرد.

**تست‌ها:** Data Lineage از منبع Backend تا UI، تفکیک Demo/Production، واحدها، ارز، منطقه زمانی، بازه روزانه/24h، جمع‌های جزئی و تطبیق مستقل. منطق و فرمول PNL یا پارامترهای معاملاتی مطلقاً تغییر نکنند.

## R-10 — دو دامنه و دو زبان
**دامنه‌های هدف گزارش‌شده:** `ibo-ts.ir` فارسی و `ibo-ts.com` انگلیسی.
**ریسک‌ها:** Canonical/Hreflang نادرست، Duplicate Content، Redirect Loop، Sitemap ناقص، Locale Switch نادرست، CSP/CORS ناسازگار، Asset URL اشتباه و مقصد Android نامتناسب.

**تست‌ها:** پاسخ HTTP، Redirect Chain، Canonical، hreflang reciprocity، Sitemap، robots، Metadata، Structured Data، Internal Links، زبان و جهت واقعی هر صفحه.

## R-11 — احراز هویت و نشست
**ریسک‌ها:** Google OAuth Callback، توکن/نشست، انقضا، Logout، CORS/CSP، Deep Link و افشای Secret.
**تست‌ها:** Login/Logout، Refresh، Expiry، Replay، CSRF/XSS، Redirect URI، خطاهای OAuth، دستگاه‌های مختلف و بررسی Log Redaction. تست نفوذ فقط در محدوده مجاز و محیط کنترل‌شده.

## R-12 — حذف یا تغییر ناخواسته قابلیت‌ها
**ریسک عمومی:** تغییرات معماری/دو دامنه‌ای/ترجمه ممکن است مسیرهای قدیمی، APIها، صفحات، تنظیمات یا امکانات را ناخواسته حذف یا غیرفعال کرده باشد.
**تست‌ها:** مقایسه Feature Inventory قبل/بعد، API Contract، Route Inventory، DB Schema و Regression Suite.

---

## قالب ثبت نتیجه هر ریسک

برای هر R-ID ثبت کن:
- Commit/Branch/HEAD بررسی‌شده
- فایل و شماره خطوط واقعی
- شرح رفتار فعلی
- مدرک مشاهده
- روش بازتولید
- Test ID و خروجی واقعی
- Severity و احتمال با دلیل
- وضعیت PASS/FAIL/BLOCKED/UNVERIFIED
- آیا به مجوز تغییر نیاز دارد؟ (در این مرحله پاسخ برای همه تغییرها «بله» است)

**مهم:** این سند فهرست فرضیه‌ها و ریسک‌های قابل بررسی است، نه اعلام وجود قطعی همه این باگ‌ها.
