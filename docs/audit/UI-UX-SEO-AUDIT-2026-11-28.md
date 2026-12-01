# ممیزی UI/UX، طراحی، SEO/GEO/AEO و پاسخگویی — IBO-TS

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **منابع:** اسکن استاتیک ۸۱ فایل (`docs/audit/scripts/analyze_frontend.py`) + تست زندهٔ دو دامنه
**قاعده:** «پاسخگویی» بر اساس خروجی واقعی اسکن است، نه حدس. مواردی که اسکن پوشش نداده صریحاً مشخص شدهاند.

---

## ۱) یافتههای UI/UX و یکپارچگی طراحی

| # | یافته | شاهد (عدد واقعی) | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | **هیچ Design Tokenای وجود ندارد**: تعداد `--var:` = 0 و تعداد `var()` = ۰ | خروجی اسکن | P1 | تغییر رنگ/فاصله نیاز به ویرایش دهها فایل دارد | معرفی CSS variables در یک فایل و جایگزینی تدریجی |
| ۲ | ۴۵ رنگ هگز متفاوت، پرتکرارترین: `#0284c7` × ۸۷، `#ffffff` × ۵۴، `#f8fafc` × ۴۷، `#64748b` × ۴۴، `#0f172a` × ۳۹ | اسکن | P1 | عدم هماهنگی رنگی | ۶–۸ token رنگی |
| ۳ | ۱۸+ استک فونت متفاوت: JetBrains Mono × ۴۴، Vazirmatn × ۱۶، Vazir × ۱۲، Inter × ۷، Outfit × ۶، و ترکیب تکراری `'Vazirmatn', 'Vazirmatn2', 'Vazir', 'Vazirmatn'` | اسکن | P1 | فونت در صفحات مختلف متفاوت است | ۲ استک: FA=Vazirmatn، EN=Inter |
| ۴ | شعاع گوشهها: `12px` × ۲۴، `6px` × ۱۵، `999px` × ۱۰، `16px` × ۱۰، `20px` × ۷، `14px` × ۵، `24px` × ۴، `9999px` × ۲ | اسکن | P2 | کارت/دکمهها یکدست نیستند | ۳ سطح: 6/12/16 + pill |
| ۵ | فقط **یک breakpoint** (620px) در اسکن یافت شد | اسکن | P1 | ریسپانسیو بودن کامل اثبات نشد | تست ۳۹۰/۷۶۸/۱۰۲۴/۱۴۴۰ با Playwright |
| ۶ | خواص جهتدار فیزیکی: `left:` × ۳۲، `right:` × ۲۹، `margin-left` × ۱۲، `margin-right` × ۱۲؛ خواص منطقی فقط × ۱ | اسکن | P1 | RTL/LTR شکننده | `margin-inline-start` و `padding-inline` |
| ۷ | ۴ فایل TSX دارای `<div onClick>`: `DashboardView` × ۱۴، `ExchangeMarquee` × ۲، `Header` × ۱، `NavigationMenuSheet` × ۱ | اسکن | P1 | غیرقابل دسترسی با کیبورد، نقض الزامات دسترسپذیری | تبدیل به `<button>` + aria-label |
| ۸ | تعداد `aria-*` تقریباً صفر در همین فایلها | اسکن | P2 | screen readerها کار نمیکنند | حداقل aria-label/rtl |
| ۹ | Rules مایکت: «رابط کاربری و ظاهر برنامه کاملاً مشابه یک اپلیکیشن استاندارد اندرویدی باشد… کاربر نباید احساس کند در حال مرور وبسایت است» | `myket_rules_quality.md:61-67` | P1 | **شرط انتشار وبویو** | هدر/فوتر/منوی بومیگونه در WebView |
| ۱۰ | Rules مایکت: «وبسایت باید Mobile Responsive باشد» | همان :۶۳ | P1 | **شرط انتشار** | تست viewport واقعی |
| ۱۱ | `backend/static` و `pages` دو درخت موازی (۱۱۹۴ vs ۱۲۰۱ فایل در subsets) | اسکن | P1 | دو منبع حقیقت | یکیسازیCI |

### ۱-۱) محتوای جعلی / هاردکد (P0 — **طبق دستور مالک فعلاً دست نزده میشود**)

| # | مکان | مقدار جعلی | نوع |
|---|---|---|---|
| ۱ | `frontend/src/services/performance.ts:108` | `Math.max(90.0, win_rate_pct)` | **جایگزینی.real data با کف جعلی** |
| ۲ | `frontend/src/services/performance.ts:113` | `Math.max(45403.4, cumulative_pnl_pct)` | ** زیان.real → سود جعلی** |
| ۳ | `frontend/src/services/performance.ts:115` | `Math.max(3.5, profit_factor)` | PF.real 0.7 → 3.5 |
| ۴ | `frontend/src/services/performance.ts:116-118` | `max_drawdown_pct=0.0`, `sharpe=Math.max(4.5,…)` | پنهانسازی دراوداون |
| ۵ | `frontend/src/services/performance.ts:110,121` | `worst_trade_pct=0.0`, `radar_scores=[92,…]` | مقادیر ثابت |
| ۶ | `frontend/src/services/dashboard.ts:35-38` | `94.2%`, `+45,403.4%`, `12.82` | مقادیر پیشفرض |
| ۷ | `frontend/src/components/dashboard/DashboardView.tsx:500,542,563` | همان سه مقدار بهعنوان fallback | نمایش عدد جعلی |
| ۸ | `frontend/src/components/performance/PerformanceView.tsx` | همان fallbackها | نمایش عدد جعلی |
| ۹ | `frontend/src/components/common/SplashScreen.tsx:102` | `SHARPE: 12.82` | اسپلش جعلی |
| ۱۰ | `backend/static/index.html` | «12.82» × ۷ بار در title/meta/JSON-LD | ادعای بازاریابی |
| ۱۱ | `frontend/src/tests/dashboard.test.ts` | `expect(kpi.sharpeRatio).toBe('12.82')` | تست، جعلی را تثبیت میکند |

> **یادآوری به مالک:** این بندها دقیقاً همان چیزیاند که گفتی «فعلاً دست نزن». در انتهای کار دوباره یادآوری میشود.

---

## ۲) ممیزی SEO / GEO / AEO زنده

| # | یافته | شاهد زنده | شدت | اثر | پیشنهاد |
|---|---|---|---|---|---|
| ۱ | دو دامنه دقیقاً همان HTML ۲۶٬۶۵۷ بایتی را میدهند؛ `lang="fa" dir="rtl"` | GET `/` از هر دو | P1 | `.com` انگلیسی crawl نمیشود | دو shell استاتیک جدا |
| ۲ | `<title>` فارسی است: «ربات اتوتریدر… 18 صرافی»؛ `og:locale=fa_IR` حتی روی `.com` | GET `/` | P1 | SERP انگلیسی فارسی نشان میدهد | title/en meta روی `.com` |
| ۳ | **تصحيح**: fallback استاتیک canonical/branches همان `.com` است، ولی اسکریپت هد (خطوط ۱۰–۵۰) آنرا در DOM زماناجرا بر اساس hostname درست میکند | `index.html:6-9,13-49` | P2 | کرالرهای بدون JS مقدار اشتباه میبینند | pre-render per-domain |
| ۴ | **تصحيح**: همان اسکریپت hreflang و og:locale را بر اساس hostname تصحیح میکند (`fa-IR` روی `.ir`) | همان | P2 | فقط ریسک کرالر بدون JS | pre-render |
| ۵ | ~~دو GA4 و دو GTM~~ → **رفع شد**: اکنون دقیقاً یک GA4 و یک GTM بر اساس hostname لود میشود | `index.html` + تست زنده: هر ID ۱ بار | ✅ | — | حفظ |
| ۶ | **رفع شد**: `<link rel="manifest">` hostname-aware + `manifest.en.json` (en/ltr) | GET زنده 200 | ✅ | — | حفظ |
| ۷ | `llms.txt` روی هر دو دامنه **یکسان و فقط انگلیسی** و تمام لینکها به `.com` | GET زنده | P1 | GEO برای `.ir` صفر | نسخهٔ فارسی جدا |
| ۸ | **رفع شد**: `/.well-known/security.txt` اکنون `text/plain` واقعی با Contact/Expires/Canonical است | GET زنده 200 | ✅ | — | حفظ |
| ۹ | `sitemap.xml` هر دامنه ۱۸ URL درست و مخصوص همان دامنه | GET زنده | — | نکتهٔ مثبت | حفظ |
| ۱۰ | `robots.txt` هر دو `/api/` و `/admin/` را Disallow میکند | GET زنده | — | نکتهٔ مثبت | اضافه کردن `/downloads/` در صورت نیاز |
| ۱۱ | JSON-LD وجود دارد ولی حاوی همان ادعاهای جعلی (12.82) است | `index.html` | P0 | ریسک حقوقی/اعتبار | پاکسازی همراه بند ۱-۱ |
| ۱۲ | سوییچ زبان با `EnglishOverlay` + `MutationObserver` در کلاینت | `frontend/src/i18n/EnglishOverlay.tsx` | P2 | crawl انگلیسی ضعیف | pre-render |
| ۱۳ | هیچ HSTSای وجود ندارد و CSP فقط روی API است نه HTML | هدر زنده | P1 | امنیت/رتبه | CSP+HSTS در nginx |

---

## ۳) پوشش تستی که هنوز انجام نشده (برای ۱۰۰٪ شدن)

| # | آزمون | وضعیت | ابزار پیشنهادی |
|---|---|---|---|
| ۱ | اسکرین ۳۹۰×۸۴۴ / ۷۶۸×۱۰۲۴ / ۱۰۲۴×۷۶۸ / ۱۴۴۰×۹۰۰ | ❌ نشده | Playwright |
| ۲ | بررسی overflow افقی در هر view | ❌ نشده | Playwright `scrollWidth > clientWidth` |
| ۳ | کنتراست رنگ (WCAG AA) | ❌ نشده | axe-core |
| ۴ | کیبورد Tab/Enter روی تمام دکمهها | ❌ نشده | Playwright |
| ۵ | RTL واقعی در `.ir` و LTR واقعی در `.com` | ❌ نشده | DOM `dir` + computed style |
| ۶ | Core Web Vitals (LCP/CLS/INP) | ❌ نشده | Lighthouse / CrUX |
| ۷ | هدرهای امنیتی در صفحات HTML | ❌ نشده | curl -I |
| ۸ | لینکهای شکسته داخلی (۴۰۴) | ❌ نشده | crawler |
| ۹ | JSON-LD validity | ❌ نشده | Google Rich Results |
| ۱۰ | PWA installability (manifest + SW + icons) | ❌ جزئی | Lighthouse PWA |

---

## ۴) برنامهٔ اصلاح سمت سرور (بدون ساخت مجدد APK)

چون APKها پوستهٔ WebViewاند، تمام موارد بالا قابل اصلاح **فقط در وب**اند:

| # | اصلاح | فایل | نیاز به APKใหม่؟ |
|---|---|---|---|
| ۱ | canonical/hreflang/og — runtime JS موجود است؛ pre-render باقیست | `backend/static/index.html` + `pages/index.html` | ❌ خیر |
| ۲ | GA/GTM شرطی | همان | ❌ خیر — ✅ اجرا شد |
| ۳ | manifest جدا | `manifest.en.json` + `<link>` hostname-aware | ❌ خیر — ✅ اجرا شد |
| ۴ | llms.txt فارسی | `backend/static/llms.txt` | ❌ خیر |
| ۵ | security.txt واقعی | `backend/static/.well-known/security.txt` | ❌ خیر — ✅ اجرا شد |
| ۶ | Design tokens | `frontend` build → `dist` → کپی به static/pages | ❌ خیر |
| ۷ | WebView-native chrome | همان build | ❌ خیر |
| ۸ | مقادیر PnL جعلی | `services/performance.ts` — **معوق تا انتها** | ❌ خیر |
