# PHASE 2 PROMPT — Signal Outcome Linking and Experience Records

Implement Phase 2 only after Phase 1 passes its gates.

## Objective

Attach the eventual result of a signal/trade to its original snapshot using a stable identity, while keeping outcome information physically/logically separate from the original-time feature record.

## Inspect before coding

Trace the authoritative lifecycle that currently updates signal/trade status, entry/exit prices, timestamps, and PnL. Inspect the existing journal and portfolio analytics logic. Do not create a competing trade ledger and do not infer outcomes from a different source if the current journal is authoritative.

## Required behavior

- Preserve the existing signal ID and add a source-qualified identity if needed.
- Store outcome events/records separately from snapshots.
- Support OPEN and all actual terminal statuses used by the repository. Do not rename existing statuses without a compatibility adapter.
- Capture available entry/exit price, entry/exit time, PnL, close reason, and resolution source exactly as represented by the existing code.
- Record outcome_observed_at_utc and outcome_schema_version.
- Make transitions idempotent; repeated polling of an unchanged status must not create uncontrolled duplicates.
- Handle late outcomes, missing snapshots, unmatched signal IDs, and corrected journal results safely.
- Never overwrite the immutable original snapshot with future outcome fields.
- Keep a clear relationship between snapshot_id and source-qualified signal identity.
- If multiple outcome revisions are possible, preserve revision history or an explicit update audit trail.

## Data separation

The model's original-time input must be constructed only from the snapshot and features known at capture time. Outcome tables/events may be joined for labels during offline training/evaluation, but outcome columns must never be included in the feature vector.

## Tests

- OPEN signal has no fabricated terminal result.
- Each real terminal status maps correctly.
- Duplicate observation is idempotent.
- A late outcome can attach to an earlier snapshot.
- Unmatched outcome is retained/reported safely and does not attach to the wrong signal.
- Corrected outcomes are auditable.
- No outcome value appears in the original snapshot or feature-vector builder.
- Existing trade journal and API behavior remain unchanged.

## Deliverables

Outcome observer/adapter, separate outcome storage, reconciliation/reporting for unmatched records, tests, and updated docs. After validation, continue to Phase 3.


## Global orchestration contract

This document is a subordinate workstream specification governed by `00_PROJECT_ORCHESTRATOR.md` and `TASK_QUEUE.md`. It is not an instruction to run independently or in parallel with other queued work.

- Execute only when this workstream is the active queue item.
- Complete preflight, planning, scoped work, validation, diff review, and reporting before marking it complete.
- Do not proceed past a failed acceptance gate or unresolved data-loss/security risk.
- Preserve all global IBO-TS invariants and authorization boundaries in the project orchestrator.
- Later owner-supplied requirements must be added as new queue items; do not anticipate or invent them.
- Creating or editing this prompt pack does not itself authorize implementation, deployment, production changes, or external account actions.
