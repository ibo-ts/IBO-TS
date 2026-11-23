# پروپوزال و دایره‌المعارف جامع سامانه چندایجنتی Hermes در پلتفرم IBO-TS
## (Hermes Multi-Agent Autonomous Enterprise Proposal & Encyclopedic Compendium)

**شناسه مستند:** `HERMES-IBOTS-PROPOSAL-V1-ENCYCLOPEDIA`  
**مالک و بنیان‌گذار پلتفرم:** علی خانی (Ali Khani)  
**نسخه فریم‌ورک:** Hermes Agent v0.23.3 (Stable Release)  
**محیط استقرار:** Windows Server (VPS اختصاصی) / Ubuntu Linux Native Standalone  
**وضعیت:** مصوب، تست‌شده به صورت زنده، مستقر در رجیستری مخزن رسمی گیت‌هاب  
**آدرس مخزن رسمی:** [https://github.com/ibo-ts/IBO-TS/tree/main/Hermes_IBO-TS_Proposal](https://github.com/ibo-ts/IBO-TS/tree/main/Hermes_IBO-TS_Proposal)

---

## 🏛️ ساختار سازمانی و فهرست مجلدات دایره‌المعارف (Master Index & Table of Contents)

این مجموعه سند، کامل‌ترین، جامع‌ترین و عمیق‌ترین مرجع مهندسی و حاکمیتی سازمان هوش مصنوعی چندایجنتی IBO-TS است. این پروپوزال در قالب **۱۲ مجلد تخصصی و به‌هم‌پیوسته** تدوین گردیده که تمامی جنبه‌های سیستم را از نقطه صفر تا صد به طور موشکافانه تبیین می‌نماید:

```
Hermes_IBO-TS_Proposal/
├── README.md                                             # مجلد ۰۰: منشور جامع، فهرست کلان و نقشه راهبری دایره‌المعارف
├── 01_EXECUTIVE_VISION_AND_STRATEGY.md                   # مجلد ۰۱: چشم‌انداز استراتژیک، فلسفه وجودی، تحول پارادایم و فرهنگ سازمانی
├── 02_HERMES_CORE_ARCHITECTURE_AND_RUNTIME.md            # مجلد ۰۲: معماری هسته هرمس، ران‌تایم، وب‌داشبورد (:9119)، دیتابیس‌ها و IPC
├── 03_SUPER_TEAMS_AND_14_SPECIALIST_AGENTS.md           # مجلد ۰۳: منشور ۳ ابرتیم، اتاق‌های فکر و شناسنامه تفصیلی ۱۴ ایجنت تخصصی
├── 04_SUPREME_COUNCIL_AND_GOVERNANCE_SYSTEM.md          # مجلد ۰۴: آیین‌نامه کمیسیون عالی ۴ نفره (Planner, Manager, QA, Inspector)
├── 05_CHIEF_INSPECTOR_LEADERBOARD_AND_SELF_UPGRADE.md   # مجلد ۰۵: منشور بازرس کل، بنچمارک ریاضی ۰٪ تا ۱۰۰٪ و لوپ خوداصلاحی ایجنت‌ها
├── 06_TWO_PHASE_COMMIT_ARCHIVAL_AND_PURGE.md            # مجلد ۰۶: پروتکل بایگانی ۲۴ ساعته، کلد استورج گوگل درایو و پاکسازی تاییدشده
├── 07_DUAL_DOMAIN_ISOLATION_AND_ANTI_LEAK.md            # مجلد ۰۷: پروتکل ایزولاسیون دامنه‌ها و دیدبان تفکر عمیق عدم نشت زبانی (.ir / .com)
├── 08_MULTI_PLATFORM_EDGE_AND_GITHUB_RELEASE.md         # مجلد ۰۸: پایداری لبه کلودفلر، پایش اینترنت ایران (MCI/Irancell) و ریلیز گیت‌هاب
├── 09_HARDCORE_5X_DEBUGGER_AND_ZERO_HALLUCINATION.md    # مجلد ۰۹: دیباگر ۵ سطحی طاقت‌فرسا و پروتکل سفت‌وسخت عدم توهم عملیات خارجی
├── 10_TOOLING_AUTOMATION_AND_SCRIPTS_ENCYCLOPEDIA.md    # مجلد ۱۰: دایره‌المعارف خط‌به‌خط ابزارها، اسکریپت‌های اتوماسیون و اسکیل‌ها
├── 11_ENCYCLOPEDIC_QA_AND_TROUBLESHOOTING_COMPENDIUM.md # مجلد ۱۱: دانشنامه پرسش و پاسخ‌های فنی، عیب‌یابی جامع و پروتکل‌های اضطراری
└── 12_PRODUCTION_DEPLOYMENT_AND_DISASTER_RECOVERY.md    # مجلد ۱۲: راهنمای گام‌به‌گام راه‌اندازی، بازیابی از فاجعه و چک‌لیست پروداکشن
```

---

## 🌐 نمای کلی دیاگرام معماری سازمان چندایجنتی (High-Level Architecture Map)

```mermaid
flowchart TD
    subgraph Governance["🏛️ لایه حاکمیت عالی و تصمیم‌گیری"]
        Owner["👤 مالک و بنیان‌گذار سامانه (علی خانی)"]
        Council["⚖️ کمیسیون عالی ۴ نفره تفکر عمیق\n(Supreme Council: Planner + Manager + QA + Inspector)"]
        Owner --> Council
    end

    subgraph CoreEngine["⚡ هسته فریم‌ورک Hermes Agent v0.23.3"]
        Orchestrator["👑 مدیر ارشد و دیسپچر کانبان (orchestrator)"]
        Council -- تصویب ۴ از ۴ --> Orchestrator
        KanbanBoard["📋 بورد کانبان وظایف (State & Sessions)"]
        WebDashboard["🖥️ وب داشبورد مانیتورینگ (:9119)"]
        TelegramGateway["📱 درگاه تله‌متری تلگرام (@IBOTS_hermes_bot)"]
        Orchestrator <--> KanbanBoard
        Orchestrator <--> WebDashboard
        Orchestrator <--> TelegramGateway
    end

    subgraph Oversight["🔍 لایه بازرسی، امنیت و تفکر عمیق"]
        ChiefInspector["🧐 بازرس کل فوق‌سخت‌گیر (chief-inspector)\n[ممیزی Read-Only + رتبه‌بندی 0% تا 100%]"]
        SecurityAuditor["🛡️ ممیز امنیت و گاردریل‌ها (security-auditor)\n[پروتکل Zero-Hallucination]"]
        DomainAuditor["🧠 دیدبان تفکر عمیق ضد نشت زبانی (domain-isolation-auditor)\n[ایزولاسیون مطلق .com و .ir]"]
        ChiefInspector --> Council
    end

    subgraph Execution["🛠️ لایه پایلوت‌ها و مهندسان اجرایی"]
        BackendEng["⚙️ مهندس بک‌اند (backend-engineer)"]
        ScannerEng["📈 مهندس اسکنر مومنتوم (scanner-engineer)"]
        DatabaseEng["🗄️ مهندس دیتابیس و والت (database-engineer)"]
        DevOpsSRE["⚡ مهندس پایداری و سرور (devops-sre)"]
        FrontendEng["💻 مهندس فرانت‌اند و تم لایت (frontend-engineer)"]
        QuantResearcher["📊 تحلیلگر استراتژی و کوانت (quant-researcher)"]
        ArchiveOfficer["📦 مسئول بایگانی و پاکسازی (archive-officer)"]
        EdgeRelease["🌐 نگهبان لبه کلودفلر و گیت‌هاب (edge-release-manager)"]
    end

    Orchestrator --> Execution
    Execution -.-> ChiefInspector
    Execution -.-> SecurityAuditor
    Execution -.-> DomainAuditor
```

---

## 🔗 ارجاعات و پیوست‌های فایل‌های بومی سیستم (Direct Repository Links)

این پروپوزال مستقیماً به کدهای اجرایی، پروفایل‌ها، قوانین و ابزارهای استقراریافته زیر متصل است:

1. **قوانین و مرام‌نامه‌های جهانی سیستم:**
   * [AGENTS.md](file:///c:/Users/Administrator/Downloads/IBO-TS/AGENTS.md) — راهنمای جامع سریع، فرامین و پروتکل‌های عملیاتی.
   * [GEMINI.md](file:///c:/Users/Administrator/Downloads/IBO-TS/GEMINI.md) — اصول محوری حقیقت‌سنجی و دیباگر ۵ سطحی.
2. **اسناد پایه و بسته‌های ایجنت‌ها:**
   * [For_Hermes_Agent_AI/00_PHASE_0_CHARTER_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/00_PHASE_0_CHARTER_FA.md) — منشور فاز صفر.
   * [For_Hermes_Agent_AI/02_GUARDRAILS_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/02_GUARDRAILS_FA.md) — گاردریل‌های نفوذناپذیر امنیتی.
   * [For_Hermes_Agent_AI/03_AGENT_PACKAGE_STANDARD_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/03_AGENT_PACKAGE_STANDARD_FA.md) — قرارداد ساختار ۳ فایلی هر ایجنت.
   * [For_Hermes_Agent_AI/07_AUTONOMOUS_IDEATION_AND_5X_DEBUGGER_PROTOCOL_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/07_AUTONOMOUS_IDEATION_AND_5X_DEBUGGER_PROTOCOL_FA.md) — پروتکل ایده‌پردازی و دیباگر سخت‌گیرانه.
   * [For_Hermes_Agent_AI/08_SUPREME_COUNCIL_AND_INSPECTION_PROTOCOL_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/08_SUPREME_COUNCIL_AND_INSPECTION_PROTOCOL_FA.md) — منشور کمیسیون عالی ۴ نفره.
   * [For_Hermes_Agent_AI/SUPER_TEAMS_ARCHITECTURE_AND_TAXONOMY_FA.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/SUPER_TEAMS_ARCHITECTURE_AND_TAXONOMY_FA.md) — سند ابرتیم‌های سه‌گانه و اتاق‌های فکر.
   * [For_Hermes_Agent_AI/agent_specs/README.md](file:///c:/Users/Administrator/Downloads/IBO-TS/For_Hermes_Agent_AI/agent_specs/README.md) — ماتریس ۱۴ ایجنت مستقر.
3. **موتورها و ابزارهای نرم‌افزاری بومی (Tools):**
   * [tools/archive_manager.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/archive_manager.py) — موتور بایگانی ۲۴ ساعته، هش SHA-256 و پاکسازی تاییدشده.
   * [tools/chief_inspector.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/chief_inspector.py) — موتور ممیزی، رتبه‌بندی ۰٪ تا ۱۰۰٪ و رای‌گیری کمیسیون عالی.
   * [tools/domain_isolation_scanner.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/domain_isolation_scanner.py) — اسکنر عمیق یونیکد و تطابق دامنه‌ها.
   * [tools/edge_release_manager.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/edge_release_manager.py) — پروب لبه شبکه کلودفلر، اینترنت ایران و ریلیز گیت‌هاب.
   * [tools/ui_debugger.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/ui_debugger.py) — دیباگر واسط کاربری مبتنی بر Playwright.
   * [tools/urban_vpn_controller.py](file:///c:/Users/Administrator/Downloads/IBO-TS/tools/urban_vpn_controller.py) — کنترلر وی‌پی‌ان سرور با اولویت آلمان و انگلیس.
4. **پروفایل‌های اجرایی فعال در هرمس:**
   * واقع در دایرکتوری: `C:\Users\Administrator\AppData\Local\hermes\profiles\`

---

## 🎯 اصول بنیادین و غیرقابل تخطی سامانه (Non-Negotiable System Invariants)

1. **ممنوعیت مطلق ادعای کاذب و توهم (Zero-Hallucination Invariant):**  
   هیچ ایجنتی مجاز نیست انجام عملیاتی در پلتفرم‌های خارجی (گیت‌هاب، گوگل درایو، کلودفلر، مایکت، بازار، درگاه پرداخت) را گزارش دهد مگر اینکه درخواست واقعی شبکه به مقصد ارسال شده و کد ۲۰۰ یا ۲۰۱ موفق دریافت شده باشد.
2. **جداسازی صلب دو دامنه (Dual-Domain Separation Invariant):**  
   * دامنه `ibo-ts.com`: ۱۰۰٪ انگلیسی، چیدمان LTR، فونت‌های Inter/Plus Jakarta Sans، فرستنده `*@ibo-ts.com` و کلید `RESEND_API_KEY_COM`. ممنوعیت حتی ۱ کاراکتر فارسی `[\u0600-\u06FF]`.
   * دامنه `ibo-ts.ir`: ۱۰۰٪ فارسی روان، چیدمان RTL، فونت Vazirmatn، فرستنده `*@ibo-ts.ir` و کلید `RESEND_API_KEY_IR`.
3. **تفکیک مطلق کلیدهای رمزنگاری از نشست‌ها (Key Separation):**  
   کلیدهای رمزنگاری مانند RSA Public Key یا `VAULT_MASTER_KEY` هرگز توکن احراز هویت وب نیستند و نباید در لاگ‌ها یا پاسخ‌ها افشا شوند.
4. **حاکمیت کمیسیون عالی ۴ نفره (Supreme Council Consensus):**  
   هیچ دستور، کامپوننت یا به‌روزرسانی مهمی روی سیستم زنده و آنلاین بارگذاری نمی‌شود مگر با موافقت ۴ از ۴ طراح استراتژیک، مدیر ارشد، کنترل کیفیت و بازرس کل.
5. **ارزیابی ریاضی و رقابت برای برتری (Meritocratic Benchmarking):**  
   بازرس کل مستمراً کارنامه عملکردی صادر می‌کند و ایجنت‌ها موظفند با ثبت تیکت‌های `[Update/Upgrade]` کاستی‌های خود را برطرف کرده و برای کسب رتبه نخست تلاش کنند.
