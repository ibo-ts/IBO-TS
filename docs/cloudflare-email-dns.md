# Cloudflare Email Sending — DNS و تنظیمات ارسال ایمیل بومی

این سند فقط رکوردهای لازم را فهرست میکند. **هیچ رکوردی توسط این عامل در Cloudflare اعمال نشده است** و مقادیر DKIM فقط از پنل Cloudflare قابل خواندناند.

> هدف: ارسال ایمیلهای تراکنشی سیستم (تأیید ثبتنام/OTP، بازنشانی رمز عبور، هشدار تغییر رمز) صرفاً از طریق Cloudflare Workers + Send Email binding. هیچ سرویس ثالثی (Brevo، SendGrid، SMTP2Go، Mailgun و ...) استفاده نمیشود.

---

## ۱. رکوردهای DNS لازم

| نوع | Name | Content | توضیح |
|-----|------|---------|-------|
| `TXT` | `@` | `v=spf1 include:_spf.mx.cloudflare.net ~all` | اجازه ارسال از سرورهای Cloudflare. مقدار دقیق را از پنل Email Sending تأیید کنید. |
| `TXT` | `_dmarc` | `v=DMARC1; p=none; rua=mailto:dmarc-reports@ibo-ts.com` | شروع با `none` برای جمعآوری گزارشها؛ پس از تأیید تحویل، به `quarantine` و سپس `reject` ارتقا دهید. |
| `CNAME` | `<selector1>._domainkey` | مقدار ارائهشده توسط Cloudflare | **مقدار واقعی را فقط از پنل Cloudflare بگیرید.** |
| `CNAME` | `<selector2>._domainkey` | مقدار ارائهشده توسط Cloudflare | Cloudflare معمولاً دو رکورد DKIM میدهد؛ هر دو را اضافه کنید. |

نکات:
- دامنه فرستنده (`CLOUDFLARE_EMAIL_FROM`) باید با دامنهای که Email Sending در Cloudflare برای آن تأیید شده است مطابقت داشته باشد (مثلاً `noreply@ibo-ts.com`).
- رکورد DMARC را روی هر دو دامنه (`ibo-ts.com` و `ibo-ts.ir`) بهصورت جداگانه تنظیم کنید.
- تا زمانی که DKIM توسط Cloudflare تأیید نشود، ایمیلها ممکن است در Spam قرار گیرند.

---

## ۲. Worker

فایلها:

- `workers/email-sender/wrangler.toml`
- `workers/email-sender/src/index.ts`

دستورها:

```bash
cd workers/email-sender
wrangler secret put EMAIL_API_TOKEN
wrangler deploy
```

پس از deploy، آدرس Worker را در `CLOUDFLARE_EMAIL_WORKER_URL` قرار دهید، مثلاً:

```
CLOUDFLARE_EMAIL_WORKER_URL=https://ibo-ts-email-sender.<your-subdomain>.workers.dev/send
```

نام binding در `wrangler.toml` و کد Worker (`SEB`) باید با آنچه در پنل Cloudflare ساختهاید یکسان باشد.

---

## ۳. متغیرهای محیطی بکاند

```
CLOUDFLARE_EMAIL_WORKER_URL=
CLOUDFLARE_EMAIL_TOKEN=
CLOUDFLARE_EMAIL_FROM=noreply@ibo-ts.com
CLOUDFLARE_EMAIL_FROM_NAME=IBO-TS
SITE_DOMAIN=ibo-ts.ir
```

`CLOUDFLARE_EMAIL_TOKEN` همان راز `EMAIL_API_TOKEN` داخل Worker است.

---

## ۴. وضعیت اجرا

تا زمانی که متغیرهای بالا تنظیم نشده باشند، کد هیچ ایمیلی ارسال نمیکند و پیام زیر را ثبت مینماید:

`[LOCAL DRAFT / NOT SENT TO EXTERNAL SERVICE]`

هرگز نباید چنین تلاشی را بهعنوان «ایمیل ارسالشده» گزارش کرد.
