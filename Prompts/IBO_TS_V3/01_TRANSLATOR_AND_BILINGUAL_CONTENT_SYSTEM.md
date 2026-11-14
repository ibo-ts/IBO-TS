# IBO-TS V3 — TRANSLATOR & BILINGUAL CONTENT SYSTEM

## 1. Product language model

IBO-TS has two primary public language/domain experiences:

- Persian: the .ir domain, Persian language, RTL layout.
- English: the .com domain, English language, LTR layout.

Audit the actual domain configuration, canonical URLs, locale routing, redirects, and current content ownership before changing anything. Do not assume that domain mapping is already correct merely because it is described here.

The goal is not to translate the entire application indiscriminately. Translate only fields explicitly classified as human-readable content and approved for localization.

## 2. Content scope

### 2.1 Initial/static content

Create an inventory of all approved static content that needs a Persian and English version, including where applicable:

- Public page titles, headings, descriptions, and body copy.
- Navigation labels, buttons, tooltips, helper text, and empty states.
- FAQ and help content.
- Blog content and SEO metadata.
- Existing transactional email copy, if included in the approved V3 scope.
- User-facing explanatory labels in eligible performance and journal views.

The first pass should create the initial bilingual content set. Do not rewrite or translate every file simply because it contains text; classify each field first.

### 2.2 Dynamic content

The owner has identified a limited dynamic scope, particularly eligible text in Performance and Journal. Audit the actual fields and data volume before implementation.

The owner previously estimated Journal translation volume at approximately 3,000 words; the measurement period was not fully specified. Treat this as an unverified planning estimate, not a billing or capacity fact. Measure actual eligible text and clarify whether the estimate is per day, per reporting period, or total before producing a cost forecast.

Do not automatically send private journal content, user notes, account data, or sensitive content to a provider. Default to excluding private/user-generated content until data classification, provider policy, consent, minimization, and explicit owner approval are complete.

## 3. Strict translation eligibility and immutable values

Before translating any page or record, classify each field as one of:

1. `TRANSLATABLE_TEXT` — approved human-readable copy.
2. `STRUCTURED_VALUE` — numbers, amounts, percentages, timestamps, IDs, keys, enums, API fields, machine-readable labels, or calculated values.
3. `PROTECTED_MARKUP` — HTML/XML structure, attributes, placeholders, interpolation tokens, code, JSON keys, CSS classes, JavaScript identifiers, and template syntax.
4. `SENSITIVE_OR_PRIVATE` — personal data, credentials, payment details, private journal content, or other content excluded unless separately approved.
5. `UNKNOWN_REQUIRES_REVIEW` — ambiguous fields that must not be translated automatically.

Only `TRANSLATABLE_TEXT` may enter the translation pipeline.

Never translate, reformat, normalize, round, convert, or otherwise alter:
- Numeric values, English digits, signs, decimal separators, percentages, currencies, quantities, chart points, performance metrics, PNL values, or calculated results.
- Dates/timestamps when they are machine values; display formatting must remain governed by the existing locale/date policy and must not change the stored value.
- IDs, usernames, symbols, tickers, strategy identifiers, API field names, enum values, database keys, JSON keys, code, URLs, routes, query parameters, deep links, or file paths.
- HTML element hierarchy, attributes, placeholders, template variables, CSS classes, JavaScript selectors, or accessibility bindings.

Use placeholders/tokens for protected values. Restore and verify them exactly after translation. If token integrity fails, reject the translation and do not publish it.

The existing project invariant of English digits in both language experiences remains in force.

## 4. Initial translation and incremental updates

Implement a two-stage content lifecycle:

### Stage A — Initial bilingual baseline

- Inventory all eligible static content.
- Establish source ownership and locale ownership at field level.
- Translate only missing approved target-language fields.
- Preserve existing human-reviewed translations.
- Validate links, canonical metadata, headings, HTML structure, placeholders, and locale direction.
- Produce a report of translated, already translated, excluded, ambiguous, failed, and review-required fields.

### Stage B — Incremental translation

After the initial baseline:
- Detect content changes using stable content IDs and normalized source hashes.
- Translate only changed eligible fields.
- Skip unchanged text when the source hash and translation policy version match.
- Reuse Translation Memory when an exact approved match exists.
- Never retransmit unchanged content just because a page was rebuilt or rendered.
- Record the source revision and target revision for every generated or updated translation.

A changed translation policy, glossary version, or model may justify re-review, but must not silently overwrite a human-approved target. Create a review candidate and preserve the published version until approved.

## 5. Bidirectional synchronization and conflict prevention

Both Persian and English may be edited independently. The system must not assume one language is permanently the only source.

For every content item and locale, store enough metadata to identify:
- Stable content/item ID and field key.
- Source locale and target locale.
- Source revision/version and target revision/version.
- Source content hash and target content hash.
- Translation Memory/glossary/style-guide version.
- Provider and model identifier (non-secret).
- Actor/origin: human edit, automated translation, import, or system update.
- Created/updated timestamps.
- Review/approval state.
- Parent/source revision that produced the translation.

### Loop prevention

- A machine-generated translation must retain its origin and parent revision.
- A translation-generated update must not be reinterpreted as a new independent human source edit.
- Ignore duplicate events using stable event IDs, revision IDs, and hashes.
- Make translation jobs idempotent.

### Conflict handling

If Persian and English are independently edited from the same prior revision:
- Mark the item as `CONFLICT`.
- Preserve both edits and their histories.
- Do not choose a winner automatically.
- Do not overwrite either language.
- Create a review task that presents both versions and the base revision.
- Resume synchronization only after an authorized resolution.

If one locale is changed by a human and the other locale is unchanged from its known base revision, create a translation candidate for the unchanged locale. Publish automatically only if the owner explicitly approves that policy and all quality gates pass; otherwise require review.

## 6. Translation Memory and glossary

Maintain a reusable Translation Memory with:
- Source text and locale pair.
- Approved target text.
- Context key (page, field type, audience, and intended meaning).
- Content hash and normalization version.
- Approval status and reviewer.
- Glossary/style-guide version.
- Creation and last-use metadata.

Exact approved matches may be reused only when context and glossary versions are compatible. Similar but non-identical matches may be suggested for review; do not silently substitute them.

Maintain a versioned glossary for:
- IBO-TS brand/product names.
- Navigation and feature names.
- Financial and technical terminology.
- Security, subscription, account, and support terminology.
- Approved Persian-to-English and English-to-Persian equivalents.

Do not invent a translation for an ambiguous product term. Flag it for owner review.

## 7. Human-native localization and tone

### Persian

- Use fluent, natural, readable Persian.
- Conversational wording is welcome where appropriate to the audience and surface.
- Common colloquial expressions may be used when they improve clarity and sound authentic.
- Avoid stiff, literal, overly formal, or robotic sentence patterns.
- Keep technical and sensitive messages precise.

### English

Use natural contemporary American English as the default English locale unless the owner explicitly chooses another locale.

- Write as a fluent American English product/content writer would naturally phrase the same meaning.
- Prefer idiomatic wording, natural phrasal verbs, contractions, and everyday expressions where appropriate.
- Expressions such as “Gotcha,” “No worries,” “Hang on a sec,” “Sounds good,” “You're all set,” and “We'll get it sorted out” are examples, not mandatory phrases.
- Use slang and informal vocabulary only when the audience, channel, and situation make it natural. Do not force slang into every sentence or use profanity in professional product content.
- Do not translate Persian idioms word-for-word; find a culturally equivalent expression or rewrite the sentence naturally.
- Avoid generic AI-sounding filler, repetitive sentence structures, unnatural transitions, and over-polished corporate clichés.
- Do not sacrifice meaning, accuracy, accessibility, or trust to sound casual.

### Surface-specific tone

- Marketing/blog content: engaging, clear, culturally localized, and credible.
- General UI: concise, natural, friendly, and immediately understandable.
- Support messages: empathetic, direct, and practical.
- Finance, performance, security, legal, account, subscription, and payment messages: precise and professional; conversational phrasing is secondary.
- Warnings and errors: state what happened and what the user can safely do next. Never soften a critical warning so much that its meaning is lost.

The objective is natural, high-quality localization. Do not claim the text was written by a human or promise to evade AI-detection systems.

## 8. Provider architecture — Gemini API proposal

Gemini API is the proposed primary translation provider, not an unconditional commitment.

Before selecting or using a model, verify from current official Google documentation:
- Exact model ID and lifecycle/availability status.
- Supported API methods and SDK compatibility.
- Input/output limits and supported languages.
- Pricing, free-tier eligibility, quotas, and rate limits.
- Regional availability and applicable restrictions.
- Data handling, retention, training-use policy, and privacy terms.
- Authentication, key restrictions, and server-side security requirements.

Do not hard-code a model name or pricing assumption from an old prompt or conversation. Store model/provider configuration in server-side settings and make it changeable without frontend exposure.

### Provider adapter

Use a provider-neutral translation interface so the application is not tightly coupled to one vendor. Gemini may be the primary configured adapter. A secondary provider may be considered only after separate verification and approval.

Failover must respond to genuine provider unavailability or configured operational failure. It must not be used to evade quotas, rate limits, billing, regional controls, or terms of service. Respect each provider's privacy and data-use requirements.

### Reliability controls

Design for:
- Bounded timeouts.
- Exponential backoff with jitter for retryable failures.
- Rate-limit-aware queues.
- Idempotency keys.
- Circuit breaker/provider health state.
- Maximum retry count and dead-letter/manual-review handling.
- Cost/usage metering and owner-configurable budget alerts.
- Redacted logs without source secrets or sensitive content.
- Cancellation and safe recovery after process restart.

Never retry permanent validation, privacy, or authorization failures as if they were transient network errors.

## 9. Embeddings — optional, evidence-driven

Embeddings are not a prerequisite for basic translation.

First implement and measure:
- Exact-hash Translation Memory.
- Glossary lookup.
- Context-aware prompt construction.
- Approved translation reuse.

Only add embeddings if an audit demonstrates a real need for semantic retrieval, such as finding approved translations for meaningfully similar but non-identical passages.

If justified:
- Verify the current official embedding model, dimensions, pricing, availability, and data policy.
- Store locale, content ID, source hash, glossary version, and access classification with each vector.
- Exclude private/sensitive content unless separately approved.
- Keep embeddings out of the critical rendering path.
- Provide deletion/re-indexing and version migration procedures.
- Compare retrieval quality against a non-embedding baseline before acceptance.

An embedding model retrieves semantic similarity; it does not itself perform translation.

## 10. MCP, events, and scheduled reconciliation

The architecture may contain these logical capabilities; do not assume they require separate servers or processes:

1. Translation engine/provider adapter.
2. Translation Memory and glossary service.
3. MCP tool interface for approved translation operations.
4. Event queue/scheduler for changed content.
5. Bidirectional synchronization and conflict manager.

Audit the existing stack before choosing process boundaries or technology. Do not assume Codespaces is a permanent production runtime. If a persistent worker is required, evaluate compatibility with the actual Windows VPS environment and existing deployment model before recommending implementation.

MCP tools, if justified, should expose narrowly scoped operations such as:
- List changed eligible content.
- Read approved translatable fields.
- Preview a translation.
- Validate protected tokens and links.
- Compare locale revisions.
- Create/update a translation candidate.
- Mark or resolve a conflict through an authorized workflow.
- Produce translation coverage and cost reports.

Every tool must enforce authorization, content classification, privacy policy, idempotency, and audit logging. An MCP connection must not grant broad database or production-write access by default.

Use event-driven processing for prompt updates and a scheduled reconciliation job to detect missed events. Reconciliation must be read-only until it produces an approved job plan.

## 11. SEO, links, and page integrity

For each eligible page, verify:
- Canonical URL and locale mapping.
- Correct language/locale metadata.
- Reciprocal alternate-language links where appropriate.
- Title, description, headings, Open Graph and structured metadata.
- Internal links and locale-aware routes.
- Deep links, query parameters, anchors, and redirects.
- No broken links or duplicated canonical content caused by synchronization.
- Correct RTL/LTR behavior and existing English-digit policy.

Never translate URL paths, slugs, identifiers, or route parameters automatically without a separately approved routing/localization design and redirect plan.

Translation must preserve HTML structure and safe placeholders. Do not allow translated content to inject scripts, unsafe markup, or executable attributes.

## 12. Quality assurance and review

For every translation candidate, run applicable checks:
- Meaning and factual fidelity against source.
- Grammar, spelling, fluency, and locale naturalness.
- Glossary consistency.
- Tone and audience fit.
- Numeric/token/placeholder integrity.
- HTML/markup integrity.
- Link, route, metadata, and deep-link integrity.
- RTL/LTR and responsive presentation.
- No unsupported product, financial, or legal claims.

Use human review for legal, security, finance, payment, account recovery, and other high-impact messages. Maintain a review queue for low-confidence or ambiguous text.

Do not publish failed, conflicting, sensitive, or unreviewed high-impact translations.

## 13. Rollback and observability

Keep version history for source text, target text, metadata, glossary, and translation policy. Support restoring the previous approved translation without changing the source content.

Monitor:
- Eligible word/character volume.
- Provider requests, latency, failures, retries, and rate-limit responses.
- Estimated and actual provider cost.
- Cache/Translation Memory reuse rate.
- Translation coverage and stale-field count.
- Conflict and human-review queue size.
- Token/markup/link validation failures.

Logs and dashboards must not expose private source content, secrets, or personal data.

## 14. Acceptance criteria

The translator workstream is not complete until evidence demonstrates:

1. Only approved `TRANSLATABLE_TEXT` fields are processed.
2. Structured values, numbers, identifiers, routes, markup, placeholders, and chart data remain byte-for-byte or semantically invariant as appropriate.
3. Initial translation creates a complete report of eligible, excluded, existing, failed, and review-required fields.
4. Unchanged text is not sent again when hashes and policy versions match.
5. Translation Memory and glossary behavior is deterministic and versioned.
6. Bidirectional edits do not create loops or overwrite independent edits.
7. Conflicts preserve both versions and require authorized resolution.
8. Gemini configuration is based on current official verification and credentials remain server-side.
9. Privacy exclusions are enforced and tested with synthetic fixtures.
10. SEO metadata, canonical/alternate links, internal links, deep links, and page structure remain valid.
11. Persian RTL, English LTR, and English digits remain correct.
12. Rollback restores the last approved translation.
13. Cost, request, error, coverage, and review metrics are available without exposing sensitive content.
14. All applicable tests pass in local/staging/sandbox before any separately approved production release.

## 15. Out of scope unless separately approved

- Translating all private journal entries or user-generated content.
- Translating numbers, PNL, chart values, signals, identifiers, or machine-readable data.
- Changing trading logic, scanner, analyzer, strategies, or order behavior.
- Rewriting routes, slugs, domain architecture, or SEO URL strategy.
- Replacing the database or changing payment/subscription flows.
- Enabling paid provider plans or creating provider accounts.
- Production publishing, bulk content overwrites, or destructive migrations.
- Using multiple accounts/API keys to bypass quotas or policies.
