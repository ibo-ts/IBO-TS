# Market Snapshot Schema V1

Status: implementation contract for the IBO-TS Market Memory workstream.

This is a contract, not a claim that every listed value already exists at every capture point. Implementations must distinguish available values from unavailable values and document the source for each populated field.

## Envelope

| Field | Type | Required | Meaning |
|---|---|---:|---|
| schema_version | string | yes | Contract version, initially `1.0` |
| snapshot_id | UUID/string | yes | Unique snapshot record identifier |
| signal_identity | object | yes | Stable source-qualified identity |
| scanner_engine | enum/string | yes | `standalone` or `embedded` plus implementation name |
| captured_at_utc | ISO-8601 UTC | yes | Actual snapshot capture time |
| evaluation_timestamp | ISO-8601 UTC | yes | Signal evaluation time, if distinct |
| cycle | integer/null | no | Scanner cycle when actually available |
| extractor_version | string | yes | Snapshot adapter/feature extraction version |
| data_quality | object | yes | Availability and integrity metadata |
| provenance | object | yes | Source function, config/version fingerprint |

## Signal identity

`signal_identity` contains:
- `existing_signal_id`: exact existing ID, preserving its original type/value;
- `source_engine`: standalone or embedded source;
- `deduplication_key`: deterministic key derived from source and existing identity, only if stable identity is verified.

Do not invent an ID from symbol and timestamp alone unless collision behavior is explicitly handled and tested.

## Market context

Optional fields, populated only when actually present at the capture point:
- `symbol`, `direction`, `primary_timeframe`, `matched_timeframes`;
- `last_price`, `open_price`, `mark_price`, `high_24h`, `low_24h`;
- `base_volume`, `quote_volume`, `pct_change_24h`, `abs_pct_change`.

Ticker model fields in `scanner/models.py` use their declared names and numeric types. A field being present in a model does not prove it is passed to a particular scanner evaluation path.

## Strategy context

Optional fields only when emitted/calculated by the real signal path:
- `grade`, `score`, `composite_score`, `confidence_score`, `purity_index`;
- `matched_grades`, `matched_timeframes`, `reason`, `background_summary`;
- `entry_price`, `tp_price`, `sl_price`, `tp_pct`, `sl_pct`;
- per-timeframe outputs such as Bollinger slopes, flat/inward flags, and band values only when the actual strategy output exposes them.

Do not claim or synthesize a feature simply because a related indicator function exists elsewhere in the repository.

## Market metrics

Optional fields when computed and available at evaluation time:
- `atr_pct`, `vol_ratio`, `wick_trap`, `expected_value_pct`;
- BTC regime/trend and BTC 24h change;
- portfolio context only if the exact value is already available to the signal evaluator at that moment and its use is justified.

## Candles

Represent each timeframe as an array of candle records:
- `timeframe`;
- `timestamp` (preserve source convention; repository Candle model documents epoch milliseconds);
- `open`, `high`, `low`, `close`;
- `base_volume`, `quote_volume`;
- `candle_state` (`closed`, `in_progress`, or `unknown`) when determinable.

Capture the exact candle objects used by evaluation. Do not refetch candles after evaluation and call them the original snapshot. Record actual candle count and requested limit per timeframe. Do not assume a fixed count across the standalone and embedded scanners.

## Data quality and missing values

- Missing is not zero. Preserve null/absent values and list them in `data_quality.missing_fields`.
- Preserve numeric zero when it is a real measured/calculated value.
- Include available timeframe names, candle counts, invalid-field notes, and capture errors where appropriate.
- Preserve raw units; document conversions explicitly and version them.

## Outcome separation

Outcomes are not part of this schema's original-time market feature payload. Store them separately, linked by `snapshot_id` and `signal_identity`. An outcome record may contain actual journal status, entry/exit values, PnL, close reason, resolution source, observation timestamp, and revision metadata. Never backfill those future values into the original-time feature vector.

## Versioning and compatibility

- Additive optional fields may be introduced under a documented compatible minor schema revision.
- Breaking type/unit/meaning changes require a new schema major version.
- Preserve old records and provide explicit readers/upcasters.
- Store schema version and extractor version on every record.


## Global orchestration contract

This document is a subordinate workstream specification governed by `00_PROJECT_ORCHESTRATOR.md` and `TASK_QUEUE.md`. It is not an instruction to run independently or in parallel with other queued work.

- Execute only when this workstream is the active queue item.
- Complete preflight, planning, scoped work, validation, diff review, and reporting before marking it complete.
- Do not proceed past a failed acceptance gate or unresolved data-loss/security risk.
- Preserve all global IBO-TS invariants and authorization boundaries in the project orchestrator.
- Later owner-supplied requirements must be added as new queue items; do not anticipate or invent them.
- Creating or editing this prompt pack does not itself authorize implementation, deployment, production changes, or external account actions.
