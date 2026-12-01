# ممیزی جامع IBO-TS — از پایه تا همه پلتفرم‌ها

**تاریخ ممیزی:** ۲۸ نوامبر ۲۰۲۶ (۲۰۲۶-۱۱-۲۸)
**محل بررسی:** نسخهٔ زندهٔ VPS ویندوز در `C:\Users\Administrator\Downloads\IBO-TS` + وضعیت Git/GitHub
**دامنه‌ها:** `ibo-ts.com` (انگلیسی) و `ibo-ts.ir` (فارسی)
**روش:** بازرسی کد، اندازه‌گیری فایل‌ها، تست زندهٔ endpointها، خواندن دیتابیس، لاگ‌ها و سرویس‌ها. هیچ مقدار محرمانه‌ای چاپ نشده است.

---

## ۰) راهنمای شدت

| کد | معنا | اقدام |
|---|---|---|
| P0 | بحرانی — ریسک مالی/امنیتی/اعتباری فوری | همین هفته |
| P1 | بالا — اثر مستقیم روی کیفیت یا درآمد | ۲ تا ۴ هفته |
| P2 | متوسط — بدهی فنی و اتلاف | ۱ تا ۳ ماه |
| P3 | پایین — بهبود و پاک‌سازی | زمان‌بندی آزاد |

---

## ۱) خلاصهٔ مدیریتی

| # | حوزه | امتیاز (از ۱۰) | حکم کلی |
|---|---|---|---|
| ۱ | معماری و جداسازی سرویس‌ها | ۵.۵ | قابل قبول ولی تکراری و монolith |
| ۲ | کیفیت سیگنال و مدیریت ریسک | ۲.۵ | **بحرانی — انتظار ریاضی منفی** |
| ۳ | امنیت | ۶.۰ | پایهٔ خوب، شکاف در HSTS/CSP HTML و رازها |
| ۴ | پایداری و عملیات | ۴.۰ | ری‌استارت‌های زیاد، Healthcheck دروغین |
| ۵ | فرانت‌اند، PWA، SEO | ۵.۰ | دو دامنه با یک HTML؛ سئوی انگلیسی سمت کلاینت |
| ۶ | اندروید و استورها | ۶.۵ | پوستهٔ WebView سبک و درست، اما APK دانلود قدیمی |
| ۷ | پرداخت و افیلیت | ۷.۰ | تأیید واقعی و fail-closed؛ اما صفر تراکنش افیلیت |
| ۸ | مستندات و CI/CD | ۳.۵ | README از واقعیت عقب است؛ مسیر deploy ناسازگار |
| ۹ | بهینه‌سازی منابع | ۲.۰ | ~۴.۸ گیگابایت اتلاف روی دیسک |
| — | **میانگین کل** | **۴.۷** | **محصول جدی، اجرای ناپخته در لایهٔ سیگنال و عملیات** |

### ۱۰ ریسک اصلی (به ترتیب اولویت)

| # | ریسک | شدت | شاهد |
|---|---|---|---|
| ۱ | TP=۱٪ و SL=۱۰٪ → برد ۸۱٪ ولی Profit Factor=۰.۷ و بازده ۲۴ ساعته ‎-۱۴۰۰.۸٪ | P0 | `scanner_data/smart_analyzer_config.json` + `/api/v1/signals/performance` |
| ۲ | همهٔ گیت‌های ریسک خاموش و پوزیشن‌ها «بدون سقف» | P0 | `smart_analyzer.py:164-168` (`0 = unrestricted`) |
| ۳ | ادعای ۵۳۶۱ بازار ولی فقط ۱۵ نماد اسکن می‌شود | P0 | `smart_server.py:127-132` |
| ۴ | تبلیغ Sharpe=۱۲.۸۲ و برد ۹۴.۲٪ در حالی که دادهٔ زنده زیان‌ده است | P0 | `index.html` + `DashboardView.tsx:500,542,563` |
| ۵ | حلقهٔ بی‌پایان Hermes هر ۲ دقیقه + داشبورد و Gateway خاموش | P1 | `logs/watchdog.log` + `hermes status` |
| ۶ | ۴.۸GB اتلاف دیسک؛ `.git` تنها ۲.۲۴GB | P1 | اندازه‌گیری مستقیم |
| ۷ | `/health` و `/` هر دو ۲۰۰ برمی‌گردانند؛ healthcheck کور | P1 | تست زنده |
| ۸ | دو GA4 و دو GTM هم‌زمان روی هر دو دامنه → دوبار شمارش | P1 | `index.html:260-297` |
| ۹ | ماژول‌های مرده و دو نسخهٔ کامل فرانت‌اند | P2 | `backend/static` + `pages` |
| ۱۰ | APK دانلود ۲۵۹KB در مقابل ریلیز ۱۳۶KB؛ deploy به مسیر لینوکسی | P2 | `backend/static/downloads` + workflow |

---

## ۲) مخزن، GitHub و بهداشت کد

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | مخزن خصوصی است؛ API بدون احراز هویت ۴۰۴ می‌دهد | `github.com/ibo-ts/IBO-TS` | — | محدودیت ممیزی آنلاین | استفاده از `gh auth` یا توکن در CI |
| ۲ | `main` محلی ۳ کامیت جلوتر از `origin/main` | `871098d`, `b7e1e1e`, `717550b` vs `d654ae1` | P1 | احتمال از دست رفتن کار | push و محافظت از برنچ |
| ۳ | README به مخزن `irancoincfb-star/IBO-TS` اشاره می‌کند که ۴۰۴ است | `README.md` | P2 | لینک شکسته و اعتبار | اصلاح به `ibo-ts/IBO-TS` |
| ۴ | README از Docker، `docker-compose.yml` و `.devcontainer` حرف می‌زند؛ هیچ‌کدام وجود ندارد | `README.md:13,28,32,70-72` | P1 | نصب‌پذیری شکسته | یا حذف یا ساخت واقعی |
| ۵ | ۶۸۴۸ فایل ردیابی‌شده شامل ZIP آرشیو ۴۵.۵MB | `archives/2026-11-23_...zip` | P2 | حجیم‌شدن clone | Git LFS یا حذف از تاریخ |
| ۶ | `Hermes-Setup.exe` ۷.۹MB داخل مخزن | ریشهٔ مخزن | P2 | باینری نامرتبط در سورس | حذف و انتقال به Releases |
| ۷ | `.git` برابر ۲.۲۴GB با ۵ پک (۲.۰۵GiB) | `git count-objects -vH` | P1 | clone/backup کند | `git gc` + پاک‌سازی تاریخ |
| ۸ | دو virtualenv هم‌زمان: `.venv` ۵۰۴MB و `backend/.venv` ۵۳۰MB | اندازه‌گیری | P2 | ۱GB اتلاف | یکی‌سازی |
| ۹ | `archives/` برابر ۷۸۲.۶MB و ۵۶۸۵ فایل | اندازه‌گیری | P2 | اتلاف دیسک | retention و آرشیو سرد |
| ۱۰ | پیام‌های کامیت تکراری «chore(sync)» | `git log` | P3 | تاریخچهٔ غیرقابل‌ردیابی | Conventional Commits |

---

## ۳) معماری، سرویس‌ها و وضعیت زنده

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | ۵ سرویس فعال: Backend، Scanner، Nginx، Cloudflared، Watchdog | `Get-Service IBO-TS-*` | — | معماری native بدون Docker | حفظ و مستندسازی |
| ۲ | ۳ سرویس غیرفعال: AutoGit، MultiDomainSync، Orchestrator | همان | P2 | قابلیت‌های نیمه‌کاره | حذف یا فعال‌سازی هدفمند |
| ۳ | Backend حدود ۳۸۳MB و Scanner حدود ۱٬۰۰۷MB RSS | `Win32_Process` | P1 | مصرف حافظهٔ بالا | پروفایل حافظه و محدودسازی |
| ۴ | Nginx با `worker_processes 1` | `nginx-windows.conf:1` | P2 | گلوگاه در بار بالا | `auto` و تست بار |
| ۵ | Redis نصب نیست؛ Rate Limit روی `memory://` | `rate_limiter.py` + پورت ۶۳۷۹ بسته | P1 | محدودیت per-process و دورزننده | Redis یا محدودیت لبه |
| ۶ | اسکنر嵌入式 خاموش است ولی هر ۱۵ ثانیه اسکنر مستقل را probe می‌کند | `EMBEDDED_SCANNER_ENABLED=0` + `scanner_service.py` | P2 | بیداری بی‌مورد | حذف کامل مسیر embedded |
| ۷ | `/servertoserver/` به پورت ۸۷۶۵ پروکسی می‌شود و ۵۰۲ می‌دهد | `nginx-windows.conf:257-273` + تست زنده | P1 | سطح حملهٔ مرده و خطای عمومی | حذف route یا اجرای سرویس |
| ۸ | self-ping خاموش است ولی کد پیش‌فرض هر ۲۴۰ ثانیه `/api/v1/health` را می‌زند | `app.py:70-96` | P3 | رفتار متناقض | حذف کد مرده |
| ۹ | بنر نسخه در `main.py` هنوز `v2.3.2` است | `backend/main.py` | P3 | سردرگمی عملیاتی | از یک منبع نسخه بخواند |
| ۱۰ | کامنت `app.py` از volume داکر حرف می‌زند | `app.py:3` | P3 | مستندات گمراه‌کننده | اصلاح |

---

## ۴) بک‌اند (FastAPI)

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | ۱۴۸ فایل پایتون و حدود ۲۳۱ route | شمارش | — | سطح API بزرگ | حفظ inventory خودکار |
| ۲ | `signals_routes.py` ۸۳KB، `admin_config_routes.py` ۶۷KB، `subscription_routes.py` ۶۵KB | اندازه‌گیری | P1 | مونولیت و ریسک تغییر | شکستن به سرویس‌های دامنه‌ای |
| ۳ | ۵ ماژول ایمیل: `email_service`, `resend_mailer`, `cloudflare_email`, `direct_mailer`, `brevo_mailer` | شمارش | P2 | مسیرهای موازی و باگ | یک facade واحد |
| ۴ | `brevo_mailer.py` صفر بایت است | اندازه‌گیری | P3 | فایل مرده | حذف |
| ۵ | ۱۱ ماژول تلگرام | شمارش | P2 | پیچیدگی و تکرار | ادغام در یک سرویس |
| ۶ | ۵ حلقهٔ پس‌زمینه داخل پروسهٔ API: Telegram، AutoTrader، انقضای اشتراک، پالس ساعتی، تسویهٔ افیلیت | `app.py:96-115` | P1 | ریسک توقف کل API | worker جدا |
| ۷ | `social_trading.py` در app ثبت نشده و کاملاً مرده است | `include_router` + `refs=0` | P2 | کد و باگ بی‌استفاده | حذف |
| ۸ | `vector_routes` ثبت شده ولی جدول `vector_documents` صفر رکورد دارد | DB + `app.py` | P2 | API بدون داده | حذف یا seed واقعی |
| ۹ | `voice_service`, `essay_generator`, `vector_store`, `vector_memory`, `vector_seed`, `admin_logs_service`, `database_postgres` ارجاع صفر یا یک دارند | تحلیل import | P2 | بدهی فنی | حذف/ادغام |
| ۱۰ | ۲۶۶ تست: ۲۵۶ سبز، **۸ قرمز**، ۲ skip در ۵:۱۶ | `pytest -q` با venv | P1 | رگرسیون واقعی در خرید/تلگرام/اتوتریدر | رفع ۸ تست قرمز پیش از انتشار |
| ۱۱ | `/api/v1/health` وجود ندارد؛ `/health` همان SPA را با ۲۰۰ برمی‌گرداند | تست زنده | P0 | مانیتورینگ کور | health واقعی با DB/Scanner |
| ۱۲ | `/docs` و `/openapi.json` در تولید ۲۰۰ و HTML SPA برمی‌گردانند | تست زنده | P2 | ۴۰۴ پنهان و سردرگمی | ۴۰۴ واقعی برای مسیرهای ناشناخته |
| ۱۳ | CORS محدود و درست است | `ALLOWED_ORIGINS` | — | نکتهٔ مثبت | حفظ |
| ۱۴ | `allow_origin_regex` هر پورت localhost را می‌پذیرد | `app.py` | P3 | ریسک کم | محدود به پورت‌های مشخص |

### ۴-۱) تست‌های قرمز (خروجی واقعی اجرا)

| # | تست | پیام/ریشه | شدت |
|---|---|---|---|
| ۱ | `scratch/test_com_white_screen.py::test_com` | خطای اجرای async در harness | P2 |
| ۲ | `scratch/test_pages_serving.py::test_pages_server` | سرو نشدن pages | P2 |
| ۳ | `test_email_hardcore_5x.py::...burn_rate_velocity_alarm_trigger` | آلارم Burn-rate فعال نمی‌شود | P1 |
| ۴ | `test_system_reporter.py::...percentage_indicators` | قالب پالس ساعتی درصدی نیست | P1 |
| ۵ | `test_telegram_stage_d.py::...owner_channel_creation_stats_and_security_guards` | گاردهای کانال مالک | P1 |
| ۶ | `test_verified_bugs_2levels.py::...auto_trader_multi_exchange_and_no_permanent_lockout` | قفل دائمی/چند صرافی | P0 |
| ۷ | `test_verified_bugs_2levels.py::...financial_numerals_consistency` | ناسازگاری اعداد فارسی/انگلیسی | P2 |
| ۸ | `test_verified_bugs_2levels.py::...myket_apk_vs_web_dom_isolation` | جداسازی DOM مایکت/وب | P1 |
| ۹ | `test_verified_bugs_2levels.py:1517` | نبود `setMethod('store')` در `PurchaseModal` | P1 |

---

## ۵) اسکنر و کیفیت سیگنال — **بحرانی‌ترین بخش**

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | TP پیش‌فرض ۱٪ و SL پیش‌فرض ۱۰٪ | `smart_analyzer_config.json`: `tp_pct=1.0`, `sl_pct=10.0` | P0 | نسبت ریسک به بازده ۱:۱۰ | TP/SL مبتنی بر ATR و بک‌تست |
| ۲ | نتیجهٔ زندهٔ ۲۴ ساعت: ۳۴۰۷ معامله، برد ۸۱.۱٪، PF=۰.۷، بازده ‎-۱۴۰۰.۸٪ | `/api/v1/signals/performance?timeframe=24h` | P0 | زیان سیستماتیک | توقف انتشار تا اصلاح |
| ۳ | روز ۱۱/۲۷: ۲۴۳۲ معامله و ‎-۱۱۰۲.۶۲٪؛ روز ۱۱/۲۸: ۹۷۵ معامله و ‎-۲۹۸.۲۱٪ | همان API | P0 | تأیید زیان مستمر | کاهش فرکانس و فیلتر کیفیت |
| ۴ | `strictness_percent=0` یعنی حداکثر سیگنال و حداقل فیلتر | config | P0 | نویز بالا | حداقل ۵۰ و پله‌ای |
| ۵ | `required_grade_contains=""` و در هر سیکل به‌زور بازنویسی می‌شود | `continuous_scanner.py:139-140` | P0 | فیلتر گرید عملاً خاموش | حذف override |
| ۶ | `post_close_cooldown_seconds=0` و بازنویسی هر سیکل | همان + config | P0 | overtrading | کول‌داون اجباری |
| ۷ | `max_open_trades_per_symbol=0`, `max_concurrent_open_positions=0`, `max_same_direction_open=0` = بدون سقف | `smart_analyzer.py:164-168` | P0 | ریسک انباشت | سقف عددی واقعی |
| ۸ | گیت‌های BTC macro، microstructure، EV، drawdown و AI vetting همه `false` | config | P0 | هیچ ترمزی فعال نیست | فعال‌سازی تدریجی |
| ۹ | `ai_fail_open=true` | config | P1 | در خطای AI سیگنال رد نمی‌شود | fail-closed |
| ۱۰ | فقط ۱۵ نماد هاردکد اسکن می‌شود | `smart_server.py:127-132` | P0 | ادعای ۵۳۶۱ بازار نادرست | discovery واقعی + whitelist |
| ۱۱ | `total_markets=5361` فقط تعداد بازارهای Bitunix است، نه نمادهای اسکن‌شده | `/api/v1/signals/engine-status` | P0 | گمراه‌کننده در UI | تفکیک «بازار» و «نماد اسکن‌شده» |
| ۱۲ | فقط Bitunix منبع داده است؛ ۱۸ صرافی فقط برای اجرا هستند | `smart_server.py:114` | P1 | تک‌منبع و ریسک قطعی | منبع دوم (Binance/Bybit) |
| ۱۳ | استراتژی‌های `demo_strategy.py` و `placeholder_user_strategy.py` در مخزن | `scanner/strategies/` | P2 | سیگنال نمایشی | حذف از production |
| ۱۴ | `scanner.log` ۲۳۴.۷MB و ۱٬۰۸۱٬۱۸۶ خط، بدون rotation | اندازه‌گیری | P1 | I/O و دیسک | RotatingFileHandler + retention |
| ۱۵ | ۱۲٬۴۱۲ ری‌استارت `portfolio_monitor`، ۶٬۵۴۲ ری‌استارت `background_scanner`، ۹۸۳ ری‌استارت `price_feed` | تحلیل `scanner.log` | P1 | ناپایداری حلقه‌ها | رفع staleness و بودجهٔ زمان |
| ۱۶ | فاز ۱ به‌مدت ۱۵ دقیقه `strictness=15` را هاردکد می‌کند | `smart_server.py:194-215` | P2 | رفتار غیرقابل پیش‌بینی در استارت | قابل تنظیم و لاگ شفاف |
| ۱۷ | خروجی‌ها: `detected_signals.json` ۱۳۱.۹MB و `live_trades.json` ۱۰۱.۲MB | اندازه‌گیری | P1 | parse سنگین | JSONL + ایندکس + پاک‌سازی |
| ۱۸ | ۲۵۰ سیگنال منتشرشده در برابر ۷۶۶ ارزیابی | engine-status | P2 | نرخ تبدیل پایین | تحلیل قیف |

---

## ۶) فرانت‌اند، PWA، دو دامنه و SEO

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | هر دو دامنه دقیقاً یک HTML ۲۶KB با `lang="fa" dir="rtl"` می‌گیرند | تست زنده + `index.html:2` | P1 | کرالر انگلیسی، فارسی می‌بیند | SSR/استاتیک جدا برای `.com` |
| ۲ | عنوان و متای استاتیک فارسی است؛ سوییچ انگلیسی با JS انجام می‌شود | `index.html:58-69` | P0 | SEO انگلیسی تقریباً صفر | pre-render دو نسخه |
| ۳ | canonical و hreflang در کلاینت اصلاح می‌شوند | `index.html:11-30` | P2 | اتکا به JS | مقدار درست از سرور |
| ۴ | هر دو GA4 (`G-XE3NG3M502` و `G-VSQ9QVPZ1B`) روی هر دو دامنه لود می‌شوند | `index.html:261-278` | P1 | دوبار شمارش + دادهٔ آلوده | شرطی‌سازی سمت سرور |
| ۵ | هر دو GTM استاتیک لود می‌شوند و بعد یکی با JS تزریق می‌شود | `index.html:263-285` | P1 | دو کانتینر و اسکریپت تکراری | فقط یک GTM per domain |
| ۶ | `manifest.json` برای هر دو دامنه `lang=fa-IR, dir=rtl` است | `backend/static/manifest.json` | P2 | PWA انگلیسی نادرست | manifest جدا |
| ۷ | Service Worker نسخهٔ `v3.7.0` و کش `/` دارد؛ نسخهٔ اپ ۲.۶.۱ است | `sw.js:7` | P2 | کهنگی نسخه | نسخه‌بندی خودکار |
| ۸ | دو فونت Vazirmatn در لیست کش تکراری است | `sw.js:14-17` | P3 | کش اضافی | حذف تکرار |
| ۹ | ۱٬۱۲۷ فایل نماد (۱۸.۱MB) در `frontend/public` و کپی در `backend/static` و `pages` | شمارش | P1 | ~۳۶MB تکرار | CDN یا یک منبع |
| ۱۰ | `pages/` تقریباً کپی کامل `backend/static/` است (۲۴۷۴ vs ۲۴۵۵ فایل) | اندازه‌گیری | P1 | دو منبع حقیقت | یکی‌سازی build |
| ۱۱ | سه بیلد قدیمی در `pages/assets` باقی مانده | بازرسی قبلی | P2 | سردرگمی کش | پاک‌سازی |
| ۱۲ | `frontend/src` (React) و `backend/static/app.js`/`template.js` (legacy) هم‌زمان وجود دارند | فایل‌ها | P2 | نگهداری دوگانه | حذف legacy |
| ۱۳ | `EnglishOverlay` با `MutationObserver` کل DOM را ترجمه می‌کند | `frontend/src/i18n/EnglishOverlay.tsx` | P2 | هزینهٔ CPU در موبایل | i18n واقعی |
| ۱۴ | KPIهای جایگزین هاردکد: `+45,403.4%`, `94.2%`, `12.82` | `DashboardView.tsx:500,542,563` | P0 | نمایش عدد جعلی در خطا | حالت خالی/خطا |
| ۱۵ | ادعای «Sharpe 12.82» ۷ بار در HTML | `index.html` | P0 | ریسک اعتباری/حقوقی | حذف یا برچسب «بک‌تست» |
| ۱۶ | ادعای «۱۸ صرافی» با ۱۸ آداپتور ثبت‌شده هم‌خوان است | `exchanges/registry.py` | — | نکتهٔ مثبت | حفظ شفافیت |
| ۱۷ | PWA push صفر مشترک دارد | DB `push_subscriptions=0` | P2 | قابلیت بی‌استفاده | حذف یا کمپین |
| ۱۸ | `assetlinks.json` روی هر دو دامنه ۲۰۰ و اثر انگشت درست | تست زنده | — | نکتهٔ مثبت | حفظ |

---

## ۷) اندروید و استورها

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | ۱۰ فلیور: bazaar, myket(ir), charkhoneh, com, uptodown, apkpure, aptoide, huawei, samsung, xiaomi | `android/app/build.gradle` | — | پوشش گسترده | حفظ |
| ۲ | همهٔ فلیورها `applicationId=com.ibots.trading` دارند | همان | P2 | نصب روی هم و ابهام استور | تصمیم آگاهانه + مستندسازی |
| ۳ | فلیور `ir` در output به `ibo-ts_myket.apk` تغییر نام می‌دهد | همان | P3 | نام‌گذاری گیج‌کننده | فلیور `myket` مستقل |
| ۴ | APKها پوستهٔ WebView ۱۳۶KB با `classes.dex` ۴۷KB هستند | باز کردن ZIP | — | سبک و کم‌ریسک | حفظ |
| ۵ | نسخهٔ داخل APK بازار `2.6.1` است ولی پیش‌فرض Gradle `2.6.0` | `AndroidManifest` + `build.gradle` | P2 | عدم تطابق منبع | تک‌منبع نسخه |
| ۶ | `versionCode` پیش‌فرض ۲۰۶۰۰ و گارد CI حداقل ۲۰۳۱۰ | `build.gradle` + workflow | — | نکتهٔ مثبت | حفظ |
| ۷ | امضای v1 + v2/v3 وجود دارد | بررسی بایت‌ها | — | نکتهٔ مثبت | حفظ keystore |
| ۸ | APK دانلود عمومی ۲۵۹٬۳۹۱ بایت و قدیمی‌تر از ریلیز ۱۳۶KB است | `backend/static/downloads/ibo-ts-trader.apk` | P1 | کاربر نسخهٔ متفاوت می‌گیرد | deploy اتمیک و checksum |
| ۹ | `pages/downloads` کپی همان فایل قدیمی است | اندازه‌گیری | P1 | تکرار خطا | یکی‌سازی |
| ۱۰ | فالبک WebView: `.ir` → `.com` → `landing.ibo-ts.ir` | `MainActivity.java:544-557` | P2 | مسیر پشتیبان وابسته به دامنه | تست خودکار فالبک |
| ۱۱ | مجوز `PAY_THROUGH_BAZAAR` فقط در APK بازار دیده شد | manifest | — | تفکیک درست | حفظ |
| ۱۲ | فلیورهای OEM همان WebView هستند و billing بومی ندارند | build.gradle | P2 | انتظار نادرست استور | برچسب «Companion» |
| ۱۳ | CI ده APK می‌سازد و آپلود می‌کند | `build-release.yml` | — | نکتهٔ مثبت | افزودن checksum |

---

## ۸) پرداخت، افیلیت، ایمیل، تلگرام و AI

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | تأیید on-chain واقعی برای TRC20/BEP20/TON با گیرنده، مبلغ و ۱۰ تأیید | `subscription_routes.py:283-420` | — | نکتهٔ مثبت قوی | حفظ و تست دوره‌ای |
| ۲ | تأیید Bazaar/Myket سمت سرور و fail-closed | `subscription_routes.py:1186-1335` | — | نکتهٔ مثبت | حفظ |
| ۳ | BazaarPay و Myket Direct IAP پیاده‌سازی شده | همان: 989-1079 | — | درآمد وب | تست end-to-end |
| ۴ | کمیسیون افیلیت ۱۵٪ + رزرو ۱۶٪ + تسویهٔ ۲۳:۰۰ + Trybit | `affiliate_settlement_scheduler.py` | — | طراحی کامل | حفظ |
| ۵ | اما `affiliate_referrals=0` و `affiliate_payouts=0` | DB | P1 | قابلیت هرگز استفاده نشده | کمپین یا حذف |
| ۶ | کیف‌پول پیش‌فرض مالک در کد هاردکد است | `OWNER_PAYOUT_WALLET` default | P1 | ریسک انتقال اشتباه | الزام env و اعتبارسنجی |
| ۷ | ۵ ماژول ایمیل و صفر رکورد `outbound_email_logs` | DB + کد | P2 | مسیرهای موازی | یکپارچه‌سازی + لاگ |
| ۸ | تفکیک ایمیل `.com`/`.ir` و قالب‌های React درست است | `email_templates.py` | — | نکتهٔ مثبت | حفظ |
| ۹ | ۱۱ ماژول تلگرام؛ Gateway خاموش و خطای «Chat not found» | `hermes status` + لاگ‌ها | P1 | اعلان‌ها نمی‌رسند | پیکربندی مجدد chat_id |
| ۱۰ | `is_ai_configured=false` چون فقط کلید OpenRouter شمرده می‌شود، با وجود `GEMINI_API_KEY` | `ai_explainer.py:345` | P1 | وضعیت نادرست | شمارش هر دو provider |
| ۱۱ | `get_current_active_engine` همیشه `status: ONLINE` برمی‌گرداند | `auto_switcher.py:135-142` | P1 | نمایش سبز جعلی | وضعیت واقعی + تست کلید |
| ۱۲ | `essay_generator` فقط از `gemini_reporter` ارجاع دارد؛ `voice_service` صفر ارجاع | تحلیل import | P2 | کد مرده | حذف |
| ۱۳ | جدول `vector_documents` صفر و ماژول‌های vector بدون ارجاع | DB | P2 | قابلیت مرده | حذف |
| ۱۴ | AutoTrader با صفر credential نمی‌تواند معامله کند | DB `user_exchange_credentials=0` | P0 | وعدهٔ اتوتریدر عملاً خاموش | onboarding واقعی |

---

## ۹) امنیت

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | `TUNNEL_TOKEN` واقعی در `.env` ریشه به‌صورت plaintext | فایل (gitignored) | P1 | ریسک نشت | Secret Manager + rotation |
| ۲ | `backend/.env` شامل کلیدهای Resend/Telegram/Bazaar/Myket/CryptoCloud/Google/VAPID | حضور کلیدها (بدون چاپ) | P1 | سطح حملهٔ بالا |最小 دسترسی + rotation دوره‌ای |
| ۳ | `/admin/` با Basic Auth محافظت می‌شود (۴۰۱) | تست زنده + nginx | — | نکتهٔ مثبت | افزودن 2FA/IP allowlist |
| ۴ | Hermes Dashboard روی ۹۱۱۹ خاموش است؛ پشت `/admin/` چیزی نیست | `hermes dashboard --status` | P1 | ادمین در دسترس نیست | راه‌اندازی و رفع خطا |
| ۵ | HTML بدون CSP و HSTS سرو می‌شود؛ CSP فقط روی API است | هدرهای زنده | P1 | XSS/clickjacking | CSP/HSTS در Nginx |
| ۶ | هدرهای امنیتی سه‌بار تکرار می‌شوند | `x-frame-options: DENY,DENY,DENY` | P2 | حجم و ابهام | یک لایه |
| ۷ | `Cache-Control: no-cache,no-cache,...` و `Vary` تکراری | هدر زنده | P3 | کیفیت کش | پاک‌سازی کانفیگ |
| ۸ | Rate Limit فقط حافظه‌ای؛ بدون Redis | پورت ۶۳۷۹ بسته | P1 | دورزدن با چند پروسه | Redis/لبه |
| ۹ | `/servertoserver/` عمومی و ۵۰۲ | تست زنده | P1 | سطح حملهٔ مرده | حذف |
| ۱۰ | مسیرهای ناشناخته ۲۰۰ SPA می‌دهند | `/docs`, `/openapi.json` | P2 | پنهان‌شدن ۴۰۴ | ۴۰۴ واقعی |
| ۱۱ | CORS محدود و بدون `*` | هدر/کد | — | نکتهٔ مثبت | حفظ |
| ۱۲ | اسکن کلید در باندل فرانت انجام شد؛ نشتی پیدا نشد | جستجوی الگو | — | نکتهٔ مثبت | اسکن در CI |

---

## ۱۰) عملکرد، منابع و هزینه

| # | یافته | حجم/عدد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | `.git` | ۲.۲۴GB | P1 | clone/backup | پاک‌سازی تاریخ |
| ۲ | `archives/` | ۷۸۲.۶MB / ۵۶۸۵ فایل | P2 | دیسک | retention |
| ۳ | `scanner_data/` | ۵۸۶.۷MB / ۹ فایل | P1 | I/O | rotation + JSONL |
| ۴ | `logs/` | ۷۱.۶MB / ۶۰۸۵ فایل | P1 | شلوغی | پاک‌سازی و سیاست |
| ۵ | دو venv | ۱٬۰۳۵MB | P2 | دیسک | یکی‌سازی |
| ۶ | `node_modules` | ۱۱۳.۹MB | P3 | طبیعی | حفظ |
| ۷ | `backend/static` + `pages` | ۹۴.۴MB / ۴۹۲۹ فایل | P1 | تکرار | یکی‌سازی |
| ۸ | ۱٬۵۷۸ فایل لاگ بک‌اند؛ ۱٬۵۳۶ ری‌استارت در ۱۱/۲۳ و ۱۱/۲۴ | شمارش | P1 | ناپایداری تاریخی | ریشه‌یابی و محدودسازی |
| ۹ | حلقهٔ Hermes هر ~۲ دقیقه؛ لاگ ۲۹۳KB | `watchdog.log` | P1 | CPU/لاگ بی‌فایده | حذف یا رفع |
| ۱۰ | Cloudflare HTML را `DYNAMIC` می‌دهد | هدر زنده | P3 | TTFB | کش لبه برای shell |

---

## ۱۱) داده و دیتابیس

| # | جدول | تعداد | تفسیر |
|---|---|---|---|
| ۱ | `users` | ۲۹ | پایهٔ کاربران کوچک |
| ۲ | `subscriptions` | ۸ | درآمد محدود |
| ۳ | `pricing_plans` | ۵ | کامل |
| ۴ | `email_otps` | ۱۶ | جریان OTP فعال |
| ۵ | `telegram_login_sessions` | ۱۸ | استفادهٔ تلگرام |
| ۶ | `user_exchange_credentials` | **۰** | اتوتریدر عملاً غیرفعال |
| ۷ | `affiliate_referrals` / `affiliate_payouts` | **۰ / ۰** | افیلیت هرگز اجرا نشده |
| ۸ | `push_subscriptions` | **۰** | PWA push مرده |
| ۹ | `vector_documents` | **۰** | RAG/Vector مرده |
| ۱۰ | `outbound_email_logs` | **۰** | لاگ ایمیل ارسالی نیست |
| ۱۱ | `telegram_automation_jobs` | ۵ | اتوماسیون تعریف‌شده |
| ۱۲ | `support_messages` | ۲ | پشتیبانی کم‌استفاده |

**نکته:** SQLite ۳۶۸KB برای این حجم مناسب است، اما `database_postgres.py` بدون استفاده، مسیر مهاجرت را نیمه‌کاره رها کرده است.

---

## ۱۲) CI/CD، دیپلوی و مستندات

| # | یافته | شاهد | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | سه workflow: build-release، ci-cd، deploy-cloudflare-pages | `.github/workflows` | — | پوشش خوب | حفظ |
| ۲ | CI تست بک‌اند و اسکنر و Alembic را اجرا می‌کند | `ci-cd.yml` | — | نکتهٔ مثبت | افزودن coverage |
| ۳ | Healthcheck لبه فقط `200` روی `/` را چک می‌کند | `ci-cd.yml` | P1 | سبز کاذب | چک `/api/v1/health` واقعی |
| ۴ | deploy APK به `/opt/ibo-ts/...` (لینوکس) است ولی VPS ویندوز | `build-release.yml` | P1 | deploy بی‌اثر | مسیر ویندوزی یا runner |
| ۵ | `continue-on-error: true` روی deploy | همان | P2 | شکست پنهان | حذف و alert |
| ۶ | Pages فقط اولین APK را برمی‌دارد (`head -n1`) | `deploy-cloudflare-pages.yml` | P1 | فلیور اشتباه | انتخاب صریح bazar/global |
| ۷ | پاک‌سازی کش Cloudflare با zone ID هاردکد | `ci-cd.yml` | P2 | شکنندگی | secret |
| ۸ | README از Docker/devcontainer حرف می‌زند ولی وجود ندارد | `README.md` | P1 | نصب شکسته | بازنویسی برای native |
| ۹ | README به مخزن مرده اشاره می‌کند | `README.md` | P2 | اعتبار | اصلاح |
| ۱۰ | مستندات Windows native پراکنده است | `AGENTS.md` | P2 | onboarding سخت | یک RUNBOOK |

---

## ۱۳) کارهای تکمیل‌شده اما بلااستفاده

| # | قابلیت | وضعیت کد | شاهد استفاده | حکم |
|---|---|---|---|---|
| ۱ | افیلیت ۱۵٪ + تسویهٔ خودکار | کامل | ۰ رکورد | بلااستفاده |
| ۲ | PWA Push | کامل | ۰ اشتراک | بلااستفاده |
| ۳ | Vector DB / RAG | کامل | ۰ سند | بلااستفاده |
| ۴ | Social Trading | کامل | route ثبت نشده | مرده |
| ۵ | Voice Service | کامل + تست | ۰ ارجاع | مرده |
| ۶ | Essay Generator | کامل | ۱ ارجاع جانبی | نیمه‌مرده |
| ۷ | Brevo/Direct Mailer | یکی صفر بایت | ۰ ارجاع | مرده |
| ۸ | PostgreSQL Adapter | کامل | ۰ ارجاع | مرده |
| ۹ | Embedded Scanner | کامل | خاموش | بلااستفاده |
| ۱۰ | OEM Flavorها | ساخته‌شده | بدون billing | نمایشی |
| ۱۱ | ۱۸ آداپتور صرافی | کامل | فقط Bitunix در اسکن | نیمه‌فعال |
| ۱۲ | `/servertoserver` | route فعال | ۵۰۲ | مرده |

---

## ۱۴) دمو / فیک / هاردکد / پلاسبولدر

| # | مورد | مکان | نوع | ریسک |
|---|---|---|---|---|
| ۱ | پروفایل‌های تریدر ماک | `social_trading.py:99-160` | Mock | فیک |
| ۲ | استراتژی دمو | `scanner/strategies/demo_strategy.py` | Demo | سیگنال نمایشی |
| ۳ | استراتژی پلاسبولدر | `scanner/strategies/placeholder_user_strategy.py` | Placeholder | سیگنال بی‌کیفیت |
| ۴ | KPI جایگزین `+45,403.4%` | `DashboardView.tsx:500` | Hardcoded | گمراه‌کننده |
| ۵ | KPI جایگزین `94.2%` | `DashboardView.tsx:542` | Hardcoded | گمراه‌کننده |
| ۶ | KPI جایگزین `12.82` | `DashboardView.tsx:563` | Hardcoded | گمراه‌کننده |
| ۷ | ادعای Sharpe 12.82 در متا | `index.html` | Marketing | ریسک حقوقی |
| ۸ | وضعیت `ONLINE` بدون کلید | `auto_switcher.py:141` | Fake status | اعتماد کاذب |
| ۹ | `is_ai_configured=false` با کلید Gemini | `ai_explainer.py:345` | Bug | گزارش نادرست |
| ۱۰ | `/health` با ۲۰۰ SPA | `app.py` catch-all | Fake health | مانیتورینگ کور |
| ۱۱ | ۱۵ نماد در برابر ۵۳۶۱ بازار | `smart_server.py:127` | Hardcoded | ادعای نادرست |
| ۱۲ | کیف‌پول پیش‌فرض مالک | `affiliate_settlement_scheduler.py` | Hardcoded | ریسک مالی |
| ۱۳ | نسخهٔ `v2.3.2` | `main.py` | Stale | سردرگمی |
| ۱۴ | `strictness=0` و گیت‌های خاموش | config | Config | ریسک مالی |

---

## ۱۵) تکرار و اتلاف پردازش

| # | مورد تکراری | نسخه‌ها | اثر | راه‌حل |
|---|---|---|---|---|
| ۱ | محیط پایتون | `.venv` + `backend/.venv` | ۱GB | یکی |
| ۲ | درخت فرانت‌اند | `backend/static` + `pages` | ۹۴MB | یکی |
| ۳ | باندل React | `backend/static/dist` + `pages/dist` | ۲MB | یکی |
| ۴ | نمادها | ۳ کپی ۱۸MB | ۵۴MB | CDN |
| ۵ | GA4/GTM | ۲+۲ تگ | دادهٔ آلوده | یکی per domain |
| ۶ | ماژول ایمیل | ۵ | نگهداری | facade |
| ۷ | ماژول تلگرام | ۱۱ | پیچیدگی | ادغام |
| ۸ | اسکنر | embedded + standalone | probe بی‌مورد | حذف embedded |
| ۹ | لاگ‌ها | ۶۰۸۵ فایل | I/O | rotation |
| ۱۰ | آرشیوها | ۷۸۲MB | دیسک | retention |

---

## ۱۶) نقشهٔ راه پیشنهادی

### P0 — همین هفته (توقف خون‌ریزی)
1. توقف انتشار سیگنال تا اصلاح TP/SL و فعال‌سازی گیت‌های ریسک.
2. حذف overrideهای `required_grade_contains` و `post_close_cooldown_seconds`.
3. تعیین سقف واقعی پوزیشن (per-symbol / concurrent / same-direction).
4. حذف KPIهای هاردکد و ادعای Sharpe از UI و متا.
5. Healthcheck واقعی `/api/v1/health` با DB + Scanner.
6. چرخش `TUNNEL_TOKEN` و انتقال به Secret Manager.
7. توقف حلقهٔ Hermes یا راه‌اندازی واقعی داشبورد.

### P1 — ۲ تا ۴ هفته
1. Discovery واقعی نمادها + منبع دادهٔ دوم.
2. Log rotation و retention برای `scanner.log` و `logs/`.
3. یکی‌سازی دو درخت فرانت‌اند و حذف بیلدهای قدیمی.
4. اصلاح GA/GTM دوگانه و pre-render انگلیسی `.com`.
5. Redis برای Rate Limit و worker جدا برای jobها.
6. اصلاح CI: health واقعی، deploy ویندوزی، انتخاب APK درست.
7. حذف ماژول‌های مرده و کاهش سطح API.

### P2 — ۱ تا ۳ ماه
1. مهاجرت به PostgreSQL و حذف SQLite در مقیاس.
2. بک‌تست و walk-forward برای استراتژی‌ها.
3. Observability (Prometheus/Grafana/Sentry).
4. HSTS + CSP روی HTML + WAF.
5. خودکارسازی انتشار استور و checksum.
6. حذف کامل قابلیت‌های بی‌استفاده یا بازاریابی واقعی برای آن‌ها.

---

## ۱۷) پیوست شواهد (نمونهٔ دستورها)

| # | بررسی | دستور/مسیر | نتیجه |
|---|---|---|---|
| ۱ | وضعیت سرویس‌ها | `Get-Service IBO-TS-*` | ۵ Running، ۳ Stopped |
| ۲ | عملکرد ۲۴ ساعته | `GET /api/v1/signals/performance?timeframe=24h` | ۳۴۰۷ معامله، PF ۰.۷، ‎-۱۴۰۰.۸٪ |
| ۳ | وضعیت اسکنر | `GET /api/v1/signals/engine-status` | ۵۳۶۱ بازار، ۲۵۰ خروجی، ۷۶۶ ارزیابی |
| ۴ | Health | `GET /health` و `/api/v1/health` | ۲۰۰ SPA و ۴۰۴ |
| ۵ | ادمین | `GET /admin/` | ۴۰۱ (Basic Auth) |
| ۶ | پل مرده | `GET /servertoserver/` | ۵۰۲ |
| ۷ | هدرها | `GET /` و `/api/v1/ai/engine-health` | HTML بدون CSP/HSTS؛ API با CSP |
| ۸ | دیتابیس | `sqlite3 data/vault.db` | ۲۹ کاربر، ۰ credential |
| ۹ | اسکنر لاگ | `scanner_data/scanner.log` | ۲۳۴MB، ۱.۰۸M خط |
| ۱۰ | Hermes | `hermes dashboard --status` | هیچ پروسه‌ای نیست |
| ۱۱ | APK | `releases/v2.6.1/*.apk` | ۱۰ فایل ~۱۳۶KB، امضای v1+v2/v3 |
| ۱۲ | تست‌ها | `pytest --collect-only` | ۲۶۶ تست |

---

**پایان گزارش.**
