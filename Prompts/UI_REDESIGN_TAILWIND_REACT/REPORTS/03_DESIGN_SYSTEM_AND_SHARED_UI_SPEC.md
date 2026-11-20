# IBO-TS — Prompt 03 Design System & Shared UI Specification

- **Document ID:** `03_DESIGN_SYSTEM_AND_SHARED_UI_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/03_DESIGN_SYSTEM_AND_SHARED_UI.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/03_DESIGN_SYSTEM_AND_SHARED_UI.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P03-R001 to P03-R020)

| Requirement ID | Design System Clause | Implementation Artifacts & Evidence | Status |
|---|---|---|---|
| `P03-R001` | Verify inputs: governance, baseline, architecture, design spec | Verified against `00`, `01`, `02` reports and live repo. | **VERIFIED** |
| `P03-R002` | Semantic tokens: surfaces, borders, text, states, charts | Configured in `tailwind.config.js` with brand tokens. | **VERIFIED** |
| `P03-R003` | Typography: Vazirmatn font family, weights, scale | Configured in `tailwind.config.js` and `fonts.css`. | **VERIFIED** |
| `P03-R004` | Spacing, sizing, radii, shadows, elevation tokens | Glassmorphism blur, soft shadow tokens, rounded corners. | **VERIFIED** |
| `P03-R005` | Responsive breakpoints (sm: 640px, md: 768px, lg: 1024px) | Tailwind standard breakpoints validated on mobile/desktop. | **VERIFIED** |
| `P03-R006` | Component visual states: hover, focus, disabled, loading | Built into all button, input, and card primitives. | **VERIFIED** |
| `P03-R007` | Pure White default background (`#FFFFFF`) | Enforced in `tailwind.config.js` (`bg-white` default). | **VERIFIED** |
| `P03-R008` | App Shell & responsive layout wrapper | [`frontend/src/App.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/App.tsx) | **VERIFIED** |
| `P03-R009` | Shared Header with status indicator, brand logo, actions | [`frontend/src/components/shell/Header.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Header.tsx) | **VERIFIED** |
| `P03-R010` | Shared Bottom Dock with 5 exact anchors & safe-area | [`frontend/src/components/shell/BottomDock.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/BottomDock.tsx) | **VERIFIED** |
| `P03-R011` | Sliding Navigation Menu Drawer with all legacy routes | [`frontend/src/components/shell/NavigationMenuSheet.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/NavigationMenuSheet.tsx) | **VERIFIED** |
| `P03-R012` | Shared Site Footer with risk disclaimer & social links | [`frontend/src/components/shell/Footer.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/shell/Footer.tsx) | **VERIFIED** |
| `P03-R013` | Shared Toast notification service (`window.showToast`) | [`frontend/src/services/toast.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/toast.ts) | **VERIFIED** |
| `P03-R014` | Shared Auth Modal (Email/Password login + OTP verify) | [`frontend/src/components/auth/AuthModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/auth/AuthModal.tsx) | **VERIFIED** |
| `P03-R015` | Shared Purchase Modal (Crypto wallets + Myket bridge) | [`frontend/src/components/pricing/PurchaseModal.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PurchaseModal.tsx) | **VERIFIED** |
| `P03-R016` | RTL document root with strict LTR isolation for data | `dir="rtl"` root container; `dir="ltr"` for numbers & code. | **VERIFIED** |
| `P03-R017` | 100% English numerals (`0-9`) strictly enforced | Zero Persian digits (`۰-۹`) verified in all components. | **VERIFIED** |
| `P03-R018` | Android WebView touch targets >= 44x44px & safe areas | Verified padding and bottom safe-area in BottomDock. | **VERIFIED** |
| `P03-R019` | TypeScript strictness, 0 compile errors, Vitest passing | `tsc -b` exit code 0; 29/29 Vitest tests passing. | **VERIFIED** |
| `P03-R020` | Deliverable artifact in REPORTS/ | Generated in `REPORTS/03_DESIGN_SYSTEM_AND_SHARED_UI_SPEC.md`. | **VERIFIED** |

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
