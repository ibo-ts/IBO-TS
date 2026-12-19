# CHANGELOG — newest first. Plain language. Append, don't rewrite history.

## 2026-12-17 - Free hosting research + deploy kit (Cloudflare / Vercel / always-on box)
Owner wants the backend on a FREE plan, ideally inside Cloudflare. Checked official docs:
- Cloudflare Workers Free = 10 ms CPU/request, no always-on process; Cloudflare Containers is
  NOT on the free plan (needs Workers Paid, ~$5/mo). => cannot host this backend free there.
- Vercel Hobby runs FastAPI (up to 300 s, 500 MB Python bundle) but has no background loops, and
  live signals are held in the scanner process memory, so an API-only deploy shows empty
  signals/performance until signals are persisted in Postgres (open task, see KNOWN_ISSUES).
- Built: `IBOTS_ROLE` (all | worker | api; `VERCEL=1` => api) in `api/app.py`, `backend/index.py`,
  `backend/vercel.json`, `backend/tools/migrate.py`, and `deploy/free-host/` (Dockerfile, compose:
  backend + Postgres + cloudflared tunnel, backup.sh, README.fa.md). Tests: `tests/test_runtime_role.py`.
- Risk noted for the owner: Oracle Always Free (best free always-on VM) may not accept signup from
  Iran; any always-on Linux box works with the same kit.

## 2026-12-17 - Super-agents + Telegram admin bot rebuilt from the root
Problem: 9 agents sent a templated, identical Persian report every hour
(including a hardcoded fake "next: fix PnL..." line), state lived in an
ephemeral JSON file so every deploy re-sent everything, the bot's agent-status
button crashed (imported a non-existent object), and there was no way to talk to
or edit the agents.
Now (`backend/core/agent_narrator.py`, `agent_store.py`, `agent_admin_bot.py`,
rewritten tail of `super_agent_system.py`, hooks in `telegram_routes.py`):
- Each agent speaks Persian in first person from REAL metrics, with honest
  "data source missing" wording (e.g. no local log files on Railway).
- A report is sent only if its fingerprint of bucketed metrics changed; an
  identical one is never sent (memory/CPU jitter is bucketed away). Manager
  digest only when a peer had news. One boot note max per hour.
- State persists in Postgres tables `super_agent_state` / `super_agent_chat`
  (migration `c3d4e5f6a7b8`, also created by `create_all` as a fallback).
- Bot: `/agents` (+ inline buttons), `/agent`, `/run`, `/chat` mode, `/ask`,
  reply-to-a-report routing, `/agent_history`, `/agent_pause|resume|interval|
  task|rules|rule_add|rule_del|reset`. Every chat and edit is logged.
- Tests: `tests/test_agent_reports.py`, `tests/test_agent_admin_bot.py` (9 pass);
  51 existing telegram/agent tests still pass.
- Could NOT verify the live deploy: owner moved the backend to a new Railway
  account (see KNOWN_ISSUES migration checklist).
- Also this session: closed PR #12 (crashed PR env holding prod secrets);
  corrected earlier wrong Google OAuth advice (see KNOWN_ISSUES "Corrections").

## 2026-12-15 — Critical fix: cross-site login was broken on both domains
Root cause found: `api.ibo-ts.com` is a different site from both
`ibo-ts.com` and `ibo-ts.ir` (different hosts = different "site" for
cookie purposes even though `.com` shares the registrable domain, the
exact-host cookie + browser's site-for-cookies check still treats the
API subdomain as cross-site relative to the apex). The Google/GitHub
OAuth session cookie (`ibots_session_jwt`) was set with `SameSite=Lax`,
which browsers do NOT send on cross-site `fetch`/XHR calls (only on
top-level navigation). So the session cookie set after OAuth login was
never actually sent back on the API calls the frontend makes afterward
-> users appeared logged out immediately. Fixed: `SameSite=None` (with
`Secure=True`, already true in production) for that cookie specifically
in `auth_google.py` and `auth_github.py`; left OAuth state/PKCE cookies
alone since those only need to survive a top-level redirect, not a
cross-site XHR.

**This is very likely also why the dashboard/performance pages looked
empty despite the backend emitting real signals**: that data is
auth-gated (`signals.ts` marks responses `is_locked` on 401/403), so a
user who can never stay logged in would always see the locked/empty
state regardless of whether the scanner is producing data. It may also
explain "I don't see any fundamental change anywhere" — most of the
redesign work landed in authenticated views (dashboard content, settings,
affiliate panel) that a perpetually-logged-out visitor would never
actually reach.

Also fixed in the same push: `ScrollStory.tsx`'s narrative crossfade was
toggling between `position: static` and `position: absolute` with no
`top`/`left` set, which caused visible jumping/overlap ("ugly and
incomplete" per the owner's report) — replaced with a standard
`inset-0` absolute-stack + opacity crossfade, and reduced the scroll
stage from 260vh to 200vh (felt unnecessarily long/empty). `SettingsView.
tsx`'s remaining CTAs were also migrated to the shared `Button`
(an import was accidentally left out in the previous session and caught
by the build before it was ever pushed — no broken code reached
production from that).

**Still open, not yet addressed this round**: "affiliate has no proper
explanation" (content/copy gap, not a bug) — see KNOWN_ISSUES.md.

## 2026-12-13 — Button migration: SignalsDesk + ProfileView (+PricingView, PurchaseModal from the previous entry's follow-up)
`PricingView.tsx` (1/1), `PurchaseModal.tsx` (3/11, rest are intentional
toggle pills / a third-party SnappPay-branded button), `SignalsDesk.tsx`
(4/8, rest are filter pills + one intentional text-link), `ProfileView.tsx`
(7/7 — fully done) all migrated to the shared `Button`. Also fixed two
more stray off-brand colors found along the way: a `yellow-400` (not in
the palette at all) on Signals' back-to-dashboard button, and a
`purple-600` gradient on Profile's admin-affiliate hub button. All
builds clean, deployed, Railway status SUCCESS after each.

## 2026-12-12 — Minor off-brand color fix
Fixed a stray `purple-600` in the performance page's timeframe selector
gradient (missed by the earlier mechanical pass since it wasn't `blue/
indigo/sky/cyan`). Full build + deploy verified SUCCESS on Railway.

## 2026-12-12 — auto_set_full control room created
Created this whole directory: `autorun.md` (onboarding for any future AI
agent), `RULES.md`, `ROLES.md`, `SKILLS_AND_TOOLS.md`, this file, and
`KNOWN_ISSUES.md`. No real secrets were committed (see `.env.example` +
`.gitignore` in this folder) — that was an explicit, deliberate decision,
not an oversight.

## 2026-12-12 — Affiliate panel adopts shared Button; success variant added
`AffiliateView.tsx` payout-wallet and login buttons now use the shared
`Button` component. Added a `success` variant (emerald) reserved for
money-moving actions.

## 2026-12-12 — Shared Button/Card components introduced
Created `frontend/src/components/common/Button.tsx` and `Card.tsx` as
the single source of truth for brand look. Adopted in the dashboard hero
CTAs as the reference pattern. ~38 other files still have hand-rolled
buttons/cards — tracked in KNOWN_ISSUES.md.

## 2026-12-12 — Brand color unification across the whole frontend
Extended `tailwind.config.js` `brand` palette to the full 50-950 scale
(it was missing 200/300/400/800/900/950). Mechanically replaced 715
ad-hoc `blue-*`/`indigo-*`/`sky-*`/`cyan-*` utility classes with
`brand-*` across 40 files. Deliberately left `emerald`/`red`/`amber`
alone — those carry real profit/loss/warning meaning, not brand
decoration.

## 2026-12-12 — Real scroll-driven story on the guest dashboard
Found that `frontend/` is a real, buildable Vite+React+TS project (the
earlier attempt to animate `pages/_worker.js`'s SEO-fallback HTML was a
dead end — that content gets replaced within ~1s by the real React app
mounting into `#root`). Built `ScrollStory.tsx`: a chart that draws
itself via `stroke-dashoffset` mapped continuously to scroll position
(not a one-shot reveal), with narrative captions that crossfade in sync,
reversible like scrubbing a video. Wired into `DashboardView.tsx`. Real
`npm run build` run and synced to both deploy targets.

## 2026-12-11/12 — Multiple backend fixes found during a live debugging pass
- Root cause of a long-standing `psycopg2` import warning: the file
  Railway's build actually installs from is the **root** `requirements.
  txt`, not `backend/requirements.txt`. Fixed in the root file.
- Alembic was stuck replaying the entire migration history and failing
  on "already exists" because its version table was never stamped (the
  app's tables were originally created via a `metadata.create_all`
  fallback, not via Alembic). Added self-healing logic in
  `backend/core/vault/database.py`: on that specific failure, stamp the
  last-known-good revision and retry.
- `/api/v1/health` was reading a `SCANNER_SIGNALS_DIR` env var that was
  never set, instead of `SCANNER_DATA_DIR` (the one everything else
  uses) — always saw a stale/missing signal file → permanent 503.
  Fixed the var and the code to prefer `SCANNER_DATA_DIR`.
- Multi-level (MLM) affiliate commissions built: 3 tiers (15% / 5% / 2%)
  walking the referral chain on every purchase, with a per-level
  dashboard breakdown (`/me` and `/public-info` endpoints).
- Postgres database provisioned on Railway (was SQLite, wiped on every
  deploy); `DATABASE_URL` wired via Railway reference variables.
- `api.ibo-ts.com` custom domain added on Railway, SSL issued, verified
  live.
- SEO: shortened an over-length EN meta description; added real,
  reciprocal, crawlable cross-domain nav links (`ibo-ts.com` ⟷
  `ibo-ts.ir`) on every page to help the "Backlinks" SEO factor, which
  was near 0%.
- Bazaar/Myket APK release audit: both clean (correct target/min SDK,
  minimal permissions, release-signed, proper risk disclaimer string,
  no policy red flags). No action needed there.

## 2026-12-10 — Initial Railway/GitHub/Cloudflare takeover of this session
Diagnosed and fixed the original crash (missing `AUTH_SECRET_KEY`), set
all real secrets from the owner's local `.env` files onto Railway
(never committed to git), enabled the embedded market scanner
(`EMBEDDED_SCANNER_ENABLED`) which had been off, fixing empty
performance/signal charts.
