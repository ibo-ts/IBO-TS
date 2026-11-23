# بسته پرامپت‌های تکمیل و ممیزی Hermes برای IBO-TS

نسخه 1.0.0 | تاریخ 2026-11-23 | مخزن ibo-ts/IBO-TS

این پوشه 13 دستور مرحله‌ای برای Antigravity دارد. ابتدا دستور 00 و سپس فایل‌های 01 تا 12 را به‌ترتیب بخوان و اجرا کن. این بسته برای تبدیل اسناد موجود به یک سامانه قابل‌آزمون و قابل‌اثبات است؛ وجود این فایل‌ها به معنی اجرای مراحل یا عملیاتی بودن Hermes نیست.

## فهرست
- 00_MASTER_EXECUTION_PROTOCOL_FA.md — حاکمیت، ترتیب اجرا، گزارش‌دهی و معیار اثبات
- 01_REPOSITORY_BASELINE_AND_EVIDENCE_FA.md — خط مبنای مخزن و فهرست شواهد
- 02_AUDIT_AND_REPAIR_UNTRUSTED_TOOLS_FA.md — ممیزی بازرس، رأی شورا و ابزار آرشیو
- 03_AGENT_REGISTRY_AND_PACKAGE_RECONCILIATION_FA.md — یکپارچه‌سازی Registry و بسته Agentها
- 04_HERMES_PROFILE_RUNTIME_MAPPING_FA.md — تطبیق Profile و Runtime واقعی Hermes
- 05_ORCHESTRATOR_AND_DISPATCH_IMPLEMENTATION_FA.md — هماهنگ‌سازی و تخصیص وظایف
- 06_KANBAN_TASK_STATE_AND_AUDIT_TRAIL_FA.md — چرخه عمر Task و تاریخچه
- 07_OBSERVABILITY_GUI_AND_MOBILE_READINESS_FA.md — مانیتورینگ و آمادگی موبایل
- 08_SECURITY_IDENTITY_AND_LEAST_PRIVILEGE_FA.md — امنیت و حداقل دسترسی
- 09_TEST_AUTOMATION_AND_CI_RELIABILITY_FA.md — تست و CI
- 10_ARCHIVE_BACKUP_AND_DATA_INTEGRITY_FA.md — آرشیو و یکپارچگی داده
- 11_STAGED_DEPLOYMENT_ROLLBACK_AND_APPROVALS_FA.md — استقرار و بازگشت
- 12_FINAL_ACCEPTANCE_AUDIT_AND_50000_WORD_DOSSIER_FA.md — ممیزی نهایی و پرونده 50,000 کلمه‌ای

## قواعد غیرقابل‌مذاکره
1. وجود Prompt، README یا agent.json اثبات اجرای Agent نیست.
2. هیچ عدد ثابت، رأی خودکار، وضعیت ساختگی یا داده نمونه به‌عنوان واقعیت گزارش نشود.
3. هیچ Secret، Token، API Key، رمز، داده مشتری یا اطلاعات خصوصی در Git یا گزارش قرار نگیرد.
4. هیچ سفارش، تراکنش، تغییر حساب مالی یا عملیات روی Production در این مأموریت انجام نشود.
5. قابلیت موجود IBO-TS بدون بررسی و تأیید صریح حذف یا تضعیف نشود.
6. وضعیت تکمیل فقط با معیار پذیرش و شواهد مستقل قابل ثبت است.
7. نبود دسترسی یعنی BLOCKED، نه SUCCESS.
8. هیچ چک‌باکسی برای زیباتر شدن گزارش تیک نخورد.

گزارش‌ها در For_Hermes_Agent_AI/logs_report/ ثبت شوند. هر ادعای تکمیل باید به Commit/Diff، تست قابل‌بازتولید، لاگ واقعی و در صورت ارتباط اسکرین‌شات واقعی و منبع رسمی پیوند داشته باشد.