# ماتریس انطباق استورها — IBO-TS

**تاریخ:** ۲۰۲۶-۱۱-۲۸ | **روش:** fetch زنده از صفحات رسمی + ذخیرهٔ متن کامل در `docs/audit/evidence/store-policies/`
**قاعدهٔ اثبات:** هر جملهٔ نقل‌شده فقط از صفحهای است که واقعاً HTTP 200 داده است. مواردی که قابلretrieve نبوده، صریحاً `نامشخص` علامت خوردهاند. هیچ بند ساختگی وجود ندارد.

---

## ۰) خلاصهٔ اجرایی (۵ یافتهٔ کلیدی)

| # | یافته | شاهد | اثر |
|---|---|---|---|
| ۱ | **چارخونه عملاً مرده است**: دامنهٔ `charkhoneh.com` منقضی شده و صفحهٔ NameBright «Domain Expired» برمیگرداند | `evidence/store-policies/charkhoneh_raw.txt` | فلیور `charkhoneh` قابل انتشار نیست |
| ۲ | **روی مایکت منتشر نشده است**: `https://myket.ir/app/com.ibots.trading` → 404، جستجوی `ibo` و `IBO-TS` صفر نتیجه، در حالی که الگوی URL با `org.telegram.messenger` → 200 کار میکند | تست زنده | ادعای حضور در مایکت تأیید نمیشود |
| ۳ | **مایکت وبویو را صریحاً قبول میکند**، مشروط به Mobile Responsive بودن و شبیه اپلیکیشن بومی بودن | `myket_rules_quality.md:59-71` | خوش خبر: نیازی به بازسازی APK نیست، باید UI وب اصلاح شود |
| ۴ | **قوانین پرداخت مایکت و بازار تککانالهاند**: «هیچ کانال جایگزین یا موازی پذیرفته نیست» و ارجاع کاربر به بیرون ممنوع | `myket_rules_payments.md`, `bz_fa_app-publish-guidelines_payment.md` | جداسازی پرداخت در APKها الزامی است |
| ۵ | **استثناء مهم بازار**: برای «معاملات سهام، مشاوره سرمایهگذاری» و «پرداختهای ارز دیجیتال» صریحاً گفته شده نباید از IAB بازار استفاده شود | FAQ صفحهٔ پرداخت بازار | مدل فعلی ( crypto وب + IAB استور) قابل توجیه است، ولی نیاز به مستندسازی نزد بازار دارد |

---

## ۱) ماتریس اصلی

| # | استور | منبع رسمی (retrieved) | پرداخت | وبویو | مالی/کریپتو | وضعیت IBO-TS |
|---|---|---|---|---|---|---|
| ۱ | **Cafe Bazaar** | `developers.cafebazaar.ir/fa/app-publish-guidelines/payment` (200, 13.7KB) | IAB انحصاری؛ لینک به بیرون ممنوع؛ استثناء: سهام/سرمایهگذاری و P2P ارز دیجیتال | بند صریحی در صفحاتretrieveشده یافت نشد | FAQ: «معاملات سهام، مشاوره سرمایهگذاری… نباید از پرداخت بازار استفاده کنید» | `applicationId` ثبت نشده قابل تأیید نیست (الگوی URL حتی برای تلگرام 404 میدهد) |
| ۲ | **Myket** | `myket.ir/docs/publishing-rules/publishing/payments-and-sales` (200) + `/app-quality` (200) + `myket.ir/docs/technical/iab` (200) | «تمامی پرداختهای درون محیط اپلیکیشن تنها باید از کانال پرداخت مایکت انجام شود. هیچ کانال جایگزین یا موازی دیگری پذیرفته نیست.» | «امکان انتشار برنامههای وبویو، PWA و TWA در مایکت وجود دارد» + ۳ شرط | «توسعهدهنده مسئول تطابق محتوا با کلیه قوانین جمهوری اسلامی ایران و کسب مجوزهای مربوطه است» (قرارداد) | **404 / منتشر نشده** |
| ۳ | **Charkhoneh** | `http://charkhoneh.com/` (200 but body = NameBright Domain Expired) | نامشخص | نامشخص | نامشخص | **دامنه منقضی** |
| ۴ | **Google Play** | `support.google.com/googleplay/android-developer/answer/9858738` و `.../9876821` و `.../13607354` (200) | Play billing اجباری؛ «apps may not lead users to a payment method other than Google Play's billing system… including in-app webviews, buttons, links» | بند مستقلیretrieveنشد؛ تحت policy کیفیت/اسپم ارزیابی میشود | «Any app that contains any financial features must complete the Financial features declaration»؛ «may not promote or glamorize any potential earning from playing or trading activities» | استور هدف فعلی نیست؛ در صورت ورود، پرداخت کریپتو داخل اپ مغایر است |
| ۵ | **Uptodown** | `en.uptodown.com/developers-zone/services` (200, text 28.7KB) | «Uptodown does not offer any in-app services»؛ پرداخت توسط توسعهدهنده مدیریت میشود | بند صریحی نیست | «comply with the applicable laws of each jurisdiction» | فلیور وجود دارد؛ پرداخت خارجی مجاز است |
| ۶ | **APKPure** | `apkpure.com/terms` → Cloudflare «Just a moment…» (200 but challenge) | نامشخص | نامشخص | نامشخص | فلیور وجود دارد؛ **سیاست قابل اثبات نیست** |
| ۷ | **Aptoide** | `docs.connect.aptoide.com/docs/about-us` (200)؛ `en.aptoide.com/terms-conditions` → 404 | In-App Purchases SDK؛ «payout rate of up to 93%» | نامشخص | نامشخص | فلیور وجود دارد؛ جزئیات policy درrettریول نبود |
| ۸ | **Huawei AppGallery** | `developer.huawei.com/consumer/en/doc/app/50103` (200) + `/50104` (200) | لینک رسمی IAB وجود دارد؛ متن اجبارretrieveنشد | نامشخص | دستهبندی «Financial / Banking / Equity funds / Personal finance» موجود است | فلیور Companion |
| ۹ | **Samsung Galaxy Store** | `developer.samsung.com/galaxy-store` (200, 24KB) | «Use Samsung IAP to sell in-app items like subscriptions»؛ 85/15 | نامشخص | نامشخص | فلیور Companion |
| ۱۰ | **Xiaomi GetApps** | `developer.xiaomi.com` → HTTP 422 | نامشخص | نامشخص | نامشخص | فلیور Companion؛ **سیاست قابل اثبات نیست** |

---

## ۲) نقل قولهای دقیق (برای استناد در اپیل استور)

### Myket — پرداخت
> تمامی پرداختهای درون محیط اپلیکیشن تنها باید از کانال پرداخت مایکت انجام شود. هیچ کانال جایگزین یا موازی دیگری برای انجام پرداختها پذیرفته نیست.
> به هیچ عنوان نباید برای فروش محصول و خدمات، کاربر را (به هر طریقی) به خارج از محیط اپلیکیشن خود ارجاع دهید.
> در صورتی که برنامه شما دارای سیستم درونپرداخت در سایر مارکتها است، باید نسخه ارسالی شما برای مایکت نیز دارای سیستم درونپرداخت مایکت باشد.

منبع: `https://myket.ir/docs/publishing-rules/publishing/payments-and-sales`

### Myket — وبویو
> امکان انتشار برنامههای وبویو، برنامههای PWA و برنامههای TWA در مایکت وجود دارد. با این حال: وبسایت باید برای اجرا در صفحه گوشی موبایل کاملاً سازگار شده یا به اصطلاح «Mobile Responsive» باشد. رابط کاربری و ظاهر برنامه، کاملاً مشابه با یک اپلیکیشن استاندارد اندرویدی باشد. کاربر نباید این برداشت را داشته باشد که در حال مرور کردن یک وبسایت است.

منبع: `https://myket.ir/docs/publishing-rules/publishing/app-quality` (خطوط ۶۱–۶۷)

### Myket — حریم خصوصی / وبویو
> در صورتی که برنامه شما از وبویو برای باز کردن سایتهای دیگر استفاده میکند، باید از امنیت سایت مربوطه اطمینان حاصل کنید یا کاربران را به مرورگر خارجی هدایت کنید.

منبع: `https://myket.ir/docs/publishing-rules/publishing/privacy-security-access`

### Cafe Bazaar — پرداخت
> فعالسازی امکانات و ابزارهای موجود در برنامه… تنها باید از کانال پرداخت بازار انجام شود و هیچ کانال جایگزین یا موازی دیگری پذیرفته نیست.
> برنامههای منتشر شده در بازار که اشتراک یا محصولات دیجیتال میفروشند بایستی از سرویس پرداخت بازار… استفاده کنند و نباید لینکهایی به خارج از برنامه بازار (مانند یک وبسایت) برای خرید ارائه کنند.
> **استثناء:** «آیا برنامههایی که کالا یا خدماتی مانند بیمه، معاملات سهام، مشاوره سرمایهگذاری… ارائه میکنند، باید از سیستم پرداخت بازار استفاده کنند؟ خیر.»
> **استثناء:** «پرداختهای همتا به همتا (Peer-to-Peer) مانند… پرداختهای ارز دیجیتال و موارد مشابه» نباید از IAB بازار استفاده شود.

منبع: `https://developers.cafebazaar.ir/fa/app-publish-guidelines/payment`

### Google Play — پرداخت
> Apps requiring or accepting payment for access to in-app features… must use Google Play's billing system…
> Other than the conditions described in Section 3, Section 8, and Section 9, apps may not lead users to a payment method other than Google Play's billing system. This prohibition includes… In-app webviews, buttons, links…

منبع: `https://support.google.com/googleplay/android-developer/answer/9858738`

### Google Play — مالی
> We don't allow apps that expose users to deceptive or harmful financial products and services. … including personalized advice.
> Any app that contains any financial features must complete the Financial features declaration form within Play Console.

منبع: `https://support.google.com/googleplay/android-developer/answer/9876821`

### Google Play — بلاکچین
> The purchase, holding, or exchange of cryptocurrencies should be conducted through certified services in regulated jurisdictions.
> You may not promote or glamorize any potential earning from playing or trading activities.

منبع: `https://support.google.com/googleplay/android-developer/answer/13607354`

### Uptodown — پرداخت
> The Applications distributed through Uptodown can include offers for In-App Products… managed solely through in-app services provided by the Developer. Uptodown does not offer any in-app services…

منبع: `https://en.uptodown.com/developers-zone/services`

### Samsung — پرداخت
> Use Samsung IAP to sell in-app items like subscriptions. … 85/15 revenue share for subscriptions.

منبع: `https://developer.samsung.com/galaxy-store`

---

## ۳) ماتریس انزوای پرداخت در کد فعلی

| فلیور | رفتار فعلی (`PurchaseModal.tsx`) | وضعیت در برابر استور | اقدام لازم |
|---|---|---|---|
| `bazaar` | `method` به `bazaar` قفل میشود (خط ۴۵–۶۱) | مطابق با انحصار IAB بازار (با استثناء سرمایهگذاری) | مستندسازی استثناء نزد بازار |
| `myket` / `ir` | `method` به `myket` قفل میشود | مطابق با بند صریح مایکت | انتشار واقعی APK + اصلاح UI وب به «شبیه اپ بومی» |
| `charkhoneh` | Companion-only، پرداخت store | استور مرده | حذف فلیور یا جایگزینی |
| `global`/`uptodown`/`apkpure`/`aptoide` | کریپتو مجاز | Uptodown مجاز؛ Aptoide نامشخص | تأیید Aptoide/APKPure پیش از انتشار |
| `huawei`/`samsung`/`xiaomi` | Companion-only | IAB بومی لازم ولی پیاده نشده | یا حذف دکمه خرید، یا SDK بومی |

---

## ۴) کلمات ممنوعه / ریسک محتوا

| مورد | منبع | ریسک در IBO-TS |
|---|---|---|
| تشویق قمار و شرطبندی | Bazaar `/content`، Myket `/content` | کلمه «signal» itself ممنوع نیست، ولی «تضمین سود»، «سود آنی»، «ربات برنده» ریسک دارد |
| تبلیغ یا آموزش هرگونه استفاده بدون مجوز | Bazaar `/content` | ادعای «اتوتریدر» بدون مجوز regulator ریسک دارد |
| «ادعاهای گمراهکننده» / «عدم مطابقت توضیحات با قابلیتها» | Myket `/deceptive-behavior`، Google Play `/9898842` | **_sharpe 12.82_ و win-rate 94.2% در حالی که آمار زنده 81.1% و منفی است → نقض صریح** |
| «نباید potencial earning را تبلیغ یا glamorize کرد» | Google Play `/13607354` | بنر «+45,403.4%» دقیقاً مصداق است |
| «بازاریابی در بخش نظرات ممنوع است» | Myket `/deceptive-behavior` | لینک افیلیت در نظرات ممنوع |

---

## ۵) موارد نامشخص و درخواست از مالک

| # | نیاز | دلیل |
|---|---|---|
| ۱ | دسترسی به Chrome/extension مرورگر (`browse` offline است) | برخی پورتالهای استور (Xiaomi، Huawei جزئیات، Aptoide Terms) فقط با JS رندر میشوند |
| ۲ | ورود به پنل توسعهدهندگان Café Bazaar / Myket / Aptoide / Huawei / Samsung / Xiaomi | تأیید وضعیت انتشار و IAPها نیاز به login دارد |
| ۳ | تأیید اینکه منظور از «چارخونه» همان `charkhoneh.com` منقضی است یا دامنهٔ دیگری | دامنهٔ `.ir` هم timeout میدهد |
| ۴ | اسکرینشات صفحهٔ `[قوانین انتشار]` در پنلها | برخی بندها فقط بعد از login قابل مشاهدهاند |

**توضیح مهم:** هیچیک از این موارد مانع کارهای سمت سرور و وب نمیشود؛ فقط بخشهای مربوط به «تأیید ۱۰۰٪ استور» را مسدود میکند.
