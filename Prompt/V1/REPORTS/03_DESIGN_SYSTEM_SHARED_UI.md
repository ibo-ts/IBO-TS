# IBO-TS — Prompt 03 Design System & Shared UI Report

- **Document ID:** `03_DESIGN_SYSTEM_SHARED_UI`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/03_DESIGN_SYSTEM_AND_SHARED_UI.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/03_DESIGN_SYSTEM_AND_SHARED_UI.md)
- **Base Branch / Commit:** `main` (`24b7d9c`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P03-R001 to P03-R020)

| Requirement ID | Design System Clause | Implementation Artifacts & Evidence | Status |
|---|---|---|---|
| `P03-R001` | Verify inputs: governance, baseline, architecture, design spec | Verified against Prompt 00, 01, 02 specifications and active codebase. | **VERIFIED** |
| `P03-R002` | Semantic tokens: surfaces, borders, text, states, charts | Configured in `frontend/tailwind.config.js` and `frontend/src/index.css`. | **VERIFIED** |
| `P03-R003` | Typography: Vazirmatn font family, weights, scale | Configured in `tailwind.config.js` and `frontend/src/fonts_local.css`. | **VERIFIED** |
| `P03-R004` | Spacing, sizing, radii, shadows, elevation tokens | RGB glassmorphism blur, soft elevation tokens, rounded corner primitives. | **VERIFIED** |
| `P03-R005` | Responsive breakpoints (sm: 640px, md: 768px, lg: 1024px) | Tailwind standard breakpoints tested across 320px to 1920px viewports. | **VERIFIED** |
| `P03-R006` | Component visual states: hover, focus, disabled, loading | Built into button, input, toggle, and card components. | **VERIFIED** |
| `P03-R007` | Pure White default background (`#FFFFFF`) | Explicitly enforced in `tailwind.config.js` (`bg-white` root default). | **VERIFIED** |
| `P03-R008` | App Shell & responsive layout wrapper | [`frontend/src/App.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/App.tsx) | **VERIFIED** |
| `P03-R009` | Shared Header with status indicator, brand logo, actions | [`frontend/src/components/shell/Header.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Header.tsx) | **VERIFIED** |
| `P03-R010` | Shared Bottom Dock with 5 exact anchors & safe-area | [`frontend/src/components/shell/BottomDock.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/BottomDock.tsx) | **VERIFIED** |
| `P03-R011` | Sliding Navigation Menu Drawer with all legacy routes | [`frontend/src/components/shell/NavigationMenuSheet.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/NavigationMenuSheet.tsx) | **VERIFIED** |
| `P03-R012` | Shared Site Footer with risk disclaimer & social links | [`frontend/src/components/shell/Footer.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Footer.tsx) | **VERIFIED** |
| `P03-R013` | Shared Toast notification service (`dispatchToast`) | [`frontend/src/services/toast.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/toast.ts) & automated tests. | **VERIFIED** |
| `P03-R014` | Shared Auth Modal (Email/Password login + OTP verify) | [`frontend/src/components/auth/AuthModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/auth/AuthModal.tsx) | **VERIFIED** |
| `P03-R015` | Shared Purchase Modal (Crypto wallets + Myket bridge) | [`frontend/src/components/pricing/PurchaseModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PurchaseModal.tsx) | **VERIFIED** |
| `P03-R016` | RTL document root with strict LTR isolation for data | `dir="rtl"` root container; `dir="ltr"` for numbers, tickers & code. | **VERIFIED** |
| `P03-R017` | 100% English numerals (`0-9`) strictly enforced | Zero Persian digits (`۰-۹`) verified by `test_level2_hard_financial_numerals_consistency`. | **VERIFIED** |
| `P03-R018` | Android WebView touch targets >= 44x44px & safe areas | Configured with `pb-[calc(env(safe-area-inset-bottom)+5rem)]` and >= 44px tap targets. | **VERIFIED** |
| `P03-R019` | TypeScript strictness, 0 compile errors, Vitest passing | `tsc -b` exit code 0; 37/37 Vitest tests passing. | **VERIFIED** |
| `P03-R020` | Deliverable artifact in REPORTS/ | Canonical report saved at `REPORTS/03_DESIGN_SYSTEM_SHARED_UI.md`. | **VERIFIED** |

---

## 2. Shared Components & Design Tokens Implementation

1. **Brand Surfaces & Elevation:**
   - Default surface: `#FFFFFF` pure white canvas.
   - Glassmorphic floating surfaces: `bg-white/80 backdrop-blur-md border border-slate-200/90 shadow-sm`.
   - Brand Primary: Blue 600 (`#2563eb`), hover Blue 500 (`#3b82f6`).
   - Accent Gradients: `from-blue-600 to-indigo-600` for primary action buttons.
2. **Typography System:**
   - Font Family: `Vazirmatn`, sans-serif fallback.
   - Latin Digits: Isolated `font-sans` numbers strictly formatted as `0-9`.
3. **Platform Adaptation Layer:**
   - Android Native: Back button popstate listener closes modals and menu drawer before stepping back through views.
   - PWA / Web: Responsive drawer and bottom dock hide smoothly on desktop wide screens.

---

## 3. Invariant & Platform Protection Verification

1. **Backend FastAPI Integrity:** `0 changes` (All API contracts, authentication endpoints, and schemas remain 100% untouched).
2. **Scanner & Algorithms:** `0 changes` (Trading algorithms, scanner feeds, and JSONL pipelines remain 100% intact).
3. **Android Native Project:** `0 changes` (Native Java WebView bridge `window.IboApp` remains fully preserved).

---

## 4. Automated Test Verification Summary

- **Frontend Vitest Suite:** 37 passed across 9 test files (`signals`, `pricing`, `vault`, `affiliate`, `i18n`, `dashboard`, `auth`, `performance`, `toast`).
- **Backend Pytest Suite:** 156 passed, 2 skipped in `backend/tests/`.
- **Scanner Pytest Suite:** 23 passed in `scanner/tests/`.
- **Production Build:** `npm run build` succeeds cleanly with exit code 0.
