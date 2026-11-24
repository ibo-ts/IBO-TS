# گزارش رسمی یکپارچه‌سازی رجیستری و بسته‌های ایجنت‌ها (Prompt 03)

**شناسه سند:** `HAA-DELIVERABLE-03-REGISTRY-REPORT`  
**تاریخ اجرا:** 2026-11-23 / 2026-11-24 UTC  
**مخزن:** `ibo-ts/IBO-TS`  
**استاندارد حاکم:** دستور شماره 03 (`03_AGENT_REGISTRY_AND_PACKAGE_RECONCILIATION_FA.md`)  
**وضعیت:** 100% اعتبارسنجی‌شده با ۴ آزمون واحد سبز  

---

## ۱. خلاصه‌سازی رجیستری ماشین‌خوان واحد (`agent_registry.json`)

رجیستری واحد، ماشین‌خوان و استاندارد در مسیر زیر ایجاد شد:
`Hermes_IBO-TS_Proposal/For_Hermes_Agent_AI/agent_registry.json`

### مشخصات کلی رجیستری:
- **تعداد کل ایجنت‌های ثبت‌شده:** ۱۴ ایجنت
- **نسخه اسکیما:** `1.1.0`
- **تفکیک صریح وضعیت‌ها:**
  - `specification_status`: `spec_verified` (بسته سه‌فایلی تایید شده)
  - `runtime_status`: `registered_standby` (عدم سوزاندن بی‌مورد منابع و اجرا به صورت on-demand در هنگام دیسپچ تسک)
- **کمیسیون عالی ۴ نفره تفکر عمیق (The 4-Member Supreme Council):**
  1. `strategic-planner`
  2. `orchestrator`
  3. `qa-lead`
  4. `chief-inspector`
  - **قاعده نصاب:** ۴ از ۴ عضو با شناسه مستند معتبر (`EVD-...`)
  - **قاعده تصمیم‌گیری برای پروداکشن:** متفق‌القول ۱۰۰٪ (`UNANIMOUS_4_OF_4_FOR_PRODUCTION`)

---

## ۲. جدول ماتریس مسئولیت‌ها و وضعیت بسته سه‌فایلی (RACI Matrix)

| # | شناسه ایجنت (Agent ID) | نام نمایشی | واحد سازمانی | عضو شورا؟ | پکیج ۳ فایلی | گزارش به |
|:---:|---|---|---|:---:|:---:|---|
| ۱ | `orchestrator` | مدیر ارشد و هماهنگ‌کننده اجرایی | حاکمیت و رهبری | ✅ بله | کامل (۳/۳) | `owner-liaison` |
| ۲ | `strategic-planner` | معمار و طراح استراتژیک | حاکمیت و رهبری | ✅ بله | کامل (۳/۳) | `supreme_council, owner` |
| ۳ | `qa-lead` | مدیر کنترل کیفیت و تست | کیفیت و نظارت | ✅ بله | کامل (۳/۳) | `orchestrator, owner-liaison` |
| ۴ | `chief-inspector` | بازرس کل و قاضی ناظر | کیفیت و نظارت | ✅ بله | کامل (۳/۳) | `supreme_council, owner` |
| ۵ | `security-auditor` | ممیز امنیت و گاردریل‌ها | امنیت و انطباق | ❌ خیر | کامل (۳/۳) | `owner-liaison` |
| ۶ | `domain-isolation-auditor` | ممیز ایزولاسیون دامنه‌ها | امنیت و انطباق | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۷ | `backend-engineer` | مهندس ارشد بک‌اند (FastAPI) | مهندسی هسته | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۸ | `database-engineer` | مهندس پایگاه داده و والت | مهندسی هسته | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۹ | `scanner-engineer` | مهندس اسکنر مومنتوم | مهندسی هسته | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۱۰ | `frontend-engineer` | مهندس فرانت‌اند و UI/UX | مهندسی هسته | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۱۱ | `quant-researcher` | محقق کوانت و استراتژی | تحلیل و تحقیق | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۱۲ | `devops-sre` | مهندس قابلیت اطمینان (SRE) | زیرساخت و پایداری | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۱۳ | `edge-release-manager` | مدیر لبه کلودفلر و ریلیز | زیرساخت و پایداری | ❌ خیر | کامل (۳/۳) | `orchestrator` |
| ۱۴ | `archive-officer` | افسر بایگانی و پکیجینگ ۲۴h | زیرساخت و پایداری | ❌ خیر | کامل (۳/۳) | `orchestrator` |

---

## ۳. نمودار جریان ساختار سازمانی و ارجاعات (Organizational Hierarchy)

```mermaid
flowchart TD
    Owner["مالک سامانه (علی خانی / Owner-Liaison)"]
    
    subgraph Council["کمیسیون عالی ۴ نفره تفکر عمیق (Supreme Council)"]
        SP["strategic-planner"]
        ORCH["orchestrator"]
        QA["qa-lead"]
        CI["chief-inspector"]
    end
    
    Owner <--> Council
    
    ORCH --> CoreTeam["تیم مهندسی و متخصصان سیستم"]
    
    subgraph CoreTeam["Specialist Squad"]
        BE["backend-engineer"]
        DB["database-engineer"]
        SE["scanner-engineer"]
        FE["frontend-engineer"]
        QR["quant-researcher"]
        SRE["devops-sre"]
        ERM["edge-release-manager"]
        AO["archive-officer"]
        DIA["domain-isolation-auditor"]
        SEC["security-auditor"]
    end
    
    CI -. نظارت بر کلیه ایجنت‌ها (0%-100%) .-> CoreTeam
    QA -. بررسی کدها و اجرای تست‌ها .-> CoreTeam
```

---

## ۴. نتایج ابزار اعتبارسنجی خودکار (`tools/validate_agent_registry.py`)

```json
{
  "valid": true,
  "total_agents": 14,
  "council_members": [
    "chief-inspector",
    "orchestrator",
    "qa-lead",
    "strategic-planner"
  ],
  "council_quorum_required": 4,
  "errors_count": 0,
  "warnings_count": 0,
  "errors": [],
  "warnings": []
}
```

---

## ۵. چک‌لیست پذیرش Prompt 03

- [x] **تعداد از Registry واحد می‌آید:** رجیستری ماشین‌خوان `agent_registry.json` منبع رسمی ۱۴ ایجنت است.
- [x] **ID تکراری یا ارجاع تعریف‌نشده حل یا ثبت شده:** تمام ارجاعات `reports_to` و `peers` بررسی و اعتبارسنجی شدند (0 خطای ارجاع).
- [x] **سه فایل هر Agent سازگارند:** هر ۱۴ ایجنت دارای `agent.json`، `README.md` و `SYSTEM_PROMPT.txt` معتبر هستند.
- [x] **وضعیت سند از وضعیت Runtime جداست:** فیلد `specification_status: spec_verified` از `runtime_status: registered_standby` تفکیک شد.
- [x] **Quorum و اعضای شورا روشن و آزمون‌پذیرند:** اعضای ۴ نفره در اسکیما و تست‌های خودکار فیکس شدند.
- [x] **JSON و Cross-reference خودکار اعتبارسنجی می‌شوند:** اسکریپت `tools/validate_agent_registry.py` و تست `backend/tests/test_agent_registry.py` با موفقیت پاس شدند.

