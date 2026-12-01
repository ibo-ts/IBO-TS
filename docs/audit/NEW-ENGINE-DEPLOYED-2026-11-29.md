# استقرار موتورnew — زنده ✅

**تاریخ:** ۲۰۲۶-۱۱-۲۹
**درخواست مالک:** «azat mikham piyadeh koni new strategy ro»

---

## ۱) چه چیزی زنده شد

| # | تغییر | شاهد |
|---|---|---|
| ۱ | پکیج جداگانهٔ موتورnew در `scanner/engine/new_engine/` (۸ فایل، imports نسبی) | لیست فایلها |
| ۲ | پل `scanner/engine/new_engine_bridge.py` | import موفق + تست |
| ③ | `continuous_scanner.py`: پرچم `use_new_engine` —newاول، old فقط fallback در خطا | خطوط ۲۰–۲۳ و ۲۰۳+ |
| ④ | `smart_server.py`: لیست ۱۵ نماد حذف شد → discovery پویا از تمام صرافیها (کش ۵ دقیقه) | خطوط ۱۱۲–۱۱۵ و ۱۲۷+ |
| ⑤ | `scanner_data/smart_analyzer_config.json`: `use_new_engine=true` (backup قبل از تغییر) | فایل config |
| ⑥ | سرویس `IBO-TS-Scanner` restart | Status=Running |

---

## ۲) تأیید زنده

| endpoint | نتیجه |
|---|---|
| `/api/v1/signals/engine-status` | `reachable=true`, `is_running=true`, **total_markets=7134**, cycle=2 |
| `http://127.0.0.1:5500/api/status` | همان ۷٬۱۳۴ بازار |
| لاگ اسکنر | «ContinuousScannerWheel started» — **هیچ خطای `new engine failed`** |
| formerly 15 symbols | ❌ حذف شد |

> ۷٬۱۳۴ بازار = تمام بازارهای فیوچرز ۹ صرافی متصل (Bitunix، Binance، Bybit، BingX، Gate.io، HTX، Toobit، LBank + ...).

---

## ۳) قبل/بعد

| مورد | قبل | بعد |
|---|---|---|
| نمادها | ۱۵ هاردکد | **۷٬۱۳۴ پویا** |
| موتور تصمیم | SmartAnalyzerEngine قدیمی | **new engine** (پرچم روشن) |
| TP/SL | ثابت 1/10 در کد قدیم | جدول per-timeframe موتورnew |
| اندیکاتور دوم | Bollinger Tip | Bollinger + Scalp/Swing co-alignment |
| fallback | — | در خطایnew → قدیمی (ولی «نه سیگنال»new معتبر است، fallback نمیشود) |

---

## ۴) چیزی که تغییر نکرد ✅

| فایل | وضعیت |
|---|---|
| `frontend/src/services/performance.ts` | untouched |
| `frontend/src/services/dashboard.ts` | untouched |
| `DashboardView.tsx`, `PerformanceView.tsx` | untouched |
| `scanner/engine/continuous_scanner.py` | فقط پرچمnew اضافه شد — منطق PnL دستنخورده |
| پیشنهاد PnL ردشده | فراموش و حذف — دوباره مطرح نشد |

**اعداد جعلی 90/45403/3.5/12.82 داخل باندل زنده هنوز هماناند — لمس نشدند.**

---

## ⑤) محدودیت صادقانه

| # | مورد |
|---|---|
| ۱ | Trailing stop پویای موتورnew **ادغام نشد** — فعلاً TP/SL ازnew میآید و بستن پوزیشن همانند قبل است |
| ۲ | live_trading خاموش است (هیچ سفارش واقعی زده نمیشود) |
| ۳ | موتورnew فقط Bitunix futures را تحلیل میکند، ولی discovery تمام بازارها را میدهد |
| ④ | endpointهای Bitunix با پول واقعی تست نشدهاند (README پیوست) |

---

## ⑥) بازگشت (rollback)

| مورد | محل |
|---|---|
| backup پکیجnew | `scanner/engine/new_engine.bak_20261128_232753` |
| backup config | `scanner_data/smart_analyzer_config.json.bak_20261128` |
| خاموش کردنnew | `use_new_engine=false` در config + restart سرویس |

---

## ⑦) ثبتنام/آپلود استور

**هیچ External actionی نشد — هیچ HTTP 201 دریافت نشد.**

---

## ⑧ تکمیل «همه چیز با سیستم جدید» ✅

پس از درخواست مالک مبنی بر جایگزینی کامل:

| # | مورد | وضعیت |
|---|---|---|
| ۱ | Trailing Stop پویا | ✅ **فعال** — بافر ROE ۵–۸٪ / اهرم ۲۰۰ → delta=**0.0325%** price (جایگزین 0.13 قدیم) |
| ۲ | TP/SL جدولnew | ✅ کدهای زنده: `TP=4.5% SL=11%` (12h)، `TP=1.25% SL=4%` (15m) |
| ③ | Calibration module | ✅ در پکیجnew (`calibration.py`) — آمادهٔ استفاده |
| ④ | Adaptive 5-min gate | ✅ در پکیجnew (`adaptive_gate.py`) — آمادهٔ استفاده |
| ⑤ | One-position-per-symbol | ✅ منطق موجود در `smart_analyzer` نگه داشته شد |
| ⑥ | Bridge config-driven | ✅ تمام تنظیماتnew از `smart_analyzer_config.json` خوانده میشوند + hot-reload |
| ⑦ | Live trading | ❌ خاموش (بدون کلید/دستور صریح پول واقعی) |

### تأیید زندهٔ نهایی
| endpoint | نتیجه |
|---|---|
| `/api/v1/signals/engine-status` | reachable=true, running=true, **7134 markets**, cycle=2 |
| لاگ اسکنر | `SIGNAL LISTAUSDT BUY TP=4.5% SL=11%`، `LABUSDT TP=1.25% SL=4%` |
| خطا | **هیچ `new engine failed`** و هیچ traceback تازه |

### مجدداً یادآوری
اعداد جعلی PnL (`90`, `45403`, `3.5`, `12.82`) **دستنخورده**اند و پیشنهاد ردشده دوباره مطرح نشد.

---

## ⑨ اتصال نهایی Calibration + Adaptive Gate ✅

| # | مورد | وضعیت |
|---|---|---|
| ۱ | `use_calibration=true` | مدل ۱٬۱۱۲ نمونه، ۴ block، `ready=True` — احتمال کالیبرهشده با break-even مقایسه میشود |
| ۲ | `use_adaptive_gate=true` | `AdaptiveGate` هر ۵ دقیقه از `live_trades.csv` rerun میشود |
| ③ | Block/Relax موثر است | تایمفریم BLOCKED رد میشود؛ hot TFها آستانه relax میگیرند |
| ④ | مدلها در پکیجnew | `calibration_model.json`, `calibration_history.json`, `calibration.py`, `adaptive_gate.py` |
| ⑤ | خروجی سیگنال زنده بعد از اتصال | `00:18:07 SIGNAL UPUSDT ... TP=4.5% SL=11%`، `OUSDT ... TP=1.5% SL=5%` |
| ⑥ | engine-status | reachable=true, running=true, **7134 markets** |
| ⑦ | خطای جدید | ❌ هیچ |

تمام اجزای سیستمnew اکنون در جریان تصمیم زندهاند. فقط **live trading خاموش** است (نیاز به اعتبار/تأیید صریح پول واقعی).
