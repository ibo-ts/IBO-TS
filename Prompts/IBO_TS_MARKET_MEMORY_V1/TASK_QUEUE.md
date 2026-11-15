# IBO-TS - ORDERED EXECUTION QUEUE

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
| 1 | Market Memory V1 - Phase 1: snapshot capture | `00_MASTER_EXECUTION_PROMPT.md`, `01_PHASE_SNAPSHOT_CAPTURE.md`, `MARKET_SNAPSHOT_SCHEMA_V1.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Repository preflight | COMPLETE |
| 2 | Market Memory V1 - Phase 2: outcome linking | `00_MASTER_EXECUTION_PROMPT.md`, `02_PHASE_OUTCOME_LINKING.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Item 1 passes all gates | COMPLETE |
| 3 | Market Memory V1 - Phase 3: similarity and shadow evaluation | `00_MASTER_EXECUTION_PROMPT.md`, `03_PHASE_SIMILARITY_LEARNING.md`, `DECISION_LOCKS_AND_ACCEPTANCE.md` | Item 2 passes all gates | COMPLETE (shadow-only, disabled by default) |
| 4 | Managed Authentication and Social Login | `04_MANAGED_AUTH_AND_SOCIAL_LOGIN_PROMPT.md` | Items 1-3 complete; execute as a separate workstream | COMPLETE (config-gated) |
| 5 | Chart integration | `05_CHARTS_INTEGRATION_PROMPT.md`, `CHARTS_PHASE0_REPORT.md` | Explicit owner approval for Phase 2 | PHASE 0 COMPLETE; Phase 2 constrained by provenance review |
| 6 | Performance Center evidence-driven UI/UX redesign, functional audit and visible-browser validation | `06_PERFORMANCE_CENTER_REDESIGN_PROMPT.md`, `PERFORMANCE_TODO.md`, `PERFORMANCE_EXECUTION_LOG.md` | Read orchestrator and repository instructions; complete Gate 0 preflight; verify visible headed Chrome + Playwright availability. Respect chart provenance constraints from Item 5. | READY FOR PREFLIGHT — prompt, living TODO and evidence log registered; execution not yet started |

## Future owner-supplied work

No additional future task has been specified. Add each later owner-supplied request below as a new item with a unique queue number, prompt filename, objective, dependencies, exclusions, tests, approvals, and rollback plan.
