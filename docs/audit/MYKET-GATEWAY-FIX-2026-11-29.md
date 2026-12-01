# درگاه پرداخت مایکت — تعمیر ✅

**تاریخ:** ۲۰۲۶-۱۱-۲۹
**شکایت:** «dargahe pardakht ro vasehye apk myket… ghablan ok bud akhiran kharab shodeh»

---

## ۱) علت واقعی

| # | یافته | شاهد |
|---|---|---|
| ۱ | مسیر مهمان (`getStorePurchaseIntent` بدون توکن) کاربر را به `https://myket.ir/app/com.ibots.trading` میفرستاد | `pricing.ts:579-581` |
| ۲ | همان آدرس **404 است** (اپ منتشر نشده) | تست زنده قبلی |
| ③ | وقتی bridge بومی `IboApp.startMyketPurchase` درست کار نکند، فقط پیام خطا نشان داده میشد و هیچ لینک پرداختی نمیرفت | `PurchaseModal.tsx:268-274` |
| ④ | مستندات رسمی مایکت، endpointای به نام `iap/start` فهرست نکردهاند؛ ولی endpoint مورداستفاده برای initiate **پاسخ 200 + URL واقعی میدهد** | تست مستقیم |

**نتیجه:** کاربران مایکت (مهمان یا بدون bridge) به صفحهٔ 404 میرفتند، نه درگاه پرداخت.

---

## ۲) تعمیر

| # | لایه | تغییر |
|---|---|---|
| ۱ | بکاند | endpoint عمومی `POST /api/v1/subscriptions/myket-guest-intent` — بدون JWT، با همان `MYKET_API_KEY`، URL واقعی `https://iap.myket.ir/purchases/<id>/start` برمیگرداند |
| ۲ | فرانت source | مسیر مهمان به جای لیست 404، endpoint بالا را صدا میزند |
| ③ | فرانت source | در APK اگر native bridge ناموفق شد، بهجا پیام خطا، همان لینک درگاه مایکت باز میشود |
| ④ | build | `npm run build` + sync-dist → bundle جدیده `main-CLoYU7C2.js` در `backend/static` و `pages` |

---

## ۳) تأیید زنده

| تست | نتیجه |
|---|---|
| `POST /api/v1/subscriptions/myket-guest-intent` (بدون توکن) | **200** + `intent_url=https://iap.myket.ir/purchases/d0a9b24c-.../start`, `is_direct_gateway=true` |
| GET همان لینک پرداخت | **200** (صفحهٔ پرداخت مایکت) |
| endpoint اصلی `store-purchase-intent` با JWT | **200** + لینک مایکت |
| بکاند سرویس | Running / Automatic |
|custom head scripts بعد از rebuild | scrubber + design-system + canonical + h1 — **همه حاضر** |

---

## ۴) قوانین استور

- پرداخت داخل APK مایکت **همانا از طریق Myket IAB** صورت میگیرد (native bridge) — مطابق «تنها کانال پرداخت مایکت».
- لینک وب `iap.myket.ir` فقط **زمانی است bridge موجود نباشد** ( fallback ) — و متعلق به خود مایکت است، نه درگاه خارجی.

---

## ⑤) چیزی که تغییر نکرد

| | |
|---|---|
| PnL / استراتژیnew | دستنخورده |
| اعداد جعلی قدیمی | دستنخورده |
| APKجدید / ثبتنام استور / HTTP 201 | **هیچ** |

---

## ⑥) فایلها

| فایل | تغییر |
|---|---|
| `backend/api/routes/subscription_routes.py` | endpoint مهمان مایکت |
| `frontend/src/services/pricing.ts` | guest fallback → درگاه واقعی |
| `frontend/src/components/pricing/PurchaseModal.tsx` | APK fallback → لینک پرداخت |
| `backend/static/dist/assets/main-CLoYU7C2.js` | bundle تازه |
| `pages/dist/` | sync |
