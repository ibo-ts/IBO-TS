# IBO-TS design checkpoint

**مرحله:** Design Read قبل از implementation

**تصمیم فعلی:** `Redesign · Overhaul` برای shell و shared primitives؛ `Redesign · Preserve` برای منطق domain، i18n، API contract و routeهای کسب‌وکار تا زمان اصلاح safety issues.

## Design Read با پنج dial

| Dial | ارزیابی فعلی | جهت تصمیم |
|---|---|---|
| Brand | برند fintech و data-driven است، اما UI فعلی gradient-heavy و light-first است | dark-first، آرام و terminal-like؛ accent محدود و semantic |
| Density | dashboard اطلاعات زیاد دارد، ولی hierarchy و stateها یکنواخت نیستند | dense در desktop، compact در mobile، با grouping و whitespace کنترل‌شده |
| Personality | رنگ و motion فعلی گاهی casino-like و پرتحرک می‌شود | institutional، دقیق و calm-by-default |
| Motion | animationهای gradient، pulse و chart بدون reduced-motion سراسری وجود دارد | transform/opacity، کوتاه، قابل توقف و با reduced-motion واقعی |
| Accessibility | focus trap، keyboard، chart fallback و contrast contract ناقص است | accessibility به‌عنوان acceptance criterion، نه polish انتهایی |

## Design direction

جهت طراحی: **Institutional Dark Terminal**.

- پس‌زمینه اصلی: `#0B0F14`.
- surface: `#121820`.
- elevated: `#1A2230`.
- border: `#263141`.
- text primary: `#F4F7FA`.
- text secondary: `#94A3B8`.
- brand: `#4F8CFF`.
- buy/success: `#16C784`.
- sell/error: `#EA3943`.
- warning: `#F0B429`.
- chart grid: `#1E2834`.

فونت فارسی `Vazirmatn` و فونت لاتین `Inter` یا `IBM Plex Sans` خواهد بود. اعداد مالی باید `tabular-nums` و در data islandها `dir="ltr"` باشند. RTL و LTR دو projection از یک component contract هستند.

## inventory و تصمیم preserve/overhaul

### Overhaul

- App shell، Header، BottomDock و NavigationMenuSheet.
- Button، Card، KPI، Modal و shared form controls.
- color، spacing، radius، shadow و motion tokens.
- dashboard و performance visual hierarchy.
- chart wrapper و chart stateها.
- loading، empty، error، retry و stale-data states.
- focus management، keyboard interaction و reduced-motion behavior.

### Preserve با refactor کنترل‌شده

- domain-based locale mapping.
- route registry و business route names.
- API service boundaries پس از حذف fabricated fallbackها.
- auth refresh policy موجود در `AuthService`.
- exchange، pricing و performance data contracts پس از data-integrity fixes.
- SEO intent و reciprocal hreflang، با بازنویسی implementation server/edge-side.

### حذف یا محدودسازی

- gradientهای تزئینی دائمی.
- glow و pulse غیرمرتبط با live state.
- radiusهای پراکنده و `rounded-3xl` در primitives.
- رنگ‌های hard-coded خارج از token layer.
- chart animation بدون reduced-motion.
- placeholder عددی برای داده مالی.

## Design decisions

1. Dark-first حالت پیش‌فرض محصول است. Light mode در این checkpoint هدف redesign نیست.
2. رنگ سبز و قرمز فقط برای معناهای مالی و status استفاده می‌شوند.
3. عملیات خطرناک مثل Panic Close All دو مرحله تأیید، توضیح اثر و state موفق/خطا دارند.
4. KPI در loading skeleton دارد. در error، پیام و retry دارد. در نبود داده، عدد ساختگی ندارد.
5. Modal و sheet باید `role="dialog"`، `aria-modal="true"`، label، focus trap، restore focus و Esc داشته باشند.
6. mobile navigation bottom-sheet با drag handle است. desktop navigation sidebar قابل collapse و breadcrumb دارد.
7. chart یک island مستقل با `dir="ltr"` است، اما label، tooltip و legend locale-aware دارد.
8. chart خالی، تک‌نقطه‌ای، خطادار و loading state مشخص دارد. fallback data summary برای screen reader ارائه می‌شود.
9. motion فقط transform/opacity را متحرک می‌کند. `prefers-reduced-motion` همه animationها را کنترل می‌کند.
10. breakpointها دقیقاً بر اساس kit تعریف می‌شوند: xs 0–479، sm 480–767، md 768–1023، lg 1024–1439 و xl 1440+.
11. safe-area برای top، bottom، inline-start و inline-end در Android WebView در نظر گرفته می‌شود.
12. route transition حدود ۱۸۰ms cross-fade است و mobile pin-heavy motion ندارد.

## v0 که باید در مرحله بعد ساخته شود

v0 فقط شامل این surfaceها خواهد بود و به business logic دست نمی‌زند:

- token layer و global typography.
- shell dark-first با Header، sidebar desktop و BottomDock mobile.
- یک KPI card در حالت loading، loaded، empty و error.
- یک Modal با focus trap و restore focus.
- یک chart نمونه با tokenهای kit، tooltip دو زبان و fallback summary.
- یک screen نمونه در دو projection فارسی/RTL و انگلیسی/LTR.

## acceptance criteria برای checkpoint بعدی

- در viewportهای ۳۲۰، ۳۷۵، ۷۶۸، ۱۰۲۴ و ۱۴۴۰ بدون overflow بحرانی render شود.
- keyboard tab order قابل پیش‌بینی باشد و focus ring واضح دیده شود.
- modal focus را بگیرد و بعد از بسته‌شدن به trigger برگرداند.
- reduced-motion همه animationهای غیرضروری را خاموش یا ساده کند.
- هیچ عدد fabricated در stateهای empty/error دیده نشود.
- رنگ‌ها و radiusها از token layer بیایند.
- projection فارسی و انگلیسی از نظر ساختار یکسان و از نظر direction صحیح باشد.

## توقف رسمی قبل از implementation

این سند checkpoint طراحی است. تا قبل از تأیید کاربر، redesign کامل، تغییر token layer، تغییر shell یا deploy انجام نمی‌شود. پس از تأیید، implementation از token layer و shell مشترک شروع خواهد شد؛ سپس v0 قابل مشاهده ساخته می‌شود و برای checkpoint بعدی متوقف می‌گردد.

## منبع طراحی

- فایل مرجع: `/home/ubuntu/ibo-design-kit`
- ورودی اصلی: `/home/ubuntu/upload/ibo-design-kit.zip`
- repository پروژه: [IBO-TS GitHub repository](https://github.com/ibo-ts/IBO-TS)
