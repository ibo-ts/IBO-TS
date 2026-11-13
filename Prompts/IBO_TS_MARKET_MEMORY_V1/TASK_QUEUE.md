# IBO-TS — ORDERED EXECUTION QUEUE

This file is the single source of truth for execution order. Follow `00_PROJECT_ORCHESTRATOR.md`.

## Queue rules

- Execute serially, one item at a time.
- Do not start an item until all prerequisites are complete.
- A blocked item stays visible as BLOCKED; do not silently skip it.
- Add future owner-supplied requirements as new numbered items. Never invent future tasks.
- Preserve completed history and append new work after its prerequisites.
- Drafting a prompt is not the same as authorization to execute it.

## Current ordered work

| Order | Work item | Governing documents | Prerequisite | Status |
|---|---|---|---|---|
| 1 | Market Memory V1 — Phase 1: snapshot capture | `00_MASTER_EXECUTION_PROMPT.md`, `01_PHASE_SNAPSHOT_CAPTURE.md`, `MARKET_SNAPSHOT_SCHEMA_V1.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Repository preflight | NOT_STARTED |
| 2 | Market Memory V1 — Phase 2: outcome linking | `00_MASTER_EXECUTION_PROMPT.md`, `02_PHASE_OUTCOME_LINKING.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Item 1 passes all gates | NOT_STARTED |
| 3 | Market Memory V1 — Phase 3: similarity and shadow evaluation | `00_MASTER_EXECUTION_PROMPT.md`, `03_PHASE_SIMILARITY_LEARNING.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Item 2 passes all gates | NOT_STARTED |
| 4 | Managed Authentication and Social Login | `04_MANAGED_AUTH_AND_SOCIAL_LOGIN_PROMPT.md` | Items 1–3 complete; execute as a separate workstream | NOT_STARTED |

## Future owner-supplied work

No future task has been specified yet. Add each later request below as a new item with:
- unique queue number and prompt filename;
- precise objective and scope;
- dependencies and execution order;
- exclusions and immutable decisions;
- tests and acceptance gates;
- required approvals and rollback plan.

Do not guess what the owner will request later.
