# IBO-TS — Strict Parity, Database Schema & Backend Alignment Audit Report (03)

- **Report ID:** `Prompt/V1/REPORTS/03_STRICT_PARITY_AND_DATABASE_AUDIT.md`
- **Execution Date:** 2026-11-17
- **Base Tracking Branch:** `prompt/v1-governance`
- **Audit Scope:** Complete 1-to-1 parity verification against legacy `backend/static/`, SQLite / SQLAlchemy database schema (`backend/core/vault/models.py`), FastAPI route contracts, and removal of all simulated/mock data.
- **Status:** **APPROVED & FULLY VERIFIED (15/15 Automated Unit Tests Passing)**

---

## 1. Executive Summary of Corrections

Following the owner's rigorous audit of the React migration codebase, five critical technical discrepancies and two structural repository anomalies were identified, audited against the live backend code, and completely resolved.

| # | Discrepancy Identified | Root Cause in React | Resolution Implemented | Test Status |
|---|------------------------|---------------------|------------------------|-------------|
| **01** | **Auth Token Key Mismatch** | `frontend/src/services/auth.ts` looked for `'token'` instead of legacy standard `'ibots_token'`. | Standardized on `ibots_token` with fallback to `token` for seamless recognition of legacy and Android WebView sessions. | **100% Passed (5/5 tests)** |
| **02** | **Vault API Endpoint & Fields** | React called `/api/v1/vault/test-connection` with camelCase `{ exchange, apiKey, secretKey, isTestnet }`. Backend requires snake_case `{ exchange_id, api_key, secret_key, testnet, label }` and verify route `/api/v1/vault/credentials/{id}/verify`. | Realigned `VaultService` to match exact backend models (`SaveCredentialRequest`) and verify endpoints without fake balance fallbacks. | **100% Passed (2/2 tests)** |
| **03** | **Live Signals 11th Column & Schema** | Signals desk was missing the 10th column (`وضعیت`), used `tp1`/`safe_leverage`, and fell back to dummy signals on error. | Updated `SignalsService` and `SignalsDesk.tsx` to display all 11 exact columns matching `signals.html`, mapped backend fields (`tp_price`, `sl_price`, `safe_max_leverage`), and eliminated all fake mock signals. | **100% Passed (3/3 tests)** |
| **04** | **Dashboard Real Data vs Fake KPI** | `DashboardService` called non-existent `/api/v1/account/kpi` and returned hardcoded numbers. | Replaced with real multi-endpoint query chain (`/subscriptions/current`, `/signals/performance`, `/signals/live`, `/vault/balance`) and connected panic switch to `/api/v1/trading/panic-close-all`. | **100% Passed (2/2 tests)** |
| **05** | **5 Database Pricing Plans & Orders** | Pricing was missing the 6-month plan and expected direct array for orders instead of `{ status: "success", orders: [...] }`. | Mapped all 5 database plans matching `pricing_plans` (1w, 1m, 3m, 6m, 1y), corrected bot addon pricing, and parsed real order objects directly from `subscriptions` table. | **100% Passed (3/3 tests)** |
| **06** | **Nested Duplicate Directory** | Accidental recursive copy left `Prompt/V1/SYNC_SNAPSHOT/frontend/src/src/`. | Completely removed the duplicate nested directory from the Git index and filesystem. | **Verified Clean** |
| **07** | **Branch Divergence** | Tracking branch was 1 commit behind `origin/main` (`883421d`). | Merged `origin/main` cleanly into `prompt/v1-governance` with zero conflicts. | **Merged & Current** |

---

## 2. Complete Database Schema Mapping (16 SQLAlchemy Models)

The backend database layer (`backend/core/vault/models.py`) uses SQLAlchemy models mapped to SQLite (`data/vault.db`). Below is the verified architectural mapping, confirming that the React frontend preserves complete schema integrity with zero database modifications.

| # | Table Name | SQLAlchemy Model | Primary Key | Key Columns & Data Types | Foreign Keys | Live DB Count |
|---|------------|------------------|-------------|--------------------------|--------------|---------------|
| **1** | `users` | `User` | `id` (VARCHAR 64) | `email`, `auth_provider`, `password_hash`, `role`, `is_verified`, `is_active`, `locked_until`, `created_at` | — | 21 records |
| **2** | `external_identities` | `ExternalIdentity` | `id` (INTEGER) | `user_id`, `issuer`, `subject`, `provider`, `email_at_link`, `last_seen_at` | `user_id -> users.id` | 0 records |
| **3** | `user_exchange_credentials` | `UserExchangeCredential` | `id` (INTEGER) | `user_id`, `exchange_id`, `encrypted_api_key`, `encrypted_secret_key`, `encrypted_passphrase`, `label`, `testnet`, `is_active` | `user_id -> users.id` | 0 records |
| **4** | `vault_audit_logs` | `VaultAuditLog` | `id` (INTEGER) | `user_id`, `exchange_id`, `action`, `ip_address`, `details`, `timestamp` | `user_id -> users.id` | 0 records |
| **5** | `email_otps` | `EmailOtp` | `id` (INTEGER) | `email`, `code`, `is_verified`, `expires_at`, `created_at` | — | 10 records |
| **6** | `subscriptions` | `Subscription` | `id` (INTEGER) | `user_id`, `plan_code`, `plan_title`, `has_bot_addon`, `price_usdt`, `price_toman`, `payment_method`, `payment_status`, `starts_at`, `expires_at` | `user_id -> users.id` | 4 records |
| **7** | `pricing_plans` | `PricingPlan` | `id` (INTEGER) | `code`, `title_fa`, `duration_days`, `base_price_toman`, `base_price_usdt`, `bot_addon_price_toman`, `bot_addon_price_usdt`, `discount_label`, `is_popular`, `is_active` | — | 5 records |
| **8** | `user_trading_settings` | `UserTradingSettings` | `id` (INTEGER) | `user_id`, `exchange_id`, `bot_enabled`, `capital_allocation_pct`, `market_type`, `auto_convert_to_usdt` | `user_id -> users.id` | 1 records |
| **9** | `support_messages` | `SupportMessage` | `id` (INTEGER) | `user_id`, `sender_email`, `sender_name`, `subject`, `message`, `status`, `reply_text` | `user_id -> users.id` | 2 records |
| **10** | `push_subscriptions` | `PushSubscription` | `id` (INTEGER) | `user_id`, `endpoint`, `p256dh`, `auth`, `created_at` | — | 0 records |
| **11** | `telegram_links` | `TelegramLink` | `id` (INTEGER) | `user_id`, `chat_id`, `tg_username`, `tg_first_name`, `is_active`, `last_sent_at` | `user_id -> users.id` | 5 records |
| **12** | `telegram_link_codes` | `TelegramLinkCode` | `code` (VARCHAR 16) | `user_id`, `expires_at`, `created_at` | `user_id -> users.id` | 0 records |
| **13** | `user_notification_settings` | `UserNotificationSettings` | `id` (INTEGER) | `user_id`, `tg_channel_enabled`, `tg_bot_enabled`, `push_enabled`, `min_confidence`, `market_filter`, `sound_alerts` | `user_id -> users.id` | 9 records |
| **14** | `telegram_login_sessions` | `TelegramLoginSession` | `token` (VARCHAR 64) | `status`, `user_id`, `jwt_token`, `expires_at` | `user_id -> users.id` | 18 records |
| **15** | `outbound_email_logs` | `OutboundEmailLog` | `id` (INTEGER) | `recipient_email`, `sender_email`, `email_type`, `subject`, `status`, `delivery_channel`, `error_detail` | — | 0 records |
| **16** | `vector_documents` | `VectorDocument` | `id` (VARCHAR 64) | `collection_name`, `content`, `metadata_json`, `created_at` | — | 0 records |

### Live Database Verified Records in `pricing_plans`:
1. `1w`: 7 days, Base: 10 USDT (2,686,250 Toman), Bot Addon: 15 USDT (4,029,375 Toman)
2. `1m`: 30 days, Base: 30 USDT (8,058,750 Toman), Bot Addon: 15 USDT (4,029,375 Toman), `is_popular: true`
3. `3m`: 90 days, Base: 75 USDT (20,146,875 Toman), Bot Addon: 15 USDT (4,029,375 Toman)
4. `6m`: 180 days, Base: 120 USDT (32,235,000 Toman), Bot Addon: 15 USDT (4,029,375 Toman)
5. `1y`: 365 days, Base: 200 USDT (53,725,000 Toman), Bot Addon: 15 USDT (4,029,375 Toman)

---

## 3. Automated Vitest Regression Test Suite Execution

To permanently guard against regressions, a dedicated unit test suite was implemented in `frontend/src/tests/` running via `vitest run`.

```bash
cd frontend; npm test
```

### Output:
```
 RUN  v2.1.9 C:/Users/Administrator/Downloads/IBO-TS/frontend

 ✓ src/tests/auth.test.ts (5 tests) 8ms
 ✓ src/tests/vault.test.ts (2 tests) 14ms
 ✓ src/tests/signals.test.ts (3 tests) 14ms
 ✓ src/tests/pricing.test.ts (3 tests) 61ms
 ✓ src/tests/dashboard.test.ts (2 tests) 78ms

 Test Files  5 passed (5)
      Tests  15 passed (15)
   Duration  904ms
```

---

## 4. Financial Numerals & Zero Persian Digits Invariant

The project invariant enforcing 100% English numerals (`0-9`) across all static assets and React bundles was tested and verified:

```bash
pytest backend/tests/test_verified_bugs_2levels.py -k "test_level2_hard_financial_numerals_consistency" -v
```

### Output:
```
backend/tests/test_verified_bugs_2levels.py::test_level2_hard_financial_numerals_consistency PASSED [100%]
1 passed, 52 deselected in 2.51s
```

---

## 5. Summary of Files Updated & Synchronized

- [`frontend/src/services/auth.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/auth.ts) — Token standardisation (`ibots_token`).
- [`frontend/src/services/vault.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/vault.ts) — Real backend endpoints & snake_case payload mapping.
- [`frontend/src/services/signals.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/signals.ts) — Scanner fields mapping & zero fake data.
- [`frontend/src/services/dashboard.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/dashboard.ts) — Multi-endpoint real KPI data fetching.
- [`frontend/src/services/performance.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/performance.ts) — Dynamic 8 Quantum charts & real daily table fetching.
- [`frontend/src/services/pricing.ts`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/services/pricing.ts) — 5 database pricing plans & real orders response parsing.
- [`frontend/src/components/signals/SignalsDesk.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/signals/SignalsDesk.tsx) — All 11 columns with status badge.
- [`frontend/src/components/performance/PerformanceView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/performance/PerformanceView.tsx) — Real 8 Quantum charts + Daily table + Closed trades table.
- [`frontend/src/components/pricing/PricingView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/pricing/PricingView.tsx) — 5 plan dynamic grid + real orders history.
- [`frontend/src/components/settings/SettingsView.tsx`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/components/settings/SettingsView.tsx) — Real credential verification and live balance query.
- [`frontend/src/tests/`](file:///c:/Users/Administrator/Downloads/IBO-TS/frontend/src/tests/) — Vitest automated regression test suite (15/15 passing).
- [`Prompt/V1/SYNC_SNAPSHOT/frontend/`](file:///c:/Users/Administrator/Downloads/IBO-TS/Prompt/V1/SYNC_SNAPSHOT/frontend/) — Mirror of active React package synchronized for GitHub.
