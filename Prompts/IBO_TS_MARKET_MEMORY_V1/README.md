# IBO-TS — Unified AI Execution Roadmap

This directory is the single handoff package for the IBO-TS coding agent. It contains a global orchestrator, an ordered task queue, and the detailed prompts/contracts for each workstream.

## Start here — mandatory

1. `00_PROJECT_ORCHESTRATOR.md` — global rules, authorization boundaries, sequential workflow, and future-task intake.
2. `TASK_QUEUE.md` — authoritative execution order, prerequisites, and task statuses.
3. Read the relevant workstream documents listed by the active queue item.
4. Before repository work, read the repository root `AGENTS.md` and all applicable local instructions.

Do not start by executing individual prompts out of order. The orchestrator and queue govern this entire directory.

## Current workstreams

### 1. Market Memory V1
- `00_MASTER_EXECUTION_PROMPT.md`
- `01_PHASE_SNAPSHOT_CAPTURE.md`
- `02_PHASE_OUTCOME_LINKING.md`
- `03_PHASE_SIMILARITY_LEARNING.md`
- `MARKET_SNAPSHOT_SCHEMA_V1.md`
- `DECISION_LOCKS_AND_ACCEPTANCE.md`

This workstream captures signal-time market context, links later outcomes separately, and performs historical similarity/shadow evaluation. It must not change live strategy decisions or trading behavior.

### 2. Managed Authentication and Social Login
- `04_MANAGED_AUTH_AND_SOCIAL_LOGIN_PROMPT.md`

This is a separate workstream. It follows Market Memory in the current queue and must preserve internal user IDs, payment history, subscription entitlements, exchange credentials, and existing business rules.

### 3. Performance Center UI/UX Redesign and Quality Audit
- `06_PERFORMANCE_CENTER_REDESIGN_PROMPT.md`
- `PERFORMANCE_TODO.md` — mandatory living checklist; tasks reach VERIFIED 100% only after evidence and independent review.
- `PERFORMANCE_EXECUTION_LOG.md` — mandatory chronological, append-only record of actions, tests, findings, evidence and review outcomes.

This owner-requested workstream covers evidence-based UX research, actual UI/UX Pro Max skill usage, review of all 25 chart types, layout and responsive auditing, functional bug investigation (including the previously reported profile/avatar access scenario), and implementation of justified in-scope corrections. All browser-based inspection and UI validation must use visible, headed Playwright-controlled Google Chrome; headless browser execution is prohibited for this workstream. It applies independently to `ibo-ts.ir` and `ibo-ts.com` and must preserve protected business and trading logic. The workstream also requires continuous TODO tracking, an append-only evidence log, milestone handoffs and independent review before any item is marked VERIFIED 100%.

### Chart reference
- `05_CHARTS_INTEGRATION_PROMPT.md`
- `CHARTS_PHASE0_REPORT.md`

The chart workstream's provenance review and constraints remain authoritative. The Performance Center workstream may inspect and select appropriate existing chart capabilities, but must not bypass the chart workstream's provenance restrictions or introduce unsupported data.

## Adding future capabilities

When the project owner supplies a new requirement, create a dedicated prompt file in this directory and append it to `TASK_QUEUE.md` with its prerequisites, scope, exclusions, acceptance tests, and rollback requirements. Do not invent future tasks or silently reorder completed work.

## Execution and safety

- Execute one queue item at a time; validate and report before moving forward.
- Continue automatically only when that item's acceptance gates pass.
- Stop and document hard blockers, security issues, data-loss risks, or missing owner approvals.
- Repository implementation and local testing do not imply permission to deploy, restart production, merge to the default branch, modify live data, configure external accounts, or incur charges.
- Preserve existing IBO-TS features, customer/payment/subscription records, and trading behavior unless a separately approved task explicitly authorizes a change.
- Registering a prompt in this directory does not itself authorize production changes or deployment.

The detailed task prompts remain the technical specifications; this README only explains how to navigate and execute the complete roadmap.
