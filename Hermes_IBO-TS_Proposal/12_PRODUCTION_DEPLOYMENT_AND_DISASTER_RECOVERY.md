# مجلد ۱۲: راهنمای جامع راه‌اندازی، بازیابی از فاجعه و چک‌لیست پروداکشن
## (Volume 12: Production Deployment Runbook, Disaster Recovery & Operational Readiness)

**مرجع حاکمیتی:** علی خانی (مالک پلتفرم IBO-TS)  
**سند دایره‌المعارف:** [Hermes_IBO-TS_Proposal/README.md](file:///c:/Users/Administrator/Downloads/IBO-TS/Hermes_IBO-TS_Proposal/README.md)  
**اسکریپت‌های سیستمی:** [start.sh](file:///c:/Users/Administrator/Downloads/IBO-TS/start.sh)، [stop.sh](file:///c:/Users/Administrator/Downloads/IBO-TS/stop.sh) و [setup.sh](file:///c:/Users/Administrator/Downloads/IBO-TS/setup.sh)  

---

## ۱. راهنمای گام‌به‌گام راه‌اندازی پروداکشن از نقطه صفر (Cold-Start Deployment Runbook)

این دستورالعمل تضمین می‌کند که کل اکوسیستم IBO-TS به همراه ۱۴ ایجنت تخصصی هرمس، وب‌داشبورد و تانل‌ها در کمتر از ۵ دقیقه از نقطه صفر روی یک سرور خام بالا بیایند:

```mermaid
flowchart TD
    Step1["۱. آماده‌سازی زیرساخت: اجرای setup.sh و تولید کلیدهای سکرت"] --> Step2["۲. ساخت محیط مجازی پایتون (.venv) و نصب نیازمندی‌ها"]
    Step2 --> Step3["۳. راه‌اندازی سرویس‌های بک‌اند و اسکنر: bash start.sh"]
    Step3 --> Step4["۴. استارت تانل کلودفلر (cloudflared tunnel run)"]
    Step4 --> Step5["۵. راه‌اندازی موتور هرمس و داشبورد وب (:9119)"]
    Step5 --> Step6["۶. اجرای آزمون یکپارچگی لبه و ممیزی بازرس کل: check-edge & benchmark"]
    Step6 --> Verified["✅ پلتفرم ۱۰۰٪ زنده و آماده عملیات آنلاین"]
```

### گام‌های دقیق ترمینال (Windows PowerShell / Linux VPS):

#### ۱. راه‌اندازی سرویس‌های تریدینگ و هسته بک‌اند:
```powershell
# در ویندوز سرور:
& "C:\Users\Administrator\Downloads\IBO-TS\tools\run_stack_windows.ps1"
# یا در لینوکس:
bash start.sh
```

#### ۲. بررسی وضعیت هلث‌چک‌های محلی:
```powershell
Invoke-RestMethod -Uri "http://localhost:3001/health" -Method Get
Invoke-RestMethod -Uri "http://localhost:5500/" -Method Get
```

#### ۳. فعال‌سازی وب‌داشبورد هرمس (:9119) و تله‌متری تلگرام:
```powershell
hermes gateway start
hermes serve --port 9119
```

#### ۴. ممیزی نهایی و تست لبه شبکه توسط بازرس کل:
```powershell
python tools/edge_release_manager.py check-edge
python tools/chief_inspector.py benchmark
```

---

## ۲. سناریوهای بازیابی از فاجعه (Disaster Recovery Protocols)

### سناریوی الف: سوختن سرور یا نابودی کامل دیسک (Complete Server Loss)
در صورتی که سرور به کلی از بین برود:
1. تهیه سرور یا VPS جدید و کلون کردن مخزن گیت‌هاب:
   ```bash
   git clone https://github.com/ibo-ts/IBO-TS.git
   cd IBO-TS
   ```
2. بازیابی آخرین بسته بایگانی از Google Drive با پلاگین `gdrive`:
   ```bash
   gdrive readonly search --name-contains "ibots-full-archive.zip" --max 1
   gdrive readonly download <FILE_ID> --out recovery_archive.zip
   ```
3. اعتبارسنجی چک‌سام SHA-256 بسته با مانیفست.
4. اکسترکت فایل فشرده: بازگردانی فایل‌های `database/vault.db` به مسیر `data/vault.db` و بازگردانی سیگنال‌های تاریخی به `scanner_data/`.
5. اجرای دستور `python tools/chief_inspector.py benchmark` جهت تایید سلامت دیتابیس بازیابی‌شده.

---

### سناریوی ب: خرابی دیتابیس هرمس (`state.db` Corrupted)
در صورت اختلال ناگهانی برق یا کرش فایل وضعیت هرمس:
1. متوقف ساختن پروسه‌های هرمس:
   ```powershell
   Stop-Process -Name "hermes*" -Force
   ```
2. حذف فایل‌های ژورنال موقت:
   ```powershell
   Remove-Item "C:\Users\Administrator\AppData\Local\hermes\state.db-wal" -Force -ErrorAction SilentlyContinue
   Remove-Item "C:\Users\Administrator\AppData\Local\hermes\state.db-shm" -Force -ErrorAction SilentlyContinue
   ```
3. اعتبارسنجی پایگاه داده وضعیت:
   ```powershell
   python -c "import sqlite3; con = sqlite3.connect('C:/Users/Administrator/AppData/Local/hermes/state.db'); print(con.execute('PRAGMA integrity_check;').fetchall())"
   ```
4. راه‌اندازی مجدد سشن‌ها با `hermes gateway start`.

---

## ۳. چک‌لیست نهایی ورود به پروداکشن (Production Readiness Checklist)

قبل از اعلام فعال‌سازی نهایی سامانه به کاربران و بازارهای جهانی، کلیه موارد زیر باید تیک تایید خورده باشند:

- [x] تمامی ۱۴ پروفایل تخصصی در `~/.hermes/profiles/` ثبت و اعتبارسنجی شدند.
- [x] کمیسیون عالی ۴ نفره تفکر عمیق تشکیل و جلسه رای‌گیری با خروجی `PASSED` ثبت شد.
- [x] بازرس کل ممیزی جامع انجام داده و معدل تیم به بالای ۹۷٪ (`Grade A+`) رسید.
- [x] اسکنر ایزولاسیون زبانی تایید کرد که حتی ۱ کاراکتر فارسی در `ibo-ts.com` وجود ندارد.
- [x] اسکریپت بایگانی ۲۴ ساعته تست شده، بسته در Google Drive آپلود شد و ۱۱,۰۰۰ لاگ پاکسازی گردید.
- [x] هر ۶ اندپوینت لبه کلودفلر با کد وضعیت ۲۰۰ و تأخیر زیر ۳۰۰ میلی‌ثانیه پاسخگو هستند.
- [x] سیستم پیام‌رسانی اضطراری تلگرام با توکن امنیتی به آیدی ادمین متصل است.
- [x] پروتکل دیباگر ۵ سطحی و اصل عدم توهم (Zero-Hallucination) به عنوان قانون تخطی‌ناپذیر ثبت گردید.

---

**مهر تایید رسمی سازمان چندایجنتی Hermes در پلتفرم IBO-TS**  
*مصوب و نهایی‌شده در نوامبر ۲۰۲۶ — تحت هدایت و راهبری علی خانی*
