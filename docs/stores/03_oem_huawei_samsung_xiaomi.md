# Priority 4: OEM Stores — Huawei AppGallery, Samsung Galaxy Store & Xiaomi GetApps

استورهای شرکت‌های سازنده موبایل روی پرداخت‌های خارج از SDK خودشان سخت‌گیر هستند. به همین دلیل در سورس فرانت‌اند برای فلاورهای `huawei`، `samsung` و `xiaomi` حالت **Enterprise Companion Mode** پیاده‌سازی شده است:
* هیچ دکمه پرداخت کریپتو یا درگاه خارجی درون APK نمایش داده نمی‌شود تا بازبین استور بابت دور زدن سیستم مالی ایراد نگیرد.
* حساب کاربری و اشتراک قبلی کاربر با لاگین به‌صورت خودکار همگام‌سازی می‌شود (الگوی استاندارد Reader / SaaS Companion).
* مسیر `/privacy`، `/terms` و دکمه **حذف دائمی حساب (Permanent Account Deletion)** در پروفایل پیاده‌سازی شده تا بندهای سخت‌گیرانه حریم خصوصی هوآوی (Section 7.6) و سامسونگ ۱۰۰٪ پاس شوند.

---

## متادیتای آماده کپی (EN — Global OEM Stores)

* **App Name:** `IBO-TS Global`
* **Package Name:** `com.ibots.trading`
* **Category:** `Finance` / `Productivity`
* **Privacy Policy URL:** `https://ibo-ts.com/privacy`
* **Data Subject / Account Deletion Rights URL:** `https://ibo-ts.com/privacy` (همچنین دکمه حذف داخل خود اپلیکیشن در تب `Profile` فعال است)
* **Support Email:** `support@ibo-ts.com`

### Short Description
`Enterprise multi-exchange market scanner & portfolio analytics companion.`

### Full Description
```text
IBO-TS Global is an enterprise quantitative trading terminal and portfolio monitoring companion application designed for active traders managing multi-exchange accounts.

Core Features:
• Multi-Exchange Monitoring: Securely monitor positions, market structure, and analytics across 18 global exchanges using encrypted, read/trade-only API keys (AES-256).
• Real-Time Technical Scanner: Access live algorithmic market scans, momentum indicators, and risk metrics on mobile.
• Portfolio & Risk Dashboard: Track PnL history, allocation percentages, and alert thresholds synced seamlessly with your web workspace.
• Privacy & Account Control: Full transparency with instant API key revocation and one-click permanent account deletion directly inside Profile settings.

Risk & Companion App Notice:
IBO-TS is an analytical software terminal and does not act as an exchange, broker, or custodian. User funds remain strictly on their respective exchanges. Trading financial instruments and cryptocurrencies carries market risk. Active enterprise plans are synced automatically from your registered web account.
```

### Reviewer Notes (بسیار مهم برای هوآوی، سامسونگ و شیائومی)
```text
1. Companion App Architecture: IBO-TS Global is a companion terminal for existing registered web platform users. It does not process any in-app external payments or cryptocurrency checkouts inside the mobile client.
2. Account Deletion Compliance: Users can permanently delete their account and all associated exchange keys directly in-app via Profile -> Permanent Account Deletion (backed by DELETE /api/v1/auth/me).
3. Test Account: Use the demo credentials provided below in the reviewer form to inspect all authenticated dashboard views.
```

---

## چک‌لیست نهایی پورتال برای هر OEM Store

### ۱. Huawei AppGallery (`ibo-ts_huawei.apk`)
* پورتال: [developer.huawei.com](https://developer.huawei.com/consumer/en/appgallery/)
* **نکته حیاتی مناطق (Countries/Regions):** در صفحه توزیع، تیک کشور **China (Mainland)** را بردارید تا با قوانین ممنوعیت کریپتوی چین برخورد نکند؛ بقیه مناطق (خاورمیانه، اروپا، آسیا، آمریکای لاتین) را تیک بزنید.
* یک حساب دمو (ایمیل + پسورد تست) در بخش **Account for review** بنویسید.

### ۲. Samsung Galaxy Store (`ibo-ts_samsung.apk`)
* پورتال: [seller.samsungapps.com](https://seller.samsungapps.com/)
* انتخاب کشورها: Global (به جز مناطق دارای محدودیت نظارتی محلی) + قرار دادن حساب تست در یادداشت بازبین‌ها.

### ۳. Xiaomi GetApps (`ibo-ts_xiaomi.apk`)
* پورتال: [global.developer.mi.com](https://global.developer.mi.com/)
* در صورت درخواست فرم خوداظهاری مالی (Declaration Letter)، تصریح کنید اپلیکیشن **غیرحضانتی (Non-custodial)** بوده و خدمات وام یا صرافی مستقیم ارائه نمی‌دهد.
