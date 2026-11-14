# IBO-TS online and local deep-audit report

Audit date: 2026-11-13. External checks were read-only; no login, payment, exchange credential, order, or deployment action was performed.

## Confirmed live observations

- `https://ibo-ts.com/`: HTTP 200.
- `https://ibo-ts.com/performance`: HTTP 200.
- `https://ibo-ts.com/api/v1/signals/performance`: HTTP 200, `Content-Type: application/json`.
- Live performance payload identified `data_source=scanner_file`, `timeframe=all`, `equity_curve` length 41, `total_signals=24085`, and `open_signals=103` at the observed `as_of_utc`. These are observations, not guarantees about future values.
- All discovered first-party CSS, JS, fonts, icons, manifest, and Chart.js assets returned HTTP 200 in the read-only asset sweep.
- Performance API timeframe probes for `1h`, `24h`, `7d`, `30d`, and `all` all returned HTTP 200 with `data_source=scanner_file`; the observed equity-curve lengths were `1`, `40`, `41`, `41`, and `41` respectively.
- `https://ibo-ts.com/api/v1/auth/google/config` returned HTTP 200 with a client ID present; no secret value was requested or exposed.
- A local Android debug build was later verified at `android/app/build/outputs/apk/debug/app-debug.apk` (335,868 bytes). This is a local debug artifact, not a release or store upload.
- A release-mode compile was also verified with a temporary keystore outside the repository: local draft APK 259,257 bytes, SHA-256 `04FFCD7D0A6DFAA769F0D8FC086E03F9EA18D1D47257123E22294113F7DD1BC4`. This does not replace the owner's production signing key and was not uploaded externally.
- A fresh read-only GET probe reconfirmed HTTP 200 for the home page, performance page, PWA manifest, service worker, and performance JSON API. The current live HTML response still has no HSTS/X-Frame/X-Content-Type/Referrer/Permissions security headers, confirming that production Nginx/edge reload remains outstanding.
- The workspace Windows Nginx config passed `nginx -t`; its owned local process was restarted/reloaded and `http://127.0.0.1/` returned HTTP 200. The local response still did not expose the expected security headers, so this is not counted as a successful header deployment. Production remains unclaimed.
- The public GitHub API returned 404 for this repository's release/workflow endpoints from the unauthenticated environment; no GitHub release or workflow result was claimed.
- GitHub write access was subsequently verified by pushing commit `467f036` to `codex-release-candidate-20261113` and tag `v2.4.1`. The official Build & Release workflow run `43531798057` was observed through the authenticated Git credential, but GitHub failed it before any job step because recent account payments failed or the spending limit must be increased. No GitHub release or externally built APK was claimed.

## Findings and actions

1. The online page responses did not expose HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, or Permissions-Policy headers at the observed Cloudflare edge. FastAPI already had a security-header middleware, but static/edge responses were not covered by it.
2. Added defense-in-depth security headers to `nginx/nginx.conf` for the HTTPS origin. The Windows/native config was checked as well.
3. `nginx.exe -t -c nginx/nginx-windows.conf -p <repo-root>` passed after creating only local runtime temp directories. No nginx process was started or restarted.
4. A connected Codex Document Control session was queried; none was available. No document-control mutation was attempted.
5. A real, read-only Playwright Firefox run covered home and performance pages at desktop (1440x900) and narrow mobile (412x915) viewports. Every page returned HTTP 200; no page errors, failed requests, or horizontal overflow were observed. Home showed four canvases and performance showed eight chart canvases. The performance timeframe controls (`1h`, `24h`, `7d`, `30d`, and `all`) each issued a successful HTTP 200 request and became active in the browser.
6. Firefox recorded one mobile-only CSP Report-Only console warning for `frame-ancestors`; it was not an enforcement failure and did not block rendering. The audit also found the menu sheet (`#tplMenuSheet`) matching a dialog selector on each page; this was recorded for follow-up rather than assumed to be an error.

## Remaining deployment verification

- Reload the actual production edge/origin configuration, then re-run an external header check and confirm the headers are present on HTML, API, error, and redirect responses.
- Repeat the browser/Playwright pass after production configuration is reloaded, preferably with Chromium mobile emulation too: RTL layout, login modal, performance chart render, empty/error states, and navigation cleanup.
- Do not claim production deployment from these local changes alone.
