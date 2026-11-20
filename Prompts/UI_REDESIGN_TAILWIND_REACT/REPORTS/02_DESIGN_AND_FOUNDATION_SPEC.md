# IBO-TS — Design & React Foundation Architecture Specification (Stage B & C)

- **Document ID:** `02_DESIGN_AND_FOUNDATION_SPEC`
- **Execution Date:** 2026-11-17
- **Base Revision:** `8e0125405cb96856ac9042f437815706534ded03` (branch: `prompt/v1-governance`)
- **Status:** `APPROVED_FOUNDATION_SPEC`

---

## 1. Design Tokens & Visual Hierarchy (Strict Acceptance Criteria)

### 1.1 Color System & Surface Roles
- **Default Surface:** `#FFFFFF` (pure clean white background for all standard views: Landing, Settings, Profile, Signals, Pricing, Docs).
- **Secondary Surface / Card Background:** `#F8FAFC` (Slate 50) and `#F1F5F9` (Slate 100) with subtle micro-borders (`#E2E8F0`).
- **High-Density Terminal Surface (Exception for Charting/Trading Terminal):** High-contrast clean dark option reserved strictly for TradingView / Orderbook embed containers if required, while keeping page framing light.
- **Brand Primary:** `#0284C7` (Sky 600) / `#0369A1` (Sky 700) for primary actions, active tabs, and identity anchors.
- **Trading Accents (Financial Semantics):**
  - **Profit / Long / Bullish:** `#10B981` (Emerald 500)
  - **Loss / Short / Bearish:** `#EF4444` (Red 500)
  - **Neutral / Pending:** `#64748B` (Slate 500)
  - **Warning / Alert:** `#F59E0B` (Amber 500)

### 1.2 Typography & Bi-Directional Layout
- **Primary Font Family:** `Vazirmatn`, system-ui, -apple-system, sans-serif.
- **Directionality (RTL/LTR Rules):**
  - App root default: `dir="rtl"` (Persian first).
  - Explicit `dir="ltr"` containers: Currency pairs (`BTC/USDT`), wallet addresses, percentages (`+12.4%`), dates/times, and code snippets.
- **Numeral Rule (Strict Invariant):**
  - **100% English Digits (`0-9`)** across all UI elements, tables, timestamps, badges, and notifications. Persian numerals (`۰-۹`) are strictly forbidden in financial interfaces.

---

## 2. Technical Architecture & Foundation Strategy (Stage C)

### 2.1 Isolated Hybrid Build Architecture
- **Location:** `frontend/` directory at the repository root.
- **Build Engine:** Vite + React 18 + TypeScript + Tailwind CSS.
- **Build Output Directory:** `backend/static/dist/`
  - Zero modification to existing FastAPI static routing.
  - Existing `.html` pages continue to serve without breaking changes.
  - React components can be mounted as modern widgets/islands or as full SPA views into existing HTML containers.
- **Package Management:** `npm` with locked dependencies (`package-lock.json`).

### 2.2 Bridge & Contract Preservations
- **Android WebView Bridge Interface:**
  - Strict TypeScript interface defining `window.IboApp`:
    ```typescript
    export interface IIboAppBridge {
      initBilling?(publicKey: string): void;
      purchase?(sku: string): void;
      getDeviceId?(): string;
      showToast?(message: string): void;
    }
    ```
  - Graceful fallback for desktop browser & PWA environments.
- **Authentication & Backend API Contract:**
  - Token stored in `localStorage.getItem('token')`.
  - HTTP Header: `Authorization: Bearer <token>`.
  - Endpoint prefix: `/api/v1/`.

---

## 3. Approved First Unit for Implementation (`MU-01`)
- **Unit ID:** `MU-01: React Foundation & Shared Shell Components`
- **Scope:**
  1. Initialize `frontend/` Vite + React + TypeScript configuration.
  2. Implement Core Types (`types/bridge.ts`, `types/api.ts`, `types/signal.ts`).
  3. Implement Shared Header Component with status pill and theme/locale support.
  4. Implement Mobile Bottom Dock navigation component with Android WebView safe-area insets.
  5. Implement unified Toast dispatcher matching legacy `window.showToast()`.
  6. Verify build output into `backend/static/dist/` with zero breaking impact on current pages.
