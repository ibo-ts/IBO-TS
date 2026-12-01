# IBO-TS — Cloudflare Pages Frontend Separation (Phase 1)

## Goal
Serve the existing built web interface independently from the Python/FastAPI backend, so the public pages and static assets remain available when GitHub Codespaces is stopped.

## Current repository findings
- The active working branch is `codespaces/safe-bootstrap-2026-12-01`.
- At the time of this check it is 12 commits ahead of `main`, 0 behind.
- The FastAPI application currently serves the React SPA from `backend/static/dist/index.html` and its assets. The legacy fallback is `backend/static/index.html`.
- The previous safe-mode branch documentation describes Codespaces port 3001 and a private-by-default forwarded port.
- The repository's actual frontend build source, build command, asset output path, and API base-URL configuration still need to be confirmed before creating a Pages build. Do not guess these values.

## Required architecture
- Cloudflare Pages: static frontend bundle, public assets, client-side routes and offline/fallback shell.
- GitHub Codespaces: Python API and analyzer services only.
- Cloudflare Tunnel: optional/private-origin connectivity for the backend API; it does not keep Codespaces running.
- Keep `ibo-ts.com` and `ibo-ts.ir` on the same Pages project after the project has been deployed and verified. Select one canonical domain and redirect the other only after confirming both domains and required subdomains.
- Never route payment confirmation, account writes, subscription activation, or other transactional operations to a static fallback.

## Important behavior during backend downtime
Pages can continue serving the already-deployed HTML, JavaScript, CSS, images, and other static assets. It cannot independently complete API-dependent actions.
The frontend must:
1. Keep public/static pages renderable without an API response.
2. Display a clear "service temporarily unavailable" state for API-dependent data.
3. Preserve only non-sensitive, previously cached public data, with its last-updated timestamp.
4. Never display stale account balances, payment status, subscription activation, or trade execution as current/confirmed.
5. Disable or safely fail login, checkout submission, account changes, and other writes while the API is unavailable.
6. Recover automatically when the API becomes reachable again.

## Phase 1 — do not publish yet
1. Confirm the actual frontend source directory and package manager.
2. Confirm the production build command and exact output directory.
3. Inspect the built bundle for hard-coded same-origin API URLs and configure a single explicit API origin (for example, a dedicated API hostname) without changing analyzer/strategy/scanner code.
4. Build the existing frontend without changing its visual behavior.
5. Preview the build locally and test direct navigation to all client-side routes.
6. Test with the API unavailable: static pages must still render and transactional actions must fail safely.
7. Only after those checks, create a Cloudflare Pages project using the confirmed repository, branch, build command, and output directory.

## Cloudflare Pages dashboard actions — wait until build settings are confirmed
In Cloudflare Dashboard:
1. Open **Workers & Pages → Create → Pages → Connect to Git**.
2. Select the private `ibo-ts/IBO-TS` repository and the intended branch.
3. Enter the exact build command and output directory discovered in Phase 1. Do not use guessed placeholders.
4. Deploy first to the generated `*.pages.dev` preview hostname.
5. Verify static assets, routing, mobile layout, and backend-offline behavior on the preview.
6. Add `ibo-ts.com` and `ibo-ts.ir` as custom domains to the same Pages project only after preview validation and DNS ownership checks.

## Secrets and permissions
- Do not use a Cloudflare Global API Key or Full Access API token for this deployment.
- Prefer the Cloudflare Git integration's supported authorization flow. If an API token is later required, scope it to the one account/zone and the minimum Pages/DNS actions needed.
- Never put Cloudflare tokens, GitHub tokens, payment secrets, exchange keys, or production environment files in Git, build logs, frontend variables, or chat.
- Public frontend build variables are visible to visitors; they must never contain secrets.

## Not done by this document
No Cloudflare project has been created, no build has been run, no DNS record has been changed, no domain has been connected, and no production deployment has occurred.
