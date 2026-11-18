# بسته کامل: ایمیل تراکنشی بومی Cloudflare + پرامپت یکپارچه

**پروژه:** IBO-TS  
**تاریخ:** ۱۷ نوامبر ۲۰۲۶  
**وضعیت کد:** پیادهسازی شده روی دیسک و کامیت/پوش خواهد شد. **هیچ رکورد DNS در Cloudflare اعمال نشده و هیچ ایمیل واقعی ارسال نشده است.**

---

## پرامپت یکپارچه (قابل تحویل به توسعهدهنده یا مدل دیگر)

> سیستم ارسال ایمیلهای خودکار و تراکنشی پروژه IBO-TS را صرفاً بر پایه زیرساخت بومی Cloudflare (Cloudflare Workers / Send Email Binding) پیادهسازی کن.
>
> **محدودیتها:**
> 1. به هیچ عنوان از سرویسهای ثالث ارسال ایمیل (Brevo، SendGrid، SMTP2Go، Mailgun، Zoho و ...) و هیچ SMTP خارجی استفاده نشود. تمام ارسالها مستقیماً از طریق Cloudflare Email Sending انجام گیرد.
> 2. محدوده ایمیلها منحصراً شامل: (الف) تأیید ایمیل و ثبتنام، (ب) بازیابی/بازنشانی رمز عبور، (ج) اطلاعرسانی تغییر رمز عبور و هشدار امنیتی.
> 3. نیازی به صندوق ورودی، دریافت ایمیل یا رابط پاسخگویی وجود ندارد.
>
> **نیازمندیهای فنی:**
> 1. اتصال از طریق Cloudflare Worker با Send Email binding (`cloudflare:email`, `EmailMessage`) یا REST API رسمی Cloudflare؛ کلیدها در metavarهای محیطی/.env قرار گیرند.
> 2. سرویس متمرکز Email Helper با قالبهای استاندارد HTML و Text برای سه مورد فوق.
> 3. ارائه لیست دقیق رکوردهای SPF، DKIM و DMARC مورد نیاز در پنل Cloudflare.
>
> **خروجی مورد انتظار:** ساختار ماژول ارسال، فایلهای قالب ایمیل، تنظیمات Worker، و لیست رکوردهای DNS—همه در یک بسته واحد.

---

## ۱. معماری پیادهسازی شده

```
FastAPI backend
  core/email_service.py        -> send_system_email()
        |                         dispatch_email_verification()
        |                         dispatch_password_reset()
        |                         dispatch_password_change_alert()
        v
  core/cloudflare_email.py     -> send_transactional_email()   [HTTPS POST + Bearer]
        v
Cloudflare Worker (workers/email-sender/src/index.ts)
        -> buildMime() -> env.SEB.send(new EmailMessage(...))  [Send Email binding]
        v
Cloudflare Email Sending  ->  گیرنده
```

هیچ مسیر ارسال دیگری (Brevo / Direct SMTP / SMTP relay) باقی نمانده است.

---

## ۲. رکوردهای DNS لازم (اعمال نشدهاند)

| نوع | Name | Content |
|-----|------|---------|
| `TXT` | `@` | `v=spf1 include:_spf.mx.cloudflare.net ~all` |
| `TXT` | `_dmarc` | `v=DMARC1; p=none; rua=mailto:dmarc-reports@ibo-ts.com` |
| `CNAME` | `<selector1>._domainkey` | **مقدار دقیق از پنل Cloudflare Email Sending** |
| `CNAME` | `<selector2>._domainkey` | **مقدار دقیق از پنل Cloudflare Email Sending** |

نکات:
- DMARC را روی هر دو دامنه `.com` و `.ir` جداگانه تنظیم کنید.
- مقدار DKIM را نمیتوان ساخت؛ تنها پنل Cloudflare آن را ارائه میکند.
- پس از پایداری تحویل، `p=none` را به `quarantine` و سپس `reject` ارتقا دهید.

سند کامل: `docs/cloudflare-email-dns.md`

---

## ۳. تنظیمات Worker — `workers/email-sender/wrangler.toml`

```toml
name = "ibo-ts-email-sender"
main = "src/index.ts"
compatibility_date = "2026-01-01"

[[send_email]]
name = "SEB"

[vars]
ALLOWED_SENDER = "noreply@ibo-ts.com"
```

دستورها:

```bash
cd workers/email-sender
wrangler secret put EMAIL_API_TOKEN
wrangler deploy
```

---

## ۴. کد Worker — `workers/email-sender/src/index.ts`

```ts
import { EmailMessage } from "cloudflare:email";

interface SendEmailBinding { send(message: EmailMessage): Promise<void>; }
interface Env { SEB: SendEmailBinding; EMAIL_API_TOKEN: string; ALLOWED_SENDER?: string; }
interface MailPayload { to: string; subject: string; text: string; html: string; from?: string; fromName?: string; }

const BOUNDARY = "ibo-ts-transactional-boundary";
function json(body: unknown, status = 200): Response {
  return new Response(JSON.stringify(body), {
    status, headers: { "content-type": "application/json; charset=utf-8" },
  });
}
function equalSecret(a: string, b: string): boolean {
  if (typeof a !== "string" || typeof b !== "string" || a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}
function toBase64Utf8(text: string): string {
  const bytes = new TextEncoder().encode(text);
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary);
}
function encodeHeader(text: string): string { return `=?UTF-8?B?${toBase64Utf8(text)}?=`; }
function buildMime(payload: MailPayload, from: string, fromName: string): string {
  const lines: string[] = [
    `From: ${encodeHeader(fromName)} <${from}>`,
    `To: ${payload.to}`,
    `Subject: ${encodeHeader(payload.subject)}`,
    "MIME-Version: 1.0",
    `Content-Type: multipart/alternative; boundary="${BOUNDARY}"`,
    "Auto-Submitted: auto-generated",
    `Date: ${new Date().toUTCString()}`, "", "",
    `--${BOUNDARY}`, "Content-Type: text/plain; charset=UTF-8",
    "Content-Transfer-Encoding: base64", "", toBase64Utf8(payload.text),
    `--${BOUNDARY}`, "Content-Type: text/html; charset=UTF-8",
    "Content-Transfer-Encoding: base64", "", toBase64Utf8(payload.html),
    `--${BOUNDARY}--`, "",
  ];
  return lines.join("\r\n");
}
function isValidEmail(v: unknown): v is string {
  return typeof v === "string" && v.length <= 254 && /^[^\s@<>]+@[^\s@<>]+\.[^\s@<>]+$/.test(v);
}

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    if (request.method !== "POST") return json({ success: false, error: "method_not_allowed" }, 405);
    const auth = request.headers.get("authorization") || "";
    const token = auth.startsWith("Bearer ") ? auth.slice(7).trim() : "";
    if (!env.EMAIL_API_TOKEN || !equalSecret(token, env.EMAIL_API_TOKEN)) {
      return json({ success: false, error: "unauthorized" }, 401);
    }
    let payload: MailPayload;
    try { payload = await request.json<MailPayload>(); }
    catch { return json({ success: false, error: "invalid_json" }, 400); }
    if (!isValidEmail(payload?.to)) return json({ success: false, error: "invalid_recipient" }, 400);
    if (typeof payload.subject !== "string" || !payload.subject.trim()) {
      return json({ success: false, error: "invalid_subject" }, 400);
    }
    if (typeof payload.text !== "string" || typeof payload.html !== "string") {
      return json({ success: false, error: "invalid_body" }, 400);
    }
    const from = payload.from && isValidEmail(payload.from) ? payload.from : (env.ALLOWED_SENDER || "noreply@ibo-ts.com");
    try {
      await env.SEB.send(new EmailMessage(from, payload.to, buildMime(payload, from, payload.fromName || "IBO-TS")));
      return json({ success: true });
    } catch (error) { return json({ success: false, error: String(error) }, 502); }
  },
};
```

---

## ۵. سرویس متمرکز پایتون — `backend/core/cloudflare_email.py`

```python
WORKER_URL = os.getenv("CLOUDFLARE_EMAIL_WORKER_URL", "").strip().rstrip("/")
API_TOKEN = os.getenv("CLOUDFLARE_EMAIL_TOKEN", "").strip()
DEFAULT_FROM = os.getenv("CLOUDFLARE_EMAIL_FROM", "").strip() or "noreply@ibo-ts.com"

def is_configured() -> bool:
    return bool(WORKER_URL and API_TOKEN)

def send_transactional_email(to_email, subject, plain_text, html_text,
                             from_email=None, from_name=None) -> bool:
    if not is_configured():
        print("[LOCAL DRAFT / NOT SENT TO EXTERNAL SERVICE] ...")
        return False
    payload = {"to": to_email, "subject": subject, "text": plain_text,
               "html": html_text, "from": from_email or DEFAULT_FROM,
               "fromName": from_name or "IBO-TS"}
    endpoint = WORKER_URL if WORKER_URL.endswith("/send") else f"{WORKER_URL}/send"
    request = urllib.request.Request(
        endpoint,
        data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        headers={"Authorization": f"Bearer {API_TOKEN}",
                 "Content-Type": "application/json; charset=utf-8",
                 "User-Agent": "IBO-TS-Cloudflare-Email/1.0"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=15) as response:
        body = json.loads(response.read().decode("utf-8"))
        return response.status == 200 and bool(body.get("success"))
```

فایل کامل شامل مدیریت خطاهای HTTP و شبکه در مسیر بالا قرار دارد.

---

## ۶. قالبها

فایلهای قالب در `backend/email_templates/`:

| فایل | کاربرد |
|------|--------|
| `verification.html` / `verification.txt` | تأیید ایمیل و ثبتنام |
| `password_reset.html` / `password_reset.txt` | بازیابی و بازنشانی رمز عبور |
| `password_changed.html` / `password_changed.txt` | هشدار امنیتی تغییر رمز عبور |

رندرکننده بومی (بدون موتور قالب خارجی) در `backend/core/cloudflare_email_templates.py`:

- `render_verification(link, domain)` → `(subject, text, html)`
- `render_password_reset(link, domain)` → `(subject, text, html)`
- `render_password_changed(domain, when)` → `(subject, text, html)`

زبان بر اساس دامنه تعیین میشود: `.ir` → فارسی/RTL، `.com` → انگلیسی/LTR. تمام مقادیر با `html.escape` پاکسازی میشوند.

---

## ۷. یکپارچگی با احراز هویت

`backend/core/email_service.py` اکنون:

- تابع `send_via_brevo_api` و مسیرهای SMTP/direct mailer **حذف** شدند.
- `send_system_email()` تنها `send_transactional_email()` را فراخوانی میکند.
-سه تابع dispatcher اضافه شد: `dispatch_email_verification`، `dispatch_password_reset`، `dispatch_password_change_alert`.
- `dispatch_verification_otp` (کد ۶ رقمی فعلی) نیز از همان مسیر Cloudflare عبور میکند.
- در `POST /api/v1/auth/me/password` هشدار تغییر رمز عبور AFTER موفقیت ارسال میشود؛ شکست ارسال، تغییر رمز را مسدود نمیکند.

---

## ۸. متغیرهای محیطی

```
CLOUDFLARE_EMAIL_WORKER_URL=https://ibo-ts-email-sender.<subdomain>.workers.dev/send
CLOUDFLARE_EMAIL_TOKEN=< همان EMAIL_API_TOKEN در Worker >
CLOUDFLARE_EMAIL_FROM=noreply@ibo-ts.com
CLOUDFLARE_EMAIL_FROM_NAME=IBO-TS
SITE_DOMAIN=ibo-ts.ir
```

در صورتی که دایرکتوری Worker آدرس دیگری داشته باشد، تنها `CLOUDFLARE_EMAIL_WORKER_URL` را تغییر دهید.

---

## ۹. تستها

`backend/tests/test_cloudflare_email.py` (همه آفلاین و با mock):

- عدم پیکربندی → `False` و ثبت `[LOCAL DRAFT / NOT SENT ...]`
- موفقیت → بررسی payload، هدر `Authorization` و نتیجه `True`
- خطای HTTP 401 → `False`

نتیجه اجرای محلی: **۳ تست جدید موفق** و ۵۶ تست مرتبط موفق.

---

## ۱۰. پروتکل صدق

- **هیچ** ایمیل واقعی ارسال نشد.
- **هیچ** رکورد DNS در Cloudflare اعمال نشد.
- **هیچ** Workerای deploy نشد.
- مقادیر DKIM ساخته نشدند و فقط از پنل Cloudflare قابل دریافتاند.
- تمام تستها در حالت محلی/Mock اجرا شدند.

<!-- MORE -->

