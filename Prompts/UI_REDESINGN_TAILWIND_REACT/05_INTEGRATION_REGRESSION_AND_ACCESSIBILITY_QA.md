# 05 — Integration, Regression, and Accessibility QA

> **ACTIVATION GATE**
>
> Execute only after the relevant migration units have been implemented and individually approved, and the owner explicitly authorizes this integration/QA cycle. Confirm the exact release candidate branch and commit range. Do not infer that all migration units are complete from a progress percentage alone.

## 1. Goal

Verify that the migrated React + TypeScript frontend works as one coherent IBO-TS product and that existing features, routes, platform behavior, and visual standards remain intact.

This is a verification and defect-reporting prompt. Do not make broad fixes or refactors without approval.

## 2. Test coverage

Build a traceable test matrix from the approved baseline and migrated-unit reports:
- All routes and navigation paths.
- Signup, login, logout, session expiry, and account flows.
- Subscription selection and payment handoff/verification behavior (test safely; never make real purchases).
- Dashboard data, charts, tables, filters, and refresh.
- Exchange connection screens and safe credential-handling behavior; never use real user secrets in test fixtures.
- Trading-related screens and scanner displays using safe test data; do not submit live orders.
- Bot controls and emergency-stop UI behavior without triggering real production actions.
- Admin, support, notifications, and other existing workflows.
- PWA install, cache update, offline/fallback behavior where applicable.
- Android WebView navigation, keyboard, permissions, touch, safe areas, and back behavior.

Use mocks or isolated test environments for sensitive or financial workflows. Never run tests against production accounts or place live trades.

## 3. Visual and interaction QA

Compare each relevant page against the owner-approved design specification:
- White-default surfaces and approved brand tokens.
- Typography and readable sizing.
- RTL/LTR and mixed-direction strings.
- English digits in all UI values.
- Navigation consistency and independent page routes.
- Responsive layouts and chart/table overflow.
- Focus visibility, keyboard navigation, touch targets, and form feedback.
- Approved motion only; respect reduced-motion preferences where supported.

Do not introduce unapproved visual changes while testing.

## 4. Regression and technical checks

Run configured checks when safe and available:
- TypeScript type checking.
- Lint and formatting checks.
- Unit, component, integration, and end-to-end tests.
- Production build validation without deploying it.
- Dependency and bundle review.
- Browser console and network inspection.
- API contract compatibility checks.
- PWA and Android WebView smoke tests.

Record the exact command, environment, commit, result, and any skipped test with reason. A passing build alone is not proof of functional correctness.

## 5. Defect handling

Classify each finding:
- Blocker: data/security/financial risk, broken critical journey, or severe platform failure.
- Critical: major existing capability unavailable or significant regression.
- Major: important workflow or layout materially impaired.
- Minor: limited visual or interaction defect.
- Observation: non-blocking improvement or future decision.

For each defect include reproduction steps, expected behavior, actual behavior, affected platform, evidence, suspected area (clearly labeled as hypothesis), and proposed safe next step.

Do not silently fix defects outside the approved scope. Obtain owner approval for remediation scope. Never downgrade severity to make the release appear ready.

## 6. Deliverables and stop

Create:
`Prompt/V1/REPORTS/05_INTEGRATION_REGRESSION_QA.md`

Include coverage matrix, passed/failed/blocked/skipped tests, defect register, platform-specific results, visual review, accessibility findings, API compatibility evidence, commit range, and recommended next action.

Set status to `READY_FOR_OWNER_REVIEW` only if the evidence supports it. Otherwise use the appropriate blocked or failed status from Prompt 00. Stop and wait for the owner's decision.
