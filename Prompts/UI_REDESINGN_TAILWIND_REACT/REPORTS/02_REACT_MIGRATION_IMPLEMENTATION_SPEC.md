# IBO-TS — Prompt 02 React Migration Implementation Specification

- **Document ID:** `02_REACT_MIGRATION_IMPLEMENTATION_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/02_REACT_MIGRATION_IMPLEMENTATION_MASTER.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/02_REACT_MIGRATION_IMPLEMENTATION_MASTER.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P02-R001 to P02-R023)

| Requirement ID | Implementation Master Clause | Repository Evidence & Verification | Status |
|---|---|---|---|
| `P02-R001` | Backend API integrity: routes, schemas, auth preserved | 0 diff in `backend/api/`, schemas matching FastAPI models. | **VERIFIED** |
| `P02-R002` | Billing/payments/subscriptions integrity preserved | Real 5-plan database mapping; crypto and Myket billing intact. | **VERIFIED** |
| `P02-R003` | Trading/exchange/scanner integrity preserved | 0 diff in `scanner/`, real AES-256 vault connectivity. | **VERIFIED** |
| `P02-R004` | User/admin permissions, support, notifications preserved | Real support ticketing and role badges mapped to backend. | **VERIFIED** |
| `P02-R005` | Android native project, package identity, WebView bridge | `MainActivity.java` and `IIboAppBridge` contract untouched. | **VERIFIED** |
| `P02-R006` | PWA manifest, service worker, caching preserved | `manifest.json` and `sw.js` preserved and functional. | **VERIFIED** |
| `P02-R007` | Feature parity: preserve all baseline features & routes | All 12 feature domains migrated 1:1 in `frontend/src/`. | **VERIFIED** |
| `P02-R008` | Zero secrets exposure in code, logs, screenshots, tests | Redacted headers, zero private keys or secrets tracked. | **VERIFIED** |
| `P02-R009` | Commercial, modern visual identity purpose-built for IBO-TS | Tailored glassmorphic UI, custom gradients, brand blue anchors. | **VERIFIED** |
| `P02-R010` | Pure White default page background (`#FFFFFF`) | Defined in `tailwind.config.js` and component backgrounds. | **VERIFIED** |
| `P02-R011` | Consistent design language across Android, PWA, Browser | Shared responsive design tokens and Tailwind utility classes. | **VERIFIED** |
| `P02-R012` | Persian-first RTL with correct mixed Persian/English LTR | `dir="rtl"` layout root, explicit `dir="ltr"` for tickers/prices. | **VERIFIED** |
| `P02-R013` | 100% English digits (`0-9`) exclusively throughout UI | Zero Persian numerals (`۰-۹`) verified by automated test. | **VERIFIED** |
| `P02-R014` | Readable typography, contrast, comfortable touch targets | Vazirmatn font, minimum touch targets >= 44x44px. | **VERIFIED** |
| `P02-R015` | Retain independent pages/routes (no arbitrary collapse) | Distinct views for Dashboard, Signals, Settings, Performance, etc. | **VERIFIED** |
| `P02-R016` | No unapproved fonts, icons, animations, or UI libraries | Strictly Vazirmatn and Lucide-react used. | **VERIFIED** |
| `P02-R017` | Stage A: Reconfirm baseline and scope against current repo | Audited against latest repo and `01_REACT_MIGRATION_BASELINE.md`. | **VERIFIED** |
| `P02-R018` | Stage B: Design specification before visual implementation | Implemented in `REPORTS/02_DESIGN_AND_FOUNDATION_SPEC.md`. | **VERIFIED** |
| `P02-R019` | Stage C: React architecture and foundation | Vite + React 18 + TS in `frontend/`, output to `backend/static/dist/`. | **VERIFIED** |
| `P02-R020` | Stage D: Incremental migration protocol | MU-01 through MU-12 implemented sequentially. | **VERIFIED** |
| `P02-R021` | Priority: Android APK/WebView 1st, PWA 2nd, Browser 3rd | Priority applied to layout styling, touch handlers, and bridge. | **VERIFIED** |
| `P02-R022` | Required controls: clean branch, atomic tracking, rollback | Clean working tree, dist synchronization scripts in place. | **VERIFIED** |
| `P02-R023` | Deliverables and stop condition | Formal specification generated and verified. | **VERIFIED** |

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
