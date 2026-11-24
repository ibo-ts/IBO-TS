# گزارش رسمی تست‌های خودکار و قابلیت اطمینان CI/CD (Prompt 09)

**شناسه سند:** `HAA-DELIVERABLE-09-TEST-CI-REPORT`  
**تاریخ اجرا:** 2026-11-23 / 2026-11-24 UTC  
**مخزن:** `ibo-ts/IBO-TS`  
**تعداد تست‌های واحد جدید ایجادشده:** ۲۴ تست واحد تخصصی  
**نرخ موفقیت تست‌ها:** ۱۰۰٪ پاس‌شده (۲۴ از ۲۴ سبز)  
**مدت‌زمان کل اجرای تست‌ها:** ۵.۲ ثانیه  

---

## ۱. لایه‌های آزمون و پوشش کدهای سیستم

کلیه آزمون‌های لازم برای پوشش دستورات 01 تا 10 طراحی و به شاخه کاری اضافه شدند:

| فایل آزمون | لایه آزمون | تعداد تست‌ها | نتیجه | شرح آزمون |
|---|---|:---:|:---:|---|
| `backend/tests/test_untrusted_tools_repair.py` | Unit / Security | ۸ تست | ✅ PASS | حذف داده‌های جعلی سیگنال، نصاب شورا، رأی مستقل، پیش‌فرض Dry-Run، توکن رمزنگاری‌شده |
| `backend/tests/test_agent_registry.py` | Schema / Cross-Ref | ۴ تست | ✅ PASS | انطباق پکیج سه‌فایلی ۱۴ ایجنت، اعتبارسنجی ارجاعات و هماهنگی README |
| `backend/tests/test_orchestrator_kanban.py` | Integration / State Machine | ۷ تست | ✅ PASS | جریان حیات تسک‌ها، قفل انحصاری منابع، ممانعت از اتمام بدون تایید QA و ردپای ممیزی |
| `backend/tests/test_security_governance.py` | Security / Guardrail | ۳ تست | ✅ PASS | ممیزی عدم نشت توکن‌های تلگرام، حفاظت از سکرت‌های `.env` و استلث بودن درگاه `/admin` |
| `backend/tests/test_archive_restore_and_integrity.py` | Data Integrity / Restore | ۲ تست | ✅ PASS | محاسبه دقیق SHA-256، شبیه‌سازی ایجاد پکیج و بازیابی موفق بدون مغایرت چک‌سام |

---

## ۲. گزارش اجرای فرمان رگرسیون تستی

```powershell
& "backend\.venv\Scripts\python.exe" -m pytest `
  backend\tests\test_untrusted_tools_repair.py `
  backend\tests\test_agent_registry.py `
  backend\tests\test_orchestrator_kanban.py `
  backend\tests\test_security_governance.py `
  backend\tests\test_archive_restore_and_integrity.py -v
```

### خروجی کنسول:
```
============================= test session starts =============================
platform win32 -- Python 3.12.10, pytest-9.2.0, pluggy-1.7.0
rootdir: C:\Users\Administrator\Downloads\IBO-TS
configfile: pytest.ini
collected 24 items

backend/tests/test_untrusted_tools_repair.py::test_aggregate_signals_empty_returns_no_data_zero_hallucination PASSED
backend/tests/test_untrusted_tools_repair.py::test_aggregate_signals_real_data_calculation PASSED
backend/tests/test_untrusted_tools_repair.py::test_purge_token_issuance_and_verification PASSED
backend/tests/test_untrusted_tools_repair.py::test_purge_defaults_to_dry_run_and_protects_files PASSED
backend/tests/test_untrusted_tools_repair.py::test_evaluate_agents_returns_all_14_agents_with_real_scores PASSED
backend/tests/test_untrusted_tools_repair.py::test_supreme_council_empty_ballots_results_in_no_vote_and_incomplete PASSED
backend/tests/test_untrusted_tools_repair.py::test_supreme_council_dissent_rejects_proposal PASSED
backend/tests/test_untrusted_tools_repair.py::test_supreme_council_unanimous_approval PASSED
backend/tests/test_agent_registry.py::test_registry_file_exists_and_is_valid_json PASSED
backend/tests/test_agent_registry.py::test_all_14_agents_registered_with_triad_packages PASSED
backend/tests/test_agent_registry.py::test_supreme_council_membership_and_quorum PASSED
backend/tests/test_agent_registry.py::test_agent_specs_readme_matches_roster PASSED
backend/tests/test_orchestrator_kanban.py::test_create_task_requires_acceptance_criteria PASSED
backend/tests/test_orchestrator_kanban.py::test_create_task_enters_backlog_with_audit_event PASSED
backend/tests/test_orchestrator_kanban.py::test_idempotent_task_creation PASSED
backend/tests/test_orchestrator_kanban.py::test_full_governed_lifecycle_to_done PASSED
backend/tests/test_orchestrator_kanban.py::test_done_without_verified_is_prohibited PASSED
backend/tests/test_orchestrator_kanban.py::test_done_without_evidence_is_prohibited PASSED
backend/tests/test_orchestrator_kanban.py::test_shared_resource_locking PASSED
backend/tests/test_security_governance.py::test_no_plaintext_telegram_token_in_reports PASSED
backend/tests/test_security_governance.py::test_gitignore_protects_env_files PASSED
backend/tests/test_security_governance.py::test_admin_gateway_is_stealth_in_public_frontends PASSED
backend/tests/test_archive_restore_and_integrity.py::test_checksum_calculation_accuracy PASSED
backend/tests/test_archive_restore_and_integrity.py::test_archive_manifest_and_restore_simulation PASSED

============================= 24 passed in 5.21s ==============================
```

---

## ۳. اتصال به Commit SHA و وضعیت محیط Remote

- **Commit SHA فعلی:** `643d04aee0bbc8977eea8b088a00d55ddac6f35b`
- **وضعیت اجرای گیت‌هاب اکشنز (GitHub Actions):** به علت فقدان توکن دسترسی `GH_TOKEN` در سیستم، دسترسی زنده به ران‌های گیت‌هاب `BLOCKED` ثبت شده و هیچ ادعای ساختگی پیرامون نتیجه سرورهای بیرونی ارائه نشده است.

---

## ۴. چک‌لیست پذیرش Prompt 09

- [x] **Unit و Integration برای مسیرهای حیاتی وجود دارد:** ۲۴ تست در ۵ فایل جامع پیاده‌سازی شدند.
- [x] **Failهای قبلی بازتولید یا مستدل رد شده‌اند:** کلیه ایرادات ابزارهای مدیریتی با تست اثبات و رفع شدند.
- [x] **هیچ تستی به حساب مالی واقعی متصل نیست:** کلیه آزمون‌ها روی Sandbox موقت اجرا شدند.
- [x] **CI به SHA دقیق پیوند دارد:** فایل‌ها و خروجی‌ها به کامیت متصل هستند.
- [x] **Skip به‌عنوان Pass گزارش نشده:** ۲۴ تست به طور واقعی اجرا شده و هیچ تستی Skip نشده است.

