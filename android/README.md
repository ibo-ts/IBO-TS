# IBO-TS Android App

اپلیکیشن رسمی سامانه معاملاتی [ibo-ts.com](https://ibo-ts.com)

---

## 🚀 ساخت خودکار APK (GitHub Actions)

هر بار که یه tag بزنی، GitHub خودش APK می‌سازه، امضا می‌کنه و Release می‌کنه:

```bash
git tag v2.1.0
git push origin v2.1.0
```

بعد از ~۵ دقیقه APK در **Releases** آماده‌ست.

---

## 📋 راهنمای راه‌اندازی اولیه

### قدم ۱ — ریپو GitHub بساز
```bash
git init
git add .
git commit -m "Initial commit"
git remote add origin https://github.com/USERNAME/ibo-ts-android.git
git push -u origin main
```

### قدم ۲ — Keystore بساز (فقط یه بار!)
```bash
bash setup_keystore.sh
```
> ⚠️ این keystore را هرگز پاک نکن. هر APK باید با همین keystore امضا بشه.

### قدم ۳ — Secrets را در GitHub تنظیم کن
برو به: `Settings → Secrets and variables → Actions → New repository secret`

| Secret | توضیح |
|--------|-------|
| `KEYSTORE_BASE64` | خروجی `base64 -w0 app/keystore/ibo-ts-release.jks` |
| `KEYSTORE_PASSWORD` | پسورد keystore (پیش‌فرض: `IboTs2026Secure!`) |
| `KEY_ALIAS` | `ibots` |
| `KEY_PASSWORD` | پسورد key (همون پسورد keystore) |

**اختیاری — برای deploy خودکار به سرور:**

| Secret | توضیح |
|--------|-------|
| `SERVER_SSH_HOST` | IP سرور VPS |
| `SERVER_SSH_USER` | نام کاربری SSH |
| `SERVER_SSH_KEY` | کلید خصوصی SSH |

---

## ❓ چرا Play Protect Warning میاد؟

این پیام برای **همه APK های خارج از Play Store** میاد — از Google،
نه از مشکل کد. با گذشت زمان و نصب‌های بیشتر کم می‌شه.

**مهم‌ترین عامل برای کاهش warning:**
همیشه با **همین keystore ثابت** امضا کن — هر بار که keystore عوض بشه،
Google از صفر شروع می‌کنه به اعتمادسازی.

---

## 📱 مشخصات

| آیتم | مقدار |
|------|-------|
| Package ID | `com.ibots.trading` |
| Min Android | 7.0 (API 24) |
| Target | Android 14 (API 34) |
| URL | `https://ibo-ts.com` |
| دسترسی‌ها | فقط اینترنت و وضعیت شبکه |
