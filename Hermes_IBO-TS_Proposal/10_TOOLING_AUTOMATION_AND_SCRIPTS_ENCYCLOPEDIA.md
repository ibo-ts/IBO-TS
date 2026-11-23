# مجلد ۱۰: دایره‌المعارف خط‌به‌خط ابزارها، اسکریپت‌های اتوماسیون و اسکیل‌ها
## (Volume 10: Tooling Encyclopedia, Production Scripts & Custom Skills Compendium)

**مرجع حاکمیتی:** علی خانی (مالک پلتفرم IBO-TS)  
**سند دایره‌المعارف:** [Hermes_IBO-TS_Proposal/README.md](file:///c:/Users/Administrator/Downloads/IBO-TS/Hermes_IBO-TS_Proposal/README.md)  
**دایرکتوری ابزارها:** [tools/](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/)  

---

## ۱. نقشه جامع ابزارها و اسکریپت‌های اتوماسیون پلتفرم

در اکوسیستم IBO-TS، هیچ کاری بدون ابزار اختصاصی، قابل تست و نسخه‌دار انجام نمی‌شود. ابزارهای نرم‌افزاری به عنوان بازوی اجرایی ایجنت‌ها عمل می‌کنند:

```
tools/
├── archive_manager.py          # موتور بایگانی ۲۴ ساعته، هش SHA-256، آپلود درایو و پاکسازی تاییدشده
├── chief_inspector.py          # موتور ممیزی، رتبه‌بندی ریاضی ۰٪ تا ۱۰۰٪ و رای‌گیری کمیسیون عالی
├── domain_isolation_scanner.py # اسکنر عمیق یونیکد و تست رندرگیری قالب‌های دو دامنه (.ir / .com)
├── edge_release_manager.py     # پروب لبه شبکه کلودفلر، اینترنت ایران و اتوماسیون ریلیز گیت‌هاب
├── ui_debugger.py              # دیباگر زنده فرانت‌اند و کچ ارورهای کنسول مبتنی بر Playwright
├── urban_vpn_controller.py     # کنترلر خودکار Urban VPN در سرور با اولویت آلمان و انگلیس
└── deploy/
    ├── cf_tunnel.py            # مدیریت تانل‌های کلودفلر و سوییچ DNS
    └── cf_ping_worker.py       # ورکر Keepalive جهت جلوگیری از اسلیپ هاست
```

---

## ۲. مستندات خط‌به‌خط و راهنمای فرامین هر ابزار

### ۲.۱. ابزار بایگانی و پاکسازی داده‌ها: `tools/archive_manager.py`
این اسکریپت بازوی فنی ایجنت `archive-officer` است و شامل ۴ زیرفرمان اصلی است:

* **زیرفرمان `package`:**
  * استخراج اسنپ‌شات آنلاین از `data/vault.db` بدون قفل کردن معاملات.
  * بسته‌بندی استریم دایرکت فایل‌ها در آرشیو فشرده: `YYYY-MM-DD_HH-mm-ss_<SERIAL>_ibots-full-archive.zip`.
  * محاسبه تجمیعی سیگنال‌ها، سود تجمعی و محاسبه هش SHA-256.
  ```bash
  python tools/archive_manager.py package
  ```
* **زیرفرمان `upload`:**
  * فراخوانی باینری `gdrive` و آپلود بسته در گوگل درایو.
  ```bash
  python tools/archive_manager.py upload --serial ARC-20261123-124545-7EDBEC
  ```
* **زیرفرمان `report`:**
  * تولید گزارش مارک‌داون برای مدیر ارکستراتور و صدور توکن امنیتی تاییدیه: `APPROVAL-<SERIAL>-<SHA8>`.
  ```bash
  python tools/archive_manager.py report --serial ARC-20261123-124545-7EDBEC
  ```
* **زیرفرمان `purge`:**
  * راستی‌آزمایی توکن تایید، ذخیره خلاصه سود در [historical_summary.json](file:///c:/Users/Administrator/Downloads/IBO-TS/data/historical_summary.json)، حذف لاگ‌های چرخشی حجیم و آزادسازی دیسک.
  ```bash
  python tools/archive_manager.py purge --serial ARC-20261123-124545-7EDBEC --approval-token APPROVAL-ARC-20261123-124545-7EDBEC-7c9c69d7
  ```

---

### ۲.۲. ابزار بازرس کل و کمیسیون عالی: `tools/chief_inspector.py`
این اسکریپت هسته ممیزی ریاضی و داوری ایجنت `chief-inspector` است:

* **زیرفرمان `benchmark`:**
  * بررسی سلامت دیتابیس، اسکنر، ایزولاسیون زبانی، لاگ‌ها و تست‌های کد.
  * وزن‌دهی به عملکرد هر ایجنت از ۰٪ تا ۱۰۰٪، تخصیص رده کیفی (A+ تا F) و تولید جدول لیدربورد.
  ```bash
  python tools/chief_inspector.py benchmark
  ```
* **زیرفرمان `council-audit`:**
  * اجرای شور ۴ نفره تفکر عمیق (طراح استراتژیک، مدیر ارشد، کنترل کیفی، بازرس کل) برای استقرار روی سیستم آنلاین و جهانی.
  ```bash
  python tools/chief_inspector.py council-audit --proposal "[حرکت مثبت] انتشار نسخه جدید آنلاین"
  ```

---

### ۲.۳. اسکنر عمیق ایزولاسیون دامنه‌ها: `tools/domain_isolation_scanner.py`
این ابزار به صورت زنده کلیه قالب‌های ۶ گانه ایمیل در [email_templates.py](file:///c:/Users/Administrator/Downloads/IBO-TS/backend/core/email_templates.py) و صفحات وب را برای هر دو دامنه اسکن می‌کند:

```bash
python tools/domain_isolation_scanner.py
# یا خروجی ساختاریافته JSON:
python tools/domain_isolation_scanner.py --json
```
* **الگوریتم تست:** رندرگیری متوالی با دامنه‌های `ibo-ts.com` و `ibo-ts.ir` و جستجوی رجکس یونیکد `[\u0600-\u06FF]`.
* **شرط قبولی:** خروجی `100% PERFECT ISOLATION: Zero cross-domain leakage detected!`.

---

### ۲.۴. ابزار لبه کلودفلر و ریلیز گیت‌هاب: `tools/edge_release_manager.py`

* **زیرفرمان `check-edge`:**
  * پروب ۶ اندپوینت حیاتی پلتفرم (وب، PWA، فایل‌های استاتیک و هلت‌چک‌ها).
  * اعتبارسنجی هدر `cf-ray` و رزولوشن Anycast IPهای تمیز برای ایران و خارج.
  ```bash
  python tools/edge_release_manager.py check-edge
  ```
* **زیرفرمان `git-status`:**
  * بررسی تمیز بودن ورک‌تری، آخرین تگ‌ها و هش کامیت‌ها.
  ```bash
  python tools/edge_release_manager.py git-status
  ```
* **زیرفرمان `publish-release`:**
  * ایجاد تگ گیت، پوش به گیت‌هاب، ساخت ریلیز رسمی با API و پیوست باینری APK اندروید همراه با هش SHA-256.
  ```bash
  python tools/edge_release_manager.py publish-release --tag v2.6.1 --title "Release v2.6.1" --apk-path "android/app/build/outputs/apk/release/app-release.apk"
  ```

---

### ۲.۵. دیباگر واسط کاربری Playwright: `tools/ui_debugger.py`
* **ماموریت:** باز کردن مرورگر هدلس بر روی ویندوز سرور و پیمایش صفحات پلتفرم.
* **قابلیت‌ها:** شکار ارورهای کنسول جاوااسکریپت، بررسی شکستگی فونت‌های Vazirmatn و Inter، ثبت اسکرین‌شات و تست ریسپانسیو موبایل.
  ```bash
  python tools/ui_debugger.py --url "http://localhost:3001" --check-console --screenshot
  ```

---

### ۲.۶. کنترلر Urban VPN در سرور: `tools/urban_vpn_controller.py`
* **ماموریت:** مدیریت خودکار وی‌پی‌ان سرور جهت دور زدن تحریم‌ها و دانلود پکیج‌های مسدود.
* **اولویت لوکیشن‌ها:** اولویت اول: آلمان (`DE`) 🇩🇪 | اولویت دوم: انگلستان (`GB`) 🇬🇧
  ```bash
  python tools/urban_vpn_controller.py status
  python tools/urban_vpn_controller.py connect --country DE
  python tools/urban_vpn_controller.py disconnect
  ```

---

### ۲.۷. مهارت اختصاصی پلتفرم: `ibots-control`
این اسکیل در `~/.hermes/skills/ibots-control/SKILL.md` مستقر بوده و به کلیه ایجنت‌ها اجازه می‌دهد بدون تداخل، دستورات عیب‌یابی استاندارد پلتفرم (هلث‌چک بک‌اند، تست اسکنر و بررسی یکپارچگی WAL دیتابیس) را اجرا نمایند.
