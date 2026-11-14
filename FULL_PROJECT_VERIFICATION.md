# IBO-TS — Full Verification and Delivery Checklist

Audit date: 2026-11-13. This document separates verified local evidence from live external state.

## 1. Verified live web/PWA surface

| Area | Evidence | Result |
|---|---|---|
| Home UI | https://ibo-ts.com/ | HTTP 200; desktop/mobile Playwright render; no horizontal overflow |
| Performance UI | https://ibo-ts.com/performance | HTTP 200; 8 chart canvases; no page errors or failed requests |
| Performance API | https://ibo-ts.com/api/v1/signals/performance | HTTP 200; scanner-backed payload and equity curve |
| Timeframes | API query `timeframe=1h,24h,7d,30d,all` | All returned HTTP 200; browser controls became active |
| Google config | https://ibo-ts.com/api/v1/auth/google/config | HTTP 200; client ID present; no secret exposed |
| PWA manifest | https://ibo-ts.com/manifest.json | Asset sweep returned HTTP 200 |
| Service worker | https://ibo-ts.com/sw.js | Asset sweep returned HTTP 200 |
| Offline shell | https://ibo-ts.com/offline.html | Asset sweep returned HTTP 200 |

The live checks were read-only. No login, payment, exchange order, deployment, or portal mutation was performed.

## 2. Browser/UI verification

- Real Firefox Playwright audit covered desktop `1440x900` and narrow viewport `412x915`.
- Home rendered four canvases; Performance rendered eight chart canvases.
- No horizontal overflow, page errors, or failed requests were observed.
- All five Performance timeframe buttons issued successful requests and became active.
- One Firefox mobile CSP Report-Only warning for `frame-ancestors` was observed; it did not block rendering.
- The menu sheet `#tplMenuSheet` is the intentionally visible dialog-like navigation surface.
- Audit runner: `tools/diagnostics/playwright_live_audit.cjs`.

## 3. Bugs fixed

1. API/scanner DOM-XSS sinks in `performance.html` and `signals.html` were escaped.
2. Support API error text is escaped before DOM insertion.
3. Google login no longer merges an unlinked account by email alone.
4. Google identities persist by immutable issuer + subject; explicit linking endpoint added.
5. Android WebView bridge now permits only `ibo-ts.com`, `www.ibo-ts.com`, and `landing.ibo-ts.com`.
6. Android popup WebView disables file/content access and geolocation.
7. Android cleartext traffic is debug-only; release is HTTPS-only.
8. Android release keystore path now matches `setup_keystore.sh`.
9. AGP 8.2.2 is paired with Gradle 8.2.
10. Scanner shutdown race handling was hardened.
11. Nginx security headers are included in locations that define cache headers, with deployment mount/hash updates.

## 4. Regression evidence

- `backend/tests` + `scanner/tests`: **194 passed**.
- `python -m compileall -q backend scanner`: passed.
- `node --check backend/static/js/app.js`: passed.
- `node --check tools/diagnostics/playwright_live_audit.cjs`: passed.
- Secret-pattern scan: no matches.

## 5. Android artifact status

- JDK 17: verified.
- Gradle 8.2: verified.
- Android SDK platform 34 and build-tools 34.0.0: installed in a temporary SDK root and used successfully.
- Debug build: **successful**.
- Verified local artifact: [app-debug.apk](android/app/build/outputs/apk/debug/app-debug.apk), 335,868 bytes.
- Release build reached signing validation but stopped because the production keystore is absent.
- With a freshly generated two-day temporary keystore stored outside the repository, `assembleRelease` completed successfully as a **LOCAL DRAFT / NOT FOR STORE UPLOAD**. The resulting local APK was 259,257 bytes with SHA-256 `04FFCD7D0A6DFAA769F0D8FC086E03F9EA18D1D47257123E22294113F7DD1BC4`.
- No release APK, Myket upload, Google Play upload, or external release is claimed.

## 6. Owner/deployment actions still required

1. Supply the real release keystore and passwords through the secret store.
2. Run `android\\gradlew.bat assembleRelease` and verify size, signature, and SHA-256.
3. Reload the actual Nginx instance and externally re-check security headers.
4. Restart the owned Scanner service and verify its live health endpoint.
5. Run a staging Google link/login flow with real provider credentials.
6. Perform any store upload only through the authenticated portal/API and retain its HTTP success evidence.

## 7. GitHub release attempt evidence

- Commit `467f036` was pushed to `codex-release-candidate-20261113`.
- Tag `v2.4.1` was pushed successfully.
- Official workflow run: `43531798057` (`Build & Release APK`).
- GitHub check-run annotation reported that the job was not started because recent account payments failed or the spending limit must be increased.
- Therefore no GitHub-built APK or GitHub Release exists from this attempt. Fix repository/account billing, then rerun the tag workflow and verify its artifact and release asset.
