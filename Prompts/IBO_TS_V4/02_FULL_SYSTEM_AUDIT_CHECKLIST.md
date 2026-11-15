# فهرست 2 — چک‌لیست کامل ممیزی سرتاسری IBO-TS

این چک‌لیست برای کشف نقص، ناسازگاری، ریسک امنیتی، Regression و شکاف تست است. اجرای آن در مرحله فعلی Read-only است. هیچ موردی مجوز تغییر کد یا منطق معاملاتی ایجاد نمی‌کند.

## 0. محدوده، نسخه و سلامت مخزن
- [ ] ثبت Repository، Branch، HEAD SHA و زمان بررسی
- [ ] ثبت Git status، staged/unstaged/untracked و فایل‌های کاربر
- [ ] شناسایی فایل‌های مخفی، Submodule، LFS، Generated و Vendor
- [ ] فهرست تمام پوشه‌ها و Entry Pointها
- [ ] شناسایی نسخه زبان‌ها، Runtimeها، Frameworkها و Package Managerها
- [ ] بررسی Lockfileها، وابستگی‌های مستقیم/غیرمستقیم و آسیب‌پذیری شناخته‌شده
- [ ] بررسی CI، Workflowها، Build Scriptها و Release Process
- [ ] مقایسه مستندات با واقعیت کد
- [ ] شناسایی کد مرده، فایل یتیم و ارجاع شکسته؛ بدون حذف

## 1. ممیزی چهار نسل Prompt و To-Do
- [ ] فهرست کامل V1، V2، V3 و V4 و همه زیرپوشه‌ها
- [ ] استخراج اولین تا آخرین پرامپت هر نسخه
- [ ] استخراج همه فازها، مراحل، خروجی‌ها، شروط و محدودیت‌ها
- [ ] تطبیق موردبه‌مورد To-Do با منبع اصلی
- [ ] شناسایی آیتم فراموش‌شده، تکراری، متناقض یا مبهم
- [ ] تعیین وضعیت هر آیتم با مدرک
- [ ] بازبینی دوم پس از اصلاح To-Do
- [ ] ارائه مرحله‌ای به کاربر و اخذ تصمیم در موارد مبهم
- [ ] رعایت ممنوعیت تغییر فازهای 1، 2 و 3 پرامپت V1
- [ ] عدم تغییر هرگونه استراتژی، PNL، پارامتر، مقدار، اسکنر، تحلیل و سیگنال

## 2. معماری و جریان داده
- [ ] Context Diagram و Component Diagram
- [ ] فهرست سرویس‌ها، فرآیندها، Workerها و زمان‌بندی‌ها
- [ ] نقشه جریان Request از UI تا API و DB
- [ ] شناسایی منبع حقیقت برای هر داده
- [ ] شناسایی Cache، Queue، Retry و Idempotency
- [ ] Timeout، Circuit Breaker و رفتار هنگام قطع وابستگی
- [ ] شناسایی Single Point of Failure
- [ ] سازگاری نسخه API و Schema
- [ ] مرز مسئولیت سرویس‌ها و وابستگی دوری

## 3. Frontend و UX
- [ ] Route و Page Inventory
- [ ] لینک‌های شکسته و مسیرهای غیرقابل دسترس
- [ ] فرم‌ها، Validation، خطاها و Loading State
- [ ] Responsive در موبایل، تبلت و دسکتاپ
- [ ] RTL فارسی و LTR انگلیسی
- [ ] فونت، فاصله، Contrast و Accessibility
- [ ] Dark/Light compatibility در جاهایی که پشتیبانی می‌شود
- [ ] رفتار منو، Modal، Toast، Dialog و Navigation
- [ ] Session Expiry و حالت Offline
- [ ] Console Error و Network Error
- [ ] جلوگیری از نمایش Demo Data در محیط واقعی
- [ ] عدم نمایش Secret در DOM، Local Storage یا Log

## 4. Backend و API
- [ ] فهرست همه Endpointها و HTTP Methodها
- [ ] Authentication و Authorization هر Endpoint
- [ ] Schema ورودی/خروجی و Validation
- [ ] Error Code و Error Message پایدار
- [ ] Rate Limit و Abuse Protection
- [ ] Pagination، Sorting و Filtering
- [ ] Timeout و Retry ایمن
- [ ] Idempotency برای عملیات حساس
- [ ] CORS، CSP و Security Headers
- [ ] Logging بدون Secret
- [ ] API Contract و سازگاری Backward Compatibility
- [ ] تست مثبت، منفی، مرزی و داده نامعتبر

## 5. احراز هویت و حساب کاربری
- [ ] Signup، Login، Logout و Password Reset
- [ ] Email Verification و کد یک‌بارمصرف
- [ ] Google OAuth و Callback
- [ ] Expiry، Refresh، Revocation و Session Invalidation
- [ ] Role/Permission و دسترسی Admin/User
- [ ] Brute Force و Rate Limit
- [ ] Account Enumeration
- [ ] CSRF، XSS، SSRF و Injection در محدوده مربوط
- [ ] نگهداری امن Secret و Token
- [ ] Redaction در Log و Error Reporting

## 6. پرداخت، اشتراک و افزونه
- [ ] تطبیق قیمت پلن در UI، Backend، Store SKU و رسید
- [ ] تطبیق واحد تومان/USDT و نرخ/مبنای تبدیل
- [ ] تفکیک انتخاب افزونه ربات از پلن پایه
- [ ] Entitlement دقیق بر اساس مبلغ و انتخاب واقعی کاربر
- [ ] اعتبارسنجی امضای Callback و تأیید سمت سرور
- [ ] Idempotency و جلوگیری از ثبت دوباره پرداخت
- [ ] پرداخت ناقص، ناموفق، منقضی و تکراری
- [ ] تمدید، ارتقا، تنزل، لغو و بازپرداخت
- [ ] تاریخ شروع/پایان و Timezone
- [ ] تطبیق تراکنش، رسید، Subscription و دسترسی
- [ ] آزمون Sandbox/Mock؛ بدون تراکنش واقعی

## 7. ربات و اتصال صرافی
- [ ] مسیر ثبت و ذخیره API Key/Secret
- [ ] رمزنگاری در حالت سکون و انتقال
- [ ] Scope و حداقل مجوز لازم
- [ ] تست اتصال فقط با مجوز Read-only در صورت امکان
- [ ] مدیریت خطا و قطع ارتباط صرافی
- [ ] Rate Limit و Retry
- [ ] جداسازی حساب‌ها و Tenantها
- [ ] عدم نشت کلید بین کاربران
- [ ] Emergency Stop و ثبت رخداد
- [ ] بررسی کنترل‌های سفارش بدون ارسال سفارش واقعی
- [ ] بررسی ریسک‌های Position/Leverage فقط Read-only
- [ ] عدم تغییر هیچ استراتژی، مقدار، پارامتر یا رفتار معاملاتی

## 8. موتور اسکنر، تحلیل، سیگنال و PNL — فقط ممیزی Read-only
- [ ] نقشه ورودی/خروجی و وابستگی‌های موتور
- [ ] بررسی Timeframeها و کیفیت داده ورودی
- [ ] بررسی Timestamp، Missing Data و Duplicate Candle
- [ ] بررسی مرزهای API صرافی و Rate Limit
- [ ] بررسی Consistency داده بین Scanner و UI
- [ ] بررسی Trace یک سیگنال از منبع تا نمایش
- [ ] بررسی منبع داده PNL و تطبیق آن با گزارش
- [ ] تفکیک داده نمونه از داده واقعی
- [ ] بررسی واحد، ارز، Precision و Timezone
- [ ] بررسی Logging و Monitoring بدون تغییر منطق
- [ ] هر تغییر احتمالی در Strategy/PNL/Parameters/Scanner ممنوع؛ فقط گزارش و ارجاع برای مجوز جداگانه

## 9. Translator و چندزبانه
- [ ] تعیین Source Language و Target Language
- [ ] فهرست تمام فایل‌های قابل ترجمه و استثناها
- [ ] پیمایش Recursive و پوشش زیرپوشه‌ها
- [ ] حفظ Placeholderها، Variableها و Template Syntax
- [ ] حفظ HTML، Attributeها، URLها، JavaScript و CSS
- [ ] عدم ترجمه کد، شناسه، نام محصول و کلیدهای داده
- [ ] Translation Memory و منبع حقیقت ترجمه
- [ ] Idempotency: اجرای دوباره نباید خروجی را خراب کند
- [ ] عدم بازنویسی Source
- [ ] مدیریت فایل حذف‌شده/تغییرنام‌یافته
- [ ] تشخیص ترجمه ناقص و متن مخلوط
- [ ] بررسی راست‌به‌چپ و چپ‌به‌راست
- [ ] مدیریت خطا، Retry، Resume و Checkpoint
- [ ] محدودیت حافظه، CPU و زمان
- [ ] تست‌های Unit/Integration/Regression

## 10. Git و اتوماسیون
- [ ] بررسی همه Git Hookها و Automationها
- [ ] ممنوعیت Add/Commit/Push خودکار به main
- [ ] بررسی Scope فایل‌های staged
- [ ] جلوگیری از Commit Secret، Temp و فایل کاربر
- [ ] توقف امن در Dirty Working Tree
- [ ] Branch اختصاصی و Pull Request
- [ ] Review و Approval قبل از Merge
- [ ] Rollback و بازیابی Commit
- [ ] Audit Trail برای عملیات خودکار
- [ ] هیچ اجرای مخرب Git مانند reset --hard یا clean بدون مجوز

## 11. Android و PWA
- [ ] Build مستقل هر Flavor
- [ ] Package ID، Version Code/Name و App Label
- [ ] Signing و Keystore بدون افشا
- [ ] WebView URL و Domain هر Flavor
- [ ] Deep Link و App Link
- [ ] assetlinks و Digital Asset Links
- [ ] Permissionها و حداقل دسترسی
- [ ] Offline، Cache و Service Worker
- [ ] Push Notification و بازشدن مقصد
- [ ] Back Navigation و وضعیت صفحه
- [ ] Network Security Config
- [ ] Target SDK و سازگاری دستگاه
- [ ] APK/AAB Artifact و Hash
- [ ] تست نصب، ارتقا و بازگشت نسخه
- [ ] هیچ انتشار Store بدون مجوز

## 12. دامنه‌ها، شبکه و SEO
- [ ] DNS و TLS هر دامنه
- [ ] Redirect و Canonical
- [ ] Hreflang دوطرفه و معتبر
- [ ] Sitemap و Robots
- [ ] صفحات قابل Index
- [ ] Duplicate Content
- [ ] Metadata و Open Graph
- [ ] Structured Data
- [ ] لینک‌های داخلی و Locale Switch
- [ ] CSP/CORS و Asset Origin
- [ ] بررسی پاسخ HTTP و Redirect Chain
- [ ] Analytics/Tag Manager/Consent و حریم خصوصی

## 13. دیتابیس و یکپارچگی داده
- [ ] Schema، Index، Constraint و Foreign Key
- [ ] Migrationها و ترتیب اجرا
- [ ] Backup/Restore و آزمون بازیابی
- [ ] Transaction و Atomicity
- [ ] داده یتیم و Duplicate
- [ ] Tenant Isolation
- [ ] Retention و حذف امن داده
- [ ] سازگاری نسخه اپلیکیشن با Schema
- [ ] عدم اجرای Migration یا تغییر داده در این مرحله

## 14. زیرساخت Windows و Deployment
- [ ] سرویس‌ها، Processها و Startup
- [ ] Windows Service/Task Scheduler/PowerShell Script
- [ ] پورت‌ها، Firewall و TLS
- [ ] مسیر فایل‌ها و Permissionها
- [ ] Environment Variables و Secret Store
- [ ] Health Check و Readiness
- [ ] Log Rotation و Disk Space
- [ ] Backup، Restore و Disaster Recovery
- [ ] Deployment و Rollback
- [ ] مانیتورینگ CPU/RAM/Disk/Network
- [ ] بررسی ادامه کار Backend بعد از بسته‌شدن IDE
- [ ] عدم فرض Ubuntu/Linux و عدم اجرای فرمان غیرمتناسب

## 15. کیفیت، تست و مشاهده‌پذیری
- [ ] Unit، Integration، Contract، E2E و Regression
- [ ] Coverage با توضیح محدوده و محدودیت
- [ ] Flaky Test و تکرارپذیری
- [ ] تست بار و ظرفیت فقط در محیط مجاز
- [ ] Error Tracking و Correlation ID
- [ ] Log، Metric و Trace
- [ ] Alert و Runbook
- [ ] تست Restore و Rollback
- [ ] مستندسازی روش بازتولید هر باگ

## 16. حریم خصوصی و امنیت
- [ ] Data Inventory و طبقه‌بندی داده
- [ ] Least Privilege
- [ ] Secret Scanning
- [ ] Dependency/Supply Chain Review
- [ ] کنترل دسترسی فایل و سرویس
- [ ] TLS و رمزنگاری داده حساس
- [ ] Log Redaction
- [ ] Backup Encryption
- [ ] Retention و رضایت کاربر
- [ ] Threat Model و Abuse Case
- [ ] گزارش آسیب‌پذیری بدون بهره‌برداری مخرب

## 17. تأیید و تحویل
- [ ] هر آیتم شناسه، وضعیت و مدرک دارد
- [ ] موارد FAIL دارای روش بازتولید هستند
- [ ] موارد BLOCKED/UNVERIFIED دلیل روشن دارند
- [ ] یافته‌های تکراری با ارجاع متقابل مشخص شده‌اند
- [ ] QA مستقل انجام شده
- [ ] To-Doها با منبع اصلی تطبیق نهایی شده‌اند
- [ ] گزارش مرحله‌ای به کاربر ارائه شده
- [ ] تغییرات ممنوع انجام نشده‌اند
- [ ] هیچ ادعای 100٪ بدون تعریف دامنه و تست وجود ندارد

## قاعده نتیجه‌گیری
تکمیل این چک‌لیست به معنای «بدون باگ بودن کل محصول» نیست. نتیجه فقط درباره دامنه، نسخه، محیط، زمان و تست‌های مستندشده معتبر است.
