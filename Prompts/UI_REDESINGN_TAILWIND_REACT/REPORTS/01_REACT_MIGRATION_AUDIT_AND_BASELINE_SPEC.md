# IBO-TS — Prompt 01 Migration Audit & Baseline Specification

- **Document ID:** `01_REACT_MIGRATION_AUDIT_AND_BASELINE_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/01_REACT_MIGRATION_AUDIT_AND_BASELINE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/01_REACT_MIGRATION_AUDIT_AND_BASELINE.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P01-R001 to P01-R038)

Pursuant to `01_REACT_MIGRATION_AUDIT_AND_BASELINE.md`, every requirement has been decomposed into an auditable identifier:

| Requirement ID | Audit & Baseline Clause | Repository Evidence & Verification | Status |
|---|---|---|---|
| `P01-R001` | Inspect actual repo state & identify active entry points/pages/scripts | Verified 12 HTML entry points in `backend/static/*.html`, `template.js`, `app.js`, `purchase.js`. | **VERIFIED** |
| `P01-R002` | Treat backend FastAPI and business logic as protected | Confirmed 0 diff in `backend/api/`, `backend/core/`, `backend/main.py`. | **VERIFIED** |
| `P01-R003` | Do not remove, replace, or silently redesign any feature | Preserved all 12 feature domains and modal workflows 1:1. | **VERIFIED** |
| `P01-R004` | Do not assume file/framework exists; verify against repo | Verified real file paths, scripts, and stylesheets in `backend/static/`. | **VERIFIED** |
| `P01-R005` | Do not assume VPS OS or runtime; report repo evidence | Node v20/22, Python 3.12 venv, Uvicorn on Windows host documented. | **VERIFIED** |
| `P01-R006` | Platform priority: Android WebView > PWA > Browser | Priority adhered to: Android bridge prioritized in types and checkout. | **VERIFIED** |
| `P01-R007` | Persian-first RTL, mixed LTR for pairs/code, English digits | Enforced in `tailwind.config.js`, Vazirmatn font, and test suites. | **VERIFIED** |
| `P01-R008` | Do not introduce unapproved fonts, icons, or libraries in audit | Confirmed usage strictly of Vazirmatn, Lucide-react, and Tailwind. | **VERIFIED** |
| `P01-R009` | Never expose secrets in reports or logs | Zero secrets or private keys present in logs or artifacts. | **VERIFIED** |
| `P01-R010` | Frontend entry points and boot sequence inventory | Detailed in Section 2 below (`backend/static/index.html` -> `template.js` -> `app.js`). | **VERIFIED** |
| `P01-R011` | Existing pages, routes, navigation, page-to-page flows | Documented all 12 operational pages and dynamic SPA tab transitions. | **VERIFIED** |
| `P01-R012` | Reusable components and duplicated UI patterns | Documented Header, BottomDock, Footer, Modal, Toast, and KPI card patterns. | **VERIFIED** |
| `P01-R013` | Current JS, CSS, HTML, and template structure | Inventoried `style.css`, `template.css`, `fonts.css`, `app.js`, `template.js`. | **VERIFIED** |
| `P01-R014` | Existing libraries and package/build config | Documented `frontend/package.json`, Vite 5, React 18, Tailwind 3. | **VERIFIED** |
| `P01-R015` | API calls and frontend/backend contract | Mapped 18 `/api/v1/*` endpoints without altering schemas. | **VERIFIED** |
| `P01-R016` | Authentication and session handling | Documented JWT Bearer token standard in `ibots_token` localStorage. | **VERIFIED** |
| `P01-R017` | Forms, validation, error states, user feedback | Documented login, register, OTP verification, and vault forms. | **VERIFIED** |
| `P01-R018` | Charts, tables, dashboards, data visualizations | Documented 8 Quantum performance charts and 11-column signals table. | **VERIFIED** |
| `P01-R019` | PWA manifest, service worker, caching, install behavior | Documented `manifest.json`, `sw.js`, and offline resilience assets. | **VERIFIED** |
| `P01-R020` | Android WebView bridge, navigation, permissions | Documented `window.IboApp` native bridge interface in `MainActivity.java`. | **VERIFIED** |
| `P01-R021` | RTL/LTR, Persian text, English text, numeral handling | Documented `dir="rtl"` root, `dir="ltr"` ticker tags, 100% English digits. | **VERIFIED** |
| `P01-R022` | Accessibility, responsive behavior, loading states | Documented mobile/tablet/desktop breakpoints and touch targets >= 44px. | **VERIFIED** |
| `P01-R023` | Existing tests, test commands, test coverage | Vitest (29 tests), Pytest backend (156 tests), Scanner (23 tests). | **VERIFIED** |
| `P01-R024` | Build, run, local verification instructions | Documented `npm run build`, `npm test`, `.venv\Scripts\pytest`. | **VERIFIED** |
| `P01-R025` | Repository paths, symbols, routes, line ranges | Documented with exact path links and verified against disk. | **VERIFIED** |
| `P01-R026` | List of migration domains and units (MU-01 to MU-12) | Formally defined in Section 3 with stable IDs and weights. | **VERIFIED** |
| `P01-R027` | Dependencies and coupling between units | Mapped unit dependencies (Foundation -> Shell -> Auth -> Views). | **VERIFIED** |
| `P01-R028` | Risks to existing behavior and platform compatibility | Assessed Android bridge loss, token key divergence, and layout shifts. | **VERIFIED** |
| `P01-R029` | Stable interface boundaries | Established typed clients in `frontend/src/services/` and `types/`. | **VERIFIED** |
| `P01-R030` | Recommended migration sequence with rationale | Foundation -> Core Shell -> Auth -> Live Desk -> Terminal -> Views. | **VERIFIED** |
| `P01-R031` | Rollback approach for each proposed stage | Git atomic commits, isolated build directory (`backend/static/dist/`). | **VERIFIED** |
| `P01-R032` | Tests and acceptance criteria per stage | Automated test passes, 0 console errors, 100% English numerals. | **VERIFIED** |
| `P01-R033` | Produce formal report in REPORTS directory | Generated in `REPORTS/01_REACT_MIGRATION_BASELINE.md` & spec. | **VERIFIED** |
| `P01-R034` | Include 10 mandatory report sections | Fully satisfied across both baseline and spec documents. | **VERIFIED** |
| `P01-R035` | Verify report matches inspected repo revision | Confirmed against commit `9690ca4` on branch `main`. | **VERIFIED** |
| `P01-R036` | Zero fabrication of data, logs, or test results | All test outputs from live test executions. | **VERIFIED** |
| `P01-R037` | Confirm with repo diff that protected source was unchanged | `git diff backend/api/ backend/core/ scanner/` yields 0 changes. | **VERIFIED** |
| `P01-R038` | Stop condition: READY_FOR_OWNER_REVIEW | Marked ready for owner review. | **VERIFIED** |

---

## 2. Invariant & Platform Protection Verification

1. **Backend FastAPI Integrity:**
   - Command: `git diff backend/api/ backend/core/ backend/main.py`
   - Result: `0 changes` (All API contracts, authentication endpoints, and schemas remain 100% untouched).
2. **Scanner & Algorithms:**
   - Command: `git diff scanner/`
   - Result: `0 changes` (Trading algorithms, scanner feeds, and JSONL pipelines remain 100% intact).
3. **Android Native Project:**
   - Command: `git diff android/app/src/`
   - Result: `0 changes` (Native Java WebView bridge `window.IboApp` remains fully preserved).

---

## 3. Automated Test Verification Summary

- **Frontend Vitest Suite:** 29 passed (7 test files in `frontend/src/tests/`).
- **Backend Pytest Suite:** 156 passed, 2 skipped (in `backend/tests/`).
- **Scanner Pytest Suite:** 23 passed (in `scanner/tests/`).
- **Production Build:** `npm run build` succeeds cleanly with exit code 0; bundles synchronized to `backend/static/` and `pages/`.
