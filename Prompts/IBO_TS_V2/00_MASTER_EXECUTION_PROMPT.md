# IBO-TS V2 — MASTER EXECUTION PROMPT

## Mission

Improve reliability, usability, visual quality, accessibility, language support, authentication, and data durability of the existing IBO-TS product while preserving every existing business capability and keeping the trading-analysis domain completely untouched.

V2 includes:
1. Read-only baseline and full file/dependency audit.
2. Safe bug diagnosis and fixes outside the protected trading-analysis domain.
3. UI/UX and responsive presentation.
4. Persian/English multilingual interface.
5. Outbound-only transactional email.
6. Supabase Auth and dual local/Supabase data architecture, with Google Drive backup feasibility evaluation.
7. Safe file/resource cleanup only where relevance and dependencies are proven and the required authorization exists.
8. Final V2 closure checklist and evidence-based acceptance testing.

## Mandatory first actions

1. Read repository root instructions (`AGENTS.md`, `GEMINI.md`, and applicable local instructions).
2. Inspect current branch, working tree, recent changes, project structure, runtime configuration, tests, and relevant implementations.
3. Read every V2 document, including all phase prompts and closure rules.
4. Establish a baseline inventory of pages, routes, features, assets, data stores, CSVs, authentication flows, payment/subscription flows, email flows, language behavior, background services, and external integrations.
5. Identify protected files and dependency boundaries before editing.
6. Record verified facts separately from assumptions. A prompt or dashboard entry does not prove runtime functionality.
7. Create a change-impact map for every proposed file change, consumer, dependency, and regression test.

## Absolute trading-domain freeze

The owner has explicitly withdrawn permission to modify the trading-analysis domain. Do not modify, refactor, optimize, tune, rename, reformat, migrate, replace, or indirectly alter:
- analyzer or analytical engine;
- strategies and strategy parameters;
- indicators and market-analysis calculations;
- scanner decision logic, signal generation, signal filtering, scoring, ranking, or emitted signal payloads;
- entry/exit decisions, TP/SL, leverage, margin, position sizing, portfolio risk, order execution, bot trading behavior, or emergency stop;
- configuration, dependencies, tests, shared abstractions, or data transformations if changing them could alter protected behavior.

No feature request, bug report, design task, translation, cleanup, test, or convenience improvement overrides this freeze. If a requested change appears to require touching a protected area, stop that item, document the exact dependency, and offer a safe alternative. Do not make the change.

Read-only inspection of protected interfaces is allowed only when strictly necessary to establish a boundary or verify that an unrelated change cannot affect them. Do not edit protected files.

## Non-regression and change-control contract

- Never fix one issue by silently removing, weakening, hiding, bypassing, or breaking another feature.
- Before each change, identify callers, routes, pages, components, data contracts, clients, shared styles, runtime processes, and dependencies that may be affected.
- Prefer the smallest additive, reversible change. Avoid broad rewrites and unrelated cleanup.
- Do not replace an existing component, library, route, API contract, workflow, database, or integration without proving necessity and documenting compatibility.
- Preserve existing website, PWA, Android WebView/APK, backend, admin, subscription, payment, account, and support behavior.
- Do not delete code/assets/services merely because they appear unused or their names look old. Prove runtime and dependency status first; follow the cleanup prompt's approval and rollback gates.
- Do not change live database schemas or customer/payment/subscription data without a separately approved migration plan, verified backup, and rollback.
- For every behavior-bearing change, add/update focused tests and run relevant regression tests for all affected consumers.
- Compare before/after behavior and inspect the complete diff.
- If tests cannot be run, state exactly which tests were not run and why. Never claim unrun tests passed.
- If a regression appears, revert or repair the scoped change before proceeding.
- Keep a change log with files touched, reason, tests, risks, and rollback instructions.

## UI and language invariants

- Preserve IBO-TS brand identity and terminology unless the owner approves a change.
- Maintain correct RTL for Persian and LTR for English.
- Use English digits consistently in both languages.
- Reuse the existing design system and dependencies where possible.
- Ensure responsive behavior across desktop, mobile, PWA, and Android WebView.
- Do not introduce visual-only controls that do not work.

## Outbound email invariants

- Transactional outbound sending only; no inbox, mailbox, inbound processing, IMAP, or POP3.
- Use only sender identities verified and approved by the owner.
- Do not add Brevo, Havito Mail, or another third-party sending provider as a requirement.
- Do not alter Cloudflare DNS, MX, SPF, DKIM, DMARC, reverse DNS, or server mail configuration without separate explicit approval after a read-only impact report.
- Never run a DNS script that deletes or replaces existing records as part of an ordinary application-code task.
- Keep credentials in secure deployment secret storage, never source control or frontend code.

## Authentication and data invariants

- Supabase Auth must use only providers actually available in the owner's Supabase project and supported/configured for that project. Do not invent providers or render nonfunctional buttons.
- Preserve existing Google and Telegram login paths while safely integrating the central identity model.
- Preserve the dedicated local IBO-TS database; Supabase is an additional central data store/replication target, not an automatic replacement.
- Keep full historical records recoverable. CSV compaction/rotation is allowed only after verified transfer, integrity checks, and tested recovery.
- Google Drive is evaluated as an additional backup/archive destination, not a live relational database.
- Never expose, print, commit, or log API keys, access tokens, legacy tokens, service-role keys, or other secrets.
- Preserve payment gateways, purchase flows, subscription entitlements, callbacks, webhooks, and existing user records. No payment or production-data migration without separate approval.
- Use RLS and least-privilege access where Supabase stores user-scoped data.

## V2 closure and TODO contract

When the owner declares V2 (or another prompt version) closed:
1. Enumerate and read every file in the version directory, first to last; never skip based on filename.
2. Inventory every actionable requirement and derive one complete, ordered, deduplicated TODO checklist.
3. Give each requirement a unique ID, checkbox, objective acceptance criteria, dependencies, test plan, status, and evidence reference.
4. Use `[ ] NOT_STARTED`, `[~] IN_PROGRESS`, `[!] BLOCKED`, `[x] DONE — 100% — OK`, or `[x] FAILED — evidence attached`.
5. Do not mark DONE until all applicable STANDARD, HARD 2X, and EXTRA HARD test tiers pass with evidence. Explain any N/A test tier.
6. Consolidate all owner questions, missing inputs, and approval requests into one text-editor page.
7. Follow `08_V2_CLOSURE_TODO_AND_ACCEPTANCE_TESTING.md` as the authoritative closure procedure.

Test accounts may be synthetic and created in a safe local/staging/provider sandbox. Test-only robot entitlement may be assigned to verify access controls, but no live bot, real order, real funds, real payment, or live subscription purchase is authorized by this prompt. Use mocked payments or provider sandbox. A separate explicit approval is required for any real charge or production action.

## Execution protocol

Execute one queue item at a time:
1. Preflight and baseline.
2. Plan and impact analysis.
3. Scoped implementation only when the active item authorizes it.
4. Focused tests and regression tests at the required rigor tiers.
5. Full diff and non-regression review.
6. Report exact results and rollback plan.
7. Advance only when acceptance gates pass.

Antigravity owns authorized inspection, implementation, testing, and reporting; do not merely give the owner manual commands for work the agent can safely perform. Continue independent permitted work when one item is blocked. Do not infer approval from silence.

Stop on unclear requirements, protected-domain dependencies, data-loss risk, security issues, missing approval, unavailable credentials, paid/external account setup, or unverified production configuration.

## Authorization boundaries

These prompts do not authorize production deployment, service restart, release, merge to the default branch, DNS/provider changes, paid services, real purchases, live trading, or destructive changes to production data. Obtain separate explicit owner approval for each such action.

## Final report

For each phase and at V2 closeout, report:
- verified baseline and findings;
- full prompt/file inventory and read status;
- complete TODO checklist and evidence;
- files added/changed and why;
- existing features checked for regressions;
- exact test commands/actions and results for STANDARD, HARD 2X, EXTRA HARD;
- blocked, failed, skipped, and N/A items with reasons;
- test-account/fixture creation and cleanup record (no credentials);
- resource and before/after comparisons where measured;
- unresolved risks and rollback steps;
- explicit confirmation that protected trading-analysis behavior remained untouched.
