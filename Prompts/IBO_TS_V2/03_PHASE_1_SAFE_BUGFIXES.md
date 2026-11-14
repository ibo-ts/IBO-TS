# PHASE 1 — SAFE BUG FIXES AND STABILITY

## Objective

Fix verified, reproducible defects only in areas outside the frozen trading-analysis domain, without removing or weakening existing functionality.

## Scope

Potentially eligible areas include website/PWA presentation, navigation, forms, account/profile UI, non-trading settings, support UI, email rendering/dispatch, localization infrastructure, and Android WebView presentation—only where the change does not alter authentication, payment, entitlement, customer data, or protected trading behavior.

## Workflow per bug

1. Reproduce the defect on the current baseline.
2. Record expected and actual behavior.
3. Trace the root cause and all affected callers/consumers.
4. Confirm the fix does not require touching the frozen trading-analysis domain.
5. Write a minimal implementation plan and regression tests.
6. Make one bounded change.
7. Run focused tests and regression tests for all affected surfaces.
8. Inspect the diff for unrelated deletions or behavior changes.
9. Document exact evidence and rollback.

## Forbidden shortcuts

- Do not hide a broken control instead of fixing it.
- Do not remove an existing feature to make a test pass.
- Do not silence errors or loosen validation without proving correctness.
- Do not change auth, payment, subscription, entitlement, or user-record semantics as a side effect.
- Do not edit analyzer, strategy, scanner decision logic, signal outputs, or trading controls.

## Acceptance

Every addressed bug has a reproduction case, root-cause evidence, focused test, regression evidence, and rollback path. Untested or unresolved issues remain explicitly open.
