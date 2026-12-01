# قبل/بعد — Batch B: حلقهٔ Hermes Watchdog

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **فایل:** `tools/keepalive_watchdog.ps1` خطوط ۱۹۴–۲۱۰

| # | مورد | قبل | بعد |
|---|---|---|---|
| ۱ | رفتار در زمانی کهdashboard خاموش است | تلاش مجدد **هر ۲ دقیقه**، بدون محدودیت | حداکثر **یک تلاش در هر ۳۰ دقیقه** |
| ۲ | لاگ `watchdog.log` | WARN مکرر (~۲۹۳KB) | DEBUG کوتاه «in cooldown» + एक WARN در هر ۳۰ دقیقه |
| ۳ | فرایند `hermes.exe` | استارتهای متعدد بالقوه | جلوگیری از تکثیر |
| ④ |state فایل | وجود نداشت | `scanner_data/hermes_watchdog_state.json` با `last_attempt_utc` |
| ۵ | اعتبارسنجی syntax | — | `[Parser]::ParseFile` → **PowerShell syntax OK** |

## یادداشت
- سرویس Watchdog نیاز به **reload/restart** دارد تا کد جدید اعمال شود؛ این کار در فاز بعدی انجام میشود.
- این تغییر هیچ ارتباطی با PnL/استراتژی ندارد.
- مشکل ریشهایdashboard (چرا بالا نمیآید) باقیست و نیاز به بر دستی خطای `hermes dashboard` دارد.

## لینک بازبینی
- `tools/keepalive_watchdog.ps1:194-245`
- `logs/watchdog.log` (پس از restart)
