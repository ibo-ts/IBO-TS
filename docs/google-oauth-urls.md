# Google OAuth — لیست دقیق Origin و Redirect URI

برای همان client_id / client_secret موجود در پروژه (یک OAuth Client واحد برای هر دو دامنه).  
منبع: `backend/api/routes/auth_google.py` → `GOOGLE_OAUTH_REDIRECT_HOSTS` و نحوه ساخت `redirect_uri`.

---

## ۱. Authorized JavaScript origins

اینها برای دکمه Google Identity Services (`ux_mode: popup`) لازماند:

```text
https://ibo-ts.ir
https://www.ibo-ts.ir
https://landing.ibo-ts.ir
https://ibo-ts.com
https://www.ibo-ts.com
https://landing.ibo-ts.com
http://localhost:3001
http://127.0.0.1:3001
http://localhost
http://127.0.0.1
```

موارد ضروری production: چهار خط اول `.ir` و `.com` (با www). باقی اختیاریاند.

---

## ۲. Authorized redirect URIs

اینها دقیقاً همان_uriهاییاند که بکاند هنگام شروع و تأیید کد میسازد:

```text
https://ibo-ts.ir/api/v1/auth/google/callback
https://www.ibo-ts.ir/api/v1/auth/google/callback
https://landing.ibo-ts.ir/api/v1/auth/google/callback
https://ibo-ts.com/api/v1/auth/google/callback
https://www.ibo-ts.com/api/v1/auth/google/callback
https://landing.ibo-ts.com/api/v1/auth/google/callback
http://localhost:3001/api/v1/auth/google/callback
http://127.0.0.1:3001/api/v1/auth/google/callback
http://localhost/api/v1/auth/google/callback
http://127.0.0.1/api/v1/auth/google/callback
```

نکات:
- Google در redirect URIها wildcard ACCEPT نمیکند؛ عیناً همین متنها را وارد کنید.
- `/api/v1/auth/google/start` و `/api/v1/auth/google/config` نیازی به ثبت ندارند.
- دکمه GSI در حالت popup از redirect URI استفاده نمیکند، ولی جریان Authorization Code (با client secret) از آن استفاده میکند؛ هر دو لیست را پر کنید.

---

## ۳. بررسی تطابق با کد

- هاستهای مجاز در بکاند: `ibo-ts.ir`، `www.ibo-ts.ir`، `landing.ibo-ts.ir`، `ibo-ts.com`، `www.ibo-ts.com`، `landing.ibo-ts.com`، localhost/127.0.0.1 با پورت 3001 یا 80.
- الگوی ساخت: `{proto}://{host}/api/v1/auth/google/callback`.
- `proto` برای localhost و 127.0.0.1 = `http` و برای بقیه = `https`.

---

## ۴. اقدام external

هیچ موردی توسط این عامل در Google Cloud Console اعمال نشده است. لیست بالا فقط برای وارد کردن دستی توسط مالک پروژه است.
