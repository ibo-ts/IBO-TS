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

## Adding future capabilities

When the project owner supplies a new requirement, create a dedicated prompt file in this directory and append it to `TASK_QUEUE.md` with its prerequisites, scope, exclusions, acceptance tests, and rollback requirements. Do not invent future tasks or silently reorder completed work.

## Execution and safety

- Execute one queue item at a time; validate and report before moving forward.
- Continue automatically only when that item's acceptance gates pass.
- Stop and document hard blockers, security issues, data-loss risks, or missing owner approvals.
- Repository implementation and local testing do not imply permission to deploy, restart production, merge to the default branch, modify live data, configure external accounts, or incur charges.
- Preserve existing IBO-TS features, customer/payment/subscription records, and trading behavior unless a separately approved task explicitly authorizes a change.

The detailed task prompts remain the technical specifications; this README only explains how to navigate and execute the complete roadmap.
