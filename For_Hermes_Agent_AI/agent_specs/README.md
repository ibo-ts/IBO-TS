# فهرست مشخصات ایجنت‌ها

این پوشه محل نگهداری بسته‌های نسخه‌دار هر نقش است. در حال حاضر فقط قالب‌ها ایجاد شده‌اند؛ هیچ‌یک از نقش‌های زیر به‌عنوان ایجنت اجرایی نصب یا فعال نشده است.

## نقش‌های پیشنهادی اولیه

### مدیریت و حاکمیت
- owner-liaison
- board-chair
- board-strategy
- board-technical
- board-security
- board-product
- board-business
- orchestrator
- project-manager
- judge
- compliance-agent

### مهندسی
- backend-engineer
- frontend-engineer
- database-engineer
- scanner-engineer
- integration-engineer
- android-engineer
- documentation-engineer

### کیفیت و امنیت
- qa-lead
- test-engineer
- security-auditor
- code-reviewer
- performance-auditor

### عملیات
- devops-engineer
- release-manager
- monitoring-agent
- recovery-agent

### رشد و پشتیبانی
- seo-agent
- growth-agent
- ux-ui-agent
- analytics-agent
- support-agent
- knowledge-agent
- research-agent

## نکته طراحی

این فهرست، بانک نقش‌های پیشنهادی است نه الزام به اجرای ۳۴ پردازشگر مستقل. در فاز شناخت باید هم‌پوشانی نقش‌ها، قابلیت‌های واقعی Hermes، هزینه اجرا و نیاز به استقلال امنیتی بررسی شود. ممکن است برخی نقش‌ها به‌صورت مهارت، وظیفه یا Subagent تحت یک مرز امنیتی مشترک پیاده‌سازی شوند.

## ساختار هر Agent

برای هر شناسه یک پوشه مستقل بساز و سه فایل الزامی را تکمیل کن:

- `README.md`
- `SYSTEM_PROMPT.txt`
- `agent.json`

از قالب‌های موجود در `_templates/` استفاده کن. فایل‌ها باید به یکدیگر و به نسخه مشخص سند استاندارد `../03_AGENT_PACKAGE_STANDARD_FA.md` ارجاع دهند.
