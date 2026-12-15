# TODO — resumable task list

**If you are a fresh Claude (or other AI) session and were only given this
repo's address:** read `auto_set_full/autorun.md` first, then come back
here. This file is the live, checkbox-level task list for the current
work-in-progress. Pick up at the first unchecked item under "ACTIVE TASK"
below — don't restart from scratch, don't re-plan, don't re-ask the human
what they want; the context and decisions are already written down here
and in `CHANGELOG.md`.

Mark an item `[x]` the moment you finish it and push. If you get cut off
mid-file, leave it `[~]` with a one-line note of exactly how far you got
(e.g. "converted buttons 1-3 of 9, stopped before AuthModal.tsx submit
button") so the next session doesn't have to re-diff the file to find out.

---

## ACTIVE TASK: migrate every hand-rolled `<button>` to the shared
`Button` component (`frontend/src/components/common/Button.tsx`), file by
file. For each file: open it, replace each raw `<button ...>` with
`<Button variant="..." ...>` preserving its exact onClick/type/disabled
logic and icon, pick the variant by meaning (primary = main brand CTA,
secondary = neutral/cancel, ghost = low-emphasis text action, danger =
destructive, success = money-moving), run `npm run build` in `frontend/`
to confirm 0 errors, then `git add` + commit + push (remember to stage
the synced `backend/static/dist`, `backend/static/index.html`,
`pages/dist`, `pages/index.html` that `npm run build` regenerates).
After each file (or small batch of small files), update this TODO and
`CHANGELOG.md` before moving to the next one.

Counts below are raw `<button>` tags found via
`grep -rc "<button" frontend/src --include="*.tsx"` at the time this list
was written — use it as a rough size guide, not gospel (re-grep if this
file is old).

### Done
- [x] `components/dashboard/DashboardView.tsx` (hero CTAs; 8 raw buttons
  total in the file, only the hero's 4 were in scope and migrated —
  check the rest of the file for others still unconverted)
- [x] `components/affiliate/AffiliateView.tsx` (4/4 buttons migrated:
  wallet edit, wallet setup, wallet save/cancel, login)
- [x] `components/performance/PerformanceView.tsx` — reviewed; its 1
  "button" is a timeframe segmented-control, not a CTA, intentionally
  left as-is (see KNOWN_ISSUES.md). Its off-brand `purple-600` gradient
  was fixed separately.
- [x] `components/pricing/PricingView.tsx` (1/1 button migrated — the
  "Select & Pay" / "Plan Details" CTA).

### Not started — ordered roughly by traffic/visibility (do the top of
this list first; re-order if you learn something that changes priority)

- [x] `components/pricing/PurchaseModal.tsx` — close button, crypto
  "Pay Instantly" submit, and store-purchase (Bazaar/Myket) submit
  migrated to `Button` (3 of 11 raw buttons). The other 8 are
  selection-toggle pills (payment method, coin, SnappPay installment
  mode) — intentionally left raw, same reasoning as PerformanceView's
  segmented control. SnappPay's own submit button was intentionally
  left with its hardcoded `#00A859` brand green (third-party payment
  provider's own button-color convention, not our brand).
- [x] `components/signals/SignalsDesk.tsx` — 4 of 8 migrated (back-to-
  dashboard, profile/sign-in, view-plans CTA). Also fixed an off-brand
  `yellow-400` (not in palette at all) on the back button. Left: 3
  ALL/BUY/SELL filter-toggle pills (segmented control, same precedent
  as PerformanceView) and the "Full Audited Performance" link, which is
  styled as an inline text link, not a button shape — forcing it into
  `Button` would add unwanted padding/border, so left as a plain
  `<button>` with link-like classes.
- [x] `components/profile/ProfileView.tsx` — 7/7 buttons migrated (sign
  in, admin-affiliate hub, sign out, update password, delete-account
  open/confirm/cancel). Also fixed an off-brand `purple-600` in the
  admin-affiliate hub button's gradient.
- [ ] `components/settings/SettingsView.tsx` (10)
- [ ] `components/shell/Header.tsx` (3), `BottomDock.tsx` (5),
  `Footer.tsx` (3), `NavigationMenuSheet.tsx` (6) — global chrome, every
  page inherits these, high leverage.
- [ ] `components/features/FeaturesView.tsx` (2)
- [ ] `components/auth/AuthModal.tsx` (14) — login/register flow.
- [ ] `App.tsx` (9) — check what these are before converting; some may
  be structural (e.g. a tab-switcher) rather than CTAs, same caveat as
  PerformanceView's segmented control.
- [ ] `components/info/AboutView.tsx` (3), `FaqView.tsx` (2),
  `PrivacyView.tsx` (2), `TermsView.tsx` (2), `AiGuideView.tsx` (1)
- [ ] `components/support/SupportView.tsx` (1)
- [ ] `components/performance/TradeScreenshotModal.tsx` (2)
- [ ] Admin panel (lower end-user visibility but still part of "100% of
  the project", do after the above):
  - [ ] `views/AdminAffiliateView.tsx` (34 — biggest single file)
  - [ ] `views/admin/AdminUsersSection.tsx` (36 — biggest single file)
  - [ ] `views/AdminConfigSection.tsx` (12)
  - [ ] `views/admin/AdminSubscriptionsSection.tsx` (12)
  - [ ] `views/admin/AdminSupportCommsSection.tsx` (12)
  - [ ] `views/admin/AdminTelegramControlSection.tsx` (14)
  - [ ] `views/admin/AdminOverviewSection.tsx` (10)
  - [ ] `views/admin/AdminSignalsSection.tsx` (5)
  - [ ] `views/admin/AdminTradingSection.tsx` (3)
  - [ ] `views/admin/AdminDiagnosticsSection.tsx` (3)
  - [ ] `views/admin/AdminNotificationsSection.tsx` (3)
  - [ ] `views/admin/AdminStoresSeoSection.tsx` (2)
  - [ ] `views/admin/AdminHermesSection.tsx` (2)
  - [ ] `views/admin-cms/AdminCmsShell.tsx` (2)
  - [ ] `views/admin-cms/ConfigGuardrailModal.tsx` (2)
  - [ ] `views/admin-cms/SectionAiChatBox.tsx` (2)
- [ ] Re-grep `frontend/src` for `rounded-2xl` / `rounded-3xl` panel-like
  `<div>` blocks that should become `<Card>` instead of staying raw divs
  — this pass hasn't started at all yet (Button migration was prioritized
  first). Treat it as a second full pass after Button is done everywhere.
- [ ] `components/common/BackToDashboardButton.tsx` and
  `components/common/ErrorBoundary.tsx` each have exactly 1 `<button>` —
  low priority, but check whether `BackToDashboardButton` itself should
  simply become a thin wrapper around `Button` (likely yes).

## NEXT TASK AFTER THE ABOVE IS FULLY CHECKED OFF

The project owner's larger standing request (see `CHANGELOG.md`
2026-12-12 and earlier): bring the **entire** product — not just the
dashboard/guest landing — up to the same design caliber: real
brand-consistent styling everywhere, no leftover generic/placeholder-
feeling sections, and (where it genuinely adds value, not everywhere by
rote) the same quality of scroll-driven storytelling used on the
dashboard. Candidate pages to review for this once the component
migration above is done: Features, Pricing, Performance, Signals, About,
FAQ. Propose a page-by-page plan to the owner rather than assuming which
pages need the cinematic treatment vs. just a cleanup pass.
