# 04 — Incremental Page and Feature Migration

> **ACTIVATION GATE**
>
> Execute only after Prompts 00–03 are completed and explicitly approved to the extent required by their gates, the React foundation and shared UI are verified, and the owner has approved the exact migration unit(s) for this cycle.
>
> Verify the approved baseline migration-unit register and the latest owner-approved sequence. If either is missing, stop. Do not select pages by guesswork.

## 1. Goal

Migrate existing IBO-TS pages and feature surfaces to React + TypeScript in small, reversible, independently testable units while preserving exact existing product behavior.

## 2. Unit-by-unit protocol

For each approved unit:
1. State its stable ID, page/route, user journey, dependencies, and acceptance criteria.
2. Inspect the current implementation and trace all data, events, API calls, permissions, and state transitions.
3. Capture a baseline of existing behavior before changes.
4. Define parity cases for normal, loading, empty, validation, error, permission-denied, and edge states.
5. Record branch, commit, clean/dirty state, backup/snapshot, and rollback.
6. Implement only the approved unit using the shared design system.
7. Test the complete user journey and all relevant states.
8. Verify Android WebView first, PWA second, browser third.
9. Review every diff and confirm no out-of-scope behavior changed.
10. Report evidence and stop for owner approval before starting another unit.

## 3. Feature preservation checklist

For each migrated page, explicitly verify all applicable existing capabilities, including:
- Navigation, route identity, deep links, and return/back behavior.
- Authentication state, access permissions, and session expiry behavior.
- Forms, field constraints, validation, submit prevention, and error messages.
- API request methods, payloads, headers, response handling, and retry behavior.
- Loading, empty, success, warning, and failure states.
- Charts, tables, filters, sorting, pagination, and data refresh.
- User preferences and persistence behavior.
- Notifications, dialogs, confirmation steps, and support entry points.
- Keyboard, touch, accessibility, and responsive behavior.

Do not remove a control because it appears unused. Confirm its purpose from source and baseline evidence first.

## 4. Protected business logic

React components must not become a place to reimplement trading, scanner, risk, payment, subscription, wallet, exchange, or authorization rules. Reuse existing backend contracts and approved frontend service boundaries. Do not change API semantics to accommodate a component.

If the current frontend contains business logic that is not documented in the baseline, preserve it exactly and request a separate owner decision before any refactor.

## 5. Migration and coexistence

- Keep legacy and React routes interoperable during transition.
- Avoid duplicate sources of truth for authentication, user settings, or server data.
- Preserve URL compatibility and refresh/deep-link behavior.
- Do not remove legacy files until every dependent route and platform has been verified and the owner explicitly approves cleanup.
- Avoid broad search-and-replace changes.
- Keep each unit small enough to revert without undoing unrelated work.

## 6. Test and evidence requirements

For each unit, record:
- Exact commands and actual results for typecheck, lint, build, and tests.
- User journey test results.
- Android WebView evidence and issues.
- PWA evidence and issues.
- Browser evidence and issues.
- Console/network errors and their disposition.
- Visual comparison against the approved design.
- Accessibility and RTL/LTR/English-digit checks.
- Diff summary and rollback verification.

Never fabricate screenshots, test output, logs, or successful results. If a platform cannot be tested, mark it unverified and do not call the unit fully verified.

## 7. Deliverables and stop

Append a unit report to:
`Prompt/V1/REPORTS/04_PAGE_FEATURE_MIGRATION_LOG.md`

Include unit ID, route, scope, files changed, behavior parity matrix, tests, platform results, known gaps, commit, rollback, and owner decision. Stop after one approved unit with status `READY_FOR_OWNER_REVIEW`. Do not start the next unit without explicit approval.
