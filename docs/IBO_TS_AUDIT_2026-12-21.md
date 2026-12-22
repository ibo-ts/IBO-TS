# ممیزی فنی و عملیاتی IBO-TS

**تاریخ ممیزی:** ۲۱ دسامبر ۲۰۲۶

**وضعیت:** read-only؛ هیچ تغییر عمدی در کد یا زیرساخت اعمال نشده است.

**نتیجه تصمیم‌گیری:** پروژه برای redesign آماده است، اما rollout یا انتشار بازطراحی نباید پیش از بستن چند ریسک P0 انجام شود. مهم‌ترین ریسک‌ها نمایش عملکرد ساختگی، اختلاف metadata بین Cloudflare و FastAPI، پاسخ ۲۰۰ برای مسیر ناشناخته، امکان ثبت تکراری GA4، مالکیت مبهم scanner و تحریف PnL منفی هستند.

## خلاصه اجرایی

IBO-TS یک محصول React/Vite/TypeScript در frontend و FastAPI/Python در backend دارد. انتشار اصلی از GitHub به Cloudflare Pages انجام می‌شود و چند surface جداگانه برای API، scanner و landing وجود دارد. هر دو دامنه‌ی `ibo-ts.ir` و `ibo-ts.com` از یک shell و یک کد مشترک استفاده می‌کنند، اما تجربه و SEO آن‌ها به hostname وابسته است.

پایه‌های پروژه قابل استفاده‌اند: build فرانت‌اند موفق است، TypeScript بدون خطا کامپایل می‌شود و ۵۰ تست در ۱۲ فایل frontend pass شده‌اند. با این حال، قراردادهای مهم production هنوز یکپارچه نیستند. سرویس performance در نبود داده واقعی اعداد ساختگی تولید می‌کند. سرویس signals برای رکورد ناقص مقادیر پیش‌فرض مالی می‌سازد. middleware backend مقادیر منفی PnL و drawdown را به صفر تبدیل می‌کند. این سه مورد قبل از هر تصمیم مالی یا انتشار عمومی باید اصلاح شوند.

## وضعیت فعلی و نقشه معماری

```text
GitHub: ibo-ts/IBO-TS (main)
        |
        +--> GitHub Actions
        |      +--> CI: frontend/backend checks + health checks
        |      +--> Cloudflare Pages deploy: pages/
        |      +--> Codespace failover: every 15 minutes
        |
        +--> Cloudflare Pages: ibo-ts
        |      +--> ibo-ts.com / www
        |      +--> ibo-ts.ir / www
        |      +--> pages/_worker.js: host routing, SEO rewrite, API/health proxy
        |
        +--> Railway API: api subdomain
        +--> Cloudflare Tunnel: landing, scanner/monitor
        +--> Scanner services and file-backed journal
        +--> GA4 properties: separate .com and .ir
        +--> GSC domain properties: separate .com and .ir
```

### مسیرهای اصلی کد

- `frontend/src/App.tsx`: route، shell و navigation اصلی.
- `frontend/src/i18n/index.tsx`: تشخیص locale و domain projection.
- `frontend/src/seo/applyRouteMeta.ts` و `publicRouteMeta.ts`: metadata runtime و فهرست routeهای عمومی.
- `pages/_worker.js`: routing لبه، rewrite SEO، robots و sitemap.
- `backend/api/app.py`: FastAPI، fallback SPA، middleware و background taskها.
- `backend/core/scanner_service.py`: تشخیص و مدیریت scanner.
- `scanner/engine/*` و `scanner/smart_server.py`: تولید journal و اجرای scanner.

## تفاوت عملیاتی `.ir` و `.com`

| موضوع | `.ir` | `.com` | نتیجه |
|---|---|---|---|
| Locale اصلی | فارسی، `fa-IR` و RTL | انگلیسی، `en` و LTR | یک codebase با دو projection است |
| GA4 property | `565666644` | `565700767` | جداسازی property وجود دارد، اما ownership رویدادها باید validate شود |
| کاربران فعال ۹۰ روزه گزارش‌شده | ۱۸۶ | ۵۰۴ | بازه‌ی گزارش تقریباً ۲۴ نوامبر تا ۲۰ دسامبر ۲۰۲۶ است |
| Sessions | ۲۹۴ | ۱۶۴ | در `.com` با active users همخوانی طبیعی ندارد |
| Page views | ۸۶۵ | ۵۳۶ | `.ir` مصرف محتوایی بیشتری در این snapshot دارد |
| وضعیت GSC home | indexed و canonical self | indexed و canonical self | home هر دو دامنه pass شده است |
| sitemap | `sitemap.xml` به نسخه‌ی فارسی route می‌شود | `sitemap.xml` انگلیسی است | robots فعلی هر دو sitemap را در هر host معرفی می‌کند |
| DNS surfaceهای شاخص | `landing` و `scanner` tunnel، `direct` VPS | `landing` و `monitor` tunnel، `scanner` tunnel | topology دو دامنه کاملاً یکسان نیست |
| نیاز اصلی | حفظ کیفیت فارسی و RTL | رفع noisy branded queries و تشخیص ترافیک غیرعادی | measurement و SEO باید domain-specific بماند |

### anomalyهای analytics

در snapshot GA4، `.com` در ۱۶ دسامبر ۲۰۲۶ تعداد ۳۷۵ active user، فقط ۴ session، ۲۴ page view و ۴۰۸ event داشته است. این الگو با رفتار عادی page view همخوان نیست و باید در GA4 DebugView، event parameters، GTM و server-side Measurement Protocol بررسی شود.

پربازدیدترین مسیرهای `.ir` شامل `/`، `/performance` و `/pricing` بودند. در `.com` نیز `/` بیشترین بازدید را داشت، اما حجم search و page-level traffic بسیار پایین‌تر بود.

## یافته‌های بحرانی و باگ‌ها

### P0 — performance در نبود داده واقعی، داده ساختگی نمایش می‌دهد

`frontend/src/services/performance.ts` برای PnL، تعداد معاملات، win-rate، profit factor، cumulative PnL، Sharpe و equity curve fallback مصنوعی می‌سازد. این مسیر با قرارداد «real performance» ناسازگار است و ممکن است تصمیم کاربر را بر اساس داده غیرواقعی شکل دهد.

**اصلاح لازم:** fallback عددی حذف شود. پاسخ باید یکی از `loading`، `NO_DATA` یا `error` باشد. مقدار unknown نباید به عدد نزدیک به واقعیت تبدیل شود.

### P0 — metadata اولیه برای host و route صحیح نیست

`frontend/index.html` در raw HTML canonical، hreflang، JSON-LD و social metadata را ابتدا روی `.com` و زبان انگلیسی قرار می‌دهد و بعد به JavaScript وابسته است. Worker بخشی از این مشکل را برای Pages جبران می‌کند، اما FastAPI shell مستقل همین قرارداد را تضمین نمی‌کند.

**اصلاح لازم:** قرارداد metadata باید server/edge-side و per-host/per-route باشد. raw response برای هر host باید canonical، language، hreflang، `og:url` و schema صحیح را بدون اجرای JavaScript داشته باشد.

### P0 — مسیر ناشناخته با ۲۰۰ و SPA shell پاسخ می‌گیرد

fallback catch-all در `backend/api/app.py` برای مسیرهای غیر API، SPA shell می‌دهد. route ناشناخته در `publicRouteMeta.ts` نیز به fallback عمومی و `index, follow` می‌رسد. این ترکیب soft-404 ایجاد می‌کند.

**اصلاح لازم:** route registry باید authoritative باشد. مسیر ناشناخته باید ۴۰۴ واقعی بدهد. مسیر private باید ۴۰۴ یا `noindex` واقعی داشته باشد و robots به‌تنهایی کنترل دسترسی یا indexability نباشد.

### P1 — fallback ساختگی در signals

`frontend/src/services/signals.ts` برای قیمت ورود، stop loss، take profit، symbol، direction، status و rationale مقدارهای پیش‌فرض می‌سازد؛ از جمله `BTCUSDT` و متن امتیازدهی ساختگی.

**اصلاح لازم:** رکورد ناقص reject شود یا با فیلدهای `unknown` و state خطا نمایش داده شود. هیچ قیمت، direction یا rationale از frontend ساخته نشود.

### P1 — PnL منفی در API به صفر تبدیل می‌شود

middleware `_display_safe_numbers` در `backend/api/app.py` اعداد منفی را برای پاسخ‌های signals و performance به صفر تبدیل می‌کند. این رفتار loss، drawdown و worst trade را تحریف می‌کند.

**اصلاح لازم:** داده تحلیلی نباید sanitize شود. فقط فیلدهایی که ذاتاً non-negative هستند محدود شوند. نمایش و تحلیل باید مقدار منفی معتبر را حفظ کنند.

### P1 — مالکیت scanner قطعی نیست

`scanner_service.py` با health check درباره‌ی scanner مستقل تصمیم می‌گیرد. اگر health موقتاً fail شود، embedded scanner ممکن است هم‌زمان با standalone scanner فعال شود و روی یک data directory بنویسد.

**اصلاح لازم:** deployment role صریح، lease یا distributed lock، ownership قابل مشاهده و readiness dependency اضافه شود. health probe به‌تنهایی قفل انحصاری نیست.

### P1 — journal file-based بدون lock و atomic write است

چند مسیر scanner با append ساده journal را می‌نویسند. در چند writer یا قطع process وسط write، line ناقص ایجاد می‌شود و parser آن را silently کنار می‌گذارد.

**اصلاح لازم:** یک writer واحد با queue، یا lock سراسری با append اتمیک، rotation و repair protocol تعریف شود. خط ناقص باید metric و alert داشته باشد.

### P1 — rate limiting در نبود Redis fail-open است

rate limiter در نبود Redis به memory یا `allowed=True` می‌رسد. خطای Redis نیز برای مسیرهای حساس می‌تواند fail-open شود. در محیط چند replica، memory limiter مشترک نیست.

**اصلاح لازم:** برای auth، OTP، vault و trading رفتار fail-closed یا quota اضطراری تعریف شود. health و alert برای Redis و تست multi-worker اضافه شود.

### P1 — admin API از auth wrapper مشترک استفاده نمی‌کند

`frontend/src/services/adminMaster.ts` مستقیماً fetch می‌کند و refresh/retry و cookie credentials policy سرویس auth را ندارد.

**اصلاح لازم:** تمام admin callها از `AuthService.authFetch` یا wrapper مشترک عبور کنند و test مربوط به expiry، refresh و cookie session اضافه شود.

### P1 — احتمال duplicate page view و event

صفحه هم `gtag.js` و هم GTM را فعال می‌کند. server-side Measurement Protocol نیز وجود دارد. دو GTM noscript برای هر دو domain در shell دیده می‌شود. در کد موجود مالک واحد page view و deduplication سراسری اثبات نشده است.

**اصلاح لازم:** یک مالک page view انتخاب شود. برای هر domain یک event contract با `event_id`، source، consent و debug validation نوشته شود. GA4 Realtime و DebugView باید برای هر host جداگانه pass شوند.

### P1 — قرارداد canonical، trailing slash، robots و sitemap یکسان نیست

sitemap برخی routeها را با slash و exchange routeها را بدون slash معرفی می‌کند. robots هر دو دامنه را در هر host معرفی می‌کند. artifactهای static و runtime نیز metadata متفاوت دارند.

**اصلاح لازم:** canonical URL contract، slash redirect و host-specific sitemap/robots مشخص شود. یک تست raw HTML، rendered HTML، 404، route عمومی، exchange route و private route برای هر دو host در CI اجرا شود.

### P2 — build و asset coupling

build frontend مستقیماً به `backend/static/dist` می‌نویسد و سپس خروجی به `pages/dist` sync می‌شود. build هشدار unresolved `/design-system.css` و chunk اصلی حدود ۹۸۸ کیلوبایت minified داده است.

**اصلاح لازم:** یک output contract مشخص، CSS موجود در build، asset manifest واحد و code-splitting route-level تعریف شود.

### P2 — modal، sheet و chart با design kit هم‌سطح نیستند

Auth modal و navigation sheet focus trap، restore focus، `role=dialog` و `aria-modal` کامل ندارند. `RealChart` canvas را بدون summary، fallback data table، empty state و RTL-aware tooltip ارائه می‌کند. Button focus-visible و loading contract کامل ندارد.

**اصلاح لازم:** accessibility gate قبل از redesign صفحه‌ها اجرا شود. نمودار باید stateهای loading، empty، error و retry داشته باشد و data قابل خواندن برای screen reader فراهم کند.

## وضعیت امنیت و زیرساخت

- CSRF مبتنی بر Origin/Referer در backend وجود دارد.
- WebSocket subject token با `user_id` تطبیق داده می‌شود.
- refresh storm در `AuthService` با promise مشترک مهار شده است.
- `DMARC` هر دو دامنه روی `p=none` است و هنوز hardening نشده است.
- CSP از `unsafe-inline` استفاده می‌کند و nonce فعلی به‌صورت قابل اتکا به scriptها inject نمی‌شود.
- background taskهای backend در چند replica می‌توانند duplicate شوند؛ singleton ownership در مسیر بررسی‌شده قطعی نیست.
- `dependabot.yml` ناقص به نظر می‌رسد و `package-ecosystem` خالی دارد.
- مستند `docs/CLOUDFLARE_PAGES_FRONTEND.md` با state واقعی Cloudflare که project آن `ibo-ts` است، drift تاریخی دارد.

## وضعیت تست و quality gate

build، TypeScript و تست‌های frontend pass شدند: ۱۲ فایل تست و ۵۰ تست. تست‌های backend و scanner در این محیط اجرا نشدند چون `pytest` نصب نبود. دو تست Playwright در نبود Chromium skip می‌شوند.

پوشش فعلی برای ریسک‌های اصلی کافی نیست. این تست‌ها باید اضافه شوند:

1. performance با پاسخ empty، stale و malformed.
2. signals با missing price، symbol، direction و rationale.
3. حفظ PnL منفی و drawdown منفی در API.
4. دو scanner هم‌زمان روی یک volume.
5. journal write هم‌زمان و قطع وسط write.
6. Redis failure برای auth و trading rate limit.
7. admin token expiry و cookie-only session.
8. concurrent WebSocket send و cancellation.
9. raw HTML و URL Inspection برای هر host و هر route اصلی.
10. GA4 duplicate page view با gtag، GTM و Measurement Protocol.

## event، task، agent، hook و scheduler پیشنهادی

### eventهای محصول

- `page_view`: فقط یک مالک، با domain و locale.
- `route_view`: برای SPA route transition، جدا از page view.
- `cta_click`: با route، placement و locale.
- `auth_started`, `auth_succeeded`, `auth_failed`.
- `signal_viewed`, `signal_opened`, `signal_actioned`.
- `performance_viewed`: بدون ارسال داده حساس.
- `pricing_viewed`, `checkout_started` و `checkout_completed` در صورت وجود پرداخت.
- `scanner_health_changed`، `journal_write_failed` و `data_freshness_changed` به telemetry داخلی.

### agent و taskهای مناسب

- **SEO verifier:** raw HTML، canonical، hreflang، robots، sitemap و 404 را برای هر دو host بررسی کند.
- **Analytics reconciler:** GA4 client، GTM و Measurement Protocol را در یک event ledger مقایسه کند.
- **Data integrity checker:** fallback عددی، مقدارهای ساختگی، PnL sanitize و stale data را در CI و staging پیدا کند.
- **Scanner ownership checker:** singleton lease، replica count، health و journal writer را بررسی کند.
- **Accessibility runner:** axe، keyboard، focus trap، reduced motion و chart fallback را روی matrix فارسی/انگلیسی اجرا کند.
- **Visual regression runner:** صفحات shell، public، dashboard و modal را در breakpointهای kit snapshot بگیرد.
- **Dependency/security checker:** Dependabot، npm audit، CSP و secret exposure را بررسی کند.

### hooks و rules

- pre-commit: typecheck، test انتخابی، lint و منع secret.
- pull request: build، test، SEO contract، accessibility smoke و bundle budget.
- rule: هیچ fallback مالی عددی در UI مجاز نیست.
- rule: هیچ رنگ، radius یا shadow جدید خارج از token layer مجاز نیست.
- rule: هر route باید metadata و status contract داشته باشد.
- rule: عملیات destructive مثل Panic Close All باید confirm دو مرحله‌ای داشته باشد.
- rule: هر event باید owner، schema، consent و deduplication key داشته باشد.

### schedulerها

- هر deploy: smoke test هر دو دامنه.
- هر ۱۵ دقیقه: health check فعلی Codespace failover، فقط پس از روشن شدن ownership و alerting.
- هر ساعت: scanner، journal، queue lag و data freshness.
- روزانه: GA4/GSC reconciliation و anomaly report.
- هفتگی: dependency/security/accessibility/SEO regression.
- ماهانه: audit DNS، DMARC، token usage، storage growth و cost.

Scheduler فعلی Codespace failover بدون ownership مشخص ممکن است مشکل زیرساخت را پنهان کند یا با deploymentهای دیگر تداخل داشته باشد. قبل از تغییر آن، باید run history و health contract دقیق بررسی شود.

## roadmap پیشنهادی

### فاز ۰ — safety و data integrity

- حذف fallbackهای ساختگی performance و signals.
- اصلاح PnL sanitization.
- تعیین scanner owner و writer واحد journal.
- امن‌کردن rate limiting.
- ثبت تست‌های regression برای هر مورد.

**معیار خروج:** هیچ داده مالی fabricated در production path وجود نداشته باشد و پاسخ‌های negative metrics حفظ شوند.

### فاز ۱ — SEO و measurement contract

- metadata server/edge-side و host-aware.
- 404 واقعی برای route ناشناخته.
- canonical/trailing slash/robots/sitemap یکپارچه.
- حذف tracking duplication و تعریف event schema.
- اجرای URL Inspection و GA4 DebugView برای هر دو host.

**معیار خروج:** raw HTML هر host مستقل و صحیح باشد و هر page view فقط یک بار ثبت شود.

### فاز ۲ — design foundation و accessibility

- token layer بر مبنای `ibo-design-kit`.
- Button، Card، KPI، Modal، Sheet و Chart با state matrix کامل.
- focus trap، restore focus، keyboard navigation و reduced-motion global.
- breakpoint و safe-area contract.

**معیار خروج:** component primitives با dark-first، RTL/LTR و accessibility smoke pass شوند.

### فاز ۳ — redesign مرحله‌ای

- shell مشترک و navigation.
- public pages.
- dashboard و performance.
- auth، pricing و exchange detail.
- chart system و financial safety states.

### فاز ۴ — enforcement و rollout

- visual regression، axe، bundle budget و SEO contract در CI.
- rollout تدریجی روی preview و سپس یک domain در هر مرحله.
- deploy نهایی فقط پس از تأیید raw HTML، analytics، health و rollback plan.

## منابع و شواهد

[1]: https://github.com/ibo-ts/IBO-TS "IBO-TS GitHub repository"
[2]: https://github.com/ibo-ts/IBO-TS/blob/main/pages/_worker.js "Cloudflare Pages Worker"
[3]: https://github.com/ibo-ts/IBO-TS/blob/main/frontend/src/seo/applyRouteMeta.ts "Runtime SEO metadata"
[4]: https://github.com/ibo-ts/IBO-TS/blob/main/frontend/src/services/performance.ts "Performance service"
[5]: https://github.com/ibo-ts/IBO-TS/blob/main/frontend/src/services/signals.ts "Signals service"
[6]: https://github.com/ibo-ts/IBO-TS/blob/main/backend/api/app.py "FastAPI application and middleware"
[7]: https://github.com/ibo-ts/IBO-TS/blob/main/backend/core/scanner_service.py "Scanner service ownership"
[8]: https://github.com/ibo-ts/IBO-TS/blob/main/frontend/src/components/common/RealChart.tsx "Chart component"
[9]: https://github.com/ibo-ts/IBO-TS/blob/main/frontend/src/components/common/Button.tsx "Shared Button component"
[10]: https://github.com/ibo-ts/IBO-TS/blob/main/.github/workflows/ci-cd.yml "CI/CD workflow"
[11]: https://developers.google.com/analytics/devguides/collection/ga4 "Google Analytics 4 collection documentation"
[12]: https://developers.google.com/search/docs/crawling-indexing/overview "Google Search crawling and indexing documentation"
[13]: https://developers.cloudflare.com/pages/ "Cloudflare Pages documentation"
