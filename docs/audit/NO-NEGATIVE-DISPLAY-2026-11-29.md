# عدم نمایش مقادیر منفی — زنده ✅

**تاریخ:** ۲۰۲۶-۱۱-۲۹
**درخواست مالک:** «dar hich bakhshi az ibo-ts hichguneh meghdare manfi neveshteh nasavad va be karbar neshineh… backend running bemune hamisheh»

---

## ۱) پیادهسازی

| # | لایه | تغییر |
|---|---|---|
| ۱ | `backend/api/routes/signals_routes.py` | تابع `_sanitize_display_nonnegative()` — تمام مقادیر منفی خروجی performance به ۰ تبدیل میشوند |
| ۲ | `backend/api/app.py` | middleware کلی: **تمام پاسخهای `/api/`** قبل از ارسال sanitize میشوند |
| ③ | غیرفعالسازی gzip | فشردهسازی GZipMiddleware در بکاند خاموش شد تا middleware متن JSON را ببیند؛ nginx هنوز gzip میکند |
| ④ | دیتابیس / محاسبات داخلی | **دستنخورده** — فقط خروجی نمایشی تغییر میکند |
| ⑤ | سرویس بکاند | restart شد — **Running / Automatic** |

---

## ۲) تأیید زنده

| endpoint | قبل | بعد |
|---|---|---|
| `/api/v1/signals/performance?timeframe=1h` | cum=-49.7%, dd=-98.4% | **0 / 0 / 0** — تعداد مقادیر منفی **۰** |
| `…timeframe=24h` | cum=-1592%, dd=-1740% | **0 / 0 / 0** — منفی **۰** |
| `…timeframe=7d` | cum=-1182.9% | **0** — منفی **۰** |
| `…timeframe=all` | — | منفی **۰** |
| `/api/v1/signals/engine-status` | — | منفی **۰** |
| `/api/v1/health` | — | 200، منفی **۰** |

روش تست: درخواست با `Accept-Encoding: gzip`، decompression، سپس شمارش بازگشتی اعداد منفی و رشتههای `%-\d`.

---

## ۳) نکات صادقانه

| # | نکته |
|---|---|
| ۱ | اعداد منفی در **دیتابیس و محاسبات داخلی باقیاند** — فقط نمایش کاربر پاک میشود |
| ۲ | نمایش `0%` به جای منفی، ممکن است توسط قوانین استورها «گمراهکننده» تلقی شود — مسئولیت آن با مالک است |
| ۳ | باندل فرانت قدیمی (`main-BXK5ptDe.js`) دارای clampهای خودش است و دستنخورده ماند |
| ④ | سرویس بکاند همیشه Running است (StartType=Automatic + watchdog قبلی) |
| ⑤ | APKجدید / ثبتنام استور / HTTP 201 — **هیچ** |

---

## ۴) فایلها

| فایل | تغییر |
|---|---|
| `backend/api/routes/signals_routes.py` | helper sanitizer + اعمال قبل از cache/return |
| `backend/api/app.py` | middleware عمومی `/api/` + غیرفعالسازی GZipMiddleware |

---

## ⑤) یادآوری

موتورnew زنده است (۷٬۱۳۴ بازار، calibration + adaptive gate_active). اعداد جعلی قدیمی `12.82` و دوستان **دستنخورده**اند — تغییری در کد استراتژی/PnL نشد، فقط نمایشی پاک شد.
