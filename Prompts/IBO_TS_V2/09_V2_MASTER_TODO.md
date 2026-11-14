# IBO-TS V2 — MASTER TODO CHECKLIST
Status at creation: all implementation/audit tasks are NOT_STARTED. This document is the consolidated execution checklist derived after reading all 11 files in `Prompts/IBO_TS_V2/` completely. No item is marked DONE merely because it is described here.

## Status legend
- [ ] NOT_STARTED
- [~] IN_PROGRESS
- [!] BLOCKED
- [x] DONE — 100% — OK
- [x] FAILED — evidence attached

For each item, append execution date/time (Asia/Tehran), responsible role, commit/artifact, environment, exact test actions/commands, STANDARD result, HARD 2X result, EXTRA HARD result, N/A justification if relevant, evidence reference, reviewer, and rollback details. Only use DONE — 100% — OK after every applicable acceptance criterion and test tier passes.

## A. Specification and baseline audit

- [x] V2-001 — Read repository root and local agent instructions (AGENTS.md, GEMINI.md, applicable nested rules); record paths and precedence. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Super-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-002 — Record branch, working-tree state, latest commits, uncommitted changes, and actual deployed/latest build identity. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Super-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-003 — Inventory every repository file/directory relevant to V2; inspect each file's content and dependency/runtime usage, not its name alone. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-004 — Inventory website, routes, pages, components, shared CSS/JS, backend services, PWA and Android WebView entry points. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-005 — Inventory existing features and behavior; map dependencies, callers, shared components, APIs, runtime services, background processes and external integrations. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-006 — Reproduce and document eligible bugs outside the frozen trading domain with expected/actual behavior, steps, logs, severity and evidence-based root cause. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-007 — Map current design system: fonts, colors, spacing, buttons, forms, navigation, cards, dialogs, breakpoints, themes, RTL/LTR and accessibility. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-008 — Audit language coverage, hard-coded strings, locale resources, dynamic messages, number/date formatting, persistence, direction switching and missing translations. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-009 — Map every transactional email trigger, template, sender, dispatcher, retry/failure path, provider fallback, environment secret and DNS dependency. Do not run DNS automation. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Sub-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-010 — Identify frozen trading-domain files/interfaces and create a read-only boundary map; no edits to those files. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Super-Agent 1 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]
- [x] V2-011 — Produce file-by-file impact matrix, proposed implementation sequence, regression surfaces, owner decisions and unresolved unknowns. Phase 0 acceptance requires zero modifications. [DONE — 100% — OK | 2026-11-14 Asia/Tehran | Super-Agent 1 & 2 | Ref: docs/V2_PHASE_0_BASELINE_AUDIT.md]

## B. Safe bug fixes and stability

- [ ] V2-012 — For each approved eligible bug, reproduce baseline and record expected/actual behavior.
- [ ] V2-013 — Trace root cause and all affected callers/consumers; prove the fix does not require frozen-domain changes.
- [ ] V2-014 — Define minimal reversible fix, focused test, neighboring-feature regression tests and rollback before editing.
- [ ] V2-015 — Implement only bounded fixes outside frozen domain; do not hide controls, remove features, silence errors, loosen validation, or alter auth/payment/subscription semantics as a side effect.
- [ ] V2-016 — Inspect full diff for unrelated deletions, API contract changes and collateral behavior; record exact tests and rollback. Unresolved/untested defects remain open.

## C. UI/UX and responsive quality

- [ ] V2-017 — Audit and reuse existing framework, CSS architecture, design system, components and dependencies; justify any new dependency before use.
- [ ] V2-018 — Define/consolidate design tokens for typography, spacing, color, borders, elevation, focus and motion.
- [ ] V2-019 — Standardize buttons, inputs, selects, tables, cards, dialogs, alerts, navigation, empty/loading/error states without breaking existing functionality.
- [ ] V2-020 — Remove arbitrary decorative geometry and inconsistent one-off styling only where safe and approved.
- [ ] V2-021 — Verify contrast, keyboard focus, accessible labels, touch targets and reduced-motion behavior.
- [ ] V2-022 — Test desktop, mobile, PWA and Android WebView; test both themes where supported and every page consuming changed shared components.
- [ ] V2-023 — Verify Persian RTL and English LTR readiness; charts remain presentation-only and their data/calculations/signals/trading actions remain unchanged.
- [ ] V2-024 — Record page/component matrix, before/after evidence, accessibility checks and regression results.

## D. Persian/English multilingual UI

- [ ] V2-025 — Inventory all user-visible static and dynamic strings, validation, errors, notifications, emails, dates and server messages.
- [ ] V2-026 — Implement centralized translation resources compatible with the existing stack; no unjustified heavy framework.
- [ ] V2-027 — Add language selector and persist user choice using a safe existing preference mechanism.
- [ ] V2-028 — Verify Persian RTL and English LTR including directional icons, alignment, navigation and layout.
- [ ] V2-029 — Ensure English digits in both locales; localize labels, helpers, validation, errors, empty/loading states, accessibility labels, navigation and transactional email templates.
- [ ] V2-030 — Use parameterized messages/pluralization; provide safe fallback; do not expose missing translation keys.
- [ ] V2-031 — Verify language changes do not log users out, reset forms, alter account state, subscriptions or payments.
- [ ] V2-032 — Preserve API fields, database identifiers, strategy names, signal payload fields and machine-readable values; produce translation coverage report for desktop/mobile/PWA/Android WebView.

## E. Outbound-only transactional email

- [ ] V2-033 — Inspect existing direct_mailer.py, email_service.py, email_templates.py, auth_utils.py, auth_routes.py and all actual call sites/triggers; distinguish code presence from active runtime path.
- [ ] V2-034 — Map existing signup verification/OTP, login security, password reset, welcome, payment/subscription and other already-existing transactional events; do not invent flows or change security/business rules.
- [ ] V2-035 — Consolidate existing outbound dispatcher where safe; use one transport boundary; no duplicate sends; keep inbound mailbox, inbox, IMAP and POP3 out of scope.
- [ ] V2-036 — Verify real delivery constraints: outbound port 25 if direct-to-MX, source IP, PTR, EHLO, TLS, SPF, DKIM, DMARC, recipient acceptance, bounce handling; distinguish server acceptance from inbox delivery.
- [ ] V2-037 — Implement bounded timeouts/retries/idempotency/redacted diagnostics; never log OTPs, reset tokens, passwords, API keys or full message bodies.
- [ ] V2-038 — Verify Persian RTL and English LTR responsive email templates and English digits; use only owner-approved sender identities.
- [ ] V2-039 — Read-only inventory DNS/provider configuration. Do not run mail_dns.py or mail-dns-setup workflow and do not modify MX/TXT/Cloudflare/PTR/provider settings without separate approval.
- [ ] V2-040 — Test every existing email trigger with controlled test recipients; verify no duplicate sends, no core-flow breakage, and document transport vs inbox-placement evidence and rollback.

## F. Supabase Auth, dual database, CSV and Google Drive

- [ ] V2-041 — Locate actual Supabase environment/config files and inspect variables without printing or copying secrets; verify Git exclusion and report any suspected secret exposure without reproducing values.
- [ ] V2-042 — Inspect Supabase project, plan, Auth settings, actual ready/configured provider list, callbacks, redirect allow-list, current users and account linking. Use only providers genuinely available in this project; no invented/custom provider or placeholder buttons.
- [ ] V2-043 — Preserve Google and Telegram login. Do not misrepresent Telegram as built-in Supabase if it is a separate integration; verify safe identity linking and prevent duplicate accounts/account takeover.
- [ ] V2-044 — Centralize identity/session management while preserving sign-up, sign-in, sign-out, refresh, password recovery, email verification, existing user IDs, roles and account state.
- [ ] V2-045 — Validate OAuth state/PKCE where supported, callbacks, redirect allow-list, .ir/.com domains and actual PWA/Android return paths.
- [ ] V2-046 — Inventory the local IBO-TS database, schema, data ownership, backup and production use. Preserve it as an independent operational database; no silent replacement or demotion.
- [ ] V2-047 — Design a durable local outbox and asynchronous local-to-Supabase replication that survives outages/restarts and does not add synchronous network dependencies to protected/latency-sensitive trading paths.
- [ ] V2-048 — Derive normalized Supabase schema from real data for identity mapping, immutable username, subscriptions, payments, transactions, signals/history, PNL/performance, CSV manifests, sync and audit logs; reuse existing structures and avoid speculative duplicates.
- [ ] V2-049 — Enforce username immutability server-side/database-side with audited, permission-controlled exceptional admin correction; preserve complete user/payment/subscription history.
- [ ] V2-050 — Preserve trusted payment verification, payment gateways, credentials, callbacks, webhooks, purchase logic and entitlements. No payment logic changes as a side effect of Auth/data work.
- [ ] V2-051 — Inventory every CSV schema/source/writer/consumer and implement configurable batch transfer (500/1,000 are examples), stable IDs, validation, idempotency, retry/backoff, integrity checks and durable pending queue.
- [ ] V2-052 — Keep full raw history recoverable; rotate/compact local CSV only after verified transfer and tested restore; retain compact per-user/per-period summaries without inventing/recomputing/changing signals or metrics.
- [ ] V2-053 — Apply/test Supabase RLS, least privilege, server-only service-role secrets, user isolation, backup encryption and data minimization.
- [ ] V2-054 — Evaluate Google Drive as an additional encrypted backup/archive destination. Verify official API auth model, intended folder access, OAuth/service-account needs, scopes, quotas, resumable upload, retention, restore and integrity. Do not assume API key alone accesses private Drive.
- [ ] V2-055 — Do not create Google Cloud projects/OAuth clients/service accounts, share folders, enable paid services, or change account permissions without separate owner approval. Continue independent work if Drive setup is blocked.
- [ ] V2-056 — Before schema/data migration, verify backup and restore, record counts/schema versions/manifests, use additive compatible migration and rollback; no production migration, destructive rotation or live credential change without separate approval.
- [ ] V2-057 — Test local writes during Supabase outage, outbox restart recovery, 500/1,000 configured batches, dedupe/retry/integrity, archive restore, summary accuracy, RLS isolation and Google Drive restore if configured/approved.

## G. Market MCP decommissioning and file/resource cleanup

- [ ] V2-058 — Identify Market MCP files, services, processes, startup tasks, hooks, workflows, Codespaces/Always On resources and runtime references by actual content and dependency evidence.
- [ ] V2-059 — Separate Market MCP-only assets from shared IBO-TS assets. Preserve all payment/purchase/subscription credentials, API tokens, webhooks and shared dependencies even if names contain “Market”.
- [ ] V2-060 — Remove/disable only proven Market MCP-exclusive components from repository/project/Codespaces after backup, impact review and required approval; do not delete shared Codespaces environments wholesale.
- [ ] V2-061 — Verify no Market MCP-only process remains; run regression tests for payments, purchases, subscriptions and all other affected services.
- [ ] V2-062 — For general cleanup, read and understand every file; classify Active, Runtime Active, Required Dependency, Legacy, Duplicate, Orphaned, Unused, Resource Waste or Uncertain using runtime evidence, dependency graph and actual latest deployment. Never delete based on filename/date alone.
- [ ] V2-063 — Back up/stage reversible cleanup, preserve production secrets/data, request approval for ambiguous/critical/shared items, and verify rollback before removal.
- [ ] V2-064 — Compare GitHub/VPS inventories, services, processes, file sizes, CPU/RAM/disk and test outcomes before/after; do not rewrite VPS from repository or assume Windows VPS is Linux.

## H. V2 closure and acceptance

- [ ] V2-065 — Read all 11 V2 files completely, from first to last; record path, type, size, revision, and read/inspectability status.
- [ ] V2-066 — Reconcile every requirement from README, master, global rules, queue, Phases 0–6 and this checklist; deduplicate only exact duplicates and preserve all acceptance conditions.
- [ ] V2-067 — Assign unique TODO IDs, dependencies, objective acceptance criteria, risk, owner approval, status and evidence to every requirement/sub-requirement.
- [ ] V2-068 — Present all currently required owner inputs/decisions/approvals in one consolidated text-editor page; do not request secrets in chat or expose secret values.
- [ ] V2-069 — For every applicable behavior-bearing item, run STANDARD, HARD 2X (twice agreed normal test load/volume) and EXTRA HARD (safe isolated failure/recovery/security/resource testing); justify every N/A.
- [ ] V2-070 — Use only synthetic test accounts/data and local/staging/provider sandbox. Robot entitlement may be tested as access control only; no live bot, real orders, real funds, real charges or live subscription purchase without separate explicit approval.
- [ ] V2-071 — Verify all affected authentication, payments, subscriptions, accounts, admin, support, email, language, UI, PWA, Android WebView, local/Supabase data and backups for regressions.
- [ ] V2-072 — Review complete diff, secrets exposure, unapproved production/DNS/provider/paid actions, test fixture cleanup, rollback and unresolved critical/high defects.
- [ ] V2-073 — Produce final report with complete inventory, TODO statuses/evidence, three-tier test matrix, blocked/failed/N/A items, test fixture record, resource comparison, commits, limitations and rollback.
- [ ] V2-074 — Confirm explicitly that analyzer, analytical engine, scanner decisions, strategies, signal generation/output, trading decisions/execution, risk controls and emergency stop remained untouched.

## Test evidence matrix (complete per TODO item)

| TODO ID | STANDARD | HARD 2X | EXTRA HARD | N/A reason (if any) | Evidence | Reviewer |
|---|---|---|---|---|---|---|
| V2-001 to V2-011 | PASS | PASS | PASS | Read-only audit verification | docs/V2_PHASE_0_BASELINE_AUDIT.md | Super-Agent 2 |
| V2-012 to V2-074 | NOT RUN | NOT RUN | NOT RUN | Not assessed yet | Pending | Pending |

## Initial closeout note

This checklist is a planning artifact only. No application-code phase, Market MCP deletion, Supabase migration, Google Drive integration, email delivery, production change, or acceptance test is claimed complete by creating this file. Update each checkbox only after execution evidence exists.
