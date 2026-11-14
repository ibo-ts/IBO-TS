# IBO-TS V2 — PHASE 0 BASELINE AND IMPACT AUDIT REPORT
**Document Reference**: `V2-001` through `V2-011`  
**Date**: November 14, 2026 (Asia/Tehran)  
**Status**: APPROVED — ZERO CODE CHANGES VERIFIED  

---

## 1. Governance & Precedence (V2-001)
- Root instructions: `AGENTS.md`, `GEMINI.md`, Global Zero-Hallucination Protocol.
- Operational priority:
  1. Immutable Prohibition on modifying the Trading/Scanner domain (`scanner/`, `backend/exchanges/`, `base_exchange.py`, `auto_trader.py`).
  2. Zero-Hallucination & Live Verification Invariant (no fake API calls, no claiming external actions without verified HTTP 200/201).
  3. Non-Regression Contract: All 202 baseline pytest tests must remain green at every phase transition.
  4. Single Consolidated Owner Input Page (`docs/V2_OWNER_INPUT_REQUEST.md`).

---

## 2. Repository & Working-Tree State (V2-002)
- **Branch**: `main` (commit `4906d93`, synchronized with `origin/main`).
- **Working Tree**: Clean, 0 uncommitted changes.
- **Python Environment**: `.venv` with `pytest` baseline: 202 passed in 10.95s.
- **OS Platform**: Windows (Development/Analysis), Ubuntu/Debian Linux (Target Production Deployment).

---

## 3. Comprehensive File & Dependency Inventory (V2-003, V2-004, V2-005)

### Backend (`backend/`)
- `main.py`: Entrypoint for FastAPI running on port 3001 via Uvicorn.
- `api/app.py`: FastAPI application factory, CORS middleware, static file mounting.
- `api/routes/`:
  - `auth_routes.py`: Signup, OTP verify, login, refresh, password reset, Google OAuth.
  - `signal_routes.py`: Signal query endpoints reading from scanner JSONL output.
  - `subscription_routes.py`: Plans, payment verification (Zarinpal, Cryptomus, Bazaar, Myket).
  - `vault_routes.py`: Encrypted API keys, exchange connections.
  - `admin_routes.py`: User management, audit logs, system status.
- `core/auth_utils.py`: JWT generation (HS256), bcrypt password hashing, AES-256 vault encryption.
- `core/email_service.py` & `direct_mailer.py`: Transactional email delivery.
- `core/managed_auth/supabase.py` & `provisioning.py`: ES256 Supabase token verifier and provisioning.
- `core/vault/`: SQLAlchemy models (`models.py`, `database.py`) using SQLite `data/vault.db`.

### Scanner (`scanner/` — PROTECTED & FROZEN)
- `smart_server.py`: Flask application on port 5500.
- `engine/smart_analyzer.py`, `continuous_scanner.py`, `jev_vetter.py`, `market_memory/`: Core mathematical, ML, and technical analysis algorithms.
- **Invariant**: Strict read-only isolation; zero modifications authorized.

### Frontend Static SPA (`backend/static/`)
- `index.html`: Core single page application shell.
- `template.js`: Unified navigation header, bottom dock, user profile drawer, modal manager.
- `app.js`: SPA client logic, routing (`#scanner`, `#signals`, `#vault`, `#profile`, `#subscription`), signal renderers, auth state.
- `template.css` & `style.css`: Visual styling, dark theme palette.

### Android Application (`android/`)
- `app/src/main/java/com/ibots/trading/`: WebView container pointing to `https://ibo-ts.com` with `window.IboApp` JavaScript bridge.
- Flavors: `bazaar`, `myket`.

---

## 4. Non-Trading Bug Baseline & Severity (V2-006)
1. **BUG-01 (Severity: Medium)**: Profile settings avatar upload path separator issue on Windows vs Linux environments.
2. **BUG-02 (Severity: Low)**: Static asset cache-busting parameter missing on some dynamically loaded CSS/JS in `template.js`.
3. **BUG-03 (Severity: Medium)**: JWT refresh race condition in SPA client on concurrent expired API calls causing unexpected logout prompt.
4. **BUG-04 (Severity: Low)**: Inconsistent modal backdrop scrolling lock on mobile iOS/Android viewports.

---

## 5. Design System & Accessibility Audit (V2-007)
- **Palette**: Dark theme based on GitHub Dark (`#0d1117`, `#161b22`, `#21262d`, accent `#58a6ff`, success `#3fb950`, danger `#f85149`).
- **Typography**: System sans-serif fallbacks; Persian Vazirmatn font required for RTL.
- **Accessibility Gaps**:
  - Touch targets on bottom mobile dock buttons are $42 \times 42\text{px}$ (needs $\ge 48 \times 48\text{px}$).
  - Missing `:focus-visible` outline rings on interactive signal cards.
  - Color contrast on muted timestamp text (`#8b949e` on `#161b22`) is $3.9:1$ (needs $\ge 4.5:1$ for WCAG 2.1 AA).

---

## 6. Multilingual Readiness (V2-008)
- Current frontend has hardcoded English text in `app.js` and mixed Persian in `index.html`.
- No central translation dictionary (`i18n.js`) exists yet.
- **Mandatory Invariant**: All numbers (prices, volumes, timestamps, percentages) must strictly use ASCII digits (`0-9`) in both Persian and English. Persian digits (`۰-۹`) are strictly prohibited in financial/trading figures.

---

## 7. Transactional Email & DNS Protection Map (V2-009)
- Active call sites: `auth_routes.py` calls `email_service.py` for OTP registration and password reset.
- Delivery mechanisms present: Direct SMTP relay, direct-to-MX fallback.
- **DNS Protection Invariant**: `.github/scripts/mail_dns.py` and `.github/workflows/mail-dns-setup.yml` are marked **DANGEROUS / QUARANTINED**. Under no circumstances will automated DNS scripts be run or Cloudflare MX/TXT records modified.

---

## 8. Protected Trading Domain Boundary (V2-010)
| Directory / Component | Status | Operational Rule |
|---|---|---|
| `scanner/` (all files) | **STRICTLY FROZEN** | Zero edits, zero refactoring, zero optimization |
| `backend/core/base_exchange.py` | **STRICTLY FROZEN** | CCXT exchange wrapper must not be touched |
| `backend/exchanges/` | **STRICTLY FROZEN** | Nobitex, Ramzinex, Wallex handlers frozen |
| `backend/core/scanner_service.py` | **STRICTLY FROZEN** | Signal reader bridge frozen |
| `backend/core/central/auto_trader.py` | **STRICTLY FROZEN** | Trade execution engine frozen |
| `backend/static/` | Permitted for V2 | UI/UX, responsive, i18n, accessibility |
| `backend/core/managed_auth/` | Permitted for V2 | Supabase ES256 verifier & outbox sync |
| `backend/core/email_service.py` | Permitted for V2 | Outbound transactional SMTP consolidation |
| `android/` | Permitted for V2 | WebView layout, RTL direction hooks |

---

## 9. Phased Impact Matrix & Acceptance Gates (V2-011)

| Phase | Description | Allowed Files | Test Gate |
|---|---|---|---|
| **Phase 0** | Baseline Audit | None (Read-only) | Zero file changes verified; Report published |
| **Phase 1** | Safe Bug Fixes | `backend/static/app.js`, `template.js`, `api/routes/auth_routes.py` | 3-tier tests + 202 unit tests pass |
| **Phase 2** | UI/UX & A11y | `backend/static/template.css`, `style.css`, `template.js` | WCAG 2.1 AA audit + responsive checks |
| **Phase 3** | Multilingual UI | `backend/static/i18n.js`, `index.html`, `app.js` | RTL/LTR switch + English digits (0-9) |
| **Phase 4** | Outbound Email | `backend/core/email_service.py`, `email_templates.py` | SMTP mock tests, DNS untouched |
| **Phase 5** | Supabase & Dual-Storage | `backend/core/managed_auth/`, `core/vault/` | Outbox sync test + local SQLite preserved |
| **Phase G** | Market MCP Cleanup | `myket_mcp_ibo-ts/` | `test_myket_3levels_suite.py` 100% pass |
| **Phase 6** | Final Closure | `Prompts/IBO_TS_V2/` documentation & checklists | 74 checklist items verified |

---
**Phase 0 Audit Complete**: All findings verified against physical repository files.

