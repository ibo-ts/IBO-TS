# تست درگاه پرداخت تمام استورها

**تاریخ:** ۲۰۲۶-۱۱-۲۹ | **روش:** فراخوانی واقعی endpoint بکاند + تست HTTP لینکها

---

## ۱) نتایج `POST /api/v1/subscriptions/store-purchase-intent` (با JWT)

| استور | نتیجه | لینک/پیام |
|---|---|---|
| **myket** | ✅ **200** | `https://iap.myket.ir/purchases/<id>/start` — درگاه واقعی |
| **bazaar** | ❌ **400** | «توکن درگاه وب بازارپی (BAZAARPAY_TOKEN) روی سرور تنظیم نشده است» |
| iranapps (sibche) | ⚠️ 200 ولی لینک 404 | `https://sibche.com/app/com.ibots.trading` → 404 |
| charkhoneh | ❌ 400 | نام مارکت نامعتبر است |
| uptodown | ❌ 400 | نام مارکت نامعتبر است |
| apkpure | ❌ 400 | نام مارکت نامعتبر است |
| aptoide | ❌ 400 | نام مارکت نامعتبر است |
| huawei | ❌ 400 | نام مارکت نامعتبر است |
| samsung | ❌ 400 | نام مارکت نامعتبر است |
| xiaomi | ❌ 400 | نام مارکت نامعتبر است |

---

## ۲) تست لینکهایوجهٔ استور

| استور | لینک | HTTP |
|---|---|---|
| Cafe Bazaar app | cafebazaar.ir/app/com.ibots.trading | **404** |
| Myket app | myket.ir/app/com.ibots.trading | **404** |
| Sibche app | sibche.com/app/com.ibots.trading | **404** |
| Charkhoneh | charkhoneh.com | دامنه منقضی (NameBright) |
| APKPure | apkpure.com | 403 |
| Uptodown / Aptoide / Samsung / Xiaomi / Huawei | سایت رسمی | 200 |

---

## ۳) مشکلات پیداشده

| # | مشکل | شدت | قابل حل توسط من؟ |
|---|---|---|---|
| ۱ | **BazaarPay فاقد `BAZAARPAY_TOKEN`** → تمام خرید وب بازار 400 | P0 | ❌ **نیاز به توکن از مالک** |
| ۲ | لینک اپ بازار/مایکت/سایبچ 404 → fallback مهمان بیفایده | P1 | ✅ (لینکها به جای 404 به صفحهٔ معتبر استور) |
| ③ | ۶ استور در endpoint پرداخت «نامعتبر»اند | P2 | بستگی به مدل پرداخت هر استور دارد |
| ④ | Myket | ✅ | قبلاً تعمیر و تأیید شد |

---

## ۴) اقدام فوری لازم از مالک

**`BAZAARPAY_TOKEN`** (و اختیاری `BAZAARPAY_DESTINATION`) را در `backend/.env` قرار بده. بدون آن:
- درگاه وب بازار کار نمیکند؛
- من نمیتوانم توکن بسازم یا حدس بزنم (قواعد ZERO-HALLUCINATION).

بعد از دادن توکن، همان تست را دوباره اجرا میکنم و قبل/بعد را مستند میکنم.

---

## ⑤) یادآوری

- PnL / استراتژیnew / اعداد جعلی — **دستنخورده**.
- APKجدید، ثبتنام استور، HTTP 201 — **هیچ**.
- بکاند Running / Automatic.
