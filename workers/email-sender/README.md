# IBO-TS Cloudflare Email Sender Worker

Worker اختصاصی ارسال ایمیل‌های تراکنشی پلتفرم IBO-TS از طریق شبکه بومی Cloudflare (بدون Brevo و بدون هیچ سرویس ثالث).

## ۱. نحوه دیپلوی در Cloudflare

```bash
cd workers/email-sender
npx wrangler secret put EMAIL_API_TOKEN
# مقدار همان CLOUDFLARE_EMAIL_TOKEN در فایل backend/.env است
npx wrangler deploy
```

## ۲. فعال‌سازی Send Email در داشبورد Cloudflare

1. در داشبورد کلودفلر، وارد بخش **Workers & Pages** شوید.
2. ورکر `ibo-ts-email-sender` را انتخاب کنید.
3. در تب **Settings** > **Bindings**:
   - یک بایندینگ از نوع **Send Email** اضافه کرده و نام آن را `SEB` بگذارید.
   - دامنه مجاز ارسال را `ibo-ts.com` (یا دامنه‌های تأییدشده پروژه) انتخاب کنید.

## ۳. اتصال به بک‌اند IBO-TS

در فایل `backend/.env`:

```env
CLOUDFLARE_EMAIL_WORKER_URL=https://ibo-ts-email-sender.<your-subdomain>.workers.dev/send
CLOUDFLARE_EMAIL_TOKEN=cf_sec_email_894f27a1b09e4c3d827a1
CLOUDFLARE_EMAIL_FROM=noreply@ibo-ts.com
CLOUDFLARE_EMAIL_FROM_NAME=IBO-TS
SITE_DOMAIN=ibo-ts.ir
```

