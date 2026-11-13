# PHASE 3 PROMPT — Historical Similarity, Embeddings, and Shadow Evaluation

Implement Phase 3 only after Phases 1 and 2 pass their gates.

## Objective

Use historical market snapshots and their separately stored outcomes to retrieve comparable past market states and evaluate whether those historical experiences provide useful information. This phase is analytical only.

## Core design

### Numeric similarity is primary

Market states are structured numeric/time-series data. Build a versioned numeric feature vector from snapshot-time fields only. Define:
- explicit feature allowlist;
- units and normalization per feature;
- missing-value policy;
- timeframe alignment policy;
- distance/similarity metric;
- minimum data-quality requirements;
- feature-extractor version.

Do not feed raw OHLCV values into a generic text embedding model as the primary market similarity method. Preserve candle sequences for optional time-series methods, but start with a transparent, deterministic numeric baseline.

### Semantic embeddings are optional

If useful, add a separate interface for semantic indexing of signal reason/background narrative. It must be optional, replaceable, privacy-safe, and must not require a paid external API or online model download. The semantic index must not replace numeric market-state similarity.

### Retrieval and evaluation

- Retrieve historical snapshots similar to the current snapshot using only snapshot-time features.
- Join retrieved records to outcomes only after retrieval, for evaluation/reporting.
- Report sample count, similarity/distance, outcome distribution, and uncertainty/limitations.
- Avoid overclaiming predictive value from small samples.
- Use chronological splits and walk-forward/out-of-sample evaluation.
- Prevent duplicate or overlapping observations from contaminating evaluation.
- Record model/algorithm version, feature version, dataset time range, and evaluation timestamp.

### Shadow mode

- Shadow results are logged/reported separately.
- No signal veto, ranking changes, confidence changes, TP/SL changes, trade execution, or user-facing recommendation is allowed.
- Add a simple configuration switch to disable similarity/evaluation completely.
- Failure of the memory/similarity subsystem must not affect scanners or backend availability.

## Learning policy

This is not permission to make autonomous live trading decisions. Do not enable online self-modification of strategy rules. Learning means collecting labeled historical experience, comparing similar contexts, and evaluating models offline or in shadow mode.

## Tests

- Feature vectors contain only fields available at snapshot time.
- Outcome fields are excluded by construction.
- Normalization is deterministic and versioned.
- Missing data is handled consistently.
- Similarity ranking is stable for fixed input.
- No future records leak into past evaluation windows.
- Walk-forward splits are chronological.
- Empty/small datasets produce explicit insufficient-data results.
- Optional semantic embedding provider can be absent without breaking the system.
- Shadow mode never changes the emitted signal payload or strategy decision.

## Deliverables

Feature-vector builder, similarity service, optional semantic index interface, shadow evaluator, reports/metrics, tests, operational controls, and final Phase 3 report.


## Global orchestration contract

This document is a subordinate workstream specification governed by `00_PROJECT_ORCHESTRATOR.md` and `TASK_QUEUE.md`. It is not an instruction to run independently or in parallel with other queued work.

- Execute only when this workstream is the active queue item.
- Complete preflight, planning, scoped work, validation, diff review, and reporting before marking it complete.
- Do not proceed past a failed acceptance gate or unresolved data-loss/security risk.
- Preserve all global IBO-TS invariants and authorization boundaries in the project orchestrator.
- Later owner-supplied requirements must be added as new queue items; do not anticipate or invent them.
- Creating or editing this prompt pack does not itself authorize implementation, deployment, production changes, or external account actions.
