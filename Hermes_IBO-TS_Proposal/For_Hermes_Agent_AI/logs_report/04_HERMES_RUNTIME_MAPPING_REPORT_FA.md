# گزارش رسمی تطبیق مشخصات با ران‌تایم واقعی و پروفایل‌های هرمس (Prompt 04)

**شناسه سند:** `HAA-DELIVERABLE-04-RUNTIME-MAPPING`  
**تاریخ ارزیابی:** 2026-11-23 / 2026-11-24 UTC  
**نسخه هرمس:** `Hermes Agent v0.23.3 (2026.9.24) · stable · local caafe5389ae5`  
**محیط پایتون هرمس:** `Python 3.14.9` (مسیر: `C:\Users\Administrator\AppData\Local\hermes\tools\python-3.14.9+20261021-win32-x64\python.exe`)  
**سیستم‌عامل سرور:** `Windows Server 2025 / Windows 10/11 x64`  
**مخزن کاری:** `C:\Users\Administrator\Downloads\IBO-TS`  

---

## ۱. هویت و مشخصات فنی ران‌تایم مستقر Hermes Agent

بر اساس راستی‌آزمایی با خروجی فرمان `hermes --version` و بازرسی پروسه‌های فعال سیستم:
- **نرم‌افزار هسته:** Hermes Multi-Agent Framework
- **کد کامیت نصب محلی:** `caafe5389ae5`
- **روش نصب:** Git Clone + Windows Standalone Toolchain
- **دایرکتوری داده‌های هرمس:** `C:\Users\Administrator\AppData\Local\hermes`
- **پروسه‌های زنده در حال اجرا:**
  - `PID 4264`: وب‌سرور داشبورد هرمس بر روی پورت `9119` (سرویس‌شده از طریق پروکسی امن Nginx روی `https://ibo-ts.ir/admin/`)
  - `PID 18256`: درگاه هرمس (`hermes_cli.main gateway run`)
  - `PID 8688`: رابط کاربری ترمینال (`ui-tui\dist\entry.js`)

---

## ۲. تعاریف رسمی مفاهیم معماری هرمس

| مفهوم | تعریف رسمی در معماری Hermes v0.23.3 | پیاده‌سازی در سرور IBO-TS |
|---|---|---|
| **Profile** | محیط پیکربندی، حافظه و پرامپت ایزوله برای یک ایجنت یا نقش خاص | دایرکتوری‌های تفکیک‌شده در `~/.hermes/profiles/<agent-id>/` |
| **SOUL.md** | پرامپت هویتی و رفتاری حاکم بر پروفایل (معادل `SYSTEM_PROMPT.txt`) | فایل‌های مارک‌داون هویتی در ریشه هر پروفایل با جزئیات مأموریت |
| **Session** | نشست کاری موقت یا پایدار برای اجرای یک تسک یا گفت‌وگو | ذخیره‌شده در فرمت JSONL/SQLite در پوشه `sessions/` |
| **Kanban Engine** | موتور هماهنگی و ردیابی وظایف چندایجنتی مبتنی بر پایگاه داده | `kanban.db` با قفل‌های تراکنشی WAL در ریشه هرمس |
| **Tools & Skills** | قابلیت‌های ماژولار اجرایی (ترمینال، فایل، پایتون، وب‌اسکرپینگ، اسکیل `ibots-control`) | اسکیل‌های رجیسترشده در `~/.hermes/skills/` و ابزارهای هسته |
| **Dashboard** | رابط وب رسمی جهت پایش وضعیت تسک‌ها، صف‌ها و لاگ‌ها | در حال اجرا روی پورت `9119`، متصل به پروکسی امن Nginx |

---

## ۳. ماتریس تطبیق مشخصات ایجنت‌ها با پروفایل‌های ران‌تایم (Runtime Mapping Matrix)

کلیه ۱۴ ایجنت تعریف‌شده در `agent_registry.json` با پروفایل‌های متناظر در ران‌تایم محلی هرمس تطبیق داده شدند:

| # | شناسه ایجنت (Agent ID) | دایرکتوری پروفایل هرمس | فایل‌های کلیدی پروفایل | وضعیت SOUL.md | مدل پیش‌فرض (Free Tier) | روش فراخوانی (Invocation) | وضعیت ران‌تایم |
|:---:|---|---|:---:|:---:|---|---|:---:|
| ۱ | `orchestrator` | `profiles/orchestrator` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۳,۷۴۰ بایت | `openrouter/free` | `hermes session --profile orchestrator` | آماده به خدمت (Standby) |
| ۲ | `strategic-planner` | `profiles/strategic-planner` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۹۹۳ بایت | `openrouter/free` | نشست اختصاصی کمیسیون | آماده به خدمت (Standby) |
| ۳ | `qa-lead` | `profiles/qa-lead` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۳۶۹ بایت | `openrouter/free` | دیسپچ در ستون Review کانبان | آماده به خدمت (Standby) |
| ۴ | `chief-inspector` | `profiles/chief-inspector` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۷۱۹ بایت | `openrouter/free` | فراخوانی با ابزار ممیزی | آماده به خدمت (Standby) |
| ۵ | `security-auditor` | `profiles/security-auditor` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۲۹۴ بایت | `openrouter/free` | ممیزی پیش از کامیت و PR | آماده به خدمت (Standby) |
| ۶ | `domain-isolation-auditor` | `profiles/domain-isolation-auditor` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۷۷۶ بایت | `openrouter/free` | بررسی قالب‌های ایمیل و وب | آماده به خدمت (Standby) |
| ۷ | `backend-engineer` | `profiles/backend-engineer` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۸۲۴ بایت | `openrouter/free` | دیسپچ کانبان تسک‌های FastAPI | آماده به خدمت (Standby) |
| ۸ | `database-engineer` | `profiles/database-engineer` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۱۳۵ بایت | `openrouter/free` | تسک‌های اسکیما و والت دیتابیس | آماده به خدمت (Standby) |
| ۹ | `scanner-engineer` | `profiles/scanner-engineer` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۱۲۰ بایت | `openrouter/free` | تسک‌های موتور مومنتوم اسکنر | آماده به خدمت (Standby) |
| ۱۰ | `frontend-engineer` | `profiles/frontend-engineer` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۸۸۳ بایت | `openrouter/free` | تسک‌های رابط کاربری SPA | آماده به خدمت (Standby) |
| ۱۱ | `quant-researcher` | `profiles/quant-researcher` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۶۵۳ بایت | `openrouter/free` | بک‌تستینگ و بهینه‌سازی استراتژی | آماده به خدمت (Standby) |
| ۱۲ | `devops-sre` | `profiles/devops-sre` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۶۸۷ بایت | `openrouter/free` | واچ‌داگ و نظارت بر پایداری سرور | آماده به خدمت (Standby) |
| ۱۳ | `edge-release-manager` | `profiles/edge-release-manager` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۱,۹۱۵ بایت | `openrouter/free` | لبه شبکه کلودفلر و بسته‌بندی APK | آماده به خدمت (Standby) |
| ۱۴ | `archive-officer` | `profiles/archive-officer` | `config.yaml`, `profile.yaml`, `SOUL.md` | ۲,۸۵۶ بایت | `openrouter/free` | بایگانی ۲۴ ساعته و کلد استوریج | آماده به خدمت (Standby) |

---

## ۴. تحلیل هزینه، ظرفیت و مدل اجرای بر حسب تقاضا (On-Demand Dispatch)

### ۴.۱. رد اجرای ۱۴ پروسه همزمان همیشه‌فعال (Anti-Pattern Rejection)
اجرای همزمان ۱۴ پروسه پس‌زمینه مداوم باعث:
1. مصرف بی‌مورد بیش از ۵ گیگابایت رم و ایجاد گلوگاه در سیستم.
2. خالی شدن سریع سهمیه‌های Rate-Limit مدل‌های رایگان OpenRouter.
3. خطرات بن‌بست دیتابیس (Lock Contention) در `kanban.db` و `vault.db`.

### ۴.۲. الگوی اجرایی پایدار و مصوب (On-Demand Lifecycle)
- **مدیر ارشد (`orchestrator`)** به عنوان هماهنگ‌کننده صف عمل می‌کند.
- **ایجنت‌های متخصص** در وضعیت `registered_standby` قرار دارند و فقط زمانی که تسک مرتبطی در ستون `ready` کانبان قرار می‌گیرد، توسط هماهنگ‌کننده احضار شده و پس از تحویل خروجی و صدور مدرک تایید، نشست بسته می‌شود.

---

## ۵. چک‌لیست پذیرش Prompt 04

- [x] **نسخه و هویت Hermes تأیید شده:** با اجرای `hermes --version` نسخه `v0.23.3` مستند شد.
- [x] **هر قابلیت منبع رسمی یا وضعیت Unsupported دارد:** ساختار `profile.yaml`، `config.yaml` و `SOUL.md` راستی‌آزمایی شد.
- [x] **Mapping هر Agent قابل ردیابی است:** هر ۱۴ ایجنت دارای پروفایل فعال در `~/.hermes/profiles` هستند.
- [x] **Profile مستنداتی به‌عنوان Profile فعال معرفی نشده:** تفکیک صریح فایل‌های Markdown مخزن از کانفیگ‌های ران‌تایم ثبت شد.
- [x] **تشخیص Runtime آزمون‌پذیر است:** پروسه‌های فعال داشبورد و گیت‌وی هرمس با PID دقیق لیست شدند.
- [x] **محدودیت دسترسی صریح است:** تفکیک ابزارها و دامنه‌های فایل هر ایجنت تثبیت شد.

