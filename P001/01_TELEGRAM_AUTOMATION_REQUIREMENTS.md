# P001 — 01: Telegram Automation, Growth, and Discoverability Requirements

**Status:** Requirements captured through the user's latest instruction; implementation is not authorized by this file.  
**Repository:** `ibo-ts/IBO-TS` (private)  
**Branch:** `docs/phase-zero-p001`  
**Document type:** Antigravity execution prompt / evolving specification  
**Language:** Persian-first user experience; technical identifiers and official API names remain in their canonical form.

---

## 1. Mission

Design and, only after the user's explicit implementation approval, build a dedicated, secure, maintainable Telegram automation and growth system for IBO-TS. This is not merely a single Telegram bot. It is a coordinated subsystem with a dedicated Telegram super-agent in Hermes, connected to the wider IBO-TS agent ecosystem.

The system must support legitimate Telegram account and bot integrations, channel/group operations where officially supported, content planning and publishing, event-driven announcements, campaign attribution, analytics, SEO/AEO/GEO-oriented content quality, monitoring, auditability, and controlled automation.

This document records requirements gathered so far. It is intentionally structured so later requirements can be added in subsequent numbered files under P001 without rewriting or losing this baseline.

## 2. Mandatory discovery before implementation

Before changing code or configuration:

1. Read the entire P001 directory and the Phase 0 operating rules.
2. Inspect the actual repository tree, branches, current commit, relevant services, Hermes installation/configuration, existing agent definitions, tools, skills, schedulers, hooks, event handlers, secrets management, deployment topology, and current Telegram-related code.
3. Verify current official Telegram documentation, including the Bot API, Telegram API/MTProto, and TDLib documentation. Select the architecture based on documented capabilities, maintenance status, security, and the actual use case. Do not assume one API can perform every action available in the Telegram applications.
4. Verify current official Google documentation for Search, Search Console, Analytics 4, campaign URL parameters, and structured content guidance.
5. Produce a capability matrix showing each requested operation, the relevant official API/method, whether it is supported, required account type/permission, known restrictions, and whether user interaction or approval is required.
6. Produce an architecture proposal, threat model, data-flow diagram, permission matrix, rollout plan, rollback plan, and acceptance tests. Stop for user review before implementation.

Do not invent API methods, permissions, Telegram limits, Google ranking factors, or Hermes capabilities. Cite official documentation and record the date checked.

## 3. Telegram integration architecture

Evaluate and, where justified, use the appropriate official integration surfaces:

- **Telegram Bot API:** official bot functions, bot identity, supported channel/group interactions, updates, commands, and permitted messaging.
- **Telegram API / MTProto and TDLib:** only where a genuine user-account client capability is required and the current official terms and technical restrictions permit it.
- **Separate identities and responsibilities:** keep bot credentials, user-account authorization sessions, channel permissions, and administrative permissions distinct.
- **Capability boundaries:** document which operations are available to bots, which require a user account, which require channel/group administrator rights, which require the account owner's interaction, and which are unavailable or restricted.

The user requested the broadest practical capability. Interpret this as the broadest **officially supported, consent-based, least-privilege** capability—not unrestricted access and not a way to bypass Telegram controls.

If a user-account sign-in is genuinely required, use the official authorization flow. Any phone number, login code, or two-step verification secret must be entered only into a trusted, secure, user-controlled interface. Never ask the user to send login codes, passwords, recovery codes, or API credentials in ordinary chat, logs, prompts, GitHub, screenshots, or source code.

Store credentials and authorization sessions in an approved secrets store or encrypted local secret storage. Apply encryption at rest, access control, rotation/revocation procedures, redaction, and an audit trail. Never commit secrets.

## 4. Dedicated Telegram super-agent in Hermes

After the integration architecture is approved and the system is implemented, define a dedicated Telegram super-agent in Hermes with:

- a clear system prompt and operating instructions;
- Telegram-specific skills and tools;
- access only to the approved Telegram integration services;
- event subscriptions and task execution permissions;
- a documented permission boundary for every tool;
- structured logs, health checks, alerts, and operational reports;
- coordination interfaces with other IBO-TS agents;
- the ability to request short-lived specialist subagents only when justified, with scoped permissions and automatic cleanup;
- handoff, escalation, and approval workflows.

The Telegram super-agent must coordinate with relevant IBO-TS roles, such as content, marketing, SEO, analytics, support, compliance/security, and reporting agents. Do not create duplicate agents if suitable agents already exist; inspect and reuse the current Hermes architecture where possible.

The agent may prepare content and recommendations autonomously within approved policy. Publishing, sending messages to audiences, changing account settings, inviting users, or other externally visible or consequential actions must follow the approval policy defined for that operation.

## 5. Unified automation control plane

Inventory and manage all Telegram-related automation through one coherent control plane, including:

- scripts and services;
- schedulers and recurring jobs;
- event listeners and event-driven triggers;
- tasks, queues, retries, and dead-letter handling;
- Hermes skills, tools, hooks, and subagents;
- campaign definitions and content templates;
- monitoring, alerting, audit logs, and reports.

Avoid hidden, duplicated, orphaned, or unmanaged automation. Every job must have an owner, purpose, trigger, schedule or event condition, permission scope, rate/concurrency limits, retry policy, timeout, kill switch, health status, and audit record.

Provide a central inventory and operator view so the user can see what is enabled, paused, failed, awaiting approval, or completed. Provide safe pause/resume/disable controls. A global emergency stop must halt outbound promotional activity without destroying logs or credentials.

## 6. Telegram policy, anti-spam, and account-safety requirements

All messaging and automation must follow current official Telegram terms, API documentation, platform restrictions, privacy expectations, and applicable law.

Non-negotiable rules:

1. Do not send unsolicited bulk direct messages.
2. Do not scrape group member lists to build unsolicited prospect lists or mass-invite people.
3. Do not automate unsolicited invitations, repetitive promotional replies, engagement manipulation, or other spam-like activity.
4. Do not evade rate limits, anti-spam systems, account restrictions, detection systems, or enforcement mechanisms.
5. Do not rotate accounts, proxies, identities, timing patterns, or credentials to conceal prohibited activity.
6. Use explicit opt-in, clear audience purpose, relevant content, reasonable frequency, and a practical opt-out mechanism wherever applicable.
7. Respect user privacy, channel/group permissions, access restrictions, and deletion/retention requirements.
8. Monitor official errors, delivery failures, account restrictions, user complaints, opt-outs, and abnormal behavior.
9. Automatically pause affected outbound activity when a restriction, warning, elevated complaint rate, suspicious error pattern, or policy uncertainty is detected. Escalate for human review.
10. Maintain a documented compliance review and evidence trail.

The user's desire is to avoid any Telegram suspicion and keep accounts in good standing. Do not promise zero risk or a probability below one percent; no legitimate architecture can guarantee that. The objective is to avoid prohibited behavior, reduce preventable risk, and stop safely when uncertain—not to make spam look human or evade enforcement.

## 7. Event-driven content and promotional publishing

The user does not want low-value promotional messages sent mechanically at fixed intervals, such as exactly once every hour. Design an event-driven editorial and publishing system in which messages are considered when a verified, relevant event occurs.

Potential event classes include:

- important, verified fundamental market news;
- material IBO-TS platform announcements, releases, maintenance notices, and new features;
- relevant educational content or market-risk notices;
- validated IBO-TS performance metrics that meet a user-approved publication threshold;
- campaign milestones and other approved business events.

A fixed recurring schedule may be used for internal checks, content review, digest preparation, and operational reporting. It must not be used to disguise repetitive unsolicited messaging or bypass anti-spam systems. Publishing frequency must be governed by relevance, consent, user preferences, platform limits, and editorial quality.

For every event-triggered message:

1. Verify the event from an authoritative source.
2. Confirm that the event is material, timely, and appropriate for the intended audience.
3. Deduplicate repeated events and prevent notification storms.
4. Apply cooldowns for user experience and campaign coordination—not as an anti-detection trick.
5. Check recipient consent, channel permissions, frequency preferences, and opt-out status.
6. Generate a draft, run factual/compliance/content checks, and obtain approval where required.
7. Record the event, source, decision, draft, approval, publication destination, timestamp, and resulting metrics.

If there is no meaningful event, do not manufacture a promotional message merely to fill a schedule.

## 8. Performance and PNL-triggered announcements

The user gave an illustrative example: if a validated total-capital PNL metric suddenly exceeds 60% over a five-minute period, the system should promptly prepare an energetic promotional announcement.

Treat the 60% and five-minute values as an example only, not as an approved production threshold. Before enabling such a trigger, define and approve:

- exact meaning of PNL and the calculation formula;
- whether the metric is realized, unrealized, or combined;
- denominator and definition of total capital;
- whether the metric is per account, portfolio, strategy, cohort, or aggregate;
- treatment of deposits, withdrawals, transfers, fees, funding, slippage, and open positions;
- exact five-minute window and timezone;
- source system, data freshness, completeness, and integrity checks;
- minimum sample size and safeguards against outliers or partial data;
- reproducibility and independent verification requirements;
- threshold, hysteresis, duplicate suppression, and cooldown behavior;
- wording, disclosure, audience, and approval requirements.

Never publish a performance figure unless it can be reproduced from reliable source data and its calculation is documented. Clearly label the period, metric definition, scope, and whether it is historical, simulated, or live. Do not imply guaranteed future returns, risk-free results, or typical customer outcomes from an isolated event. Do not fabricate or selectively distort performance. If the data is stale, incomplete, anomalous, or unverified, suppress the message and alert an operator.

The system should be able to prepare an urgent draft quickly after a verified event, but publication must respect the configured approval policy and platform rules.

## 9. SEO, AEO, GEO, Telegram discoverability, and content quality

The user wants every relevant promotional or informational item to be considered for discoverability and search performance, including words, hashtags, links, and public identifiers.

Implement a content-quality workflow that distinguishes the following surfaces:

- SEO for IBO-TS web pages and publicly accessible content;
- indexing and discovery of public Telegram channels/posts by external search engines, where technically available;
- Telegram's own public search and hashtag discovery;
- AEO: clarity and usefulness for answer-oriented search experiences;
- GEO: clear, trustworthy, well-structured information that may be understood and cited by generative search systems.

Do not assume that private chats, private groups, or all Telegram posts are indexable by Google. Do not promise indexing, ranking, trending, or inclusion in AI-generated answers. Verify current platform behavior and official search-engine guidance.

For each public content item, evaluate where relevant:

- accurate topic and search intent;
- clear title/opening and readable structure;
- natural use of primary and related terms;
- relevant, non-spammy hashtags;
- valid canonical destination links;
- descriptive link text;
- relevant public channel/user identifiers only where useful;
- factual accuracy, source attribution, freshness, and original value;
- accessibility and Persian/English language quality as appropriate;
- consistency with the matching IBO-TS landing page or documentation;
- absence of keyword stuffing, repetitive hashtags, fake engagement, misleading metadata, or artificial trend manipulation.

Do not force SEO fields or hashtags into every message when they do not fit the content or the platform. Optimize for people first and search systems second. Never expose private user IDs, phone numbers, internal account identifiers, or personal information in public content.

## 10. Campaign attribution and analytics

Design reliable attribution from Telegram content to IBO-TS website behavior and business outcomes.

Where appropriate, use valid UTM parameters and campaign naming conventions for links to IBO-TS. Keep campaign/source/medium/content identifiers consistent and documented. Do not put secrets or personal data in URLs.

Evaluate and integrate, subject to user authorization and existing project architecture:

- Google Analytics 4 for website events and campaign attribution;
- Google Search Console for eligible website search performance and indexing diagnostics;
- Telegram's native channel statistics where available to the connected account;
- IBO-TS internal analytics for visits, registrations, subscription purchases, renewals, and support conversions.

Do not claim that Google Analytics can see all Telegram-native views or private Telegram activity. Keep the measurement surfaces distinct and reconcile them only where reliable identifiers and consent permit.

Provide dashboards/reports that can answer:
- which public channel, campaign, post, or link generated website sessions;
- which content contributed to registrations and paid subscriptions;
- which topics generated meaningful engagement and conversion;
- which campaigns had poor outcomes or elevated opt-outs/complaints;
- how SEO/search visibility and Telegram discovery changed over time.

Define events, attribution windows, consent/privacy handling, data retention, access control, and reporting caveats before implementation. Verify all GA4 and Search Console integrations using official documentation and real authorized property access. Do not fabricate data or use placeholders as if they were live analytics.

## 11. Content approval and publication workflow

Use a staged workflow:

**Signal/event → source verification → audience relevance → content draft → factual and performance validation → SEO/AEO/GEO review → policy/privacy review → approval (if required) → publication → attribution → monitoring → report.**

The content agent may draft multiple variants, but each variant must preserve the same verified facts and disclosures. Keep an immutable record of the final approved content and the version actually published.

Support Persian-first communication and English content where the user's marketing plan requires it. Maintain consistent brand terminology and avoid exaggerated claims.

## 12. Security, privacy, observability, and operational resilience

Require:

- least-privilege access and role-based permissions;
- encrypted secret/session storage;
- secure authentication and session revocation;
- redaction of secrets and personal data in logs;
- append-only or tamper-evident audit records where feasible;
- structured logs, metrics, traces, health checks, and alerts;
- retry limits, idempotency, deduplication, and queue backpressure;
- safe handling of Telegram/API outages and rate-limit responses;
- backups and tested recovery procedures;
- data minimization and retention/deletion policies;
- a kill switch and safe pause behavior;
- clear separation of test, staging, and production credentials and destinations.

Do not use production Telegram accounts or publish real campaigns during development tests. Use mocks, fixtures, test bots, private test channels, or other authorized test environments. Any production connection or publication requires explicit approval.

## 13. Protected IBO-TS project boundaries

This is a documentation and future subsystem specification. It does not authorize changes to the existing IBO-TS application.

Preserve the existing user's explicit project boundary: do not modify the original analyzer, strategy engine, scanner, signal engine, trading logic, or their outputs as part of this Telegram work. Integrate through documented, read-only interfaces or approved service boundaries wherever possible.

Do not place live trades, alter exchange settings, change subscriptions/payments, deploy to production, or change unrelated application behavior under this prompt.

## 14. Required deliverables from Antigravity after implementation approval

After discovery and user approval, propose and then implement in separately reviewable stages:

1. Telegram integration capability matrix and official-source references.
2. Architecture and data-flow diagrams.
3. Threat model, permission matrix, and secrets/session design.
4. Telegram integration service and API adapters, only for approved capabilities.
5. Hermes Telegram super-agent definition, system instructions, tools, and skills.
6. Unified automation inventory and control plane for scripts, schedulers, events, tasks, hooks, and jobs.
7. Event-driven content and campaign workflow.
8. Verified PNL/performance trigger specification and tests.
9. SEO/AEO/GEO content review pipeline.
10. UTM convention and GA4/Search Console/Telegram/IBO-TS analytics integration plan.
11. Monitoring, audit, alerting, emergency stop, and operational runbooks.
12. Unit, integration, permission, privacy, compliance, regression, failure-recovery, and security tests.
13. A final evidence-backed report and rollback instructions.

Each deliverable must state whether it is proposed, implemented, tested, or production-enabled. These statuses are not interchangeable.

## 15. Acceptance criteria

The system is not accepted until evidence demonstrates that:

- every Telegram operation maps to a verified official capability and permission;
- no secrets are committed or exposed;
- unauthorized or non-opted-in recipients cannot receive promotional messages through the system;
- rate-limit and restriction responses pause or safely defer affected activity;
- no automation attempts to evade anti-spam or platform enforcement;
- event-driven publishing rejects duplicate, unverified, stale, or immaterial events;
- PNL triggers are mathematically defined, reproducible, and protected against misleading claims;
- every published campaign link follows the documented attribution convention;
- GA4/Search Console/Telegram analytics are described within their actual measurement limits;
- SEO/AEO/GEO checks improve content quality without keyword stuffing or ranking guarantees;
- Hermes agent permissions and cross-agent communication are bounded and auditable;
- all scripts, schedulers, events, tasks, skills, hooks, and tools are inventoried and controllable;
- the IBO-TS analyzer, strategy engine, scanner, signal engine, and outputs remain untouched;
- tests and Git diffs provide evidence for every claimed result.

## 16. Incremental continuation protocol for future P001 files

This is the first Telegram requirements document, not the final complete specification.

When the user provides more requirements:

1. Re-read the complete P001 directory, including this file and the Phase 0 rules.
2. Preserve all existing requirements unless the user explicitly changes them.
3. Record additions, refinements, and conflicts in a change register.
4. Add the next sequential document, for example `02_TELEGRAM_...`, rather than silently overwriting this baseline.
5. Update a P001 index/roadmap when the document set grows, listing each file, purpose, status, and dependencies.
6. Cross-reference earlier requirements and identify which sections later documents extend or supersede.
7. If a requirement conflicts with platform rules, security, privacy, or a protected project boundary, explain the conflict and propose a compliant alternative.
8. Do not execute implementation steps merely because a prompt document was added. Obtain the required explicit approval first.

## 17. Current scope boundary and status

Captured in this document:
- official Telegram API/TDLib architecture research;
- secure and permission-aware Telegram integration;
- dedicated Hermes Telegram super-agent;
- coordination with the wider agent ecosystem;
- unified management of scripts, schedulers, events, tasks, skills, hooks, tools, monitoring, and reports;
- anti-spam, consent, privacy, account-safety, and emergency-stop requirements;
- event-driven rather than mechanically fixed promotional publishing;
- validated performance/PNL-triggered announcement concept, with the 60%/five-minute example still unapproved;
- SEO, AEO, GEO, hashtags, links, public identifiers, and content quality;
- UTM attribution, Google Analytics 4, Search Console, Telegram statistics, and IBO-TS conversion reporting;
- staged approvals, testing, audit evidence, and protection of the existing trading/analyzer systems.

**Not done by this document:** no Telegram account has been connected; no bot or user session has been created; no Hermes agent has been installed; no campaign has been sent; no analytics account has been connected; no application code has been changed; no production deployment has occurred.

**Next action:** continue collecting the user's requirements. Antigravity must reread all P001 files before acting on any later prompt and must wait for explicit approval before implementation.
