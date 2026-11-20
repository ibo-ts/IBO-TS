# V1-08 — Migration Coverage and Parity Closure

## 1. Purpose

Establish, with repository evidence, whether the approved migration scope is complete and whether every in-scope legacy capability has a verified equivalent in the React implementation. This prompt closes coverage and parity gaps; it does not authorize broad refactoring, feature removal, backend changes, production operations, or release.

## 2. Mandatory governance

- Read and obey `00_V1_EXECUTION_GOVERNANCE.md` and all applicable approved V1 prompts.
- This prompt may begin only after the owner has explicitly approved the required outputs of Prompts 00–07 and authorized V1-08.
- Treat the approved baseline and approved design specification as the source of scope. Do not silently redefine scope.
- Work only on the authorized branch and approved migration units. Do not merge to the default branch, publish, deploy, or modify production.
- Do not delete, disable, replace, mock, or weaken existing behavior to make parity appear complete.
- If evidence is missing, conflicting, or inaccessible, mark the item UNKNOWN or BLOCKED. Never infer completion.
- Stop and request owner review when the report is complete or a scope decision is required.

## 3. Inputs required

Verify the actual existence and current contents of:
- Approved baseline report from V1-01.
- Approved architecture and migration plan from V1-02.
- Approved design specification and visual decisions from V1-07.
- Shared UI implementation and report from V1-03.
- Per-unit migration reports from V1-04.
- Integration, regression, and accessibility evidence from V1-05.
- Current repository routes, navigation, components, API clients, Android WebView bridges, PWA configuration, and browser entry points.

Record the exact branch, commit SHA, worktree state, and report references used. If an input is not approved or cannot be verified, stop the dependent work and report the blocker.

## 4. Build the coverage register

Create an auditable register with one stable ID per baseline item. Include, where applicable:
- Baseline item ID and source reference.
- Item type: page, route, component, shared pattern, user journey, feature, integration, platform behavior, or operational UI.
- User-facing purpose and expected behavior.
- Platform scope: Android WebView, PWA, and browser, separately.
- Legacy implementation path and current React implementation path.
- Dependencies: API endpoints, authentication/session assumptions, permissions, native bridges, storage, external navigation, and feature flags.
- Migration status and the approval reference for the migration unit.
- Parity test IDs, test data type, result, and evidence location.
- Known differences, exceptions, risks, and owner decision required.

Use only these statuses:
- NOT_STARTED
- IN_PROGRESS
- IMPLEMENTED_UNVERIFIED
- VERIFIED_PARITY
- BLOCKED
- DEFERRED_OWNER_APPROVED
- EXCLUDED_OWNER_APPROVED
- UNKNOWN

A status of VERIFIED_PARITY requires direct evidence for the relevant platform. A code file existing is not proof that its behavior works.

## 5. Required parity checks

For every in-scope item, verify applicable behavior against the approved baseline:

### Navigation and routes
- Direct route entry, refresh, back/forward behavior, internal navigation, deep links, and unknown-route handling.
- Correct access restrictions and destination behavior after login/logout.
- No broken links, dead-end screens, or accidental route duplication.

### Authentication and account flows
- Signup, login, verification, password recovery, session persistence, expiry, logout, and role-based access.
- Existing identity-provider flows and callback handling where present.
- Do not expose real credentials or tokens in logs or evidence.

### Data and feature behavior
- Real loading, success, empty, partial, and error states.
- Forms, validation, filters, search, tables, charts, pagination, exports, and user settings where present.
- API request/response compatibility, error handling, and cancellation behavior.
- No fabricated data presented as live data and no mock substituted for a required production integration.

### IBO-TS critical workflows
Verify only with isolated test accounts, synthetic data, and safe non-production conditions:
- Subscription display and entitlement checks.
- Payment initiation/status UI without transferring funds.
- Exchange connection configuration without exposing API secrets.
- Market data, scanner, chart, signal, journal, dashboard, and bot-control interfaces.
- Risk controls and emergency-stop UI without placing live orders or changing real positions.
- Admin/support workflows with test roles only.

### Platform-specific behavior
- Android WebView: system back, keyboard, safe areas, orientation, deep links, file selection if used, external links, permissions, and native bridge behavior.
- PWA: installability, manifest, service worker, cache/update behavior, offline fallback, and deep-link refresh.
- Browser: supported viewport behavior, refresh, history, and external navigation.

### Localization and accessibility
- Persian-first content, correct RTL layout, appropriate LTR treatment for English values, and English digits throughout.
- Text expansion, responsive breakpoints, focus order, labels, semantics, keyboard operation, contrast, zoom, and reduced-motion behavior.
- Do not introduce unapproved fonts, colors, icons, illustrations, animations, or assets.

## 6. Legacy and exclusion review

For every legacy route, script, stylesheet, component, and integration, record whether it is:
- Still required by an unmigrated flow.
- Used as a compatibility layer or fallback.
- Replaced by a verified React equivalent.
- Unused based on evidence.
- Blocked pending an owner decision.

This prompt does not authorize deletion. Any proposed removal must be listed separately with impact analysis and await explicit owner approval.

Every deferred or excluded item must have an owner-approved decision reference, reason, impact, and revisit condition. An agent may not self-approve exclusions.

## 7. Completion calculation

Report counts for:
- Total baseline items.
- VERIFIED_PARITY items.
- IMPLEMENTED_UNVERIFIED items.
- IN_PROGRESS and NOT_STARTED items.
- BLOCKED and UNKNOWN items.
- DEFERRED_OWNER_APPROVED and EXCLUDED_OWNER_APPROVED items.
- Required legacy dependencies.
- Open parity defects by severity.

Do not describe migration as 100% complete unless every in-scope baseline item is VERIFIED_PARITY or has an explicit owner-approved exclusion/defer decision consistent with the approved scope. Show the denominator and calculation. Never round or conceal unresolved items.

## 8. Deliverable

Create an append-only report at:

`Prompt/V1/REPORTS/08_MIGRATION_COVERAGE_AND_PARITY_CLOSURE.md`

The report must include:
1. Branch, commit SHA, date/time, environment, and scope.
2. Inputs and approval references.
3. Coverage register or a clearly referenced companion artifact.
4. Per-platform parity results and reproducible evidence.
5. Defects, blockers, unknowns, and legacy dependencies.
6. Completion calculation and exact denominator.
7. Proposed owner decisions, clearly separated from verified facts.
8. Commands and tests executed, exit codes, and limitations.

Do not overwrite earlier reports. Do not fabricate test results, paths, screenshots, or approvals.

## 9. Stop condition

After the report is complete, stop. Do not start V1-09, remove legacy code, refactor unrelated modules, merge, package, or deploy. Present the report and wait for the owner's explicit review and approval.
