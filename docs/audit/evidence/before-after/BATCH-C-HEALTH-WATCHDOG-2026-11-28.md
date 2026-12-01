# قبل/بعد — Batch C: Healthcheck واقعی + خاموش کردن حلقهٔ Hermes

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **سرویسهای راهاندازی مجدد:** `IBO-TS-Backend`, `IBO-TS-Watchdog`

| # | مورد | قبل | بعد (شاهد زنده) |
|---|---|---|---|
| ۱ | `GET /api/v1/health` | **404** | **200** + `{"status":"ok","db":true,"scanner":true,"scanner_last_write_age_seconds":4.8}` |
| ۲ | محتوای health | SPA HTML 200 (`/health`) | JSON واقعی با بررسی DB (`SELECT 1`) و تازگی `detected_signals.json` |
| ۳ | رفتار در Failed state | فاقد بررسی | **503** + `status: degraded` |
| ④ | CI healthcheck | `curl "$host/"` + فقط 200 | `curl "$host/api/v1/health"` + بررسی `"status":"ok"` |
| ۵ | لاگ Watchdog | WARN هر ۲ دقیقه (۱۲+ خط در ۲۴ دقیقه) | WARN با `(cooldown 30 min)` + فایل state |
| ۶ | state فایل Hermes | وجود نداشت | `scanner_data/hermes_watchdog_state.json` = True |

## لینکهای بازبینی
- https://ibo-ts.com/api/v1/health
- https://ibo-ts.ir/api/v1/health
- `tools/keepalive_watchdog.ps1:194-245`
- `.github/workflows/ci-cd.yml:127-139`
- `logs/watchdog.log` (آخرین خط: `09:12:47 ... (cooldown 30 min)`)

## فایلهای تغییریافته
| فایل | تغییر |
|---|---|
| `backend/api/app.py` | endpoint واقعی `/api/v1/health` |
| `.github/workflows/ci-cd.yml` | healthcheck واقعی بهجای SPA 200 |
| `tools/keepalive_watchdog.ps1` | cooldown ۳۰ دقیقهای |

## یادداشت
- **هیچ APKجدیدی ساخته یا نصب نشد.**
- **هیچ تغییری در PnL/استراتژی نشد.**
