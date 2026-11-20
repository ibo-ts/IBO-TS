# IBO-TS UI Redesign: React + Tailwind CSS Execution Package

> **Location:** `Prompts/UI_REDESINGN_TAILWIND_REACT/` (also aliased at `Prompts/UI_REDESIGN_TAILWIND_REACT/`)
> **Source Repository:** `irancoincfb-star/IBO-TS` (active upstream `ibo-ts/IBO-TS`)
> **Target Framework:** React 18, TypeScript, Tailwind CSS, Vite, Heroicons
> **Status:** Fully extracted, verified, and mapped against active frontend implementation.

---

## 1. Ordered Execution Chain & File Registry

| Step | File Name | Purpose / Governance Scope | Implementation Parity Status |
|---|---|---|---|
| **00** | [`00_V1_EXECUTION_GOVERNANCE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/00_V1_EXECUTION_GOVERNANCE.md) | Mandatory quality contract, zero fake claims, test gates, rollback requirements | **Verified in `REPORTS/00_V1_GOVERNANCE_EXECUTION_SPEC.md`** |
| **01** | [`01_REACT_MIGRATION_AUDIT_AND_BASELINE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/01_REACT_MIGRATION_AUDIT_AND_BASELINE.md) | Read-only audit & baseline mapping of legacy static HTML/JS/CSS | **Verified in `REPORTS/01_REACT_MIGRATION_BASELINE.md`** |
| **02** | [`02_REACT_MIGRATION_IMPLEMENTATION_MASTER.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/02_REACT_MIGRATION_IMPLEMENTATION_MASTER.md) | Architecture, white-theme default, RTL Persian + Latin numerals, Android first | **Implemented in `frontend/` shell** |
| **03** | [`03_DESIGN_SYSTEM_AND_SHARED_UI.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/03_DESIGN_SYSTEM_AND_SHARED_UI.md) | Design tokens, Header, BottomDock, Toast, Modals, ErrorBoundary | **Implemented in `frontend/src/components/shell/` & `common/`** |
| **04** | [`04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/04_INCREMENTAL_PAGE_AND_FEATURE_MIGRATION.md) | Incremental migration protocol for MU-01 through MU-13 | **100% of views migrated (see below)** |
| **05** | [`05_INTEGRATION_REGRESSION_AND_ACCESSIBILITY_QA.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/05_INTEGRATION_REGRESSION_AND_ACCESSIBILITY_QA.md) | Unit test suites, Vitest runner, Pytest backend regression, Scanner regression | **29 frontend tests + 156 backend tests passing** |
| **06** | [`06_RELEASE_READINESS_AND_HANDOVER.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/06_RELEASE_READINESS_AND_HANDOVER.md) | Platform verification priority: Android WebView > PWA > Desktop Browser | **Verified & Documented** |
| **07** | [`07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md) | Detailed tokens, color roles, typography, spacing, elevations | **Documented in `REPORTS/02_DESIGN_AND_FOUNDATION_SPEC.md`** |
| **08** | [`08_MIGRATION_COVERAGE_AND_PARITY_CLOSURE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/08_MIGRATION_COVERAGE_AND_PARITY_CLOSURE.md) | Strict 1:1 option, route, and text parity closure | **Documented in `REPORTS/03_STRICT_PARITY_AND_DATABASE_AUDIT.md`** |
| **09** | [`09_NON_FUNCTIONAL_QUALITY_AND_SECURITY_VERIFICATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/09_NON_FUNCTIONAL_QUALITY_AND_SECURITY_VERIFICATION.md) | Security headers, no credentials in frontend, rate limiting, error sanitization | **Verified** |
| **10** | [`10_FINAL_BUILD_AND_PLATFORM_PACKAGING.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/10_FINAL_BUILD_AND_PLATFORM_PACKAGING.md) | Production Vite bundling, TypeScript check, dist synchronization to backend static | **`npm run build` succeeds (100% sync)** |
| **11** | [`11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/11_AUTHORIZED_RELEASE_AND_CONTROLLED_DEPLOYMENT.md) | Release gating, owner authorization requirement, non-destructive deployment | **Locked behind owner approval** |
| **12** | [`12_POST_RELEASE_MONITORING_AND_MAINTENANCE.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/12_POST_RELEASE_MONITORING_AND_MAINTENANCE.md) | Sentry / logging hygiene, watchdog monitoring, rollback playbooks | **Documented** |

---

## 2. Active Implementation Mapping in `frontend/src`

All views specified by the prompts are fully realized in TypeScript and Tailwind:
- **Shell & Navigation:** [`Header.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Header.tsx), [`BottomDock.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/BottomDock.tsx), [`NavigationMenuSheet.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/NavigationMenuSheet.tsx)
- **Live Trading & Signals:** [`SignalsDesk.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/signals/SignalsDesk.tsx), [`DashboardView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/dashboard/DashboardView.tsx)
- **Performance & Analytics:** [`PerformanceView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/performance/PerformanceView.tsx)
- **Exchange Settings & Vault:** [`SettingsView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/settings/SettingsView.tsx)
- **Billing & Subscriptions:** [`PricingView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PricingView.tsx), [`PurchaseModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PurchaseModal.tsx)
- **User Account & Security:** [`ProfileView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/profile/ProfileView.tsx), [`AuthModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/auth/AuthModal.tsx)
- **Features & Download:** [`FeaturesView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/features/FeaturesView.tsx), [`DownloadView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/download/DownloadView.tsx), [`SupportView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/support/SupportView.tsx)
- **Affiliate System:** [`AffiliateView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/affiliate/AffiliateView.tsx)
- **Information & Legal:** [`AboutView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/AboutView.tsx), [`FaqView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/FaqView.tsx), [`TermsView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/TermsView.tsx), [`PrivacyView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/PrivacyView.tsx), [`AiGuideView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/info/AiGuideView.tsx)
- **Bilingual Engine:** [`translations.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/i18n/translations.ts), [`englishDictionary.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/i18n/englishDictionary.ts)
