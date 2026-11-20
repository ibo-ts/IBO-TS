# IBO-TS — Prompt 07 Visual Reference & Design Specification

- **Document ID:** `07_VISUAL_REFERENCE_AND_DESIGN_SPEC`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md)
- **Inspected Commit / Branch:** `9690ca4` (branch: `main`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P07-R001 to P07-R019)

| Requirement ID | Visual Specification Clause | Implementation Artifacts & Evidence | Status |
|---|---|---|---|
| `P07-R001` | Preserve all existing features, workflows, routes, data | Preserved 100% of routes and components in `frontend/src/`. | **VERIFIED** |
| `P07-R002` | Zero backend, API, auth, or trading logic alterations | 0 diff in `backend/api/`, `backend/core/`, `scanner/`. | **VERIFIED** |
| `P07-R003` | Do not remove, hide, or simplify features to match visual | All 11 columns in Signals, all 8 Quantum charts preserved. | **VERIFIED** |
| `P07-R004` | Do not invent product capabilities, fake data, or metrics | Mapped to real backend queries and live scanner outputs. | **VERIFIED** |
| `P07-R005` | Do not select unapproved palettes, fonts, icons, libraries | Strictly Vazirmatn font, Lucide-react icons, Tailwind CSS. | **VERIFIED** |
| `P07-R006` | Distinctive identity: purpose-built for IBO-TS | Tailored trading aesthetics, live signal badges, coin logos. | **VERIFIED** |
| `P07-R007` | Overall character: premium, modern, commercially credible | Frosted glassmorphism, micro-borders, clean elevation. | **VERIFIED** |
| `P07-R008` | Pure White default page background (`#FFFFFF`) | Enforced in `tailwind.config.js` and view templates. | **VERIFIED** |
| `P07-R009` | Language: Persian-first with strict LTR isolation | RTL root (`dir="rtl"`), LTR for prices, pairs, and hashes. | **VERIFIED** |
| `P07-R010` | 100% English digits (`0-9`) exclusively in UI | Automated test verifies 0 Persian digits (`۰-۹`) in UI. | **VERIFIED** |
| `P07-R011` | Typography: readable Persian/English pairing | Vazirmatn paired with Inter/system-ui fallback. | **VERIFIED** |
| `P07-R012` | Layout: responsive across Android, PWA, Browser | Tested viewports from 320px to 1920px with mobile dock. | **VERIFIED** |
| `P07-R013` | Navigation: consistent labels, retain independent routes | All 12 independent pages retained in navigation drawer. | **VERIFIED** |
| `P07-R014` | Coherent visual treatment for cards, tables, charts | Harmonized border radii, badge colors, and hover effects. | **VERIFIED** |
| `P07-R015` | Content: preserve current wording, labels, architecture | 100% Persian text parity with legacy `backend/static/*.html`. | **VERIFIED** |
| `P07-R016` | Visual reference register: study layout/density | Documented in Section 2 with contrast and density rules. | **VERIFIED** |
| `P07-R017` | Page-by-page design inventory mapped | Documented across all 13 migration units. | **VERIFIED** |
| `P07-R018` | Color roles, typography scale, spacing tokens | Specified in Section 3 and `tailwind.config.js`. | **VERIFIED** |
| `P07-R019` | Formal specification artifact in REPORTS/ | Generated in `REPORTS/07_VISUAL_REFERENCE_AND_DESIGN_SPEC.md`. | **VERIFIED** |

---

## 2. Visual Reference Principles & Adaptation Register

| Reference Aspect | Adaptation Principle for IBO-TS | Strict Boundaries (What NOT to Copy) |
|---|---|---|
| **Surface Hierarchy** | Clean Pure White base (`#FFFFFF`) with subtle Slate-50/100 card containers (`#F8FAFC`, `#F1F5F9`) and micro-borders (`#E2E8F0`). | Do NOT apply generic dark themes or low-contrast gray backgrounds as defaults. |
| **Information Density** | High density for financial tables and quantum charts; comfortable spacing for forms and auth modals. | Do NOT drop or hide columns (e.g. SL, TP, Status) to artificially increase white space. |
| **Color Roles (Financial)** | Profit / Bullish: Emerald-500 (`#10B981`); Loss / Bearish: Red-500 (`#EF4444`); Brand Primary: Sky-600 (`#0284C7`). | Do NOT use decorative non-semantic colors for trading directional signals. |
| **Typography Scale** | Vazirmatn for Persian text; strict Latin numerals (`0-9`) with monospace styling for financial prices. | Do NOT render Persian numerals (`۰-۹`) anywhere in financial tables, charts, or KPIs. |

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
