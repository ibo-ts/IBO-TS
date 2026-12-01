# قبل/بعد — Batch A: SEO/PWA (سمت سرور، بدون APKجدید)

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **روش اعمال:** `docs/audit/scripts/apply_seo_fix_batch_a.py` + فایل امنیتی
**دامنهها:** `https://ibo-ts.com/` و `https://ibo-ts.ir/` (هر دو ۲۰۰ تأیید شد)

---

| # | مورد | قبل (شاهد) | بعد (شاهد زنده) | لینک بازبینی |
|---|---|---|---|---|
| ۱ | تعداد بار حضور `G-XE3NG3M502` در HTML | ۳ | **۱** | https://ibo-ts.com/ |
| ۲ | تعداد بار حضور `G-VSQ9QVPZ1B` در HTML | ۳ | **۱** | https://ibo-ts.com/ |
| ۳ | تعداد بار حضور `GTM-NKM4X3ZS` | ۴ | **۲** (۱ در اسکریپت + ۱ noscript) | https://ibo-ts.com/ |
| ۴ | تعداد بار حضور `GTM-5SGSGT9M` | ۴ | **۲** (۱ در اسکریپت + ۱ noscript) | https://ibo-ts.com/ |
| ۵ | اسکریپتهای `<script async src>` خارجی analytics | ۴ | **۰** (همه پویا و تککاناله) | https://ibo-ts.ir/ |
| ۶ | `gtag('config')` | ۲ | **۱** (بر اساس hostname) | https://ibo-ts.com/ |
| ۷ | `<link rel="manifest">` در HTML | وجود نداشت | **وجود دارد + hostname-aware** | https://ibo-ts.com/ |
| ۸ | `manifest.en.json` | وجود نداشت | **HTTP 200، `lang=en`, `dir=ltr`** | https://ibo-ts.com/manifest.en.json |
| ۹ | `/.well-known/security.txt` | ۲۰۰ و HTML SPA (۲۶٬۶۵۷ بایت) | **HTTP 200، `text/plain`، Contact/Expires/Canonical** | https://ibo-ts.com/.well-known/security.txt |
| ۱۰ | حجم HTML | ۲۶٬۶۵۷ بایت | ۲۶٬۵۰۲ بایت | https://ibo-ts.ir/ |

---

## فایلهای تغییریافته

| # | فایل | تغییر |
|---|---|---|
| ۱ | `frontend/index.html` | bloc analytics + manifest link/script |
| ۲ | `backend/static/index.html` | همان |
| ۳ | `pages/index.html` | همان |
| ۴ | `backend/static/manifest.en.json` | new |
| ۵ | `pages/manifest.en.json` | new |
| ۶ | `frontend/public/manifest.en.json` | new |
| ⑦ | `backend/static/.well-known/security.txt` | new |
| ۸ | `pages/.well-known/security.txt` | new |

---

## تأییدیهٔ Deployment

- nginx بهصورت مستقیم از `backend/static` سرو میکند → تغییرات بلافاصله زنده شدند.
- **هیچ APP rebuild، APKجدید، امضا یا نصب مجددی انجام نشد.** همان ۱۰ APK موجود از طریق WebView تغییرات را میگیرند.
- `pages/` بهصورت محلی بهروز شد؛ انتشار آن به Cloudflare Pages نیاز به push دارد (جداگانه).

---

## محدودیت باقیمانده

- `enTitle` حاوی «12.82 Sharpe Ratio» است — **طبق دستور مالک فعلاً تغییر نکرد**.
- noscript دو iframe دارد (فقط زمانی که JS خاموش است) — تأثیری بر کاربران عادی ندارد.
- fallback استاتیک canonical هنوز `.com` است؛ runtime JS آنرا درست میکند. pre-render باقیست.
