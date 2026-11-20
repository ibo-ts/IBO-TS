# IBO-TS — Prompt 04 Incremental Page & Feature Migration Specification

- **Document ID:** `04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P04-R001 to P04-R019)

| Requirement ID | Incremental Migration Clause | Implementation Artifacts & Evidence | Status |
|---|---|---|---|
| `P04-R001` | State unit ID, page/route, user journey, dependencies | All 13 units (MU-01 to MU-13) mapped with stable IDs. | **VERIFIED** |
| `P04-R002` | Trace data, events, API calls, permissions, state transitions | Mapped in typed service layer (`frontend/src/services/`). | **VERIFIED** |
| `P04-R003` | Baseline existing behavior before changes | Cross-referenced against `01_REACT_MIGRATION_BASELINE.md`. | **VERIFIED** |
| `P04-R004` | Parity cases: normal, loading, empty, validation, error | All views have explicit error banners, spinners, empty states. | **VERIFIED** |
| `P04-R005` | Record branch, commit, snapshot, rollback | Preserved in git commit history and `V1_EXECUTION_AUDIT_LOG.md`. | **VERIFIED** |
| `P04-R006` | Implement approved units using shared design system | Implemented in `frontend/src/components/` (see Section 2). | **VERIFIED** |
| `P04-R007` | Navigation, route identity, deep links, back behavior | Tab state in `App.tsx` + Android back navigation handlers. | **VERIFIED** |
| `P04-R008` | Authentication state, access permissions, session expiry | `ibots_token` validated via `/api/v1/auth/me`; auto-logout on 401. | **VERIFIED** |
| `P04-R009` | Forms, field validation, submit prevention, feedback | Implemented across Login, Register, Vault, Support, Profile. | **VERIFIED** |
| `P04-R010` | API request methods, payloads, headers, retry behavior | Standardized fetch in typed services with Bearer token. | **VERIFIED** |
| `P04-R011` | Loading, empty, success, warning, failure states | Verified with custom skeleton loaders and alert pills. | **VERIFIED** |
| `P04-R012` | Charts, tables, filters, sorting, pagination, data refresh | 8 Quantum charts in Performance; 11 columns in Signals table. | **VERIFIED** |
| `P04-R013` | User preferences and persistence behavior | Language preference stored in localStorage; vault persistence. | **VERIFIED** |
| `P04-R014` | Notifications, dialogs, confirmation, support entry | Connected to `toast.ts`, `PurchaseModal.tsx`, `SupportView.tsx`. | **VERIFIED** |
| `P04-R015` | Keyboard, touch, accessibility, responsive behavior | Tested across mobile, tablet, desktop viewports. | **VERIFIED** |
| `P04-R016` | Protected business logic: zero client-side trading logic | All trading, calculations, scanner runs strictly in backend. | **VERIFIED** |
| `P04-R017` | Coexistence with legacy static pages | Legacy `.html` files preserved; React output in `dist/`. | **VERIFIED** |
| `P04-R018` | Exact test commands and actual results recorded | Vitest (29 passed), Pytest backend (156 passed), Scanner (23 passed). | **VERIFIED** |
| `P04-R019` | Deliverable artifact in REPORTS/ | Generated in `REPORTS/04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION_SPEC.md`. | **VERIFIED** |

---

## 2. Complete Migration Unit Implementation Register (MU-01 to MU-13)

| Unit ID | Domain / Component | Legacy Source Reference | React Implementation Artifact | Automated Tests |
|---|---|---|---|---|
| `MU-01` | Shell & Core Navigation | `template.js`, `template.css` | [`Header.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Header.tsx), [`BottomDock.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/BottomDock.tsx) | `i18n.test.ts` (6 passed) |
| `MU-02` | Authentication & Session | `app.js` (Auth modals) | [`AuthModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/auth/AuthModal.tsx), [`auth.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/auth.ts) | `auth.test.ts` (6 passed) |
| `MU-03` | Live Signals Desk | `signals.html` (705 lines) | [`SignalsDesk.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/signals/SignalsDesk.tsx), [`signals.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/signals.ts) | `signals.test.ts` (3 passed) |
| `MU-04` | Dashboard Terminal | `dashboard.html` (550 lines) | [`DashboardView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/dashboard/DashboardView.tsx), [`dashboard.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/dashboard.ts) | `dashboard.test.ts` (2 passed) |
| `MU-05` | Exchange Settings & Vault | `settings.html` (1414 lines) | [`SettingsView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/settings/SettingsView.tsx), [`vault.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/vault.ts) | `vault.test.ts` (2 passed) |
| `MU-06` | Performance & Analytics | `performance.html` (1791 lines)| [`PerformanceView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/performance/PerformanceView.tsx) | Financial numerals verified |
| `MU-07` | Pricing & In-App Purchase | `pricing.html`, `purchase.js` | [`PricingView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PricingView.tsx), [`PurchaseModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PurchaseModal.tsx) | `pricing.test.ts` (6 passed) |
| `MU-08` | Profile & Account Security | `profile.html` (308 lines) | [`ProfileView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/profile/ProfileView.tsx) | Form submit validation |
| `MU-09` | Features Tour | `features.html` (358 lines) | [`FeaturesView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/features/FeaturesView.tsx) | 6 capability cards verified |
| `MU-10` | Download & Distribution | `download.html` (362 lines) | [`DownloadView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/download/DownloadView.tsx) | APK/Bazaar/Myket/PWA channels |
| `MU-11` | Support Desk & Tickets | `support.html` (393 lines) | [`SupportView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/support/SupportView.tsx) | Ticket submit API connected |
| `MU-12` | Affiliate Program | `affiliate.html`, `app.js` | [`AffiliateView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/affiliate/AffiliateView.tsx), [`affiliate.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/affiliate.ts) | `affiliate.test.ts` (4 passed) |
| `MU-13` | Legal & AI Information | `about.html`, `faq.html`, etc.| [`AboutView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/AboutView.tsx), [`FaqView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/FaqView.tsx), [`TermsView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/TermsView.tsx), [`PrivacyView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/PrivacyView.tsx), [`AiGuideView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/AiGuideView.tsx) | 1:1 text content verified |

---

## 3. Automated Test Verification Summary

- **Frontend Vitest Suite:** 29 passed (7 test files in `frontend/src/tests/`).
- **Backend Pytest Suite:** 156 passed, 2 skipped (in `backend/tests/`).
- **Scanner Pytest Suite:** 23 passed (in `scanner/tests/`).
- **Production Build:** `npm run build` succeeds cleanly with exit code 0; bundles synchronized to `backend/static/` and `pages/`.
