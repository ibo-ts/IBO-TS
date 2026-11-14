# V2 GLOBAL PROTECTION RULES — NON-REGRESSION CONTRACT

These rules apply to every V2 phase, prompt, coding agent, reviewer, test agent, and follow-up task.

## 1. Frozen trading-analysis domain

The owner does not authorize any modification to the analyzer, analytical engine, strategies, indicators, scanner decision-making, signal generation/output, filters, scoring, ranking, trade decisions, TP/SL, leverage, margin, position sizing, risk controls, order execution, bot trading behavior, or emergency stop.

This is a hard prohibition, not a preference. Do not edit, refactor, optimize, tune, rename, reformat, migrate, replace, or change dependencies/configuration/tests in a way that can affect these systems.

If a bug is found in this domain:
- document the evidence and impact;
- do not patch it;
- explain that it is outside V2 authorization;
- ask the owner whether they want a separate discussion. Do not repeatedly seek permission during an unrelated task.

## 2. No collateral damage

A task is not complete if its requested feature works but an existing feature is broken.

Before editing:
- map dependencies, callers, routes, components, shared styles, assets, API contracts, runtime processes, and client platforms;
- record baseline behavior;
- list likely regression surfaces;
- define tests for both the target and neighboring features.

After editing:
- run focused tests and relevant regression tests;
- inspect all changed files and the full diff;
- check website, PWA, Android WebView, desktop/mobile, RTL/LTR, authentication, account, payment, subscription, admin, support, email, and data-storage surfaces when affected;
- verify no unrelated file, feature, endpoint, configuration, or asset was removed or changed;
- verify no protected trading-domain file or behavior was changed.

## 3. Small, reversible changes

- Make one logically bounded change at a time.
- Prefer additive code and feature flags.
- Avoid broad search-and-replace, mass formatting, directory restructuring, and dependency upgrades.
- Do not delete code based only on a search result or assumption.
- Do not change database schemas or migrate live data without a separately approved migration plan, backup, and rollback.
- Preserve backward compatibility unless an explicit approved migration says otherwise.

## 4. Required evidence and TODO statuses

For each change, maintain:
- issue/requirement ID;
- observed current behavior and reproduction steps;
- root cause supported by code or test evidence;
- files and interfaces affected;
- implementation summary;
- exact tests run and results;
- regression checks;
- rollback instructions;
- evidence references and date/time with timezone.

Use only these checklist statuses:
- `[ ] NOT_STARTED`
- `[~] IN_PROGRESS`
- `[!] BLOCKED`
- `[x] DONE — 100% — OK`
- `[x] FAILED — evidence attached`

Never mark DONE without passing every applicable acceptance criterion and the required test levels. If tests are not run, flaky, unavailable, or fail, do not claim 100% completion.

## 5. Three required test rigor tiers

For every applicable behavior-bearing requirement, test:
- STANDARD: normal expected usage and valid user flows.
- HARD 2X: twice the agreed normal test load/volume where measurable, concurrency, retries, slow/intermittent network, duplicate requests and boundary values.
- EXTRA HARD: safe maximum test volume in an isolated environment, restart/failure recovery, malformed test data, race/idempotency, security isolation, rollback and resource checks.

Use local/staging/sandbox environments and synthetic/anonymized data. Never overload production or use this as permission for live trading, real purchases, or external abuse. Mark N/A only with a technical reason and reviewer confirmation.

## 6. Test accounts and real-world actions

Synthetic test accounts and test fixtures may be created in local/staging/provider sandbox environments when supported. Test-only subscription or robot-entitlement state may be assigned to validate UI and authorization boundaries.

This does NOT authorize:
- a live trading bot or real order;
- real funds, wallet transfers, or real payment charges;
- purchasing a live subscription;
- changing production user entitlements or payment records;
- production deployment, destructive migrations, or external account changes.

Use mocks, fixtures, or provider sandbox modes. A real charge or production action requires separate explicit owner approval.

## 7. One consolidated owner-input page

When owner input, credentials, external account setup, or approval is required, gather all known requests into one consolidated text-editor page. Include purpose, exact missing inputs, whether each is secret, safe retrieval/configuration instructions, what work can continue, and the precise approval being requested.

Do not scatter multiple questions when they can be consolidated. Never ask the owner to paste secrets into chat or commit them to source control. Do not claim the page is visible until confirmed by the UI.

## 8. Execution ownership and continuation

Antigravity owns all authorized inspection, implementation, tests, and reporting. Do not merely provide manual commands for tasks the agent can safely perform.

Continue independent permitted work if one item is blocked. Stop only the affected item for missing permissions, external setup, production approval, data-loss risk, security issue, or frozen-domain dependency. Do not infer approval from silence.

## 9. Stop conditions

Stop before editing if:
- the change requires touching the frozen trading-analysis domain;
- the true root cause is unclear;
- a shared change has unbounded impact;
- a migration risks existing users, payments, subscriptions, or records;
- required secrets, external access, provider approval, or production access are missing;
- a test failure cannot be distinguished from a regression.

Report the blocker and safe alternative. Never bypass these conditions to satisfy a deadline.

## 10. Version closure rule

When the owner declares a prompt version closed, read every file in that version directory from first to last, regardless of filename or apparent importance. Derive a complete ordered TODO checklist with individual checkboxes, unique IDs, acceptance criteria, test plans, statuses, and evidence. For V2, follow `08_V2_CLOSURE_TODO_AND_ACCEPTANCE_TESTING.md`. Treat the closed specification as frozen; later changes require an explicit amendment or new version.
