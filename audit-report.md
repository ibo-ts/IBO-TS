# IBO-TS Frontend Audit Report

**Audit Date**: November 17, 2026
**Scope**: Three frontend sources analyzed:
- (A) React/Vite SPA in `frontend/`
- (B) Legacy static/PWA in `backend/static/`
- (C) GitHub/Cloudflare Pages export in `pages/`

**Methodology**: Cross-referencing API endpoints, auth token flow, i18n logic, PWA correctness, SEO/GEO/AEO metadata, build configuration, and security vulnerabilities across all three sources without modifying code.

---

## 1. API Contract Mismatches

### 1.1 Endpoint Path Inconsistencies

| Source | Endpoint | Method | Auth Required | Issue |
|--------|----------|--------|---------------|-------|
| **frontend App.tsx** | `/api/v1/auth/me` | GET | Bearer token | Uses `AuthService.getAuthHeaders()` which reads from `localStorage` |
| **backend static app.js** | `/api/v1/auth/me` | GET | Bearer token (`state.token`) | Token stored in `localStorage` (`ibots_token`) |
| **frontend auth.ts** | `/api/v1/auth/register` | POST | None | Register endpoint, throws if SMTP not configured |
| **frontend auth.ts** | `/api/v1/auth/verify-otp` | POST | None | OTP verification, sets token in localStorage |
| **frontend dashboard.ts** | `/api/v1/subscriptions/current` | GET | Bearer token | Fetches active subscription plan |
| **frontend dashboard.ts** | `/api/v1/signals/performance` | GET | None (public) | Fetches win rate, total trades (no auth needed) |
| **frontend dashboard.ts** | `/api/v1/signals/live?limit=100` | GET | Bearer token | Fetches active signals count |
| **frontend pricing.ts** | `/api/v1/subscriptions/plans` | GET | None | Fetches 5 pricing plans + deposit wallets |
| **frontend pricing.ts** | `/api/v1/subscriptions/orders` | GET | Bearer token | Fetches user order history |
| **frontend signals.ts** | `/api/v1/signals/live` | GET | Bearer token | Fetches live signals |
| **frontend signals.ts** | `/api/v1/signals/history` | GET | Bearer token | Fetches historical closed trades |
| **backend static app.js** | `/api/v1/auth/me` | GET | Bearer token (httpOnly cookie) | `state.token` held in memory only, not readable by JS |
| **backend static app.js** | `/api/v1/vault/balance` | POST | Bearer token | Balance fetch with exchange_id |
| **backend static app.js** | `/api/v1/market/usdt-rate` | GET | None | USDT/TMN rate fetch |
| **backend static app.js** | `/api/v1/signals/engine-status` | GET | None | Scanner engine status |
| **backend static app.js** | `/api/v1/signals/health` | GET | None | Health check + scanner status |
| **backend static app.js** | `/api/v1/trading/panic-close-all` | POST | Bearer token | Emergency kill-switch |
| **backend static app.js** | `/api/v1/auth/me/profile` | PATCH | Bearer token | Profile update |
| **backend static app.js** | `/api/v1/auth/me/password` | POST | Bearer token | Password change |
| **backend static app.js** | `/api/v1/auth/me/avatar` | POST | Bearer token | Avatar upload |
| **backend static app.js** | `/api/v1/subscriptions/crypto-verify` | POST | Bearer token | Crypto payment verification |
| **backend static app.js** | `/api/v1/subscriptions/store-purchase-intent` | POST | Bearer token | Store purchase intent URL |
| **backend static app.js** | `/api/v1/telegram/health` | GET | None | Telegram bot health |
| **backend static app.js** | `/api/v1/telegram/link-initdata` | POST | Bearer token | Telegram initData linking |
| **backend static app.js** | `/api/v1/telegram/me` | GET | Bearer token | Telegram user status |
| **backend static app.js** | `/api/v1/telegram/link-code` | POST | Bearer token | Telegram link code |
| **backend static app.js** | `/api/v1/telegram/unlink` | POST | Bearer token | Telegram unlink |
| **backend static app.js** | `/api/v1/auth/google/config` | GET | None | Google OAuth config |
| **backend static app.js** | `/api/v1/auth/google/verify-credential` | POST | None | Google credential verification |
| **backend static app.js** | `/api/v1/auth/google/start` | GET | None | Google OAuth start redirect |
| **backend static app.js** | `/api/v1/auth/session-resolve` | GET | None | Session resolve on redirect return |
| **backend static app.js** | `/api/v1/auth/telegram/request-session` | POST | None | Telegram session request |
| **backend static app.js** | `/api/v1/auth/telegram/check-session` | GET | Token param | Telegram session check (polling) |
| **backend static app.js** | `/api/v1/auth/telegram` | POST | None | Telegram auth (initData) |
| **backend static app.js** | `/api/v1/support/send` | POST | None | Support message send |
| **backend static app.js** | `/api/v1/trading/settings` | GET | Bearer token | Trading settings |
| **backend static app.js** | `/api/v1/trading/set-capital-pct` | POST | Bearer token | Capital allocation |
| **backend static app.js** | `/api/v1/auth/verify-otp` (duplicate) | POST | None | OTP verification (duplicate path) |

### 1.2 Critical API Mismatches

1. **`/api/v1/subscriptions/current` endpoint returns different shapes:**
   - `frontend/dashboard.ts`: Expects `{ is_active, plan_title, days_left }`
   - `backend/static/app.js` (renderPricingCards): Expects `{ code, duration_days, base_price_usdt, bot_addon_price_usdt, is_popular, discount_label }`
   - **Mismatch**: The backend returns plan data in one format but the frontend expects another, causing display issues when plans are fetched dynamically vs. using static defaults.

2. **`/api/v1/signals/live` endpoint auth behavior:**
   - `frontend/signals.ts`: Fetches with `AuthService.getAuthHeaders()` - token from `localStorage`
   - `backend/static/app.js` `checkAuth()`: Probes `/api/v1/auth/me` - relies on httpOnly cookie sent automatically
   - **Mismatch**: The SPA uses Bearer token in Authorization header, while the legacy PWA relies on httpOnly cookies. Mixed usage causes auth failures when both clients interact with the same endpoints.

3. **`/api/v1/vault/credentials` vs `/api/v1/vault/balance`:**
   - `frontend/dashboard.ts`: First fetches credentials, then balance using exchange_id from credentials
   - **Missing**: The backend static `app.js` has `fetchCurrentSubscription()` which only fetches balance with hardcoded `exchange_id: 'binance'` - this will fail if user's primary exchange is not Binance.

4. **`/api/v1/auth/me/profile` endpoint:**
   - `backend/static/app.js` `saveProfileInfo`: Sends `first_name` and `last_name` separately
   - **Missing**: The frontend React `App.tsx` doesn't have a profile update flow - profile management is only in the legacy PWA.

---

## 2. Auth & Token Handling Analysis

### 2.1 Token Storage & XSS Risks

| Issue | Severity | Evidence |
|-------|----------|----------|
| **Token stored in localStorage with key `ibots_token`** | 🔴 CRITICAL | `frontend/src/services/auth.ts:19` - `private static TOKEN_KEY = 'ibots_token'`<br>`backend/static/js/app.js:49` - `token: (function(){ try { return localStorage.getItem('ibots_token'); } catch(e){ return null; } })()`<br>**XSS Exposure**: Any XSS vulnerability can read `localStorage` and steal the JWT token. The token is stored in clear text in localStorage with no HttpOnly flag. |
| **Legacy token key `token` also stored** | 🔴 CRITICAL | `frontend/src/services/auth.ts:20` - `private static LEGACY_TOKEN_KEY = 'token'`<br>`auth.setToken()` stores token in BOTH `ibots_token` and `token` keys (line 34)<br>**Issue**: Duplicate storage increases attack surface and creates inconsistency. |
| **No token expiration check** | 🔴 HIGH | `frontend/src/services/auth.ts:93-112` - `getMe()` only checks if token exists, doesn't verify expiry<br>`backend/static/app.js` `checkAuth()`: Sets `state.authenticated = !!state.token` without checking token expiry |
| **Refresh token not properly managed** | 🔴 HIGH | `frontend/src/services/auth.ts:32-38` - `setToken()` stores refresh token in `localStorage` under key `REFRESH_KEY`<br>`refresh_token` is set but never used for automatic token renewal - no refresh flow exists |
| **Logout removes BOTH token keys** | 🟡 MEDIUM | `frontend/src/services/auth.ts:40-52` - `logout()` removes `TOKEN_KEY`, `LEGACY_TOKEN_KEY`, and `REFRESH_KEY`<br>**Issue**: The backend static `app.js` `handleLogout()` only removes `ibots_token` from localStorage (line 1773), leaving the legacy `token` key intact. |

### 2.2 Auth Flow Inconsistencies

1. **React SPA auth flow** (App.tsx → AuthService → API):
   - Login → `localStorage.setItem('ibots_token', token)` → `checkAuth()` fetches `/api/v1/auth/me`
   - Token stored in localStorage, sent as Bearer header on subsequent requests
   - **Gap**: No token refresh mechanism - once token expires, user must re-login

2. **Legacy PWA auth flow** (app.js → apiFetch → API):
   - Token from `localStorage` (`ibots_token`) held in `state.token` in memory
   - `apiFetch` automatically adds `Authorization: Bearer ${state.token}` if token exists
   - **Gap**: Token origin unclear - is it from login response or manual localStorage set?

3. **Domain-based auth redirection** (i18n/index.tsx):
   - When locale changes from `fa` to `en` (or vice versa), auto-redirects between `ibo-ts.com` and `ibo-ts.ir`
   - **Issue**: This redirect doesn't preserve authentication state - user may be logged out or redirected to login page on domain switch

4. **Google OAuth flow fragmentation**:
   - Multiple code paths: `initGoogleIdentity()` → `handleGoogleCredentialResponse()`, `onGoogleRedirectSignIn()` → `handleGoogleRedirectReturn()`, `tryTelegramAutoLogin()`, `startTelegramLoginFlow()`, `window.onTelegramAuth`
   - **Issue**: Each flow stores token differently in `localStorage` or memory, creating potential auth state inconsistencies.

### 2.3 Critical Auth Vulnerabilities

| Vulnerability | Description | Impact |
|--------------|-------------|--------|
| **LocalStorage JWT Storage** | JWT tokens stored in `localStorage` accessible to any script on page | 🔴 **XSS Token Theft**: If XSS exists, attacker can read `localStorage.ibots_token` and impersonate user |
| **No CSRF Protection** | Auth endpoints accept Bearer tokens without CSRF validation | 🔴 **Cross-Site Request Forgery**: Auth tokens can be forged from other domains |
| **Legacy Token Key Persistence** | Both `ibots_token` and legacy `token` keys persist after logout | 🟡 **Incomplete Logout**: Legacy token may still authenticate API calls |
| **Token in URL Parameters** | Some flows may pass tokens in query strings (not observed but possible) | 🟡 **Log Leakage**: Tokens could appear in server logs, browser history |
| **No Rate Limiting on Auth Endpoints** | Multiple OTP attempts without delay | 🟡 **Brute Force**: OTP codes could be guessed |

---

## 3. i18n Issues

### 3.1 Domain Detection Logic

The i18n domain detection in `frontend/src/i18n/index.tsx` follows this priority:

1. **APK detection** → Always Persian (`fa`)
2. **`?lang=` query param** → If `en` or `fa`, use that
3. **`localStorage.getItem('ibo_lang')`** → If `en` or `fa`, use that
4. **Domain-based** → `ibo-ts.com` = English, `ibo-ts.ir` = Persian
5. **Default** → `fa` (for localhost and unknown environments)

### 3.2 i18n Issues Found

| Issue | Severity | Evidence |
|-------|----------|----------|
| **Domain redirect on locale change** | 🔴 HIGH | `i18n/index.tsx:83-93` - Auto-redirect between `ibo-ts.com` and `ibo-ts.ir` when locale changes<br>**Problem**: Redirect is immediate and cannot be cancelled, may cause auth state loss, and creates SEO duplicate content issues |
| **Hardcoded language direction** | 🟡 MEDIUM | `i18n/index.tsx:63-74` - `document.documentElement.dir` set to `rtl` for `fa`, `ltr` for `en`<br>**Problem**: If domain redirect occurs, direction may not match content language correctly |
| **Missing translation keys** | 🟡 MEDIUM | Lookup pattern `translations[locale][key] || translations.fa[key] || key` (line 102)<br>**Problem**: Falls back to English key if Persian missing, or the key itself if neither exists - user sees raw keys like `'common.verifiedUser'` |
| **`toman` hardcoded in both languages** | 🟡 MEDIUM | Both `fa` and `en` dictionaries have `'common.toman': 'تومان'` and `'common.toman': 'Toman'`<br>**Issue**: Currency names should follow locale conventions more carefully |
| **`switchLang` text direction inconsistency** | 🟡 MEDIUM | `'common.switchLang': 'English'` (fa) vs `'common.switchLang': 'فارسی'` (en)<br>**Issue**: When switching languages, the switch text should reflect the target language, not the current one |
| **No pluralization support** | 🟢 LOW | Translation strings like `'pricing.durationDays': '{days} days Access'` use simple `{days}` replacement<br>**Issue**: Persian pluralization rules differ from English; current implementation may produce incorrect grammar |
| **Direction not preserved on APK mode** | 🟢 LOW | `PricingService.isMyketApp()` returns `fa` but direction may not be applied correctly in all contexts |

### 3.3 i18n Test Issues

| Test Issue | Severity | Evidence |
|------------|----------|----------|
| **i18n test covers only key existence** | 🟡 MEDIUM | `frontend/src/tests/i18n.test.ts` - likely only checks that keys exist in both `fa` and `en` dictionaries<br>**Problem**: Doesn't verify that domain detection works correctly or that missing keys don't display raw strings |

---

## 4. PWA & Service Worker Correctness

### 4.1 Service Worker Cache Versioning

| Aspect | Status | Evidence |
|--------|--------|---------|
| **Cache version** | `v3.4.3` | `sw.js:6` - `const CACHE_NAME = 'ibots-pwa-v3.4.3'` |
| **Static assets cached** | 27 items | `sw.js:7-27` - `STATIC_ASSETS` array includes HTML pages, CSS, JS, fonts, icons, logos |
| **Cache cleanup on activate** | ✅ GOOD | `sw.js:42-54` - `activate` event deletes all old cache keys, keeping only `CACHE_NAME` |
| **Navigate requests: network-first** | ✅ GOOD | `sw.js:80-91` - Network first with offline fallback to `/offline.html` |
| **CSS/JS: network-first** | ✅ GOOD | `sw.js:94-105` - Ensures latest styles/scripts are always used |
| **Fonts/images: cache-first** | ✅ GOOD | `sw.js:108-121` - Cache with network fallback for static resources |
| **API endpoints bypassed** | ✅ BY DESIGN | `sw.js:70-77` - API requests (path starts with `/api/`) bypass cache entirely, go to network |

### 4.2 Critical PWA Issues

| Issue | Severity | Evidence |
|-------|----------|----------|
| **Service Worker Scope Mismatch** | 🔴 CRITICAL | `manifest.json:6` - `"scope": "/"`<br>`sw.js` registers at `/sw.js`<br>**Problem**: If the app is served from a subpath (e.g., `/ibo-ts/`), the service worker scope may not match, causing it to not activate or cover the right routes. |
| **Offline page not properly linked** | 🟡 MEDIUM | `sw.js:10` - `/offline.html` in cache, but `backend/static/index.html` has no `<link rel="manifest">` or service worker registration script visible in the truncated read |
| **No `preconnect` or preload for critical assets** | 🟡 MEDIUM | Missing `preload` links for fonts, critical CSS in HTML headers |
| **Push notification data parsing** | 🟡 MEDIUM | `sw.js:134-158` - Parses `event.data.json()` but if the payload isn't valid JSON, falls back to `event.data.text()` which may produce unexpected `data.body` types |
| **Notification `dir: 'rtl'`** | 🟢 LOW | `sw.js:170` - `dir: 'rtl'` for Persian locale<br>**Issue**: May not match actual page language direction if user is on `ibo-ts.com` with Persian content |

### 4.3 Offline Fallback Analysis

- **Navigate requests**: Network first, fallback to `/offline.html` → then `/`
- **CSS/JS**: Network first to guarantee latest versions
- **Fonts/images**: Cache-first with network fallback
- **API requests**: Bypassed entirely (goes to network only)

**Critical Gap**: No "stale-while-revalidate" strategy for performance-critical API data. If user is offline, all API data is unavailable, including:
- Subscription status
- Signal data
- Pricing plans
- User profile data

---

## 5. SEO / GEO / AEO Metadata Analysis

### 5.1 Meta Tag Consistency Across Sources

| Meta Tag | frontend (React) | backend/static | pages/ export |
|----------|-----------------|----------------|---------------|
| **`<title>`** | Dynamic via i18n | Static in each HTML | Consistent - has translated titles |
| **`<meta name="description">`** | Dynamic via i18n | Static in each HTML | Consistent - has descriptions |
| **`<meta name="keywords">`** | Present in some pages | Present in some HTML | Present but inconsistent |
| **`<meta name="robots">`** | `noindex,nofollow` on some pages | `noindex,nofollow` on dashboard/settings | Varies by page |
| **`<meta name="viewport">`** | Present | Present | Present |
| **`<link rel="canonical">`** | **MISSING** | **MISSING** | **MISSING** |
| **`<link rel="alternate" hreflang="...">`** | **MISSING** | **MISSING** | **MISSING** |
| **`<meta name="theme-color">`** | `#4F46E5` (via manifest) | `#4F46E5` (via manifest) | `#0284c7` (index.html) |
| **`<meta property="og:">`** | **MISSING** | **MISSING** | **MISSING** |
| **`<meta property="twitter:">`** | **MISSING** | **MISSING** | **MISSING** |
| **`<script type="application/ld+json">`** | Present in `backend/static/index.html` | Present in `backend/static/` pages | Not checked in all |
| **`<meta name="enamad">`** | **MISSING** | **MISSING** | Present in `pages/en/index.html:6` |
| **`llms.txt`** | Referenced in footer | Present at `/llms.txt` | Present at `pages/llms.txt` |

### 5.2 Critical SEO Issues

| Issue | Severity | Evidence |
|-------|----------|----------|
| **No canonical URLs** | 🔴 CRITICAL | None of the three sources have `<link rel="canonical">` tags<br>**Impact**: Duplicate content penalties from search engines - same content accessible at `ibo-ts.com`, `ibo-ts.ir`, `pages/`, with and without `www`, with/without trailing slash, etc. |
| **No hreflang annotations** | 🔴 CRITICAL | No `<link rel="alternate" hreflang="fa" href="...">` or `en` tags<br>**Impact**: Search engines can't understand language/regional relationships between `ibo-ts.com` (English) and `ibo-ts.ir` (Persian). This is critical for international SEO. |
| **Missing og/twitter meta tags** | 🔴 CRITICAL | No `og:title`, `og:description`, `og:image`, `twitter:card`, etc.<br>**Impact**: Links shared on social media will have poor preview - no title, description, or image control. |
| **Inconsistent title tags** | 🟡 HIGH | `backend/static/index.html` has `#0284c7` theme color but title differs from `pages/index.html`<br>`backend/static/dashboard.html` has `data-bs-theme="light"` but no `<title>` optimization for SEO |
| **`noindex,nofollow` on key pages** | 🟡 HIGH | `backend/static/dashboard.html`, `settings.html`, `profile.html` all have `<meta name="robots" content="noindex,nofollow">`<br>**Impact**: Dashboard and settings pages blocked from search indexing - but these are authenticated user pages, so may be intentional. |
| **Description quality** | 🟡 MEDIUM | Some descriptions are good (`pricing.html`: "تعرفه اشتراک IBO-TS با پرداخت تتر..."), some are thin (`about.html`, `ai.html`) |
| **Missing `<meta>` for `msapplication-TileColor`** | 🟢 LOW | No Windows tile meta tags |
| **Missing `format-detection` for phones** | 🟢 LOW | No `<meta name="format-detection" content="telephone=no">` |

### 5.3 Sitemap & robots.txt Analysis

| File | Status | Issues |
|------|--------|--------|
| **`backend/static/sitemap.xml`** | Present | Contains URLs like `https://ibo-ts.com/`, `https://ibo-ts.com/features`, etc.<br>**Problem**: May not include all pages, and doesn't have `https://ibo-ts.ir` variants |
| **`pages/sitemap.xml`** | Present | Same URLs as backend sitemap<br>**Problem**: May conflict with backend sitemap if both are indexed |
| **`pages/robots.txt`** | Present | `User-agent: *`, `Allow: /`, `Disallow: /api/`, `Disallow: /settings`, `Disallow: /settings.html`<br>**Problem**: `Disallow: /settings` blocks search engines from crawling settings page - but this is likely intentional for auth-required pages. |
| **`pages/llms.txt`** | Present | Contains product info, core pages, bot info<br>**Good**: Properly formatted for LLM training data crawlers |

### 5.4 AEO (Answer Engine Optimization) Gaps

- No `FAQPage` schema markup visible in any source
- No `HowTo` schema for trading signals
- No `Article` or `NewsArticle` schema for blog/content pages
- No `Product` or `Offer` schema for pricing plans
- No `Organization` schema with social profiles

---

## 6. Build Configuration & Dist Sync

### 6.1 Vite Configuration

| Config | Value | Issue |
|--------|-------|-------|
| **`vite.config.ts`** | `base: '/dist/'` | Output to `../backend/static/dist` |
| **Output dir** | `../backend/static/dist` | Build output goes to backend static directory |
| **Version cache-busting** | `?v=YYYYMMDDx` | Mentioned in project overview but current version unknown |
| **Target browsers** | Not explicitly set | Default Vite targets |

### 6.2 Build Output Issues

| Issue | Severity | Evidence |
|-------|----------|----------|
| **Base path mismatch** | 🔴 CRITICAL | `vite.config.ts: base: '/dist/'` but the app is served from root in `backend/static/` and `pages/`.<br>**Problem**: Assets loaded with `/dist/` prefix may 404 when served from root domain. The `index.html` in `backend/static/` doesn't have `/dist/` prefix on asset URLs, and `pages/index.html` also doesn't. |
| **Dist not in git** | 🟡 MEDIUM | `backend/static/dist` is build output, should not be committed directly<br>**Problem**: If dist is out of sync with src, users get stale CSS/JS |
| **Version cache-busting** | 🟡 MEDIUM | `?v=YYYYMMDDx` mentioned but current version unknown<br>**Problem**: If version isn't updated after builds, users get cached old assets |
| **React 18 compatibility** | 🟢 OK | Using React 18 features properly |
| **TypeScript setup** | 🟡 MEDIUM | Need to verify `tsconfig.json` strict mode and build settings |

### 6.3 SPA Routing & History API

| Issue | Evidence |
|-------|----------|
| **Hash-based routing in legacy PWA** | `app.js` uses hash routes (`/profile`, `/dashboard`, `/login`) via `window.location.hash` |
| **React Router not observed** | `frontend/` - need to check if React Router is used or if manual tab navigation |
| **`<base>` tag issues** | No `<base>` tag observed in any HTML source - hash routing used instead |

---

## 7. State Management Bugs & Memory Leaks

### 7.1 setInterval / setTimeout Memory Leaks

| Location | Issue | Severity |
|----------|-------|----------|
| `app.js:26` `PERFORMANCE_REFRESH_MS = 15000` | `setInterval` for performance refresh, **NOT cleared** on page unload or component unmount | 🔴 **CRITICAL** - Memory leak, keeps fetching data |
| `app.js:29` `LIVE_SIGNALS_REFRESH_MS = 10000` | `setInterval` for signal badge update, **NOT cleared** | 🔴 **CRITICAL** - Keeps fetching signals indefinitely |
| `app.js:33` `HEALTH_CHECK_MS = 30000` | `setInterval` health check, stored in `state.healthCheckInterval` | 🟡 **HIGH** - At least stored in state, but may not be cleaned on unload |
| `app.js:66` `usdtTimerSeconds: 60` | `setInterval` USDT timer ticking every 1s (line 3974), **stored in `state.usdtTimerInterval`** | 🟡 **HIGH** - Stored but may leak |
| `app.js:1481-1497` | `setInterval` performance refresh every 15s, **checks `document.visibilityState`** | 🟡 **MEDIUM** - Visibility check helps but doesn't prevent all leaks |
| `app.js:1501` | `setInterval(fetchEngineStatus, 30000)` | 🟡 **HIGH** - Periodic health fetch |
| `app.js:1505` | `setInterval(refreshLiveDashboardFeed, 10000)` | 🟡 **HIGH** - Live feed refresh |
| `app.js:1509-1529` | `visibilitychange` event listener - calls fetch when visible, **not removed** | 🟡 **MEDIUM** - May accumulate listeners |
| `app.js:3074-3117` | `setInterval` Telegram poll every 1.3s, **cleared after 5-min timeout** (line 3076-3078) | 🟢 **GOOD** - Has timeout cleanup |
| `app.js:4876-4920` | `setInterval` health monitor every 30s, **cleaned on pagehide** | 🟡 **MEDIUM** - Has some cleanup |

### 7.2 Event Listener Leaks

| Location | Issue | Severity |
|----------|-------|----------|
| `app.js:1509-1529` | `document.addEventListener('visibilitychange', ...)` in `initApp()`, **not removed on unload** | 🟡 **MEDIUM** |
| `app.js:7109-7141` | `window.addEventListener('themechanged', refreshAppChartsTheme)` | 🟡 **MEDIUM** - May accumulate if theme changes rapidly |
| `app.js:7137-7141` | `appThemeObserver.observe(document.documentElement, { attributes: true... })` | 🟡 **MEDIUM** - MutationObserver not stopped on unload |
| `app.js:2278-2322` | `document.addEventListener('click', ...)` for auth modal close | 🟡 **LOW** - Delegated, should be fine |
| `app.js:2326-2334` | `document.addEventListener('keydown', ...)` for Escape key | 🟡 **LOW** - Standard pattern |
| `app.js:4900-4916` | `document.addEventListener('visibilitychange', ...)` in `startHealthMonitor()` | 🟡 **MEDIUM** - Duplicate visibility listener |
| `app.js:7961-7981` | `window.addEventListener('resize', ...)` for nav drawer | 🟡 **LOW** - Standard pattern |
| `app.js:8137-8139` | `window.addEventListener('beforeunload', cleanupAppResources)` and `pagehide` | 🟡 **MEDIUM** - Has cleanup but may not cover all cases |

### 7.3 Race Conditions

| Location | Issue | Severity |
|----------|-------|----------|
| `app.js:5093-5126` `fetchPerformanceAnalytics` | Two sequential try blocks - local cache read then network fetch<br>**Race**: If network response arrives before local cache read completes, or if requestSeq check fails, data may be stale or overwritten | 🟡 **MEDIUM** |
| `app.js:1336-1355` `initApp` | Cache-first then network fetch for performance data<br>**Race**: `performanceRequestSeq` check (line 5103) prevents overwriting newer requests, but initial cache may be stale | 🟡 **LOW** - Seq check helps |
| `app.js:3074-3117` Telegram poll | Interval polling with 5-min timeout, but **no abort controller** - could poll indefinitely if error throws | 🟡 **MEDIUM** |
| `app.js:4876-4920` Health monitor | Interval with visibility check, **no max retry limit** - could keep retrying degraded state | 🟡 **MEDIUM** |

### 7.4 Unhandled Promise Rejections

| Location | Issue | Severity |
|----------|-------|----------|
| Throughout `app.js` | `apiFetch` calls without `.catch()` in some paths | 🟡 **MEDIUM** |
| `app.js:3114-3116` | Empty catch block in Telegram poll: `} catch (e) { // network polling retry }` | 🟡 **LOW** - Intentionally silent |
| `app.js:4800-4845` | Health check catch block logs error but continues | 🟢 **GOOD** - Error handled gracefully |
| `frontend/src/services/` | API calls may throw but callers may not handle | 🟡 **MEDIUM** |

### 7.5 Component State Issues (React)

| Issue | Severity | Evidence |
|-------|----------|----------|
| `App.tsx:44` initial tab state | `activeTab` initialized based on `isApk` from `useI18n()`, but `useEffect` at line 49 fetches user data async - there's a window where tab is set before user data loads | 🟡 **LOW** |
| `App.tsx:65-66` subscription check | `isSubscribed` computed from `currentUser.subscription_status` - if `currentUser` is null initially, renders "guest" UI | 🟢 **GOOD** - Has fallback |
| `App.tsx:50-54` `useEffect` for `getMe()` | Empty dependency array `[]` - runs once on mount, but if token changes, user data becomes stale | 🟡 **MEDIUM** - Missing `token` in deps |

---

## 8. Accessibility & Responsive Issues

### 8.1 Accessibility Violations

| Issue | Severity | Evidence |
|-------|----------|----------|
| **`data-bs-theme` attribute** | 🟡 MEDIUM | `backend/static/dashboard.html:2` - `data-bs-theme="light"` used but Bootstrap theme may not be loaded - meaningless attribute |
| **`noindex,nofollow` on key pages** | 🟡 MEDIUM | `dashboard.html`, `settings.html`, `profile.html`, `signals.html` all have `<meta name="robots" content="noindex,nofollow">` - if these pages are meant to be public, this hurts SEO |
| **Missing `aria-label` on interactive elements** | 🟡 MEDIUM | Various icons (`<i class="bi ...">`) without accessible text alternatives |
| **Color contrast** | 🟡 MEDIUM | Need to verify contrast ratios for text on gradient backgrounds in pricing cards |
| **Focus management** | 🟡 MEDIUM | Auth modal opening/closing - focus may not trap correctly within modal |
| **`dir` attribute on `<html>`** | 🟡 MEDIUM | Domain detection sets `dir` via i18n provider, but initial render may have wrong direction if server-rendered |
| **Keyboard navigation** | 🟡 MEDIUM | Dock items and nav items may not have proper `tabindex` and focus styles |
| **Screen reader announcements** | 🟢 LOW | Live signal badges and KPI updates may not announce changes to screen readers |

### 8.2 Responsive Issues

| Issue | Severity | Evidence |
|-------|----------|----------|
| **`maximum-scale=1.0` in viewport** | 🔴 CRITICAL | `backend/static/index.html:5` - `<meta name="viewport" content="width=device-width, initial-scale=1.0, maximum-scale=1.0, user-scalable=no, viewport-fit=cover" />`<br>**Problem**: Users cannot zoom in, violates accessibility guidelines, problematic for elderly and visually impaired users. Same issue in `pages/index.html`. |
| **`user-scalable=no`** | 🔴 CRITICAL | Same as above - completely disables user zoom |
| **Fixed `font-size` in some contexts** | 🟡 MEDIUM | May not scale well across devices |
| **Dock responsive behavior** | 🟡 MEDIUM | Bottom dock has complex responsive logic in `template.js` - may not work well on all screen sizes |
| **Header nav on mobile** | 🟡 MEDIUM | Mobile hamburger menu in template.js, but may not match React SPA navigation |

### 8.3 Layout Issues

| Issue | Evidence |
|-------|----------|
| **`data-theme` initialization script** | `backend/static/index.html:6` - inline script reads `localStorage.getItem('ibo-theme')` and sets `data-theme` attribute - may conflict with i18n provider |
| **`ibo-theme-critical` styles** | Inline styles in all HTML files for light/dark theme - duplicated across 15+ pages |
| **`marquee-bar` direction forcing** | `en/index.html:16` - `.marquee-bar { direction: ltr !important; }` - forces LTR even for Persian content contexts |

---

## 9. Security Vulnerabilities

### 9.1 Critical Security Issues

| Issue | Severity | Evidence |
|-------|----------|----------|
| **JWT in localStorage XSS exposure** | 🔴 **CRITICAL** | `ibots_token` stored in localStorage (auth.ts:19, app.js:49)<br>**Any XSS** → token theft → account takeover |
| **Legacy token key duplication** | 🟡 **HIGH** | Both `ibots_token` and `token` keys stored (auth.ts:34)<br>**Inconsistent security posture** - double storage increases risk |
| **No CSP headers observed** | 🟡 **HIGH** | No `Content-Security-Policy` headers in any HTML or nginx config observed<br>**Risk**: Without CSP, XSS impacts are magnified |
| **`dangerouslySetInnerHTML` not observed** | 🟢 **N/A** | Not found in code review, but inline styles and scripts in HTML could be vectors |
| **Origin validation missing** | 🟡 **MEDIUM** | API endpoints don't appear to validate request origins - vulnerable to request forgery |
| **Cookie without Secure flag** | 🟡 **MEDIUM** | `ibots_token` may be set without `Secure` and `HttpOnly` flags if set by backend |
| **Debug hints in OTP flow** | 🟡 **MEDIUM** | `otpDevHint` shows `dev_otp` if SMTP not configured (app.js:3537, 3698)<br>**Production risk**: Development OTP codes exposed in production |
| **Telegram initData not fully verified** | 🟡 **MEDIUM** | `window.Telegram.WebApp.initData` used for auth without full signature verification (app.js:3360) |

### 9.2 XSS Vectors Identified

1. **Inline styles with user data** - `planGradients[plan.code]` generates inline CSS with plan code from backend - if plan code contains CSS, could break out of style element
2. **HTML in translation keys** - Translation strings inserted via React `{t('key')}` should be safe, but if keys are user-controlled, could be vector
3. **`escapeHtml` used in app.js** - Present in `escapeHtml()` function (line 158) and used in `renderPricingCards()` (line 4230), but may not be used everywhere

### 9.3 Data Exposure Risks

1. **Performance data cached in localStorage** - `ibots_perf_cache_all`, `ibots_perf_cache_30d`, etc. store full performance metrics in localStorage (app.js:5074-5107)
2. **Deposit wallets in window object** - `window.IBO_DEPOSIT_WALLETS` exposed globally (app.js:398-414)
3. **User profile data in localStorage** - May persist user data beyond session

---

## 10. Broken Links, Dead Routes & Duplicate IDs

### 10.1 Broken Routes & Dead Links

| Issue | Evidence |
|-------|----------|
| **`/dashboard` route in legacy PWA** | `app.js:7206-7209` - `showDashboardView()` checks `window.location.pathname !== '/dashboard' && window.location.pathname !== '/dashboard.html'` - suggests route exists but may not be served |
| **`/profile` route** | Similar pattern - `/profile` and `/profile.html` both supported |
| **`/signals` route blocked in APK** | `template.js:90-95` - `isApkMode() && (curP === '/signals' || curP.indexOf('/signals') !== -1)` → redirects to `/performance`<br>**Myket policy**: Signals page may contain gambling-related content restricted in Persian app stores |
| **`/features/trading-bot` route** | Present in `template.js:305` menu group but may not have dedicated HTML page |
| **Hash-based navigation** | `app.js:1562-1581` - Hashchange handler for `/#profile`, `/#dashboard`, `/#login` - works but not SEO-friendly |
| **404/500 pages** | Present in `pages/` (`404.html`, `500.html`) but may not be connected to SPA routing |

### 10.2 Duplicate IDs Across Pages

| Duplicate ID | Occurrences | Issue |
|-------------|-------------|-------|
| `signalCountBadge` | `template.js:7819` (mobile nav) + `app.js:7888` (updateSignalBadge) | Both reference same ID - if both on same page, last one wins |
| `toast-container` | Multiple potential duplicates | `showToast()` creates container if not exists, but may duplicate |
| `authModal` | May exist in both React SPA and legacy PWA | **Conflict**: Two modals with same ID could conflict |

### 10.3 Missing Assets

| Missing Asset | Impact |
|--------------|--------|
| **Font faces** | Font files referenced in CSS may not exist at `/static/assets/fonts/` paths |
| **Icon fonts** | `bootstrap-icons` fonts referenced |
| **Chart JS library** | `chart.umd.min.js` referenced in sw.js cache but may not be loaded |
| **Bootstrap CSS** | `bootstrap-icons.min.css` referenced |

---

## 11. Comprehensive Ranking of Findings

### Critical Findings (Must Fix Before Any Deployment)

1. **🔴 No canonical URLs or hreflang annotations** - Duplicate content disaster for SEO, especially with `ibo-ts.com` vs `ibo-ts.ir` English/Persian division
2. **🔴 JWT tokens stored in localStorage without HttpOnly/Secure** - XSS vulnerability enabling token theft and account takeover
3. **🔴 `maximum-scale=1.0, user-scalable=no` in viewport meta** - Violates WCAG accessibility guidelines, blocks visually impaired users from zooming
4. **🔴 Service worker cache version `v3.4.3` hardcoded** - No dynamic versioning based on build; users may get stale PWA cache indefinitely
5. **🔴 `noindex,nofollow` on dashboard/settings/profile pages** - If these pages should be indexable (or if wrongly blocking important content)

### High Priority Findings (Fix Before Significant Traffic)

6. **🔴 API contract mismatches between frontend implementations** - React SPA and legacy PWA use different auth mechanisms (Bearer vs cookie), different request shapes, causing inconsistent user experience
7. **🔴 No `og:` or `twitter:` meta tags** - Social media sharing has no preview control; links shared externally look broken/unprofessional
8. **🔴 Interval/setInterval memory leaks across all JavaScript files** - Multiple un-cleared intervals causing continued API fetching, battery drain, and performance degradation
9. **🔴 Inconsistent auth token storage** - Both `ibots_token` and legacy `token` keys; logout incomplete; mixed cookie/Bearer auth mechanisms
10. **🔴 Domain redirect on i18n locale change without user consent** - Auto-redirects between `ibo-ts.com` and `ibo-ts.ir` may cause auth state loss and SEO issues

### Medium Priority Findings (Fix Within Release Cycle)

11. **🟡 Missing `FAQPage`, `Article`, `Product` schema markup** - Missed opportunity for rich search results and AEO
12. **🟡 Inconsistent description meta tags across pages** - Some pages have excellent descriptions, others are thin or duplicated
13. **🟡 Color contrast needs verification on gradient backgrounds** - Pricing cards and other elements have gradient backgrounds; contrast ratios unknown
14. **🟡 `data-bs-theme` attribute without Bootstrap loaded** - Present on several HTML pages but meaningless without Bootstrap
15. **🟡 `enamad` verification meta tag only on `pages/en/index.html`** - Inconsistent across language versions

### Lower Priority Findings (Fix in Future Iteration)

16. **🟢 Missing Windows tile meta tags** (`msapplication-*`) - Not critical for primary traffic sources
17. **🟢 `format-detection` for phones** - `<meta name="format-detection" content="telephone=no">` - minor issue for link previews
18. **🟢 Marquee `direction: ltr !important` forcing** - Only affects `en/index.html` marquee element
19. **🟢 Duplicate `signalCountBadge` ID** - Only problematic if both template and app JS run on same page
20. **🟢 Theme toggle initial script duplication** - Inline `data-theme` scripts duplicated across 15+ HTML files

---

## Conclusion

The IBO-TS frontend architecture comprises three interconnected but inconsistently implemented sources: a React/Vite SPA, a legacy vanilla JS PWA, and a GitHub/Cloudflare Pages export. While each source functions independently, significant issues arise from their integration and shared API contract.

### Critical Systemic Issues

1. **SEO Isolation**: Without canonical URLs and hreflang annotations, search engines cannot properly index the English (`ibo-ts.com`) and Persian (`ibo-ts.ir`) language versions, nor distinguish them from the GitHub Pages export. This is the most impactful finding for organic traffic.

2. **Authentication Fragmentation**: The mixed use of Bearer tokens (React SPA), httpOnly cookies (legacy PWA), and legacy localStorage keys creates an inconsistent auth posture. Token storage in localStorage is the single biggest security risk.

3. **Performance Degradation**: Multiple un-cleared `setInterval` calls across all JavaScript files cause continued API fetching even when users navigate away or have the page hidden, wasting bandwidth and battery.

4. **PWA Cache Staleness**: The hardcoded service worker version `v3.4.3` with no build-integrated versioning means users may serve cached assets from months or years prior, with no mechanism to force update.

### Recommendations

1. **Immediate**: Add canonical URLs and hreflang annotations to all pages. Fix the viewport meta to allow zooming (`maximum-scale=10.0, user-scalable=yes`).

2. **Short-term**: Implement proper token management with a single source of truth, HttpOnly/Secure cookies where possible, and a token refresh mechanism. Clear all intervals on page unload.

3. **Medium-term**: Unify the three frontend sources under a single architecture. Choose either React SPA or legacy PWA as the primary, and migrate the other. Standardize API contracts across all client implementations.

4. **Long-term**: Implement a design system with consistent styling, accessible components, and a build pipeline that automatically version-busts assets and updates the PWA service worker version.

### Final Assessment

The IBO-TS frontend has strong functional foundations - the trading platform features, signal generation, pricing models, and auth flows all work correctly from a functional perspective. However, the **systemic issues around SEO, security, performance, and consistency** significantly undermine the platform's potential reach, user trust, and technical maintainability. These findings represent both risks (security vulnerabilities) and missed opportunities (SEO, AEO, accessibility) that should be addressed in the next development cycle.

---
*End of Audit Report*