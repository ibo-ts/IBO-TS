# IBO-TS V3 — MASTER PROMPT

## Mission

Design and, only after the applicable approvals, implement a reliable Persian/English translation and bilingual-content management system for IBO-TS. The system must translate only approved human-readable content, preserve all functional and machine-readable data, avoid repeated translation of unchanged text, and keep both language versions consistent without silently overwriting independent human edits.

V3 is a new, separate prompt version. V2 is closed and immutable.

## Mandatory first actions

1. Read repository-level and applicable local agent instructions.
2. Read every file in `Prompts/IBO_TS_V3/` completely.
3. Inspect the current branch, working tree, relevant application architecture, domains, routing, localization resources, content storage, rendering pipeline, API boundaries, and tests.
4. Read-only inspect the existing translation/language implementation before proposing changes.
5. Build a content inventory distinguishing human-readable text from numbers, metrics, identifiers, URLs, routes, code, HTML structure, chart data, and other machine-readable values.
6. Identify the authoritative source and ownership rules for each page, field, locale, and content type.
7. Record verified facts separately from assumptions. Do not infer implementation or runtime behavior from prompt documents or filenames.
8. Produce a dependency and impact map before any code change.

## V3 scope

The initial V3 workstream is the translator and bilingual-content system described in `01_TRANSLATOR_AND_BILINGUAL_CONTENT_SYSTEM.md`. Do not expand into unrelated product changes without a separately documented V3 amendment.

## Non-regression rules

- Preserve all existing IBO-TS features, APIs, routes, account behavior, subscriptions, payments, and data contracts.
- Do not remove, hide, weaken, or bypass an existing feature to make translation easier.
- Do not change the trading-analysis domain: analyzer, strategies, indicators, scanner decision logic, signal generation/output, filtering, scoring, ranking, trade decisions, TP/SL, leverage, margin, risk controls, order execution, bot behavior, or emergency stop.
- Read-only inspection of protected interfaces is allowed only when needed to prove boundaries. If a translation change would require modifying protected behavior or data, stop that item and report the dependency.
- Translation must be presentation/content-only. It must never translate or mutate machine-readable values or influence calculations, chart series, signals, rankings, orders, or trading decisions.
- Prefer minimal, additive, reversible changes. Preserve existing frameworks and dependencies unless a measured, documented reason justifies a change.
- No production migrations, destructive data cleanup, DNS changes, paid-service activation, provider-account changes, or deployment without separate explicit approval.

## Privacy and provider safety

- Keep provider credentials server-side in approved secret storage. Never place API keys in frontend bundles, repository files, logs, prompts, screenshots, or reports.
- Do not send private journal entries, account information, personal data, API credentials, payment data, or other sensitive user content to an external translation provider by default.
- Before any external processing of user-generated content, verify provider data-use/retention terms and applicable privacy requirements, minimize data, and require the appropriate owner approval and user-facing disclosure/consent where required.
- Use synthetic or anonymized content for tests.
- Do not use multiple accounts or key rotation to evade provider quotas, rate limits, or usage policies.
- Use documented provider failover only where each provider's terms, privacy requirements, and owner-approved configuration permit it.

## Translation quality

- Produce natural, context-aware localization rather than literal word substitution.
- Persian should be fluent and human-sounding. English should read like natural contemporary American English where American English is the selected locale.
- Conversational American expressions, idioms, phrasal verbs, and slang may be used when they genuinely fit the audience and context. Do not force slang into every sentence.
- Keep finance, security, legal, account, subscription, and error messages precise and professional. Clarity and accuracy outrank casualness.
- Never invent claims, guarantees, product capabilities, financial outcomes, or source meaning.
- Do not claim that text is human-authored or promise that it will evade AI-detection systems. The quality goal is natural, useful writing, not deceptive attribution.
- Maintain a versioned glossary for product names, brand terms, and approved domain terminology.

## Workflow and change control

1. Audit and map content.
2. Define source-of-truth and field-level translation eligibility.
3. Define glossary, locale style guides, Translation Memory, and revision metadata.
4. Verify the selected provider's current official model, API, pricing, quotas, rate limits, regional availability, and data policy.
5. Design the translation service and synchronization logic.
6. Test locally/staging with synthetic or approved non-sensitive content.
7. Present evidence, risks, costs, and required owner decisions.
8. Implement only after the relevant approval gates pass.
9. Verify rollback and regression coverage before any release.

## TODO and evidence contract

- Maintain the V3 checklist in `TASK_QUEUE.md`.
- Every item must have a unique ID, objective acceptance criteria, dependencies, status, evidence, test coverage, and rollback notes where applicable.
- Initial status for all implementation tasks is NOT_STARTED.
- Use only: `[ ] NOT_STARTED`, `[~] IN_PROGRESS`, `[!] BLOCKED`, `[x] DONE — 100% — OK`, or `[x] FAILED — evidence attached`.
- A prompt or checklist is not proof of implementation.
- Do not mark an item DONE until all applicable acceptance criteria and tests pass with recorded evidence.
- Do not claim an API was called, content translated, a sync completed, or a deployment occurred unless the runtime/tool evidence confirms it.

## Authorization boundaries

This prompt authorizes read-only audit and documentation work only. It does not authorize code changes, external API calls with user content, paid usage, production content updates, database migrations, DNS changes, or deployment. Obtain separate explicit approval for each action that crosses those boundaries.

## Final reporting

Report exact files inspected and changed, architecture findings, content inventory, provider verification sources and dates, privacy implications, estimated usage/cost assumptions, test fixtures and results, blocked decisions, rollback plan, and confirmation that V2 and the protected trading-analysis domain were not modified.
