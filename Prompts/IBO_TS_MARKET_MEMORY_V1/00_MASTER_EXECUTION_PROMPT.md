# MASTER PROMPT — IBO-TS Market Memory V1

You are the implementation agent working inside the existing IBO-TS repository. Your task is to implement the three phases in this directory, in order, using the repository's actual code as the source of truth.

## Mission

Build an independent, versioned market-experience memory for signals. For every eligible signal, capture only information available at its evaluation time; later attach the observed trade outcome; then enable historical similarity retrieval and offline/shadow evaluation.

The feature must support both existing signal production paths:
- Standalone Flask scanner: `scanner/smart_server.py` and its analyzer.
- Embedded scanner: `backend/core/scanner_service.py`.

Do not assume the two paths emit identical payloads. Trace each path and build explicit adapters where needed.

## Mandatory first actions

1. Read root `AGENTS.md` and every relevant local instruction file.
2. Inspect the current branch, working tree, tests, persistence mechanisms, signal model/journal, and both scanner paths.
3. Trace the exact signal creation, persistence, and outcome-update lifecycle. Record verified file/function/field references in your implementation notes.
4. Reconcile this prompt with the live code. If a field listed in the schema is unavailable at capture time, preserve it as absent/null with a data-quality explanation; never fabricate it.
5. Check whether a prior or partial implementation already exists. Extend it safely; do not create duplicate stores or duplicate listeners.

## Immutable decisions

- Capture is observational only. It must not change signal generation, scoring, filtering, ranking, or delivery.
- No modification to the existing Bollinger strategy rules.
- No change to entry/exit, TP/SL, leverage, margin, order execution, portfolio risk, or emergency-stop behavior.
- Snapshot features and later outcomes must be stored separately. Outcome fields must never leak into the original-time feature vector.
- Support both scanner paths without causing double capture when a signal is observed by more than one component.
- Use stable idempotency keys and preserve the existing signal ID. If an existing ID cannot safely identify a signal across engines, add an explicit source-qualified key/mapping; never overwrite or reinterpret the existing ID.
- Do not assume PostgreSQL is active. Repository notes currently describe SQLite and JSON/JSONL persistence. Follow verified runtime configuration and keep storage replaceable.
- No secrets, exchange API keys, authentication tokens, customer identifiers, or unnecessary personal data in snapshots, logs, embeddings, or tests.
- No production deployment, production service restart, release, merge to the default branch, or external account action.
- No network-dependent model download or paid API requirement. Phase 3 must work with a deterministic numeric similarity baseline; semantic embeddings are optional and isolated behind an interface.

## Autonomous execution policy

Implement Phase 1, run its focused tests and relevant existing tests, inspect the diff, and write a report. Then proceed to Phase 2 and Phase 3 automatically. Do not ask the user to approve routine code edits that are explicitly authorized by this pack.

Stop and report instead of guessing if:
- the current code contradicts an immutable decision;
- a migration could destroy or rewrite existing user/trade data;
- reliable signal-to-outcome identity cannot be established;
- implementation would require production credentials, deployment, or a live service restart;
- existing tests reveal a pre-existing failure that makes safe validation impossible;
- a feature requires a new external service, paid API, or model download.

When blocked, complete independent safe work, document the exact blocker and evidence, and do not bypass the guardrail.

## Required architecture

Prefer small, isolated modules under a clearly named market-memory package. Use adapters for standalone and embedded signal payloads, a versioned snapshot schema, a storage/repository interface, an outcome observer, a feature-vector builder, a similarity service, and an evaluation/reporting component.

Keep capture and persistence off latency-sensitive scanner paths where feasible. Use bounded queues or a safe lightweight write strategy, explicit error handling, and observability. A memory write failure must never fail or delay the existing signal decision path.

## Data integrity and time correctness

- Use UTC timestamps with explicit timezone information.
- Preserve source units and raw values. Do not silently convert percentages, ratios, milliseconds, seconds, or price units.
- Distinguish missing, invalid, and actual zero values.
- Record candle timeframe, source timestamp, and whether each candle was closed or still in progress when that status can be determined.
- Only capture data available at the signal evaluation timestamp. No future candle, future price, or outcome-derived field may enter a snapshot.
- Store schema and feature-extractor versions.
- Make writes idempotent and recoverable.
- Keep raw snapshot, derived numeric features, narrative text, and outcomes logically separate.

## Phase completion gates

### Phase 1 — Snapshot capture
- Schema and documentation implemented.
- Both scanner paths integrated through safe adapters.
- Capture is observational and failure-isolated.
- Unit tests cover schema, null/missing handling, idempotency, and both adapters.
- Existing strategy behavior is unchanged.

### Phase 2 — Outcome linking
- Existing trade/signal journal remains authoritative for outcomes.
- Outcome updates link to the correct source-qualified signal identity.
- OPEN-to-terminal transitions and repeated updates are idempotent.
- Outcome data is stored separately from the original snapshot.
- Tests cover TP/SL/closed/unknown states, duplicate events, and unmatched records.

### Phase 3 — Similarity and learning evaluation
- Numeric feature vectors are the primary market-state representation.
- Similarity baseline is deterministic, versioned, and tested.
- Semantic text embeddings, if added, are optional and cannot block core operation.
- Evaluation uses chronological / walk-forward separation and excludes future outcomes from input features.
- Results are reports only: no live signal veto, score adjustment, or trading action.
- Include a shadow mode and a clear off switch.

## Engineering standards

- Follow project style and supported Python versions/dependencies.
- Add migrations only if the actual persistence layer requires them; provide safe backup/rollback instructions.
- Do not add heavyweight dependencies without a demonstrated need.
- Do not modify unrelated files.
- Do not weaken existing tests or delete tests to obtain a green run.
- Run focused tests first, then the broadest practical test suite.
- Inspect `git diff`, check for secrets, and ensure no generated runtime data is committed.
- Keep documentation synchronized with actual implementation.

## Final report

At completion, report:
1. Files added/changed.
2. What each of the three phases now does.
3. Verified tests and their results (do not claim tests not run).
4. Data storage location and configuration actually used.
5. How to enable/disable capture and shadow evaluation.
6. Any limitations, blockers, migration needs, or follow-up work.
7. Explicit confirmation that strategy decisions and production deployment were not changed.


## Global orchestration contract

This document is a subordinate workstream specification governed by `00_PROJECT_ORCHESTRATOR.md` and `TASK_QUEUE.md`. It is not an instruction to run independently or in parallel with other queued work.

- Execute only when this workstream is the active queue item.
- Complete preflight, planning, scoped work, validation, diff review, and reporting before marking it complete.
- Do not proceed past a failed acceptance gate or unresolved data-loss/security risk.
- Preserve all global IBO-TS invariants and authorization boundaries in the project orchestrator.
- Later owner-supplied requirements must be added as new queue items; do not anticipate or invent them.
- Creating or editing this prompt pack does not itself authorize implementation, deployment, production changes, or external account actions.
