# KNOWN ISSUES — the "don't forget this" list. Check items off; don't delete history.

Format: `[ ]` open, `[x]` fixed (keep a one-line note of when/how), `[~]`
in progress / partially done.

## Railway audit 2026-12-17 (found by Claude chat session)
- [ ] Railway has a second, ephemeral environment `IBO-TS-pr-12`
  (id bd620170-2f9a-407a-8409-070171f260d1), auto-created for open PR #12
  (`audit/opencode-debug-handoff-2026-12-17`, a docs-only OpenCode handoff
  PR). Its IBO-TS service is CRASHED (cause not read; log query returned
  nothing). It holds a COPY of production variables (real Telegram bot
  token, payment keys, TELEGRAM_ENABLED=true, EMBEDDED_SCANNER_ENABLED)
  plus its own Postgres and a `cloudflared` service. Risks: a second
  Telegram poller with the same bot token can fight production; a second
  cloudflared with the same tunnel token can steal tunnel traffic. Needs
  the owner's decision: close/merge PR #12 (Railway then removes the env)
  or strip these vars from the PR env. Not deleted by Claude (ROLES.md:
  destructive ops need a human go).
- [ ] A short-lived "OpenCode worker scaffold" was deployed and reverted
  in that PR env on 2026-12-16; nothing of it remains on main.
- [x] Production env (`production`): IBO-TS, Postgres, cloudflared all
  SUCCESS, deployment d8b038ab from main c51c0c6 (real-PnL merge).
- [ ] Old Railway diagnosis-agent tasks (2026-12-10) failed with HTTP 402
  spend limit on the Claude/Railway link; not an active problem, but
  automated crash diagnosis will not work until that billing link is fixed.
## Corrections to earlier Claude notes (read this)
- WRONG earlier claim: "add `https://api.ibo-ts.com/api/v1/auth/google/callback`
  to Google Console". The worker proxies `/api/*` and sets `X-Forwarded-Host`,
  so the backend builds `redirect_uri = https://ibo-ts.com/api/v1/auth/google/callback`
  for BOTH domains (.ir is routed through ibo-ts.com). Verify THAT exact URI is in
  Google Cloud Console -> Credentials -> the OAuth client's Authorized redirect URIs.
- "Access blocked" in Google usually means: (a) redirect URI not registered, or
  (b) OAuth consent screen is in *Testing* mode and the user is not a listed test
  user, or (c) app unverified/blocked. (b) is the most common once the URI is right
  - publish the consent screen to *In production*. Owner-only (needs Google login).
- The `SameSite=None` session-cookie change (2026-12-15) was harmless but NOT the
  real login cause: through the worker proxy cookies are first-party to ibo-ts.com.
  Real login causes still open: Google console config above; frontend deploy state.
- The failing GitHub Actions workflow `Deploy IBO-TS Frontend to Cloudflare Pages`
  targets a SEPARATE experimental Pages project (`ibo-ts-frontend`); see
  `docs/CLOUDFLARE_PAGES_FRONTEND.md`. Its failure does not affect the live domains.

## Hosting (free-tier push)
- [ ] Persist live signals in Postgres (today: in-memory SignalBus + `detected_signals.json`).
  Needed before the API can run on serverless (Vercel) separately from the scanner worker.
- [ ] Owner must pick the always-on host (Oracle Free / own PC / cheap VPS) and run
  `deploy/free-host/README.fa.md`. Until then production has no confirmed home (Railway trial ended).
- [ ] Vercel path is prepared but intentionally NOT recommended as primary (see CHANGELOG 2026-12-17).

## Railway account migration (owner moved the backend to a NEW Railway account, 2026-12-17)
The old project (`efficient-presence` / `ibo-ts backend`) is no longer reachable
by Claude's Railway connector (viewer-role error). The trial ended. Checklist
for whoever (human or AI) finishes the move - tick as done:
- [ ] New project has 2 services from `ibo-ts/IBO-TS` `main`: backend (start
  `cd backend && python main.py`, root `requirements.txt` is what installs) + Postgres.
- [ ] ALL variables copied (values live in the owner's local `backend.env`;
  never commit them). Beyond that file these were set by Claude and must be
  set again: `DATABASE_URL` (Railway reference to the new Postgres, driver
  `postgresql+asyncpg://`), `SCANNER_DATA_DIR=/app/backend/scanner_data`,
  `SCANNER_SIGNALS_DIR=/app/backend/scanner_data`, `EMBEDDED_SCANNER_ENABLED=1`
  (the env file says 0 - with 0 there are NO live signals/charts),
  `ALLOWED_ORIGINS` (both domains), `PUBLIC_BASE_URL=https://ibo-ts.com`.
- [ ] DATABASE DATA: a fresh Postgres is EMPTY (users, subscriptions, affiliate
  rows). If a `pg_dump` of the old DB exists, restore it into the new one
  BEFORE users return. Alembic + startup self-heal will build the schema.
- [ ] Custom domain `api.ibo-ts.com` re-added on the new service; Railway
  gives a NEW CNAME target + `_railway-verify` TXT - update both in Cloudflare
  DNS (DNS-only, not proxied). `pages/_worker.js` proxies `/api/*` to
  `api.ibo-ts.com`, so no code change is needed once DNS points to the new host.
- [ ] Telegram webhook keeps working unchanged (`https://ibo-ts.com/api/v1/
  telegram/webhook` -> worker proxy -> backend) as long as the same
  `TELEGRAM_WEBHOOK_SECRET` is set. Re-run `tools/deploy/telegram_setup.py` if unsure.
- [ ] GitHub -> Railway auto-deploy reconnected for branch `main`.
- [ ] Do NOT enable Railway "PR environments": they copy production secrets
  (this is what the crashed `IBO-TS-pr-12` env did; PR #12 was closed 2026-12-17).
- [ ] `cloudflared` service is NOT required by the current architecture
  (the worker proxy reaches the API over plain HTTPS). Leave it out unless the
  owner confirms they use a tunnel on purpose.
- [ ] Claude's Railway connector must be re-authorised against the NEW account
  before Claude can inspect deploys/logs again.

## Design-system migration
- [~] ~38 frontend files still have hand-rolled buttons/cards instead of
  the shared `Button`/`Card` components (`frontend/src/components/
  common/`). Done so far: `DashboardView.tsx`, `AffiliateView.tsx`.
  `PerformanceView.tsx` checked: its one "button" is a timeframe pill/
  segmented-control, not a CTA -- doesn't fit Button's variants as-is;
  a future `toggle`/`segmented` variant could cover this pattern if it
  recurs elsewhere. Remaining (not exhaustive, check `grep -rn
  "<button" frontend/src`): `SettingsView.tsx`, `SignalsDesk.tsx`,
  `App.tsx`, all of `views/admin/*.tsx`, `components/info/*.tsx`,
  `PurchaseModal.tsx`, `NavigationMenuSheet.tsx`.
- [x] Stray off-brand `purple-600` in `PerformanceView.tsx`'s timeframe
  selector gradient — fixed, see changelog 2026-12-12.
- [ ] Only the dashboard (guest landing) has the real scroll-driven
  story treatment. Owner asked for the same caliber of design across
  "100% of the project" — Features, Pricing, Performance, Signals,
  About, FAQ, etc. still need their own pass (not necessarily the same
  chart-scrub effect everywhere, but consistent brand polish and no
  leftover generic/placeholder-feeling sections).

## Infra / ops
- [x] Cross-site login (SameSite cookie) bug — fixed 2026-12-15, see
  CHANGELOG. **Needs a real human test** on both `ibo-ts.com` and
  `ibo-ts.ir` with Google/GitHub OAuth before fully trusting it's
  resolved — only verified by code review + successful deploy, not by
  an actual browser login attempt (no browser available to this
  session).
- [ ] Manual email/password login was NOT touched by the above fix (it
  returns the JWT in the response body, not a cookie, so it shouldn't
  have the same cross-site problem) — but it also wasn't specifically
  verified. If email/password login is still broken after the cookie
  fix, it's a different root cause and needs its own investigation.
- [ ] Affiliate page has no proper explanatory copy (owner's words: "no
  real explanation"). Not yet addressed — needs actual content written
  (what the 3-tier MLM commission structure means, how payout works,
  etc.), not just a functional/visual fix.
- [ ] The `psycopg2` Alembic warning's self-heal (stamp + retry) has
  only been exercised once in production. If a *future* new migration
  ever fails for a genuinely different reason, don't assume it's the
  same "already exists" issue — read the actual error.
- [ ] No Cloudflare MCP tool exists yet for DNS zone record management.
  `api.ibo-ts.ir` was never provisioned as a separate custom domain
  (Railway's plan only allows 1 custom domain/service) — both domains'
  frontends currently point at `api.ibo-ts.com` for the backend. If the
  Railway plan is upgraded, revisit giving `.ir` its own API subdomain.
- [ ] `uptodown.apk` release flavor was removed by the owner already
  (site delisted it for quality reasons) — don't re-add it without the
  owner asking.
- [ ] Telegram `sendPhoto failed` errors were seen once in logs
  (unrelated to the dashboard/signal pipeline itself) — never
  root-caused. Check Telegram bot logs if this recurs.

## Content / SEO
- [ ] Per-page title/H1 wording could be tightened further on both
  domains (Seobility flagged "H1 should suit content better" as a minor
  item on both `.com` and `.ir` homepages even after the redesign) —
  low priority, revisit after the broader page-by-page redesign lands
  since copy will change anyway.

## Security hygiene (reminders, not code bugs)
- [ ] A GitHub PAT and a Cloudflare API token were pasted directly into
  chat by the owner at one point. They were used for the immediate task
  and never written to any committed file, but the owner should rotate
  both when convenient.
