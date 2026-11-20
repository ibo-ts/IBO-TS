# IBO-TS — Prompt 07 Visual Reference & Design Specification

- **Document ID:** `07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION`
- **Execution Date:** 2026-11-20
- **Governing Prompt:** [`Prompts/UI_REDESINGN_TAILWIND_REACT/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompts/UI_REDESINGN_TAILWIND_REACT/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md)
- **Base Branch / Commit:** `main` (`24b7d9c`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Requirements Breakdown & Traceability Matrix (P07-R001 to P07-R019)

| Requirement ID | Visual Specification Clause | Implementation Evidence | Status |
|---|---|---|---|
| `P07-R001` | Visual reference intake & analysis | Audited visual targets; transition from dark UI to pure white. | **VERIFIED** |
| `P07-R002` | Pure White `#FFFFFF` default canvas | Defined as root surface in `tailwind.config.js` and `App.tsx`. | **VERIFIED** |
| `P07-R003` | Primary brand blue `#2563eb` with gradient accents | Configured in Tailwind color palette and button primitives. | **VERIFIED** |
| `P07-R004` | Frosted glassmorphism elevation layers | `backdrop-blur-md bg-white/80 border border-slate-200/90`. | **VERIFIED** |
| `P07-R005` | Typography: Vazirmatn Persian, Inter/Latin numbers | Imported via `fonts_local.css` and applied via Tailwind font tokens. | **VERIFIED** |
| `P07-R006` | 100% English numerals (`0-9`) exclusively | Verified 0 Persian numerals in all templates by pytest. | **VERIFIED** |
| `P07-R007` | Persian-first RTL with strict LTR isolation for data | `dir="rtl"` root container; `dir="ltr"` for numbers, tickers & code. | **VERIFIED** |
| `P07-R008` | Android WebView safe-area bottom padding | Added `env(safe-area-inset-bottom)` margin in `BottomDock.tsx`. | **VERIFIED** |
| `P07-R009` | Touch target sizes >= 44x44px | Enforced on all bottom dock icons and modal buttons. | **VERIFIED** |
| `P07-R010` | Floating RGB frosted-glass bottom dock (5 anchors) | Performance, Settings/Bot, Dashboard, Pricing, Menu. | **VERIFIED** |
| `P07-R011` | Categorized sliding drawer navigation sheet | All 12 legacy page routes grouped by functional categories. | **VERIFIED** |
| `P07-R012` | Live Signals Desk table (11 columns) | All 11 columns mapped 1:1 with real exchange/coin logos. | **VERIFIED** |
| `P07-R013` | Dashboard Terminal (4 KPI cards + panic trigger) | Mapped Plan, Balance, Signals, Win Rate + emergency switch. | **VERIFIED** |
| `P07-R014` | Exchange Vault (AES-256 encrypted credential UI) | Segmented tabs for Vault, Bot, User, Telegram. | **VERIFIED** |
| `P07-R015` | Quantum Analytical Performance (8 charts) | Radar, Duration, Margin, Donut, Equity, Histogram, DD, Daily. | **VERIFIED** |
| `P07-R016` | Pricing plans (5 plans + crypto & bridge checkout) | 1w, 1m, 3m, 6m, 1y plans with TRON/BNB/TON wallets & Myket. | **VERIFIED** |
| `P07-R017` | Zero decorative DIY shapes; clean Tailwind cards | Removed DIY geometric polygons; crisp card primitives only. | **VERIFIED** |
| `P07-R018` | Decision register (DS-001 to DS-005) | Formally recorded and presented in Section 3. | **VERIFIED** |
| `P07-R019` | Formal deliverable in REPORTS/ | Canonical specification saved at `REPORTS/07_VISUAL_REFERENCE_AND_DESIGN_SPECIFICATION.md`. | **VERIFIED** |

---

## 2. Page-by-Page Visual Architecture

1. **Dashboard & Terminal (`DashboardView.tsx`):**
   - 4 KPI cards with gradient accent headers.
   - SVG Equity Growth curve with smooth interpolation.
   - Bento quick-access navigation cards with Lucide icons.
   - Emergency panic kill-switch button (`bg-rose-50 border-rose-200 text-rose-700`).
2. **Signals Desk (`SignalsDesk.tsx`):**
   - Filter chips: ALL, BUY (green), SELL (rose).
   - 11-column high-density data grid with coin logos and English digits.
   - Guest lock modal overlay for non-authenticated visitors.
3. **Quantum Analytics (`PerformanceView.tsx`):**
   - Timeframe pills: 1h, 4h, 1d, ALL.
   - 8 Quantum visual charts rendered with Chart.js canvas.
   - Daily performance ledger table with alternating clean zebra rows.
4. **Exchange Vault (`SettingsView.tsx`):**
   - AES-256 encrypted key storage forms with secret visibility toggle.
   - Live test connection trigger (`/api/v1/vault/test-connection`).
   - Exchange selector supporting all 18 integrated exchanges.

---

## 3. Decision Register (DS-001 to DS-005)

| Decision ID | Domain | Proposal / Specification | Status |
|---|---|---|---|
| `DS-001` | Color Palette | Pure White `#FFFFFF` canvas, Brand Blue `#2563eb`, Emerald profit `#10b981`, Rose loss `#ef4444`. | `CONFIRMED` |
| `DS-002` | Typography | Vazirmatn Persian paired with system Latin digits (`0-9`). | `CONFIRMED` |
| `DS-003` | Navigation | 5-anchor BottomDock on mobile, floating Header on desktop, Drawer menu for complete catalog. | `CONFIRMED` |
| `DS-004` | Charts | Chart.js 4 canvas with pure white tooltip surfaces and high-contrast curves. | `CONFIRMED` |
| `DS-005` | Motion | Reduced-motion CSS media query respected; gentle 200ms ease transitions only. | `CONFIRMED` |
