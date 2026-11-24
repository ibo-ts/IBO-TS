# IBO-TS Multi-Store Submission Master Guide

تمام ساختار فنی، مانیفست‌های ایزوله، درگاه‌های پرداخت درون‌برنامه‌ای (Bazaar & Myket AIDL v3 + Consume)، حالت همراه سازمانی (OEM Companion Mode)، مسیرهای Privacy/Terms و حذف دائمی حساب کاربری در سورس پیاده‌سازی شده است.

**نکته مهم بیلد:** هیچ APK انتشاری به‌صورت دستی روی سیستم محلی ساخته نمی‌شود. با ثبت یک Git Tag جدید (مثلاً `git tag v2.6.1 && git push origin v2.6.1`)، ورک‌فلو گیت‌هاب اکشنز (`.github/workflows/build-release.yml`) هر ۱۰ فایل زیر را همزمان کامپایل، با کلید رسمی v1+v2+v3 امضا و در بخش **GitHub Releases** منتشر می‌کند:

| اولویت | استور | نام فایل APK | دامنه و زبان | مدل پرداخت و انطباق | راهنمای تکمیل پورتال |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **۰ (فعال)** | **کافه‌بازار** | `ibo-ts_bazar.apk` | `ibo-ts.ir` (FA) | پرداخت درون‌برنامه‌ای بازار (AIDL v3 + Consume) | [02_cafe_bazaar_myket_charkhoneh.md](./02_cafe_bazaar_myket_charkhoneh.md) |
| **۰ (فعال)** | **مایکت** | `ibo-ts_myket.apk` | `ibo-ts.ir` (FA) | پرداخت درون‌برنامه‌ای مایکت (AIDL v3 + Consume) | [02_cafe_bazaar_myket_charkhoneh.md](./02_cafe_bazaar_myket_charkhoneh.md) |
| **۱** | **Uptodown** | `ibo-ts_uptodown.apk` | `ibo-ts.com` (EN) | آزاد: تتر USDT (TRC20/BEP20/TON) + وب | [01_uptodown_apkpure_aptoide.md](./01_uptodown_apkpure_aptoide.md) |
| **۱** | **APKPure** | `ibo-ts_apkpure.apk` | `ibo-ts.com` (EN) | آزاد: تتر USDT (TRC20/BEP20/TON) + وب | [01_uptodown_apkpure_aptoide.md](./01_uptodown_apkpure_aptoide.md) |
| **۲** | **چارخونه (ایرانسل)** | `ibo-ts_charkhoneh.apk` | `ibo-ts.ir` (FA) | حالت همراه (Companion) تا زمان افزودن SDK چارخونه | [02_cafe_bazaar_myket_charkhoneh.md](./02_cafe_bazaar_myket_charkhoneh.md) |
| **۳** | **Aptoide** | `ibo-ts_aptoide.apk` | `ibo-ts.com` (EN) | آزاد: تتر USDT (TRC20/BEP20/TON) + وب | [01_uptodown_apkpure_aptoide.md](./01_uptodown_apkpure_aptoide.md) |
| **۴** | **Huawei AppGallery** | `ibo-ts_huawei.apk` | `ibo-ts.com` (EN) | حالت همراه سازمانی (Companion Mode) | [03_oem_huawei_samsung_xiaomi.md](./03_oem_huawei_samsung_xiaomi.md) |
| **۴** | **Samsung Galaxy Store** | `ibo-ts_samsung.apk` | `ibo-ts.com` (EN) | حالت همراه سازمانی (Companion Mode) | [03_oem_huawei_samsung_xiaomi.md](./03_oem_huawei_samsung_xiaomi.md) |
| **۴** | **Xiaomi GetApps** | `ibo-ts_xiaomi.apk` | `ibo-ts.com` (EN) | حالت همراه سازمانی (Companion Mode) | [03_oem_huawei_samsung_xiaomi.md](./03_oem_huawei_samsung_xiaomi.md) |
| **مستقیم** | **سایت و تلگرام** | `ibo-ts_global.apk` | `ibo-ts.com` (EN) | آزاد: تمام امکانات + افیلیت ۱۵٪ کریپتو | — |

## لینک‌های ثابت و الزامی برای ثبت در همه استورها
* **Privacy Policy (EN):** `https://ibo-ts.com/privacy`
* **Privacy Policy (FA):** `https://ibo-ts.ir/privacy`
* **Terms & Conditions (EN):** `https://ibo-ts.com/terms`
* **Terms & Conditions (FA):** `https://ibo-ts.ir/terms`
* **Support Portal (EN):** `https://ibo-ts.com/support`
* **Support Portal (FA):** `https://ibo-ts.ir/support`
* **Package Name (ثابت در همه):** `com.ibots.trading`
* **حذف حساب کاربری (Account Deletion):** داخل خود اپلیکیشن در مسیر `Profile -> Permanent Account Deletion` و اندپوینت `DELETE /api/v1/auth/me` پیاده‌سازی شده است.
