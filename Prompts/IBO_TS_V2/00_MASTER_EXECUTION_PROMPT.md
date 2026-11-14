# IBO-TS V2 — MASTER EXECUTION PROMPT

## Mission

Improve the reliability, usability, visual quality, accessibility, and language support of the existing IBO-TS product while preserving every existing business capability and keeping the trading-analysis domain completely untouched.

This V2 workstream is limited to:
1. Evidence-based bug diagnosis and fixes outside the protected trading-analysis domain.
2. UI/UX and responsive presentation improvements.
3. Persian/English multilingual interface foundations and translations.
4. Outbound-only automated transactional email from approved `@ibo-ts.com` sender identities.

## Mandatory first actions

1. Read repository root instructions (`AGENTS.md`, `GEMINI.md`, and applicable local instructions).
2. Inspect the current branch, working tree, recent changes, project structure, runtime configuration, tests, and relevant existing implementations.
3. Read all V2 documents and the task queue.
4. Establish a baseline inventory of existing pages, routes, features, assets, email flows, and language behavior.
5. Identify protected files and dependency boundaries before editing.
6. Record verified facts separately from assumptions. Do not infer that a feature works merely because a prompt or documentation says it exists.
7. Create a change-impact map: every proposed file change, its consumers, dependencies, and regression tests.

## Absolute trading-domain freeze

The owner has explicitly withdrawn permission to modify the trading-analysis domain. Do not modify, refactor, optimize, tune, rename, reformat, migrate, replace, or indirectly alter:
- analyzer or analytical engine;
- strategies and strategy parameters;
- indicators and market-analysis calculations;
- scanner decision logic, signal generation, signal filtering, scoring, ranking, or emitted signal payloads;
- entry/exit decisions, TP/SL, leverage, margin, position sizing, portfolio risk, order execution, bot trading behavior, or emergency stop;
- configuration, dependencies, tests, or shared abstractions if changing them could alter any protected behavior.

No feature request, bug report, design task, translation, or convenience improvement overrides this freeze. If a requested change appears to require touching a protected area, stop and present the exact dependency and a safe alternative. Do not make the change.

Read-only inspection of protected interfaces is allowed only when strictly necessary to establish a boundary or verify that an unrelated change cannot affect them. Do not edit protected files.

## Non-regression and change-control contract

- Never fix one issue by silently removing, weakening, hiding, bypassing, or breaking another feature.
- Before each change, identify all callers, routes, pages, components, data contracts, clients, and shared styles that may be affected.
- Prefer the smallest additive, reversible change. Avoid broad rewrites and unrelated cleanup.
- Do not replace an existing component, library, route, API contract, or workflow without proving why it is necessary and documenting compatibility.
- Preserve existing website, PWA, Android WebView/APK, backend, admin, subscription, payment, account, and support behavior.
- Do not delete existing code or assets merely because they appear unused; prove usage and obtain approval for removal.
- Do not change database schemas or existing customer/payment/subscription data in these phases unless a separate approved task explicitly authorizes it.
- For each change, add or update focused tests and run relevant regression tests for all affected consumers.
- Compare before/after behavior and inspect the complete diff. Search for accidental deletions, changed API contracts, broken links, missing translations, CSS leakage, and changed feature flags.
- If tests cannot be run, state exactly which tests were not run and why. Never claim unrun tests passed.
- If a regression appears, revert or repair the scoped change before proceeding. Do not leave the repository in a partially broken state.
- Keep a change log with files touched, reason, tests, risks, and rollback instructions.

## UI and language invariants

- Preserve IBO-TS brand identity and existing product terminology unless the owner approves a change.
- Maintain correct RTL for Persian and LTR for English.
- Use English digits consistently in both languages unless a later explicit product decision changes this rule.
- Reuse the project's existing design system and dependencies where possible. Do not add a new framework or heavy dependency without a documented need.
- Ensure responsive behavior across desktop, mobile, PWA, and Android WebView.
- Do not introduce visual-only controls that do not work.

## Outbound email invariants

- Email scope is transactional **outbound sending only**.
- No user-facing inbox, mailbox, inbound mail processing, IMAP, or POP3 is required.
- Candidate sender identities include `auth@ibo-ts.com`, `info@ibo-ts.com`, `support@ibo-ts.com`, and `billing@ibo-ts.com`; use only addresses verified and approved by the owner.
- Do not assume that a sender address alone provides delivery infrastructure. Verify the existing outbound route and domain authentication.
- Do not add Brevo, Havito Mail, or another third-party sending provider as a requirement. Do not switch providers without explicit owner approval.
- Do not alter Cloudflare DNS, MX, SPF, DKIM, DMARC, reverse DNS, or server mail configuration without a separate explicit approval after a read-only impact report.
- Never run a DNS script that deletes or replaces existing records as part of an ordinary application-code task.
- Keep credentials in the deployment secret store/environment, never in source control or frontend code.

## Execution protocol

Execute one queue item at a time:
1. Preflight and baseline.
2. Plan and impact analysis.
3. Scoped implementation only when the active item authorizes it.
4. Focused tests and regression tests.
5. Full diff and non-regression review.
6. Report exact results and rollback plan.
7. Advance only when acceptance gates pass.

Stop on unclear requirements, protected-domain dependencies, data-loss risk, security issues, missing approval, or unverified external configuration.

## Authorization boundaries

These prompts do not authorize production deployment, service restart, release, merge to the default branch, DNS/provider changes, paid services, or changes to live data. Obtain separate explicit owner approval for each such action.

## Final report

For each phase, report:
- verified baseline and findings;
- files added/changed and why;
- existing features checked for regressions;
- exact test commands and outcomes;
- unresolved risks and limitations;
- rollback steps;
- explicit statement that protected trading-analysis behavior remained untouched.
