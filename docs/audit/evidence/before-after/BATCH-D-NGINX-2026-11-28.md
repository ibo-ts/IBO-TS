# قبل/بعد — Batch D: Nginx (پل مرده + هدرهای تکراری)

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **اعتبارسنجی:** `nginx -t` → successful، سپس `Restart-Service IBO-TS-Nginx`

| # | مورد | قبل | بعد (شاهد زنده) |
|---|---|---|---|
| ۱ | `GET /servertoserver/` | **502 Bad Gateway** (proxy به 127.0.0.1:8765) | **404 Not Found** |
| ۲ | `GET /servertoserver` (بدون slash) | 301 → 502 | **404 Not Found** |
| ۳ | هدر `X-Content-Type-Options` | `nosniff,nosniff,nosniff` | `nosniff` |
| ④ | هدر `X-Frame-Options` | `DENY,DENY,DENY` | `DENY` |
| ⑤ | هدر `Referrer-Policy` | ۳ بار تکرار | ۱ بار |
| ۶ | هدر `Permissions-Policy` | ۳ بار تکرار | ۱ بار |
| ⑦ | `GET /` | 200 | 200 (بدون تغییر) |
| ۸ | `GET /api/v1/health` | 200 | 200 (بدون تغییر) |

## فایل تغییریافته
- `nginx/nginx-windows.conf`: حذف بلوک proxy `/servertoserver/` و جایگزینی با `return 404`؛ حذف ۶ خط `add_header` تکراری.

## لینک بازبینی
- https://ibo-ts.com/servertoserver/ → 404
- https://ibo-ts.ir/servertoserver → 404
- https://ibo-ts.com/ → 200

## یادداشت
- سرویس nginx دو بار restart شد (یک بار برای پل، یک بار برای هدرها).
- **هیچ APKجدید و هیچ تغییر PnL/استراتژی نبود.**
