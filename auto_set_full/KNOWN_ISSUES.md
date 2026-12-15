# KNOWN ISSUES — the "don't forget this" list. Check items off; don't delete history.

Format: `[ ]` open, `[x]` fixed (keep a one-line note of when/how), `[~]`
in progress / partially done.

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
