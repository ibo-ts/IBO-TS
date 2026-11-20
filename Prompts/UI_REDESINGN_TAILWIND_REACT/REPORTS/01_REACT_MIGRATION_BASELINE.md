# IBO-TS — Frontend React Migration Baseline & Audit Report

- **Document ID:** `01_REACT_MIGRATION_BASELINE`
- **Execution Date:** 2026-11-17
- **Inspected Revision:** `8e0125405cb96856ac9042f437815706534ded03` (branch: `prompt/v1-governance`)
- **Status:** `READY_FOR_OWNER_REVIEW`

---

## 1. Audit Scope & Verification Method

This audit is a strictly read-only inspection conforming to `00_V1_EXECUTION_GOVERNANCE.md` and `01_REACT_MIGRATION_AUDIT_AND_BASELINE.md`.
**No application source code, API routes, database schemas, or build configurations have been altered.**

### Repositories & Directories Inspected:
- Static Frontend: `backend/static/`
  - Markup & HTML entry points: `index.html`, `dashboard.html`, `signals.html`, `settings.html`, `performance.html`, `download.html`, `pricing.html`, `profile.html`, etc.
  - Core scripts: `backend/static/js/app.js`, `template.js`, `purchase.js`, `sw.js`
  - Style rules: `backend/static/css/style.css`, `template.css`, `figma_sds.css`, `fonts.css`, `ltr_multidomain.css`
  - Manifest & PWA: `backend/static/manifest.json`, `sw.js`
- Mobile Bridge: `android/app/src/main/java/com/ibots/trading/MainActivity.java`, `MyketBilling.java`
- Backend API Gateway: `backend/api/app.py`, `backend/api/routes/`

---

## 2. Verified Frontend Architecture & Inventory

### 2.1 Entry Points & Routing Mechanism
- **Architecture Type:** Multi-Page Static HTML Application behaving as a client-side SPA through dynamic HTML rewriting, shared templates, and unified script imports.
- **Root Entry Point:** `backend/static/index.html` (serves landing page, trading statistics summary, and dynamic modal overlays).
- **Primary Operational Pages:**
  - `dashboard.html` — Live trading terminal, signals overview, wallet & balance summary.
  - `signals.html` — Real-time signal filterable table, scanner feeds, win-rate breakdown.
  - `settings.html` — Exchange API key management (AES-256 encrypted storage via backend vault), notification preferences, risk settings.
  - `performance.html` — Trade history, ROI analytics, win/loss distribution, timeframe charts.
  - `profile.html` — Account security, user subscriptions, active devices, Telegram link.
  - `download.html` — Direct APK download, PWA installation trigger, Myket/Bazaar store links.
  - `pricing.html` — Subscription tiers (Free, Pro, VIP), billing gateway options (crypto, Rial via Zarinpal/Shaparak/Myket).
  - Static Policy & Support pages: `about.html`, `features.html`, `faq.html`, `support.html`, `privacy.html`, `terms.html`, `404.html`, `500.html`.

### 2.2 Script Modules & UI Components
- **`template.js` (50.9 KB):** Injects shared structural UI components:
  - Header with navigation items, status indicator, language/theme toggles.
  - Bottom Dock navigation (optimized for Android WebView & Mobile PWA).
  - Footer with legal links, social links, system version stamp.
  - Toast & notification dispatchers (`window.showToast()`).
- **`app.js` (122.7 KB):** Central client-side logic:
  - JWT token lifecycle management (`localStorage.getItem('token')`).
  - Auth modals (OTP login, register, password reset, Google OAuth bridge).
  - Signal polling and WebSocket/SSE listener for live scanner events.
  - Live exchange status ping and health monitoring.
- **`purchase.js` (31.7 KB):** Checkout flows:
  - Rial payment gateway integration.
  - Crypto payment handling (TRC-20, TON).
  - Android native bridge communication via `window.IboApp`.

### 2.3 Mobile & WebView Integration
- **Android Host:** `android/app/src/main/java/com/ibots/trading/MainActivity.java`
- **Bridge Interface:** Injected Javascript interface named `IboApp`:
  - `window.IboApp.initBilling(publicKey)`
  - `window.IboApp.purchase(sku)`
  - `window.IboApp.getDeviceId()`
  - `window.IboApp.showToast(message)`
- **PWA Capabilities:** `manifest.json` configured with standalone display mode, `sw.js` caching core assets for offline resilience (`offline.html`).

### 2.4 Typography, Direction (RTL/LTR) & Styling
- Persian RTL is enforced as default layout with `dir="rtl"` and Vazirmatn font families (`fonts.css`).
- LTR overrides exist for technical data, pair tickers (`BTC/USDT`), code snippets, and English locale (`en/` directory).
- CSS uses CSS custom variables defining the design system tokens in `template.css` and `style.css`.

---

## 3. Migration Readiness & Risk Assessment

### 3.1 Migration Constraints & Boundaries
1. **Zero Backend Disruption:** No changes permitted to FastAPI backend endpoints (`/api/v1/*`), JWT HS256 auth headers, or scanner JSONL formats.
2. **Android WebView Compatibility:** React bundle must load cleanly in Android system WebViews without modern syntax crashes (ES2020 target or transpiled via Vite/SWC).
3. **PWA & Offline Integrity:** `manifest.json` and service worker must continue serving the app shell when disconnected.

### 3.2 Identified Migration Units (Register)

| Unit ID | Name | Current Implementation | Migration Complexity | Risk Level |
|---------|------|------------------------|----------------------|------------|
| `MU-01` | Shell & Core Layout | `template.js`, `template.css`, Header/Footer/Dock | Medium | Medium (Must preserve `window.IboApp` bridge) |
| `MU-02` | Authentication & User Session | `app.js` (Auth modal, OTP, JWT in storage) | Medium | High (Auth break breaks entire app) |
| `MU-03` | Signals & Scanner Terminal | `signals.html`, `app.js` (polling/SSE table) | High | Medium (Real-time updates) |
| `MU-04` | Live Dashboard & Terminal | `dashboard.html`, `app.js` | High | Medium (Chart.js / TradingView widgets) |
| `MU-05` | Exchange Settings & Vault UI | `settings.html`, `app.js` (API keys, pairs) | Medium | High (Security & credential validation) |
| `MU-06` | Performance & Analytics | `performance.html` (ROI calculations, charts) | Low | Low |
| `MU-07` | Pricing & In-App Purchase Flow | `pricing.html`, `purchase.js`, `IboApp` bridge | High | High (Payment & store revenue critical) |
| `MU-08` | Static Marketing & Content Pages | `about.html`, `faq.html`, `terms.html`, etc. | Low | Low |

---

## 4. Recommended Staged Migration Strategy (Phases)

1. **Phase 1: Tooling & Hybrid Foundation (Non-breaking)**
   - Setup React 18+ / TypeScript build with Vite in a isolated build target (e.g. `frontend/` generating bundles into `backend/static/dist/`).
   - Create shared TypeScript definitions matching backend FastAPI schemas (`UserResponse`, `SignalItem`, `ExchangeCredential`).
   - Keep current static pages running; mount React islands or components behind a feature flag.

2. **Phase 2: Core Components & Layout Shell**
   - Migrate Header, Bottom Dock, Toast notifications (`MU-01`).
   - Preserve `window.IboApp` bridge mock/real interfaces in TypeScript wrappers.

3. **Phase 3: Auth & Account State**
   - Migrate Auth Modal, OTP verify, and user profile management (`MU-02`).

4. **Phase 4: Signals & Trading Dashboard**
   - Migrate `signals.html` and `dashboard.html` (`MU-03`, `MU-04`) into high-performance React virtualized tables and reactive signal stores.

5. **Phase 5: Vault & Settings**
   - Migrate Exchange API management and preferences (`MU-05`).

6. **Phase 6: Billing & In-App Purchases**
   - Migrate checkout and Myket/Bazaar bridge handling (`MU-07`).

---

## 5. Verification & Absence of Source File Modifications

- Working tree verification:
  - `Prompt/V1/REPORTS/01_REACT_MIGRATION_BASELINE.md` created as requested by prompt deliverables.
  - Zero modifications to `backend/`, `scanner/`, `android/app/src/`, `nginx/`.
  - All existing tests and production assets remain 100% untouched and functional.

---

## 6. Stop Condition & Gate Status

- **Status:** `READY_FOR_OWNER_REVIEW`
- **Awaiting:** Explicit owner sign-off on `Prompt 01 Baseline Report` before any React code, build scripts, or subsequent prompt files are initiated.

