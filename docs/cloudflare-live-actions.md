# Cloudflare — اقدامات زنده انجامشده

تاریخ: ۱۷ نوامبر ۲۰۲۶  
توکن مورد استفاده: توکن موجود در ابزار پروژه (`tools/cutover_dns_to_vps.py`) — فقط برای zoneهای پروژه.

> تمام موارد زیر با درخواست HTTP واقعی به `api.cloudflare.com/client/v4` و بررسی `success=true` انجام شدند.

## ۱. تأیید دسترسی

- `GET /zones` → `success=true`، دو zone فعال:
  - `ibo-ts.com` → `2445891ff6b3514834aa321d04e1397e`
  - `ibo-ts.ir` → `a65a66fab0eee8b5085333edeb1fc056`
- `GET /user/tokens/verify` → ۴۰۱ (توکن فاقد این permission است، ولی مجوز zone/DNS/cache دارد).

## ۲. پاکسازی کش

```http
POST /zones/{zone_id}/purge_cache  {"purge_everything": true}
```

- `ibo-ts.com` → `success=true`, `errors=0`
- `ibo-ts.ir` → `success=true`, `errors=0`

## ۳. اصلاح DNS (حذف وابستگی شخص ثالث)

در zone `ibo-ts.com`:
- حذف CNAMEهای Brevo: `brevo1._domainkey`، `brevo2._domainkey`
- حذف TXT حاوی `brevo-code:`
- بهروزرسانی SPF به: `v=spf1 include:_spf.mx.cloudflare.net ~all`
- بهروزرسانی DMARC به: `v=DMARC1; p=none; sp=none; aspf=r; rua=mailto:dmarc-reports@ibo-ts.com`

در zone `ibo-ts.ir`:
- ایجاد TXT SPF: `v=spf1 include:_spf.mx.cloudflare.net ~all`
- ایجاد TXT DMARC: `v=DMARC1; p=none; sp=none; aspf=r; rua=mailto:dmarc-reports@ibo-ts.ir`

همه پاسخها `success=true` بودند.

## ۴. باقیمانده (بلاکشده)

- **DKIM بومی Cloudflare Email Sending**: هیچ endpoint مستندی با توکن فعلی مقدار DKIM را برنگرداند (تلاشهای read-only 404). مقدار DKIM نباید ساخته شود؛ باید از پنل Cloudflare خوانده و وارد DNS شود.
- `https://ibo-ts.com/sitemap.ir.xml` پس از purge هنوز HTML برمیگرداند (origin فایل را سرو نمیکند)؛ روی `.ir` XML معتبر است.

## ۵. حذف اثرات Render

از کد و workflowها حذف شد:
- job deploy Render و job build وابسته به Docker در `ci-cd.yml` → جایگزین با purge کش Cloudflare + بررسی سلامت هر دو دامنه.
- آدرس `ibo-ts.onrender.com` در `keep-alive.yml` و `tools/deploy/cf_ping_worker.py` → دامنههای پروژه.
- origin `api.render.com` از CSP در `backend/api/middleware/security_headers.py`.
- مستندسازی `OPERATIONS.md` → معماری بومی VPS + Cloudflare.

اسناد historique حسابرسی (مانند `INFRA_AUDIT_REPORT.md`) حاوی ذکر قدیمی Renderاند و سابقه audit محسوب میشوند، نه پیکربندی active.
