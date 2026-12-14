# CHANGELOG — newest first. Plain language. Append, don't rewrite history.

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
