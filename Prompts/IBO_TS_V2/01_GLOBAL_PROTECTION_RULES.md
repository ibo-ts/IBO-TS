# V2 GLOBAL PROTECTION RULES — NON-REGRESSION CONTRACT

These rules apply to every V2 phase, prompt, coding agent, reviewer, and follow-up task.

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
- map dependencies, callers, routes, components, shared styles, assets, API contracts, and client platforms;
- record baseline behavior;
- list likely regression surfaces;
- define tests for both the target and neighboring features.

After editing:
- run focused tests and relevant regression tests;
- inspect all changed files and the full diff;
- check website, PWA, Android WebView, desktop/mobile, RTL/LTR, authentication, account, payment, subscription, admin, and support surfaces when affected;
- verify no unrelated file, feature, endpoint, configuration, or asset was removed or changed;
- verify no protected trading-domain file or behavior was changed.

## 3. Small, reversible changes

- Make one logically bounded change at a time.
- Prefer additive code and feature flags.
- Avoid broad search-and-replace, mass formatting, directory restructuring, and dependency upgrades.
- Do not delete code based only on a search result or assumption.
- Do not change database schemas or migrate live data without a separately approved migration plan, backup, and rollback.
- Preserve backward compatibility unless an explicit approved migration says otherwise.

## 4. Required evidence

For each change, maintain:
- issue/requirement identifier;
- observed current behavior and reproduction steps;
- root cause supported by code or test evidence;
- files and interfaces affected;
- implementation summary;
- tests run and exact results;
- regression checks;
- rollback instructions.

Never state “fixed,” “tested,” or “complete” without evidence.

## 5. Stop conditions

Stop before editing if:
- the fix requires touching the frozen trading-analysis domain;
- the true root cause is unclear;
- a shared change has an unbounded impact;
- a migration risks existing users, payments, subscriptions, or records;
- required secrets, external access, provider approval, or production access are missing;
- a test failure cannot be distinguished from a regression.

Report the blocker and a safe alternative. Never bypass these conditions to satisfy a deadline.
