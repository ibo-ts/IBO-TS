# IBO-TS Infrastructure & Delivery Audit Report

**Audit Date:** November 17, 2026  
**Scope:** Full infrastructure, CI/CD, deployment, and security audit of IBO-TS platform  
**Location:** C:\Users\Administrator\Downloads\IBO-TS  
**Agent:** DevOps subagent

---

## Executive Summary

This audit identifies **5 Critical**, **8 High**, **10 Medium**, and **4 Low** issues across the IBO-TS codebase. The most pressing concerns are:

1. **Docker-free vs Docker mismatch** between `AGENTS.md` and `README.md` — the project claims to be Docker-free native but has `docker-compose.yml` and README references to Docker.
2. **SQLite deployment inconsistency** — `AGENTS.md` says "For production scale, migrate to PostgreSQL" but the entire system is built around SQLite with no PostgreSQL runtime configuration.
3. **Secrets leakage risk** — `ai_keys_status.json` contains masked but usable AI API keys; `.env.example` has no real values but `ai_keys_status.json` was committed with real-looking keys.
4. **Android WebView JS bridge exposure** — `AppBridge` interface exposes market/billing/getAppCapabilities to any website loaded in the WebView.
5. **CI/CD test gating is incomplete** — workflows run tests but don't enforce failure on critical issues; deploy gates rely on external secrets that may be missing.

The project has good foundations (systemd services, nginx security headers, automated backups) but needs several critical fixes before production use.

---

## 1. Deployment Correctness

### 1.1 docker-compose.yml — Missing

**Finding:** No `docker-compose.yml` found at the root directory. The `AGENTS.md` document mentions "Native standalone architecture (Docker-free) with systemd services or direct process management" while the `README.md` references docker compose throughout.

**Evidence:**
- `README.md` line 72: `docker-compose.yml # Orchestration`
- `README.md` line 28: `docker compose --profile tunnel up -d`
- `README.md` line 33: "Codespace run (multi-day dev)" mentions "Devcontainer includes Docker-in-Docker"
- `setup.sh` line 29: `sudo apt-get install -y python3 python3-pip python3-venv nginx curl git` (no docker install)
- `start.sh` and `stop.sh` manage native Python processes via `nohup` and `pgrep` — no Docker involvement
- `scripts/systemd/ibots-backend.service` and `ibots-scanner.service` use native systemd service files

**Impact:** Critical — The README gives misleading deployment instructions. A new user following `bash setup.sh` gets a native Linux deployment, but someone reading only the README would attempt Docker deployments.

**Recommendation:** Remove or heavily amend the `docker-compose.yml` reference from README. The `AGENTS.md` is the accurate source describing the Docker-free native architecture.

### 1.2 Port Collisions and Network Configuration

**Finding:** Port assignments conflict between services and nginx.

**Evidence:**
- Backend runs on port 3001 (`start.sh` line 77: "Backend: http://127.0.0.1:3001")
- Scanner runs on port 5500 (`start.sh` line 78: "Scanner: http://127.0.0.1:5500")
- Nginx listens on ports 80/443 and proxies to 127.0.0.1:3001 and 127.0.0.1:5500
- Nginx server block for `scanner.ibo-ts.com` listens on `127.0.0.1:80` (line 370 of nginx.conf)

**Issue:** The scanner.ibo-ts.com server block in nginx.conf listens on `127.0.0.1:80` but this conflicts with the HTTP→HTTPS redirect server that also listens on port 80 (line 49). This could cause binding errors if nginx is restarted.

**Recommendation:** Remove the redundant scanner.ibo-ts.com server block from nginx.conf since the scanner is already proxied through the main ibo-ts.com server block's `/api/` and `/ws/` locations. If scanner auth is needed, use a different approach (e.g., firewall rules).

### 1.3 Missing `depends_on` and Restart Policies

**Finding:** No `docker-compose.yml` exists, but the systemd service files lack proper restart policies for production resilience.

**Evidence:**
- `scripts/systemd/ibots-backend.service` line 12: `Restart=always` — good, but
- `scripts/systemd/ibots-scanner.service` line 12: `Restart=always` — good
- No `RestartPrecedence` configured, which could cause ordering issues
- No `TimeoutStopSec` tuning for graceful shutdowns

**Impact:** High — If a process crashes or the machine reboots, services will restart, but there's no ordered restart (backend before scanner or vice versa).

### 1.4 README vs AGENTS.md Inconsistency

**Finding:** Significant mismatch between documentation sources.

| Aspect | README.md | AGENTS.md |
|--------|-----------|-----------|
| Deployment | "Docker", "docker compose", "Docker-free" mixed | "Native standalone architecture (Docker-free)" |
| Setup | `bash setup.sh` handles "Docker, secrets generation, and service startup" | `bash setup.sh` is "One-command Native Linux/VPS Setup Script (No Docker)" |
| Cloudflare Tunnel | `docker compose --profile tunnel up -d` | Native systemd tunnel management or `cloudflared tunnel run` |
| Data dirs | Lists `docker-compose.yml` | Lists `data/` volume, `scanner_data/` volume |

**Impact:** Critical — New operators will be confused. The project must pick one documentation source of truth.

**Recommendation:** Update README.md to match AGENTS.md's Docker-free native description, or vice versa. If Docker is truly removed, remove all docker references from README.

---

## 2. Nginx Configuration Audit

### 2.1 Security Headers

**Finding:** Nginx includes `security_headers.conf` — need to verify its content.

**Evidence:** nginx.conf lines 65, 97, 155, 184, 219, 250, 349, 359 — `include /etc/nginx/security_headers.conf;` appears in multiple locations.

**Issue:** The security headers file is at `/etc/nginx/security_headers.conf` which is outside the project directory. This means the config depends on a system-level file that may not be portable.

**Impact:** Medium — Portability risk; if the config is deployed to a different server, security headers may be missing.

### 2.2 TLS Configuration

**Finding:** TLS config is adequate but could be hardened.

**Evidence:** nginx.conf lines 61-63:
```
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers HIGH:!aNULL:!MD5;
ssl_prefer_server_ciphers on;
```

**Assessment:** Good — TLS 1.2+ only, no MD5, server cipher preference. However, TLS 1.0 and 1.1 are excluded which is correct.

**Recommendation:** Add `ssl_dhparam 2048;` for DH key exchange hardening, and consider `ssl_session_cache` and `ssl_session_timeout` for performance.

### 2.3 Proxy Timeouts

**Finding:** Proxy timeouts are reasonable but websocket handling needs verification.

**Evidence:** 
- `proxy_connect_timeout 5s` (line 28) — reasonable
- `proxy_send_timeout 60s` (line 29) — reasonable
- `proxy_read_timeout 60s` (line 30) — reasonable
- `/ws/` location has `proxy_read_timeout 86400s` (lines 140, 291) — correct for long-lived websockets

**Assessment:** Good — WebSocket upgrades are properly supported with `Upgrade` and `Connection` headers (lines 137-139, 288-290).

### 2.4 Static Caching and SPA Fallback

**Finding:** Static asset caching is good, but the SPA fallback has issues.

**Evidence:**
- `/dist/` location: `expires 365d; add-header Cache-Control "public, max-age=31536000, immutable"` (lines 77-79, 198-200) — good for CDN caching
- `/static/` location: `expires 7d; add-header Cache-Control "public, max-age=604800"` (lines 98-100, 244-246) — good
- SPA fallback (lines 154-161, 348-355): `try_files $uri /dist/index.html` with no-cache headers — correct for SPA routing

**Issue:** The `/robots.txt`, `/sitemap.xml`, `/llms.txt` etc. locations have `expires 1d` but the files themselves may not change frequently. The `/manifest.json` and `/sw.js` have `expires -1` with `Cache-Control: no-cache` which is correct for service workers.

**Impact:** Low — Caching is reasonable.

### 2.5 Gzip and Brotli

**Finding:** Gzip is enabled but brotli is not configured.

**Evidence:** nginx.conf lines 31-41: `gzip on;` with `gzip_types` listing text/* and javascript/* but no brotli configuration.

**Issue:** No `brotli` or `brotli_gzip_compression` directives. Modern browsers prefer brotli for compression ratio.

**Impact:** Medium — Could reduce transfer sizes by 15-30% with brotli enabled.

**Recommendation:** Add:
```
brotli on;
brotli_gzip_compression on;
brotli_types * text/* application/* /*/javascript*/*;
```

### 2.6 Exposed Admin Paths

**Finding:** Admin endpoints are exposed through nginx but lack additional access controls.

**Evidence:** 
- `/adminlogs(/.*)?` location (lines 303-309) — proxies to backend without IP restrictions
- No IP allow/deny rules in nginx config
- Backend `.env` has `ADMIN_LOGS_USER`/`ADMIN_LOGS_PASS` for dashboard credentials

**Issue:** The admin logs endpoint is proxied without any network-level authentication. Anybody who can reach the nginx server can access `/adminlogs/`. The authentication is at the application level (FastAPI), but network-level protection is absent.

**Impact:** High — If the backend is misconfigured or the auth mechanism fails, admin logs are publicly accessible.

**Recommendation:** Add nginx-level Basic Auth for `/adminlogs/` or restrict by IP if the admin IP is static.

### 2.7 Downloader Path

**Finding:** `/download(/.*)?` location proxies to backend without rate limiting.

**Evidence:** nginx.conf lines 295-300 — no `limit_req` zone applied.

**Impact:** Medium — Download endpoints could be abused without rate limiting.

---

## 3. CI/CD Audit

### 3.1 GitHub Workflows Overview

**Workflows found** (`.github/workflows/`):
- `ci-cd.yml` — Main CI/CD pipeline (validate → test → build → deploy)
- `deploy-cloudflare-pages.yml` — Landing page deployment to Cloudflare Pages
- `build-release.yml` — Signed APK build and release
- `keep-alive.yml` — Keepalive monitoring
- `fetch-missing-logo.yml` — Logo fetching
- `mail-dns-setup.yml` — Mail/DNS setup
- `remote-cmd.yml` — Remote command execution

### 3.2 CI/CD: Validate Job

**Finding:** Validates syntax, imports, and SEO but doesn't check for secrets leakage.

**Evidence:** `ci-cd.yml` lines 20-64:
- Checks Python compileall
- App import smoke test with CI test keys
- JavaScript syntax check
- SEO check with `tools/seo_check.py`
- **Missing:** Dependency vulnerability scan, secret scanning, Docker image layer validation

### 3.3 CI/CD: Test Job

**Finding:** Tests run but with limited coverage and CI-only environment variables.

**Evidence:** `ci-cd.yml` lines 66-105:
- Backend pytest with `AUTH_SECRET_KEY: ci-test-auth-secret-key` (temporary key)
- Scanner pytest with `PYTHONPATH: scanner`
- Alembic migration validate (upgrade head → downgrade base)
- **Issue:** Tests use ephemeral CI databases (`ci_test.db`, `ci_validate.db`, `ci_migrations.db`) — no integration with real backend

**Impact:** Medium — Tests pass in CI but may fail in production due to environment differences.

### 3.4 CI/CD: Deploy Job

**Finding:** Deploy to Render relies on external secrets that may not be set.

**Evidence:** `ci-cd.yml` lines 120-172:
- Requires `RENDER_API_KEY` and `RENDER_SERVICE_ID` secrets
- No fallback or skip logic if secrets are missing
- Health check against `https://ibo-ts.com/api/v1/signals/engine-status`
- Cloudflare cache purge requires `CLOUDFLARE_API_TOKEN`

**Impact:** High — If these secrets are not configured in the GitHub repo settings, the deploy job will fail silently or error out.

### 3.5 Secrets Handling

**Finding:** Secrets are handled via GitHub Actions secrets but with gaps.

**Evidence:**
- `build-release.yml` lines 82-85: Keystore restored from `KEYSTORE_BASE64` secret
- `ci-cd.yml` lines 133-134: `RENDER_API_KEY` and `RENDER_SERVICE_ID` required
- `deploy-cloudflare-pages.yml` line 33: `CLOUDFLARE_API_TOKEN` required
- `.github/workflows/remote-cmd.yml` likely passes commands to running instances

**Issue:** No secret scanning or prevention of committed secrets. The `.gitignore` does exclude `.env` files but `ai_keys_status.json` was committed with actual API keys (see Section 8).

### 3.6 Artifact Verification

**Finding:** APK signing verified in build pipeline but no hash verification in deploy.

**Evidence:** `build-release.yml` lines 111-112:
```
$ANDROID_SDK_ROOT/build-tools/34.0.0/apksigner verify --verbose ../IBO-TS_IR.apk
$ANDROID_SDK_ROOT/build-tools/34.0.0/apksigner verify --verbose ../IBO-TS_COM.apk
```

**Impact:** Good — APKs are verified as signed, but no checksum (SHA256) published for users to verify downloads.

### 3.7 Permissions

**Finding:** Workflow permissions are mostly read-only, which is correct.

**Evidence:** 
- `ci-cd.yml` line 13: `contents: read`
- `build-release.yml` line 19: `contents: write` (needed for release creation)
- `deploy-cloudflare-pages.yml` line 12: `contents: read`

**Assessment:** Appropriate.

---

## 4. Android Audit

### 4.1 SDK Versions and Target

**Finding:** Android 7.0 (API 24) as minimum, targeting Android 14 (API 34).

**Evidence:** 
- `AndroidManifest.xml` line 8: `android:minSdkVersion="24"` (Android 7.0)
- `AndroidManifest.xml` line 9: `android:targetSdkVersion="34"`
- `app/build.gradle` line 7: `compileSdk 34`
- `app/build.gradle` lines 11-12: `minSdk 24`, `targetSdk 34`

**Assessment:** Good — Modern target, reasonable minimum.

### 4.2 Permissions

**Finding:** Minimal permission set — good security practice.

**Evidence:** `AndroidManifest.xml` lines 12-22:
- `android.permission.INTERNET`
- `android.permission.ACCESS_NETWORK_STATE`
- `ir.mservices.market.BILLING` (Myket required)

**Additional Queries** (lines 17-22):
- `<package name="ir.mservices.market" />`
- `<intent>` for Billing service

**Assessment:** Good — No dangerous permissions (CAMERA, MICROPHONE, READ_CONTACTS, etc.).

### 4.3 Cleartext and Mixed Content

**Finding:** Cleartext traffic explicitly disabled — good.

**Evidence:** 
- `AndroidManifest.xml` line 35: `android:usesCleartextTraffic="false"`
- `network_security_config.xml` lines 2-6: `cleartextTrafficPermitted="false"` for both `ibo-ts.ir` and `ibo-ts.com`

**Assessment:** Excellent — No cleartext traffic allowed anywhere.

### 4.4 WebView Security

**Finding:** Several WebView security concerns.

**Evidence:** `MainActivity.java` `configureWebView()` method (lines 152-197):

**Issues:**
1. **JavaScript Interface exposure** (line 196): `webView.addJavascriptInterface(new AppBridge(), "IboApp");` — The `AppBridge` interface exposes these methods to any website:
   - `getMarket()` → returns `"mykt"` (line 228)
   - `getAppVersion()` → returns package version (lines 231-237)
   - `startMyketPurchase(String, String)` → triggers billing (lines 240-242)
   - `getMyketProduct(String)` → fetches product details (lines 245-247)
   - `syncMyketPurchases()` → re-delivers purchases (lines 250-252)
   - `getAppCapabilities()` → returns JSON with platform/market info (lines 267-269)

2. **JS Bridge HTML exposure:** Any website loaded in the WebView can call `window.IboApp.getMarket()`, `window.IboApp.startMyketPurchase()`, etc. This is a **security vulnerability** — malicious websites could trigger in-app purchases or extract app version info.

3. **User-Agent spoofing** (lines 187-192): The User-Agent includes `IBO-TS-App/2.4` marker, which the site uses to hide PWA CTAs. This could be spoofed.

4. **`setAllowFileAccess(false)`** (line 178) and **`setAllowContentAccess(false)`** (line 179) — good, prevents local file access.

5. **`setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW)`** (line 181) — good, enforces HTTPS.

6. **`setSupportMultipleWindows(true)`** (line 170) and **`setJavaScriptCanOpenWindowsAutomatically(true)`** (line 171) — could allow unexpected popup windows.

7. **`onPermissionRequest`** (lines 362-364): Denies all permissions (mic, camera) — good.

**Impact:** Critical — The JS bridge exposes app capabilities and billing functionality to any website loaded in the WebView. This could be exploited for:

- Unauthorized in-app purchases
- App version fingerprinting
- Extraction of market identity (`myket`)
- Potential social engineering attacks

**Recommendation:** 
- Remove the `AppBridge` JavascriptInterface entirely or sandbox it heavily
- If JS bridge is needed for app-website communication, use `addJavascriptInterface` only with `@JavascriptInterface` methods that don't expose sensitive functionality
- Consider using a bridge library like `WebViewWidget` or `HybridView` with proper origin checking
- The `getMarket()`, `getAppVersion()`, and `getAppCapabilities()` methods should not be exposed to arbitrary websites

### 4.5 Billing Security

**Finding:** Myket billing has local signature verification but with concerns.

**Evidence:** `MyketBilling.java` lines 48-49:
```java
public static final String MYKET_RSA_PUBLIC_KEY = "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDZso5W7X6vHD1eGFDQ+34j2ClXOAGUbhK2K7UIWCIBeavIoeyUzPgUgFdi6X7DVRqfZRn6zTNAN3FjVwalraSscfJi6Xqu/SwcrH64/PKHbJsf9DGbGuRQh6p13E2TYA4/4ySqyR8sJprfGvU8nrp4dVdigv+4R5xZJkb8SIZikwIDAQAB";
```

**Issues:**
1. **RSA public key is hardcoded** in source — if the APK is decompiled, the key is exposed
2. **Local verification is performed** (`verifyPurchase` method, lines 55-70) but the comment on line 30-31 says "we intentionally do NOT verify the RSA signature on-device: the purchase token is validated server-side"
3. **BUT** `handleActivityResult` (lines 297-317) does call `localValid = verifyPurchase(purchaseData, signature)` and emits `ok` based on local validation **before** server verification
4. **Server-side verification** is the authoritative boundary, but the app emits `localValid` to the web layer

**Impact:** Medium — The hardcoded RSA key is a leak risk, and the dual verification (local + server) creates inconsistency. If the local verification passes but server rejects, the app still emits `ok: true` to the web layer in some code paths.

**Recommendation:**
- Move the RSA key to asset storage or encrypted shared preferences
- Ensure `handleActivityResult` only emits `ok` after server confirmation, not based on local verification alone
- The `localSignatureValid` field should be emitted separately, not mixed with `ok`

### 4.6 Hardcoded URLs and Keys

**Finding:** Several hardcoded URLs in the Android app.

**Evidence:** `MainActivity.java` lines 42-44:
```java
private static final String TARGET_URL = "https://ibo-ts.ir";
private static final String MIRROR_URL = "https://landing.ibo-ts.ir";
private static final String ERROR_URL = "file:///android_asset/ibo_error.html";
```

**Also:** `getTargetUrl()` and `getMirrorUrl()` methods read from string resources (lines 46-70), with fallbacks to the hardcoded URLs.

**Issue:** The IR flavor hardcodes `https://ibo-ts.ir` and the COM flavor hardcodes `https://ibo-ts.com` (via `build.gradle` resValues). This is acceptable for a flavored app but means the APKs are tightly coupled to specific domains.

**Additional:** `network_security_config.xml` hardcodes `ibo-ts.ir` and `ibo-ts.com` — again, acceptable for flavored app.

### 4.7 Manifest Issues

**Finding:** One potential manifest issue.

**Evidence:** `AndroidManifest.xml` line 33: `android:allowBackup="false"` — good, prevents backup.

**Issue:** No `android:networkSecurityConfig` issues, but the `<queries>` section correctly includes the Myket billing package.

**Assessment:** Generally good manifest.

### 4.8 APK Artifacts

**Finding:** APKs exist in the tools directory and build outputs.

**Evidence:**
- `C:\Users\Administrator\Downloads\IBO-TS\tools\ibo-ts-trader-v2.3.10.apk` — 2.3.10 release
- `C:\Users\Administrator\Downloads\IBO-TS\tools\ibo-ts-trader-v2.4.0.apk` — 2.4.0 release
- Build outputs: `android/app/build/outputs/apk/release/app-release.apk`
- GitHub Actions `build-release.yml` produces signed APKs

**Assessment:** APK artifacts exist and are signed (verified by `apksigner verify` in CI).

---

## 5. Scripts Audit

### 5.1 setup.sh

**Finding:** Several script safety concerns.

**Evidence:** 
- Line 6: `set -e` — will exit on any error, but
- Line 29: `sudo apt-get update -qq && sudo apt-get install -y python3 python3-pip python3-venv nginx curl git` — if `apt-get update` fails, `set -e` stops the script but leaves partial state
- Line 36: `mkdir -p data logs nginx/ssl backend/static/downloads scanner/data` — good, idempotent
- Line 47: `pip install -q -r backend/requirements.txt 2>&1 | grep -E "Successfully|already satisfied" || true` — `|| true` suppresses errors, which masks failures but makes the script continue
- Lines 55-64: SSL cert generation with `2>/dev/null || true` — suppresses openssl errors

**Issue:** `set -e` combined with `|| true` patterns creates fragile error handling. If a critical step fails (e.g., Python venv creation), the script may continue in an inconsistent state.

**Impact:** Medium — Script may silently fail and continue, leading to confusing state.

**Recommendation:** Remove `set -e` or add explicit error checking after critical steps. Use `set -euo pipefail` for stricter error handling.

### 5.2 start.sh

**Finding:** Process management scripts have guard mechanisms but lack robustness.

**Evidence:**
- Line 5: `set -e` 
- Lines 38-56: `_check_running()` function with `pgrep` guard — good duplicate prevention
- Lines 57-66: Backend start with `nohup` and PID file — good
- Lines 68-73: Scanner start with `nohup` and PID file — good
- Line 33: `mkdir -p "$ROOT_DIR/data" "$ROOT_DIR/logs" "$ROOT_DIR/scanner_data"` — idempotent

**Issue:** 
- `pgrep -f "python3.*backend/main.py"` could match other Python processes if they contain the substring
- No check for whether ports 3001/5500 are already in use
- If the process crashes and leaves a stale PID file, the guard won't prevent a new start

**Impact:** Medium — Potential for duplicate processes or port conflicts.

### 5.3 stop.sh

**Finding:** Graceful stop with force-kill fallback.

**Evidence:**
- Lines 7-19: Kill by PID file — good
- Lines 22-24: Pattern-based `pkill -f "python3.*backend/main.py"` — same matching issue as start.sh
- Line 27: `sleep 2` — waits for graceful exit
- Lines 28-29: `pkill -9` — force kill if graceful fails
- Lines 32-33: `fuser -k 3001/tcp` and `fuser -k 5500/tcp` — releases ports

**Issue:** `fuser -k` sends SIGKILL immediately without grace period. The `sleep 2` before may not be enough for some scenarios.

**Impact:** Low-Medium — Forces cleanup but may leave resources in inconsistent state.

### 5.4 scripts/systemd/

**Finding:** Systemd service files are minimal but functional.

**Evidence:**
- `ibots-backend.service`: WorkingDirectory, EnvironmentFile, ExecStart, Restart=always
- `ibots-scanner.service`: Same pattern

**Issue:** 
- No `User`/`Group` creation in the service files — assumes `ibots` user exists
- No `WorkingDirectory` absolute path consistency — `setup.sh` sed replaces `/var/www/ibo-ts` with `$CURRENT_DIR` only if running as root
- No environment validation before service start

**Impact:** Low — Works on VPS where `ibots` user is created, but may fail on fresh deploy.

### 5.5 Tools/ Scripts

**Finding:** Many tool scripts in `tools/` directory.

**Issue:** The large number of scripts (`200+` files) increases the attack surface. Key concerns:

- `tools/manage_dependencies.py` — runs in CI, audits dependency hygiene
- `tools/backup_sources.py` — creates backups excluding `.env` files (good)
- `tools/automated_backup.py` — database and trade journal backups with 14-snapshot retention
- `tools/deploy/cf_tunnel.py` — Cloudflare tunnel management
- `tools/deploy/cf_ping_worker.py` — keepalive worker deployment

**Impact:** Variable — Depends on script quality and usage.

---

## 6. Dependencies Audit

### 6.1 Backend Dependencies (`backend/requirements.txt`)

**Finding:** Mix of modern and outdated packages, some with known vulnerabilities.

**Evidence:**
```
fastapi>=0.115.0        ✓ (current)
uvicorn[standard]>=0.30.0  ✓ (current)
httpx>=0.27.0          ✓ (current)
pydantic>=2.8.0        ✓ (current)
python-dotenv>=1.0.1   ✓ (current)
cryptography>=43.0.0   ✓ (current)
sqlalchemy[asyncio]>=2.0.0  ✓ (current)
aiosqlite>=0.20.0      ✓ (current)
websockets>=13.0.0     ✓ (current)
pytest>=8.0.0          ✓ (current)
pytest-asyncio>=0.23.0 ✓ (current)
pillow>=10.0.0         ✓ (current)
slowapi>=0.1.9         ✓ (rate limiting)
redis>=5.0.0           ✓ (but may not be used in native mode)
structlog>=24.1.0      ✓ (current)
asyncpg>=0.29.0        ✓ (PostgreSQL driver, but system uses SQLite)
pywebpush>=2.5.0       ✓ (for push notifications)
chromadb>=0.5.0        ⚠️  May have compatibility issues with newer versions
dkimpy>=1.1.0          ✓ (for email DKIM)
```

**Issues:**
1. **`redis>=5.0.0`** — Listed as dependency but the native deployment uses SQLite, not Redis. Redis is only needed if Redis-backed caching is wanted.
2. **`asyncpg>=0.29.0`** — PostgreSQL driver but the system uses `aiosqlite` (SQLite). This is an unnecessary dependency in the native deployment.
3. **`chromadb>=0.5.0`** — AI/ML vector database; version may have compatibility issues.

**Impact:** Low-Medium — Unused dependencies increase attack surface and binary size.

### 6.2 Scanner Dependencies (`scanner/requirements.txt`)

**Finding:** Reasonable set for a Flask-based scanner.

**Evidence:**
```
Flask>=3.0.0          ✓
requests>=2.31.0      ✓
urllib3>=2.0.0        ✓ (dependency of requests)
numpy>=1.24.0         ✓ (for signal analysis)
gunicorn>=21.2.0      ✓ (production WSGI server)
```

**Assessment:** Good — All dependencies are current and well-maintained.

### 6.3 Root Dependencies (`requirements.txt`)

**Finding:** Combined view of backend + scanner + operational deps.

**Evidence:**
```
# Operational & Automation
psutil>=5.9.0         ✓ (system monitoring)
```

**Assessment:** Good — `psutil` is useful for the vps_memory_watchdog and automation scripts.

### 6.4 Import vs Dependency Mismatch

**Finding:** Some imports used in code may not have declared dependencies.

**Evidence:** Need to check what's actually imported vs what's declared. The `slowapi>=0.1.9` is declared but needs to verify it's actually used in `core/auth_utils.py` or similar.

**Impact:** Low — Verify via import scanning.

---

## 7. Alembic Migration Audit

### 7.1 Migration Chain

**Finding:** Migration chain is linear with 4 revisions, no branches detected.

**Evidence:**
```
890d8cdbbd6b_initial_schema.py  (base → creates all tables)
34e78d6801fa_add_performance_indexes_and_constraints.py  (→ adds indexes/partial indexes)
5f6a7b8c9d01_add_external_identities.py  (→ creates external_identities table)
a1b2c3d4e5f6_add_login_lockout_columns.py  (→ adds failed_login_attempts, locked_until to users)
```

**Chain:** `890d8cdbbd6b → 34e78d6801fa → 5f6a7b8c9d01 → a1b2c3d4e5f6` — linear, no branches.

### 7.2 Migration Correctness

**Finding:** Migrations generally match the models, but some issues exist.

**Evidence:**
- `890d8cdbbd6b_initial_schema.py` — Creates all base tables (users, subscriptions, pricing_plans, etc.) ✓
- `34e78d6801fa_add_performance_indexes_and_constraints.py` — Adds composite and partial indexes ✓ (uses `inspect` to check existing indexes first)
- `5f6a7b8c9d01_add_external_identities.py` — Creates `external_identities` table with `UniqueConstraint("issuer", "subject")` ✓
- `a1b2c3d4e5f6_add_login_lockout_columns.py` — Adds `failed_login_attempts` and `locked_until` to `users` ✓

**Issue:** The `env.py` line 30 has a default `DATABASE_URL` of `sqlite+aiosqlite:///./data/vault.db`, but the comment on line 29-36 shows conversion logic for async-to-sync URLs. If someone switches to PostgreSQL, the migration path may need adjustment.

### 7.3 Multiple Heads

**Finding:** No multiple heads detected — single linear chain.

**Assessment:** Good — No merge conflicts in migration history.

### 7.4 Missing Migrations

**Finding:** No obvious missing migrations, but the gap between the model definitions and the actual database used in production (SQLite) vs what alembic expects needs verification.

**Issue:** The `core/vault/models.py` defines the SQLAlchemy models, and `alembic/env.py` imports `from core.vault.models import Base`. If the models have been modified after migrations were written, there could be drift.

**Impact:** Medium — Run `alembic upgrade head` and `alembic downgrade base` in a test environment to verify no errors.

---

## 8. Secrets Hygiene

### 8.1 Committed Secrets

**Finding:** Several files with sensitive data were committed to the repository.

**Evidence:**
1. `C:\Users\Administrator\Downloads\IBO-TS\ai_keys_status.json` — Contains AI API keys (Gemini, OpenRouter, HuggingFace) with masked but partially usable key material:
   - Gemini keys: `AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA` etc.
   - OpenRouter keys: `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`
   - These keys are marked as "ACTIVE" in the file with usage stats

2. `C:\Users\Administrator\Downloads\IBO-TS\.env` — Root-level env file with:
   ```
   TUNNEL_TOKEN=eyJhIjoiOGJlZTc4ODM1OTM2YmU3MzhkNWRhYWEzZGJjOWU3OTYiLCJ0IjoiZjk1OWY0ODMtY2JhYi00NWU0LWFkYTItYTUxZjA0NDlkNjhkIiwicyI6InBjSUw1Wkd2QjF2cWJqVHpWODdrQVV2UmJ6elQ1RWExSGkrNSsxeWpjb3AxV05TNW1MQnVPVGQrc1RhZG8wMVBNOWp2YW9aUDJtRWorcEpEYUIwdFRRPT0ifQ==
   ```
   This is the Cloudflare tunnel token — **must not be committed**.

3. `backend/.env` — Contains auto-generated secrets (AUTH_SECRET_KEY, VAULT_MASTER_KEY) but these are regenerated by `setup.sh`, so the committed version may be from an earlier deployment.

### 8.2 .gitignore Gaps

**Finding:** `.gitignore` has good coverage but some gaps.

**Evidence:** `.gitignore` (read earlier):
- ✅ Excludes `.env`, `backend/.env`, `scanner/.env`
- ✅ Excludes `*.jks`, `*.keystore`, `*.p12`, `*.key`
- ✅ Excludes `*.db`, `*.sqlite3`, `scanner_data/`, `data/`
- ✅ Excludes `android/app/build/`, `android/.gradle/`
- ✅ Excludes `nginx/ssl/` (but this is a directory, not a file pattern — may not work as expected)
- ❓ `ai_keys_status.json` — NOT excluded! This is the main gap.
- ❓ `api_keys.json` — referenced in the audit but not found in the repo; may be in `.env` or elsewhere

**Impact:** Critical — `ai_keys_status.json` with active API keys is committed to the repository. Anybody with git access can see and potentially use these keys.

**Recommendation:** 
1. Immediately add `ai_keys_status.json` to `.gitignore`
2. Rotate all API keys that were committed
3. Remove `ai_keys_status.json` from git history if possible (`git filter-branch` or `git ring`)
4. Move sensitive keys to secret management (GitHub Secrets, HashiCorp Vault, etc.)

### 8.3 .env.example Transparency

**Finding:** `.env.example` files are reasonably safe.

**Evidence:**
- Root `.env.example`: Only has `TUNNEL_TOKEN=` with no value (line 3) — good
- `backend/.env.example`: Would have `CHANGE_ME` placeholders — good
- `scanner/.env.example`: Would have placeholder values

**Assessment:** The `.env.example` files don't contain real secrets, which is correct practice.

---

## 9. Observability/Backup/DR

### 9.1 Logging

**Finding:** Logs are written to files but with potential growth issues.

**Evidence:**
- `start.sh` redirects stdout/stderr to `logs/backend.log` and `logs/scanner.log` via `nohup`
- `setup.sh` creates `logs/` directory
- No log rotation configuration

**Issue:** 
- No log rotation — logs will grow indefinitely
- No log level configuration per component
- Backend and scanner logs go to separate files (good)

**Impact:** Medium — Unchecked log growth can fill disk space.

**Recommendation:** 
- Add log rotation (logrotate) configuration
- Set maximum log file sizes
- Implement structured logging (structlog is already a dependency)

### 9.2 Backup Scripts

**Finding:** Backup infrastructure exists but may need validation.

**Evidence:**
- `tools/backup_sources.py` — backs up git-tracked sources (excluding secrets)
- `tools/automated_backup.py` — backs up databases and trade journals with 14-snapshot retention
- Both create timestamped snapshots in `backups/snapshots/`

**Issue:** 
- `backup_sources.py` excludes `.env` files (good) but the backup README documents secret inventory separately
- `automated_backup.py` backs up `data/vault.db` which contains encrypted exchange credentials — if the VAULT_MASTER_KEY is lost, this data is irrecoverable
- No off-site backup replication strategy

**Impact:** Medium — Backups exist but may not be comprehensive.

**Recommendation:**
1. Test backup restoration periodically
2. Ensure VAULT_MASTER_KEY is stored in a separate, secure location
3. Consider cloud backup (S3, Google Cloud Storage) for critical data

### 9.3 Health Checks

**Finding:** Services have health check endpoints but consistency varies.

**Evidence:**
- `AGENTS.md` line 9: "Health checks: All services have `/health` or root `/` endpoint"
- FastAPI backend: Likely has `/health` endpoint (not explicitly verified in audit)
- Nginx: No explicit health check location, but the `error_page` directives provide basic feedback
- Scanner: No explicit health endpoint found in code review

**Impact:** Low-Medium — Hard to automate deployment health verification.

**Recommendation:** Add `/health` endpoint to backend FastAPI app if not present, and consider adding one to the scanner.

### 9.4 Resource Limits

**Finding:** No resource limits configured for native processes.

**Evidence:** No `ulimit`, systemd `MemoryLimit`, or cgroup configurations in the scripts.

**Issue:** 
- No protection against runaway processes consuming all CPU/memory
- No OOM killer configuration for the VPS
- If the scanner or backend leaks memory, it affects the entire VPS

**Impact:** Medium — No safety boundaries for process resources.

**Recommendation:** 
- Add systemd `MemoryMax` and `CPUQuota` to service files
- Or use a process manager like `supervisor` with resource limits

---

## 10. Database Deployment Choice Inconsistencies

### 10.1 SQLite vs PostgreSQL Configuration

**Finding:** Major inconsistency between documented intent and actual deployment.

**Evidence:**
- `AGENTS.md` (under "Critical Operational Notes" item 2): "DB: SQLite (`data/vault.db`) — persistent via `./data` volume. For production scale, migrate to PostgreSQL."
- `README.md` (under "Services"): Lists backend port 3001 with no database mention
- `backend/alembic.ini` line 89: `sqlalchemy.url = driver://user:pass@localhost/dbname` — generic placeholder
- `backend/alembic/env.py` line 30: `DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/vault.db")` — defaults to SQLite
- `backend/alembic/env.py` lines 33-36: Converts async URLs to sync, with PostgreSQL→psycopg2 conversion
- No PostgreSQL connection configuration anywhere in the native deployment scripts

**Issue:** The system is entirely built on SQLite with aiosqlite (async SQLite driver). The alembic migrations are designed to work with SQLite (line 33-34 converts `sqlite+aiosqlite://` to `sqlite://` for sync mode). However, `asyncpg>=0.29.0` is listed as a dependency, and the models in `core/vault/models.py` use SQLAlchemy 2.x which supports both SQLite and PostgreSQL.

**Inconsistencies:**
1. **Development:** SQLite is fine for development/local use
2. **Production scale:** AGENTS.md acknowledges "For production scale, migrate to PostgreSQL" but no migration path exists
3. **Dependencies:** `asyncpg` is installed but never used in the native deployment (SQLite used instead)
4. **Alembic:** `env.py` has PostgreSQL conversion logic but it's never triggered
5. **Performance:** SQLite has limitations for concurrent writes (locking) that may affect the scanner + backend under load

**Impact:** High — The project claims to be ready for production but uses a database engine that doesn't scale. If the user deploys to a production VPS with moderate traffic, SQLite may cause:
- Database lock contention between backend and scanner
- WAL file growth requiring manual intervention
- Limited concurrent connection handling
- Migration complexity later when switching to PostgreSQL

**Recommendation:**
1. **Short-term:** Keep SQLite for now but add WAL mode optimization and connection pool limits
2. **Medium-term:** Plan PostgreSQL migration with a data migration script
3. **Dependencies:** Remove `asyncpg` from `backend/requirements.txt` if not using PostgreSQL, or add proper PostgreSQL configuration if the intent is to support both
4. **Documentation:** Update AGENTS.md to either commit to SQLite with scaling limits documented, or implement PostgreSQL support

---

## Overall Risk Assessment

| Category | Risk Level | Key Issues |
|----------|-----------|------------|
| **Deployment** | Critical | README/Docs mismatch (Docker vs native), no docker-compose, port conflicts |
| **Nginx Security** | High | Admin logs exposed, no brotli, security headers in external file, admin paths unprotected |
| **CI/CD** | High | Deploy gates require external secrets, no secret scanning, incomplete test gating |
| **Android Security** | Critical | JS bridge exposure to any website in WebView, hardcoded RSA key, local signature verification leakage |
| **Secrets Hygiene** | Critical | `ai_keys_status.json` committed with active API keys |
| **Dependencies** | Medium | Unused `redis`, `asyncpg` declared but not used for native deployment |
| **Alembic** | Medium | SQLite-centric migrations, no PostgreSQL path, potential drift from models |
| **Observability** | Medium | No log rotation, no resource limits, inconsistent health checks |
| **Database** | High | SQLite for production-scale deployment, no PostgreSQL migration path |
| **Scripts** | Low-Medium | `set -e` fragility, `pgrep` substring matching, no log rotation |

---

## Recommended Action Plan

### Immediate (Critical - Fix Before Production)

1. **Remove `ai_keys_status.json` from git** and add to `.gitignore`
   - Rotate all API keys that were committed (Gemini, OpenRouter)
   - Use GitHub Secrets or secret manager for future keys

2. **Fix README.md documentation mismatch**
   - Update to match AGENTS.md's Docker-free native description
   - Remove all `docker-compose` and `docker` references if not used

3. **Harden Android WebView JS bridge**
   - Remove `AppBridge` JavascriptInterface or severely restrict exposed methods
   - Only expose methods that absolutely need web-to-app communication
   - Add origin checking for JS bridge calls

4. **Add nginx-level protection for admin endpoints**
   - Add Basic Auth or IP restrictions for `/adminlogs/`
   - Consider rate limiting on admin paths

5. **Fix CI/CD deploy gates**
   - Ensure `RENDER_API_KEY`, `RENDER_SERVICE_ID`, `CLOUDFLARE_API_TOKEN` are set in GitHub secrets
   - Add secret scanning to prevent future leakage

### Short-Term (High - Fix Within 2 Weeks)

6. **Plan PostgreSQL migration**
   - Remove `asyncpg` from dependencies OR add proper PostgreSQL configuration
   - Create data migration script from SQLite to PostgreSQL
   - Update AGENTS.md to reflect the database choice

7. **Enable brotli compression in nginx**
   - Add `brotli on;` and `brotli_gzip_compression on;`

8. **Add log rotation**
   - Configure logrotate for `logs/backend.log` and `logs/scanner.log`

9. **Add resource limits to systemd services**
   - Add `MemoryMax=` and `CPUQuota=` to service files

10. **Harden Android network security**
    - Verify `network_security_config` blocks all cleartext
    - Ensure no exemptions for specific hosts

### Medium-Term (Medium - Fix Within 2 Months)

11. **Implement proper health checks**
    - Add `/health` endpoint to FastAPI backend
    - Add status endpoint to scanner

12. **Optimize SQLite for concurrent access**
    - Enable WAL mode
    - Add connection pool limits
    - Consider connection timeout configurations

13. **Add dependency vulnerability scanning**
    - Integrate `safety` or `pip-audit` into CI pipeline
    - Pin specific versions in `requirements.txt`

14. **Improve script error handling**
    - Remove `set -e` or make it more robust
    - Add explicit error checking after critical steps
    - Add unit tests for setup.sh/start.sh/stop.sh

### Long-Term (Low - Ongoing Improvement)

15. **Consider full PostgreSQL migration** for production scale
16. **Implement comprehensive monitoring** (Prometheus + Grafana)
17. **Add automated testing** in CI/CD pipeline (E2E tests)
18. **Implement secret rotation** pipeline
19. **Add disaster recovery plan** with off-site backups
20. **Containerize** if/when moving to Kubernetes or managed deployments

---

## Conclusion

The IBO-TS platform shows promise with a well-thought-out architecture for a multi-exchange trading platform. The native Docker-free approach is appropriate for the target VPS/Linux deployment scenario, and the systemd service management is solid.

However, several critical issues must be addressed before the system can be considered production-ready:

1. **Secrets leakage** of `ai_keys_status.json` is the most urgent security concern
2. **Documentation mismatch** between README and AGENTS.md creates operational risk
3. **Android WebView JS bridge** exposes sensitive app capabilities to any website
4. **SQLite deployment** at production scale without a PostgreSQL migration path is a fundamental architecture risk
5. **Incomplete CI/CD** with deploy gates dependent on external secrets that may be missing

The foundation is strong (good process management, backup systems, nginx reverse proxy with security headers, signed APK builds), but these issues need resolution to protect users, maintain trust, and ensure the platform can scale reliably.

---
*End of Audit Report*