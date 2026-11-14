# IBO-TS V2 — Product Quality, UI, Multilingual, Outbound Email, Authentication & Data

This directory contains the complete V2 specification set. V2 includes improvements that preserve all existing product capabilities and keep the trading-analysis domain completely untouched.

## Start here

1. Read `00_MASTER_EXECUTION_PROMPT.md`.
2. Read `01_GLOBAL_PROTECTION_RULES.md`.
3. Read `TASK_QUEUE.md`.
4. Read every phase prompt from beginning to end before working on that phase.
5. Inspect repository instructions and actual implementation; never decide from filenames alone.
6. Apply `08_V2_CLOSURE_TODO_AND_ACCEPTANCE_TESTING.md` whenever the owner declares V2 (or another prompt version) closed.

## V2 scope

- Read-only baseline, inventory, and dependency audit.
- Evidence-based bug investigation and safe fixes outside the protected trading-analysis domain.
- File-by-file relevance and resource audit, with safe removal only under the applicable authorization and approval gates.
- UI/UX, responsive design, accessibility and visual consistency.
- Persian/English multilingual UI.
- Outbound-only transactional email using approved IBO-TS domain sender identities.
- Supabase Auth using only providers actually available and configured in the owner's Supabase project.
- Preserve the dedicated local IBO-TS database while evaluating/implementing approved Supabase data replication and archival.
- Evaluate Google Drive as an additional encrypted backup/archive destination, not as a live database replacement.
- Complete TODO generation, evidence-based checkboxes, and STANDARD / HARD 2X / EXTRA HARD test tiers at V2 closure.

## Explicitly frozen

The analyzer, analytical engine, strategies, indicators, scanner decision logic, signal generation/output, signal ranking/scoring, market filters, trade decisions, order execution, TP/SL, leverage, margin, portfolio risk, bot trading behavior, and emergency-stop behavior are frozen. See global protection rules.

## V2 closure

The owner has stated that V2 is the final prompt pack for this scope. When the owner declares V2 closed, treat the directory as a closed specification set: read every file in order, inventory every requirement, and create one complete TODO checklist. Do not infer completion from code presence or claims. Every applicable item requires evidence-backed STANDARD, HARD 2X, and EXTRA HARD testing before it can be marked `DONE — 100% — OK`.

## Execution and authorization

Antigravity owns execution of authorized work; it must not simply hand the owner manual commands for tasks it can perform. This does not authorize live trades, real purchases, production data destruction, production deployment, DNS changes, paid services, or external account changes. Use synthetic test accounts and sandbox/mock payment and robot-entitlement tests only unless the owner separately approves a specific live action.

When owner input is required, gather all known questions and approvals into one consolidated text-editor page. Never request secrets in chat or expose secret values.

Creating these documents does not itself mean application code has been changed, deployment completed, or tests passed.
