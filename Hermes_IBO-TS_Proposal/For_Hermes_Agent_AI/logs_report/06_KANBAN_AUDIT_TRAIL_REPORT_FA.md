# گزارش رسمی چرخه حیات کانبان و تاریخچه ممیزی (Prompt 06)

**شناسه سند:** `HAA-DELIVERABLE-06-KANBAN-AUDIT-REPORT`  
**تاریخ اجرا:** 2026-11-23 / 2026-11-24 UTC  
**مخزن:** `ibo-ts/IBO-TS`  
**فایل ثبت رویدادها:** `data/kanban_audit_events.jsonl`  
**فایل وضعیت تسک‌ها:** `data/kanban_tasks.json`  
**وضعیت:** 100% اعتبارسنجی‌شده با تست ماشین وضعیت  

---

## ۱. ماشین وضعیت رسمی کانبان (Kanban State Machine)

چرخه استاندارد حرکت وظایف در سیستم IBO-TS:

```mermaid
stateDiagram-v2
    [*] --> BACKLOG : Task Created
    BACKLOG --> READY : Decomposed & Scoped
    READY --> QUEUED : Enqueued by Orchestrator
    QUEUED --> ASSIGNED : Agent Allocated
    ASSIGNED --> RUNNING : Execution Started
    RUNNING --> REVIEW : Output & Tests Submitted
    REVIEW --> VERIFIED : Independent Reviewer Verified (QA)
    VERIFIED --> DONE : Owner/Manager Final Closure
    DONE --> [*]

    RUNNING --> BLOCKED : Dependency/Access Missing
    RUNNING --> WAITING_APPROVAL : Sensitive/Production Action
    RUNNING --> PAUSED : Suspended
    RUNNING --> FAILED : Execution Error

    BLOCKED --> REOPENED
    FAILED --> REOPENED
    REOPENED --> READY
```

---

## ۲. ساختار رویداد تغییر وضعیت (Append-Only Event Schema)

هرگونه جابجایی وضعیت در کانبان به صورت رخداد ناوردا (Immutable) در فایل `data/kanban_audit_events.jsonl` ذخیره می‌شود:

```json
{
  "event_id": "EVT-4A9B1C2D",
  "task_id": "TSK-20261124-E8B1A2",
  "actor_id": "qa-lead",
  "from_state": "REVIEW",
  "to_state": "VERIFIED",
  "reason": "All 5x regression tests green; zero leaked secrets",
  "evidence_ref": "EVD-TEST-999",
  "timestamp_utc": "2026-11-24T00:59:20.123456+00:00"
}
```

---

## ۳. تضمین‌های امنیتی ماشین وضعیت

1. **ممنوعیت پرش مستقیم به `DONE`:**
   انتقال مستقیم تسک از `RUNNING` یا `REVIEW` به `DONE` بدون ورود به ستون `VERIFIED` با استثنای خطای `PermissionError` بلاک می‌شود.
2. **الزام وجود شناسه مدرک (`evidence_ref`):**
   هیچ تسکی بدون استناد به شناسه مدرک معتبر حق رسیدن به `DONE` را ندارد.
3. **عدم امکان حذف تاریخچه:**
   لاگ رخدادها به صورت Append-Only نوشته شده و هیچ سابقه‌ای بازنویسی نمی‌شود.

---

## ۴. چک‌لیست پذیرش Prompt 06

- [x] **هر وضعیت به رویداد واقعی متصل است:** کلیه تراکنش‌ها در `kanban_audit_events.jsonl` ثبت می‌شوند.
- [x] **تاریخچه append-only و قابل ممیزی است:** رویدادها به صورت خطی اضافه می‌گردند.
- [x] **اجرای واقعی از وضعیت نمایشی قابل تشخیص است:** ستون `RUNNING` فقط هنگام اجرای واقعی پروسه مجاز است.
- [x] **شمارنده‌ها تعریف و منبع دارند:** گزارش `status` تعداد واقعی هر ستون را برمی‌گرداند.
- [x] **انتقال نامعتبر رد و ثبت می‌شود:** انتقال‌های غیرمجاز با خطای صریح رد می‌شوند.

