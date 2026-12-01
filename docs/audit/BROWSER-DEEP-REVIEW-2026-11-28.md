# مرور عمیق مرورگری — دو دامنهٔ IBO-TS

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **ابزار:** Chrome extension متصل (`browse`) —.tabAgent `ibo-deep-review`
**روش:** ۳۰+ ناوبری واقعی، اسکرین شات ۱۴۴۰×۹۰۰ و ۳۹۰×۸۴۴،console capture،DOM audit.

---

## ۱) نتایج صفحهای (همه 200)

| # | صفحه | `.com` | `.ir` | h1 | overflow | broken img |
|---|---|---|---|---|---|---|
| ۱ | `/` | en/ltr ✅ | fa/rtl ✅ | ✅ | ❌ | ۰ |
| ۲ | `/features` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۳ | `/signals` | ✅ | ✅ | **❌ ندارد** | ❌ | ۰ |
| ۴ | `/performance` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۵ | `/pricing` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۶ | `/affiliate` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۷ | `/faq` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۸ | `/support` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۹ | `/download` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۱۰ | `/about` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۱۱ | `/ai` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۱۲ | `/terms` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۱۳ | `/privacy` | ✅ | ✅ | ✅ | ❌ | ۰ |
| ۱۴–۱۸ | `/features/{ai-analysis,risk-management,signals,trading-bot,exchange-integration}` | ✅ | ✅ | همان h1 صفحهٔ Features (محتوای تکراری) | ❌ | ۰ |

---

## ۲) باگهای پیداشده و اصلاحشده (زنده)

| # | باگ | قبل | بعد | شاهد |
|---|---|---|---|---|
| ۱ | canonical تمام صفحات به `/` اشاره میکرد | `https://ibo-ts.com/` | `https://ibo-ts.com/pricing/` و `https://ibo-ts.ir/pricing/` | DOM زنده |
| ۲ | hreflang self همیشه `en` حتی روی `.ir` | `en` | `en` روی `.com`، `fa-IR` روی `.ir` | DOM زنده |
| ۳ | `og:url` / `twitter:url` / `og:locale` بهروز نمیشدند (اسکریپت هد قبل از meta اجرا میشد) | `.com/` + `fa_IR` | per-path + `en_US`/`fa_IR` | DOM زنده |
| ④ | `/api/v1/auth/session-resolve` هر بار 401 در console | 401 | **200 + `token:null`** | https://ibo-ts.com/api/v1/auth/session-resolve |

---

## ۳) یافتههای باقیمانده (غیربحرانی/معوق)

| # | یافته | شاهد | حکم |
|---|---|---|---|
| ۱ | `/signals` فاقد `<h1>` است (از `<h2>` استفاده شده) | `SignalsDesk.tsx:92` | نیاز به rebuild فرانت → معوق تا اجازهٔ PnL |
| ۲ | ۵ مسیر `/features/*` در sitemap محتوای یکسانی دارند | h1 و textLen یکسان (۲۷۸۷) | حذف از sitemap یا ساخت محتوای واقعی |
| ۳ | ۱۷–۲۷ هدف لمسی کوچکتر از ۴۰px در موبایل | DOM audit | نقض WCAG 2.5.8 → rebuild فرانت |
| ④ | خطاهای `ERR_BLOCKED_BY_CLIENT` برای GTM/Cloudflare Insights | console | **ادبلوکر کاربر است، باگ سایت نیست** — ولی تأیید میکند هر دامنه فقط ID مخصوص خود را میخواهد |
| ⑤ | شمارش KPI متفاوت از اسکریپت قبلی: `+116,953.6%`، `99.4%`، `92.8%`، `3.47` | اسکرین شات | **PnLمرتبط → دست نزده شد** |

---

## ۴) اسکرین شاتها

| فایل | ابعاد |
|---|---|
| `docs/audit/evidence/screenshots/com-desktop.png` | ۱۴۴۰×۹۰۰ |
| `docs/audit/evidence/screenshots/com-mobile.png` | ۳۹۰×۸۴۴ |
| `docs/audit/evidence/screenshots/ir-desktop.png` | ۱۴۴۰×۹۰۰ |
| `docs/audit/evidence/screenshots/ir-mobile.png` | ۳۹۰×۸۴۴ |

بررسی بصری: RTL/LTR درست، هدر و dock بومیگونه، بدون overflow افقی در موبایل، بدون تصویر شکسته.
