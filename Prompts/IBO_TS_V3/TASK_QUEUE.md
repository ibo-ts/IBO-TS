# IBO-TS V3 — TRANSLATOR TASK QUEUE

All tasks start as NOT_STARTED. This is a specification checklist, not evidence that implementation has begun.

## Status legend

- [ ] NOT_STARTED
- [~] IN_PROGRESS
- [!] BLOCKED
- [x] DONE — 100% — OK
- [x] FAILED — evidence attached

For every task, record execution date/time (Asia/Tehran), responsible role, branch/commit, environment, files inspected/changed, exact tests, results, evidence references, reviewer, and rollback details.

## A. Version and repository preflight

- [ ] V3-001 — Confirm V2 directory is unchanged; record current branch, working tree, and latest commit.
- [ ] V3-002 — Read all V3 prompt files and repository/local agent instructions completely.
- [ ] V3-003 — Audit current website domains, locale routing, canonical URLs, redirects, and language-selection behavior.
- [ ] V3-004 — Inventory existing translation/localization code, content stores, templates, API boundaries, and runtime jobs without editing.
- [ ] V3-005 — Map dependencies and prove the translator scope cannot affect the frozen trading-analysis domain.

## B. Content inventory and classification

- [ ] V3-006 — Inventory all static public content fields proposed for initial bilingual translation.
- [ ] V3-007 — Inventory dynamic Performance and Journal fields; measure actual eligible text volume and clarify the owner's 3,000-word estimate period.
- [ ] V3-008 — Classify each field as TRANSLATABLE_TEXT, STRUCTURED_VALUE, PROTECTED_MARKUP, SENSITIVE_OR_PRIVATE, or UNKNOWN_REQUIRES_REVIEW.
- [ ] V3-009 — Identify private/user-generated content and exclude it from external processing by default.
- [ ] V3-010 — Define field-level source ownership and locale ownership without assuming one permanent source language.
- [ ] V3-011 — Produce an inventory report with field IDs, locale coverage, eligibility, dependencies, and unresolved questions.

## C. Localization policy and language quality

- [ ] V3-012 — Define Persian style guide and locale conventions.
- [ ] V3-013 — Define contemporary American English style guide and surface-specific tone.
- [ ] V3-014 — Define contextual rules for colloquial wording, idioms, phrasal verbs, and slang; prevent forced slang in professional or sensitive surfaces.
- [ ] V3-015 — Create a versioned product/brand/financial/security glossary with owner-review workflow.
- [ ] V3-016 — Define English-digit and immutable-value validation rules for both locales.
- [ ] V3-017 — Define human review gates for legal, financial, security, payment, and account-recovery content.

## D. Provider and cost verification

- [ ] V3-018 — Verify current Gemini API model availability and exact model ID using official Google documentation.
- [ ] V3-019 — Verify official pricing, free-tier conditions, quotas, rate limits, regional availability, and API limits.
- [ ] V3-020 — Review current provider data-use, retention, training-use, and privacy terms for the proposed content categories.
- [ ] V3-021 — Estimate monthly word/request volume and cost from measured eligible content, not unverified assumptions.
- [ ] V3-022 — Design server-side secret handling and redacted diagnostics; prove no key reaches frontend, Git, or logs.
- [ ] V3-023 — Evaluate provider-neutral adapter and compliant failover; explicitly reject quota-evasion account/key rotation.

## E. Translation Memory and optional embeddings

- [ ] V3-024 — Design exact-hash Translation Memory with context and approval metadata.
- [ ] V3-025 — Define glossary versioning and invalidation rules.
- [ ] V3-026 — Benchmark exact-match reuse and glossary lookup before considering embeddings.
- [ ] V3-027 — If semantic retrieval has a demonstrated need, verify official embedding model details and data policy.
- [ ] V3-028 — Compare embedding retrieval against a non-embedding baseline using synthetic/non-sensitive test data.

## F. Bidirectional synchronization

- [ ] V3-029 — Define stable content IDs, source/target revisions, hashes, actor/origin, and parent revision metadata.
- [ ] V3-030 — Design idempotent event processing and translation-loop prevention.
- [ ] V3-031 — Implement conflict detection for independently edited Persian and English versions.
- [ ] V3-032 — Verify conflicts preserve both edits and never auto-overwrite either side.
- [ ] V3-033 — Design human review and authorized conflict resolution.
- [ ] V3-034 — Design initial full baseline translation and incremental changed-field-only translation.

## G. MCP, events, and runtime

- [ ] V3-035 — Audit whether an MCP interface is necessary and identify least-privilege tool boundaries.
- [ ] V3-036 — Audit existing event/queue/scheduler capabilities before selecting additional infrastructure.
- [ ] V3-037 — Verify compatibility with the actual Windows VPS and deployment environment; do not assume Linux services or persistent Codespaces.
- [ ] V3-038 — Design read-only reconciliation and approval-gated translation job creation.
- [ ] V3-039 — Define queue retry, timeout, backoff, circuit breaker, idempotency, and dead-letter behavior.

## H. SEO, quality, and rollback

- [ ] V3-040 — Define locale-aware canonical and alternate-language metadata checks.
- [ ] V3-041 — Verify internal links, deep links, query parameters, routes, and anchors are preserved.
- [ ] V3-042 — Define markup, placeholder, numeric, identifier, and machine-value integrity tests.
- [ ] V3-043 — Define translation quality checks and human-review queue.
- [ ] V3-044 — Define version history, rollback, audit trail, and safe restoration.
- [ ] V3-045 — Define privacy-safe observability for usage, cost, failures, coverage, stale content, and conflicts.

## I. Testing and release gates

- [ ] V3-046 — Build synthetic fixtures covering Persian/English, slang context, technical terminology, placeholders, numbers, markup, and links.
- [ ] V3-047 — Test initial translation baseline and verify the complete eligible/excluded/review report.
- [ ] V3-048 — Test incremental translation and prove unchanged text is not retransmitted.
- [ ] V3-049 — Test bidirectional synchronization, loop prevention, duplicate events, and concurrent-edit conflicts.
- [ ] V3-050 — Test privacy exclusions and prove sensitive/private fields never reach external providers.
- [ ] V3-051 — Test provider timeout, rate limit, retry, circuit breaker, and recovery using mocks or sandbox.
- [ ] V3-052 — Test RTL/LTR, English digits, responsive rendering, metadata, canonical/alternate links, and deep links.
- [ ] V3-053 — Test rollback to the last approved translation.
- [ ] V3-054 — Run applicable STANDARD, HARD 2X, and EXTRA HARD test tiers in local/staging/sandbox; no production load testing.
- [ ] V3-055 — Review full diff, verify V2 remains unchanged, and prove trading-analysis behavior was not modified.
- [ ] V3-056 — Present evidence, cost estimate, privacy assessment, unresolved owner decisions, and release/rollback plan before requesting any production approval.

## Initial status

All 56 tasks are [ ] NOT_STARTED. No application code, provider configuration, production content, database, DNS, or deployment has been changed by this checklist.
