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

## Findings and actions

1. The online page responses did not expose HSTS, CSP, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, or Permissions-Policy headers at the observed Cloudflare edge. FastAPI already had a security-header middleware, but static/edge responses were not covered by it.
2. Added defense-in-depth security headers to `nginx/nginx.conf` for the HTTPS origin. The Windows/native config was checked as well.
3. `nginx.exe -t -c nginx/nginx-windows.conf -p <repo-root>` passed after creating only local runtime temp directories. No nginx process was started or restarted.
4. A connected Codex Document Control session was queried; none was available. No document-control mutation was attempted.
5. No Playwright tool is connected in this environment. The online evidence above comes from direct HTTP and rendered-page extraction, not a fabricated browser/Playwright run.

## Remaining deployment verification

- Reload the actual production edge/origin configuration, then re-run an external header check and confirm the headers are present on HTML, API, error, and redirect responses.
- Run a real browser/Playwright pass when a browser automation tool/session is available: desktop/mobile viewport, RTL layout, login modal, performance chart render, empty/error states, and navigation cleanup.
- Do not claim production deployment from these local changes alone.
