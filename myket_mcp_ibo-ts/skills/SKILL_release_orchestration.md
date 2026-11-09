---
name: myket-release-orchestration
description: Manages Myket in-app product catalogs, purchase verification tests, and release packaging.
---

# Myket Release Orchestration Skill

## Purpose
Enables complete lifecycle management of Myket releases for IBO-TS:
- Inspecting app metadata and configured SKUs via `X-Access-Token`.
- Testing server-to-server purchase verification and token consumption.
- Validating deterministic release APK build artifacts before store upload.

## Execution Steps
1. Verify `MYKET_API_KEY` is active.
2. Call `myket_api_query` with action `get_application_info` and `list_products`.
3. Confirm configured SKUs match backend plans (`ibo_plan_pro`, `ibo_plan_vip`, etc.).
4. Test verification flow using `verify_purchase`.

