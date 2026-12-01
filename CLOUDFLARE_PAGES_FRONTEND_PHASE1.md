# IBO-TS — Cloudflare Pages Frontend Separation (Phase 1)

## Goal
Serve the existing React frontend independently from the Python/FastAPI backend. Public HTML, JavaScript, CSS, fonts, and images should remain available when the backend Codespace is stopped.

## Confirmed repository findings
- Working branch: `codespaces/safe-bootstrap-2026-12-01`.
- Frontend source and npm package: `frontend/`.
- Package manager lockfile: `frontend/package-lock.json` (npm lockfile v3).
- Build command declared by the project: `npm run build` in `frontend/`.
- Build script: `tsc -b && vite build && node scripts/sync-dist.mjs`.
- Vite output: `backend/static/dist/`.
- Vite public base path: `/dist/`.
- The existing sync script copies the built HTML to `pages/index.html` and the built assets to `pages/dist/`.
- Therefore, when the repository root is the Pages build root, the intended Pages output directory is `pages`, not `pages/dist`.
- FastAPI currently serves the same SPA from `backend/static/dist/index.html` and has a legacy fallback at `backend/static/index.html`.
- `frontend/src/services/auth.ts` uses relative API paths beginning with `/api/v1`; `frontend/src/services/signals.ts` also constructs API requests from the current page origin. A Pages deployment on the public domains will therefore need a confirmed backend API origin and a deliberate routing/proxy design before API-dependent features can work.
- `backend/api/app.py` includes `https://api.ibo-ts.com` in its default CORS allowlist. This is only an application allowlist entry; it does not prove that the hostname has working DNS, a live Tunnel route, a running backend, or a valid TLS certificate.
- The build and browser tests have not yet been run in this environment. The above are repository configuration findings, not a successful build result.

## Intended Cloudflare Pages build settings
Use the repository root as the Pages root directory so the existing sync script can write to the repository-level `pages/` directory.

- Build command: `npm --prefix frontend ci && npm --prefix frontend run build`
- Build output directory: `pages`
- Production branch: do not select or publish until preview validation is complete.

The build command must be verified in a clean checkout before configuring production deployment.

## Required architecture
- Cloudflare Pages: static frontend bundle, public assets, client-side routes, and static fallback shell.
- GitHub Codespaces: Python API and analyzer services.
- Cloudflare Tunnel: optional connection to the backend API; it does not keep a stopped Codespace running.
- Keep `ibo-ts.com` and `ibo-ts.ir` on one Pages project only after preview validation and domain/DNS checks.
- Do not route payment confirmation, account writes, subscription activation, or other transactional operations to a static fallback.

## API-origin blocker — resolve before live Pages testing
The frontend currently calls same-origin `/api/v1` endpoints. On a separate Pages deployment those calls would go to the Pages hostname unless an explicit API routing layer is configured.

Before connecting either production domain:
1. Confirm the actual backend API hostname and its TLS/Cloudflare Tunnel route.
2. Choose and test one supported approach: a Cloudflare Pages Function/Worker proxy, or a controlled frontend API-base configuration. Do not guess an API hostname.
3. Ensure CORS, cookies, authentication refresh, WebSockets (if used), and credential handling work across the chosen origins.
4. Never expose secrets in frontend variables or static assets.
5. Verify that login, payment, subscription, trading, and account writes fail safely when the backend is unavailable.

Do not modify analyzer, strategy, scanner, or signal-engine code for this frontend hosting task.

## Behavior during backend downtime
Pages can continue serving the deployed static files, but it cannot complete API-dependent actions by itself.
- Keep public/static pages renderable without an API response.
- Show a clear unavailable/stale state for API-dependent data.
- Only retain non-sensitive public cached data, visibly labelled with its last-updated time.
- Never show stale balances, payment status, subscription activation, or trade execution as current/confirmed.
- Fail safely for login, checkout, account changes, and other write operations while the API is unavailable.
- Recover when the backend becomes reachable again.

## Pages routing and caching files
The repository now includes:
- `pages/_redirects`: SPA fallback for client-side routes.
- `pages/_headers`: cache policy for content-hashed assets and HTML.

These files are intended for the Pages output directory produced by the existing sync script.

## Cloudflare Dashboard — not yet performed
After the build and API routing have been validated:
1. Open **Workers & Pages → Create → Pages → Connect to Git**.
2. Select the private `ibo-ts/IBO-TS` repository and the intended working branch for preview.
3. Enter the confirmed build command and output directory above.
4. Deploy to the generated `*.pages.dev` preview hostname only.
5. Test assets, direct navigation to client-side routes, mobile layout, API calls, authentication, and backend-offline behavior.
6. Add `ibo-ts.com` and `ibo-ts.ir` only after preview validation and DNS ownership checks.

## Secrets and permissions
- Do not use a Cloudflare Global API Key or Full Access API token.
- Prefer Cloudflare's Git integration authorization flow. If an API token is needed later, scope it to the single account/zone and minimum Pages/DNS actions required.
- Never commit Cloudflare/GitHub tokens, payment secrets, exchange keys, or production environment files.
- Public frontend build variables are visible to visitors and must never contain secrets.

## Current completion status
- Repository structure and build-output flow: inspected.
- Pages SPA fallback and static cache policy: added on this working branch.
- Clean build: not yet executed.
- API hostname/proxy: not yet confirmed or configured.
- Cloudflare Pages project: not created.
- DNS/custom domains: unchanged.
- Production deployment: not performed.

## Same-origin API and WebSocket proxy — implemented, not yet deployed
To avoid changing the existing React service URLs, this branch now includes Cloudflare Pages Functions:
- `functions/api/[[path]].ts` forwards `/api/*` requests to the configured backend origin.
- `functions/ws/[[path]].ts` forwards `/ws/*` requests, preserving WebSocket upgrade headers.
- `functions/_shared/proxy.ts` forwards request methods, query strings, request bodies, bearer headers and cookies. API responses are marked `Cache-Control: no-store`; backend failures return explicit 502/503 errors rather than fake success.
- The proxy requires a Pages environment variable named `API_ORIGIN`, containing only the backend HTTPS origin, for example `https://api.example.com`. This is an example format, not a verified IBO-TS hostname. Do not set it to either Pages hostname, or the proxy will loop.

This keeps browser API calls same-origin and means the existing frontend `/api/v1` paths do not need to be rewritten. The backend origin must be verified before setting `API_ORIGIN`. The existing CORS allowlist entry for `api.ibo-ts.com` does not establish that DNS, TLS, the backend service, or a tunnel is live.

WebSocket proxy code is present, but a real WebSocket handshake and authenticated stream still require a deployed preview test. Cloudflare Pages Functions are not yet deployed or tested in this repository branch.

### Configure only after the backend endpoint is confirmed
In the Pages project settings, add `API_ORIGIN` separately for Preview and Production. Use a secret/variable setting appropriate to the platform; never put credentials in frontend `VITE_*` variables or committed files. Do not point it at the Codespaces safe-mode server: that server intentionally blocks POST and other write methods, so login/OTP and account operations will return 503. A production-capable backend with authentication and authorization must be independently verified first.

### Current API routing status
- Same-origin HTTP API proxy code: added, not runtime-tested.
- WebSocket proxy code: added, not runtime-tested.
- Backend origin/DNS/TLS: not verified.
- Codespaces safe-mode backend: read-only and unsuitable for live auth/payment/account writes.
- No Pages project, custom domain, DNS record, or production deployment has been changed.
