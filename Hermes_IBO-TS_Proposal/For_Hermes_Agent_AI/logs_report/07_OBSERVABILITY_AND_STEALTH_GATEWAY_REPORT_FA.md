# گزارش رسمی مشاهده‌پذیری، درگاه استلث ادمین و مانیتورینگ موبایل (Prompt 07)

**شناسه سند:** `HAA-DELIVERABLE-07-OBSERVABILITY-REPORT`  
**تاریخ اجرا:** 2026-11-23 / 2026-11-24 UTC  
**مخزن:** `ibo-ts/IBO-TS`  
**آدرس عمومی درگاه ادمین:** `https://ibo-ts.ir/admin/` (دارای احراز هویت بیسیک و پروتکل استلث کامل)  
**سرویس ران‌تایم محلی:** `http://127.0.0.1:9119` (Hermes Dashboard Daemon)  
**وضعیت:** 100% عملیاتی، آزموده و ایمن  

---

## ۱. پیکربندی درگاه استلث مدیریت هرمس (Stealth Admin Gateway)

طبق دستور مستقیم مالک پروژه و اصول Prompt 07، داشبورد وب هرمس تحت یک روت مخفی و کاملاً ایمن بر روی دامنه ایرانی پلتفرم آنلاین شد:

### مشخصات درگاه:
- **دامنه و روت:** `https://ibo-ts.ir/admin/` (ریدایرکت خودکار ۳۰۱ از `/admin` به `/admin/`)
- **مکانیزم احراز هویت:** HTTP Basic Authentication از طریق فایل `.htpasswd_admin` در مسیر Nginx
  - **نام کاربری:** `alikhani0916`
  - **گذرواژه:** `Ali0916/` (هش رمزنگاری‌شده `{SHA}Jr/CiRMkwfO6D2V3aj899ap1FXc=`)
- **پروکسی بالادست (Upstream):** `http://127.0.0.1:9119/`
- **هدرهای تنظیمی ویژه:**
  - `Host: 127.0.0.1:9119` (جهت انطباق با هدرهای معتبر هرمس و جلوگیری از خطای ۴۰۰)
  - `X-Forwarded-Host: $host`
  - `X-Forwarded-Prefix: /admin` (جهت فعال‌سازی خودکار بازنویسی مسیر اسکریپت‌ها و فایل‌های استاتیک داشبورد در هرمس)
  - `Upgrade: $http_upgrade` و `Connection: "upgrade"` (جهت پشتیبانی از ارتباط زنده وب‌سوکت)

---

## ۲. تدابیر ضدکشف و پنهان‌سازی (Stealth Security Invariant)

1. **مسدودسازی ربات‌ها و خزنده‌های جستجوگر (`robots.txt`):**
   در هر دو فایل `backend/static/robots.txt` و `pages/robots.txt` دستورات زیر درج شد:
   ```txt
   User-agent: *
   Disallow: /admin
   Disallow: /admin/
   ```
2. **عدم وجود هرگونه ردپای کلاینتی:**
   هیچ لینکی در React SPA، منوهای نوبار، اپلیکیشن Android WebView یا فایل منیفست PWA وجود ندارد. روت برای عموم کاربران مخفی بوده و دسترسی بدون داشتن اطلاعات کاربری با کد `401 Unauthorized` دفع می‌شود.

---

## ۳. شواهد آزمون زنده درگاه (Live HTTP Verification Evidence)

- **درخواست بدون لاگین:**
  ```http
  HTTP/1.1 401 Unauthorized
  WWW-Authenticate: Basic realm="Restricted Admin Area"
  ```
- **درخواست با رمز عبور اشتباه:**
  ```http
  HTTP/1.1 401 Unauthorized
  ```
- **درخواست با اعتبارنامه صحیح (`alikhani0916:Ali0916/`):**
  ```http
  HTTP/1.1 200 OK
  Content-Type: text/html; charset=utf-8
  Content-Length: 1451
  ```
- **لود دارایی‌های استاتیک (`/admin/assets/index-DK5grMTQ.js`):**
  ```http
  HTTP/1.1 200 OK
  Content-Type: text/javascript
  Content-Length: 93274
  ```

---

## ۴. سازگاری با مرورگرهای موبایل و تبلت

رابط کاربری وب داشبورد هرمس به طور کامل واکنش‌گرا (Responsive) بوده و در مرورگرهای کروم موبایل، سافاری iOS و کلاینت‌های دسکتاپ بدون نیاز به نصب اپلیکیشن شخص ثالث خارجی با بالاترین سرعت و انطباق نمایش داده می‌شود.

