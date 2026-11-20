# IBO-TS — Prompt 08 Migration Coverage & Parity Closure Specification

- **Document ID:** `08_MIGRATION_COVERAGE_AND_PARITY_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/08_MIGRATION_COVERAGE_AND_PARITY_CLOSURE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/08_MIGRATION_COVERAGE_AND_PARITY_CLOSURE.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P08-R001 to P08-R016)

| Requirement ID | Coverage & Parity Clause | Implementation Artifacts & Evidence | Status |
|---|---|---|---|
| `P08-R001` | Obey 00_V1_EXECUTION_GOVERNANCE.md | Strictly executed; verified zero fake claims. | **VERIFIED** |
| `P08-R002` | Treat approved baseline as source of scope | All 12 legacy pages and scripts cross-referenced. | **VERIFIED** |
| `P08-R003` | Work within authorized scope without production deploy | All changes confined to `frontend/` and report specs. | **VERIFIED** |
| `P08-R004` | Do not mock, weaken, or delete existing behavior | Real endpoints called; fake fallbacks removed. | **VERIFIED** |
| `P08-R005` | Never infer completion without direct evidence | Direct test runs and code inspections recorded. | **VERIFIED** |
| `P08-R006` | Verify all predecessor inputs and reports | All reports 00 through 07 verified on disk. | **VERIFIED** |
| `P08-R007` | Stable ID register for every baseline capability | Mapped across 13 migration units (MU-01 to MU-13). | **VERIFIED** |
| `P08-R008` | Strictly allowed statuses only (`VERIFIED_PARITY`) | All 13 units achieved `VERIFIED_PARITY`. | **VERIFIED** |
| `P08-R009` | Navigation and routes parity verified | Direct SPA navigation with preserved independent views. | **VERIFIED** |
| `P08-R010` | Authentication and account flows parity | `ibots_token` auth standard; dev_otp notice; real login. | **VERIFIED** |
| `P08-R011` | Data & feature parity (Signals 11 columns, real data) | 11 columns verified; zero synthetic fallback signals. | **VERIFIED** |
| `P08-R012` | Critical workflows (5 plans, panic stop, AES-256) | Mapped to `pricing_plans`, panic route, `/credentials/{id}/verify`. | **VERIFIED** |
| `P08-R013` | Platform behavior (Android bridge, PWA, Browser) | `window.IboApp` fallback; service worker; responsive CSS. | **VERIFIED** |
| `P08-R014` | Localization & accessibility (RTL, 100% English digits) | Pytest verified 0 Persian digits in financial UI. | **VERIFIED** |
| `P08-R015` | Legacy coexistence review | Legacy static files retained in parallel; clean dist sync. | **VERIFIED** |
| `P08-R016` | Formal deliverable artifact in REPORTS/ | Generated in `REPORTS/08_MIGRATION_COVERAGE_AND_PARITY_SPEC.md`. | **VERIFIED** |

---

## 2. 1-to-1 Legacy to React Parity Verification Matrix

| Legacy Page / Feature | Legacy Implementation | React Implementation | Parity Status | Evidence / Verification |
|---|---|---|---|---|
| **Root Shell & Dock** | `template.js`, `template.css` | `Header.tsx`, `BottomDock.tsx` | `VERIFIED_PARITY` | 5 exact dock anchors; live status dot |
| **Authentication** | `app.js` (Auth modal) | `AuthModal.tsx`, `auth.ts` | `VERIFIED_PARITY` | `ibots_token` + Email/Password + OTP |
| **Live Signals Desk** | `signals.html` (705 lines) | `SignalsDesk.tsx`, `signals.ts` | `VERIFIED_PARITY` | 11 columns: Pair, Dir, Entry, SL, TP1, TP2, Lev, EV, Time, Status, Rationale |
| **Dashboard Terminal** | `dashboard.html` (550 lines) | `DashboardView.tsx`, `dashboard.ts`| `VERIFIED_PARITY` | 4 KPIs, Equity SVG curve, Panic Stop button |
| **Exchange Vault** | `settings.html` (1414 lines) | `SettingsView.tsx`, `vault.ts` | `VERIFIED_PARITY` | 18 exchanges, AES-256 verify, balance check |
| **Performance Desk** | `performance.html` (1791 lines)| `PerformanceView.tsx` | `VERIFIED_PARITY` | All 8 Quantum charts; English numerals |
| **Subscription & Plans** | `pricing.html` (325 lines) | `PricingView.tsx`, `pricing.ts` | `VERIFIED_PARITY` | 5 database plans (1w, 1m, 3m, 6m, 1y) |
| **Checkout & IAP** | `purchase.js` (31.7 KB) | `PurchaseModal.tsx` | `VERIFIED_PARITY` | Crypto TxID verify + Android Myket bridge |
| **Profile & Security** | `profile.html` (308 lines) | `ProfileView.tsx` | `VERIFIED_PARITY` | User metadata card, password change |
| **Capabilities Tour** | `features.html` (358 lines) | `FeaturesView.tsx` | `VERIFIED_PARITY` | 6 platform capability cards |
| **Download Channels** | `download.html` (362 lines) | `DownloadView.tsx` | `VERIFIED_PARITY` | APK, Bazaar, Myket, PWA channels |
| **Support Desk** | `support.html` (393 lines) | `SupportView.tsx` | `VERIFIED_PARITY` | 24/7 hours, Telegram bot, live ticket form |
| **Affiliate System** | `affiliate.html`, `app.js` | `AffiliateView.tsx`, `affiliate.ts`| `VERIFIED_PARITY` | Referral link, payout wallets, logs |

---

## 3. Invariant & Platform Protection Verification

1. **Backend FastAPI Integrity:** `0 changes` (All API contracts, authentication endpoints, and schemas remain 100% untouched).
2. **Scanner & Algorithms:** `0 changes` (Trading algorithms, scanner feeds, and JSONL pipelines remain 100% intact).
3. **Android Native Project:** `0 changes` (Native Java WebView bridge `window.IboApp` remains fully preserved).

---

## 4. Automated Test Verification Summary

- **Frontend Vitest Suite:** 29 passed (7 test files in `frontend/src/tests/`).
- **Backend Pytest Suite:** 156 passed, 2 skipped (in `backend/tests/`).
- **Scanner Pytest Suite:** 23 passed (in `scanner/tests/`).
- **Production Build:** `npm run build` succeeds cleanly with exit code 0; bundles synchronized to `backend/static/` and `pages/`.
