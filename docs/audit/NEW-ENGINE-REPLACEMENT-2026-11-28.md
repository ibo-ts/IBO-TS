# جایگزینی موتور تحلیلی IBO-TS با موتور BitunixFuturesScanner

**تاریخ:** ۲۰۲۶-۱۱-۲۸
**منبع:** `C:\Users\Administrator\Desktop\BitunixFuturesScanner`
**وضعیت:** **staging/test فقط.** روی موتور زندهٔ IBO-TS هیچ تغییری اعمال نشده و سرویسها restart نشدهاند.

---

## ۰) ⚠️ هشدار امنیتی فوری

فایل `settings.json` پیوست حاوی **کلید و secrete واقعی Bitunix بهصورت plaintext** در فیلدهای `api_key` و `api_secret` است (مقادیر اینجا چاپ نمیشوند).

| # | اقدام | اولویت |
|---|---|---|
| ۱ | این دو مقدار را **بلافاصله rotate** کن در پنل Bitunix | P0 |
| ۲ | در کپی staging ما (`settings.sanitized.json`) هر دو خالی و `live_trading=false` است | ✅ |
| ۳ | هرگز settings.json اصلی را در مخزن یا لاگ کپی نکن | P0 |

نکتهٔ مثبت: `live_trading=false` در فایل پیوست، یعنی سفارش واقعی زده نمیشد.

---

## ۱) موتور پیوست دقیقاً چه دارد؟

| قابلیت | فایل | توضیح |
|---|---|---|
| استراتژی Scalp/Swing | `strategies/scalp_swing_strategy.py` | EMA9/21 + RSI7 + ATR14، TP=2.5×ATR، SL=1.5×ATR |
| استراتژی Bollinger Tip | `strategies/bollinger_tip_strategy.py` | باند مسطح + خمشدن باند مقابل (second indicator) |
| Confluence | `engine/confluence_analyzer.py` | وزندهی ۱۲ تایمفریم + co-alignment + grade |
| Trailing Stop پویا | `web_ui.py:603-635` | فعالسازی نزدیک TP، ratchet فقط به سمت سود |
| جدول TP/SL | `tpsl_table.py` | 1m 0.5/2.5 … 1h 2/6 |
| Calibration | `calibration.py`, `adaptive_gate.py` | یادگیری raw score → win rate واقعی |
| یک پوزیشن per symbol | `web_ui.py` + تست | جلوگیری از دوبله و انباشت |
| Live trading | `api/bitunix_trader.py` | خاموش پیشفرض |

> README صریحاً میگوید endpointها فقط با mock تست شدهاند و «Verify before real money» لازم است.

---

## ۲) معماری پل (staging)

```
[ BitunixFuturesScanner code ]  (کپی تمیز، بدون secrets/logs)
        │
        ▼
[ staging/new-engine/adapter.py ]  →  دیکت مطابق SmartSignalAlert IBO-TS
        │
        ▼
[ staging/new-engine/trailing_engine.py ]  →  ratchet مستقل و تستپذیر
        │
        ▼
[ IBO-TS scanner_data / signals API ]   ← فقط بعد از تأیید مالک
```

فایلها:
- `staging/new-engine/` — ۲۲ فایل کد، بدون `settings.json` اصلی و بدون `scanner.log` ۳۲MB
- `adapter.py`, `trailing_engine.py`, `test_bridge.py`, `compare_old.py`, `compare_new.py`
- `settings.sanitized.json` — کلیدها خالی، live_trading=false

---

## ۳) تستها (سیستم عامل واقعی)

### ۳-۱) تستهای اصلی موتور پیوست
`python tests/test_full_suite.py` → **5/5 OK** (scalp swing، confluence toggle، hedge TP/SL، trailing، tray).

### ۳-۲) تستهای پل ما
`python test_bridge.py` → **8/8 OK**

| # | تست | نتیجه |
|---|---|---|
| ۱ | تبدیل candle به مدلnew | OK |
| ۲ | schema خروجی مطابق `SmartSignalAlert` | OK |
| ③ | جدول TP/SL (15m → 1.25/4.0) | OK |
| ④ | خاموشکردن scalp → جلوگیری از سیگنال | OK |
| ⑤ | gate حداقل اطمینان | OK |
| ⑥ | trailing LONG ratchet + عدم بستن دوبار | OK |
| ⑦ | trailing SHORT ratchet | OK |
| ⑧ | تنظیمات بدون secret | OK |

### ۳-۳) مقایسهٔ عملکردی Old vs New (همان کندلها)

| موتور | نتیجه |
|---|---|
| **Old IBO-TS** (`SmartAnalyzerEngine.evaluate_symbol`) | **بدون سیگنال** (تنها ۱۵m دادهایم؛ موتور قدیمی طیف کامل 1m–1d میخواهد) |
| **New engine adapter** | **BUY**، TP=1.25%، SL=4.0%، confidence=77، grade=EXCELLENT |

> مقایسه کاملاً برابر نیست: موتور قدیمی با طیف کامل تایمفریمها ارزیابی میشود. این نتیجه فقط نشان میدهد موتورnew با دادهٔ محدودتر هم تصمیم میدهد.

---

## ۴) جدول قبل/بعد — موتور قدیم ← موتورnew

| # | ویژگی | موتور قدیم IBO-TS | موتورnew پیشنهادی |
|---|---|---|---|
| ۱ | TP/SL | ثابت 1%/10% در config | جدول per-timeframe (15m=1.25/4) |
| ۲ | Trailing stop | وجود ندارد | پویا، ratchet، sync با صرافی |
| ③ | دومین اندیکاتور | Bollinger Tip | Bollinger Tip + Scalp/Swing co-alignment |
| ④ | Confluence | ۱۲ تایمفریم با strictness | وزندهی + co-alignment bonus 2.2× |
| ⑤ | Calibration | ندارد | raw score → win rate واقعی |
| ⑥ | Adaptive gate | ندارد | بلاک تایمفریمهای منفی + shadow trades |
| ⑦ | EV gate | خاموش | `require_positive_ev=true` |
| ⑧ | AI fail mode | fail-open | fail-closed |
| ⑨ | پوزیشنها | نامحدود (0) | `max_open_positions`, one-per-symbol |
| ⑩ | خروجی | `SmartSignalAlert` | همان schema (adapter) |
| ⑪ | منبع data | Bitunix همراه ۱۸ صرافی | Bitunix futures |
| ⑫ | اجرا | سرویس `IBO-TS-Scanner` | همان سرویس + adapter (بدون APKجدید) |

---

## ⑤) پروتکل deploy (منتظر تأیید تو)

| مرحله | وضعیت |
|---|---|
| ۱ | کپی تمیز + adapter + ۱۳ تست | ✅ |
| ۲ | بازبینی تو | ⏳ |
| ③ | تأیید نهایی و ساخت `APPROVED.flag` | ⏳ |
| ④ | خاموش کردن localhost 8899 | ⏳ |
| ⑤ | جایگزینی موتور در `scanner/` + restart `IBO-TS-Scanner` | ⏳ |
| ⑥ | تست زنده: engine-status، تعداد سیگنال، PnL، trailing | ⏳ |

**هیچ ثبتنام استور، آپلود APK و هیچ External actionی انجام نشده و هیچ HTTP 201 دریافت نشده است.**

---

## ⑥) محدودیتها

| # | مورد |
|---|---|
| ۱ | endpointهای Bitunix با real money تست نشدهاند (README خود پیوست) |
| ۲ | در مقایسه Old/New تایمفریمها برابر نبودند |
| ③ | motorenew فقط Bitunix را پوشش میدهد، در حالی که IBO-TS ۱۸ آداپتور دارد |
| ④ | تا تأیید تو، موتور قدیمی زنده است |
