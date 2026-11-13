# PHASE 1 PROMPT — Versioned Market Snapshot Capture

Implement Phase 1 only, then validate it before proceeding to Phase 2 under the master prompt.

## Objective

Create a versioned, immutable-at-capture-time market snapshot for each eligible signal from both the standalone and embedded scanner paths. Capture must be observational and must never alter the current strategy result.

## Repository inspection requirements

Verify in current code:
- `Candle` and `Ticker` definitions in `scanner/models.py`.
- Signal/alert structures and journal persistence in `scanner/engine/smart_analyzer.py`.
- Standalone scan loop and signal emission in `scanner/smart_server.py`.
- Embedded scan loop, candle fetches, and emitted alert payload in `backend/core/scanner_service.py`.
- Exact field availability at the moment each signal is evaluated.

Do not rely on old notes if the code has changed.

## Schema contract

Implement `MARKET_SNAPSHOT_SCHEMA_V1.md` as the normative contract. At minimum support:
- schema_version, snapshot_id, source-qualified signal identity, scanner_engine, captured_at_utc, evaluation timestamp, cycle when available;
- symbol, direction, signal timeframe(s);
- ticker values only when actually available at capture time;
- strategy output fields actually present, such as grade, score/confidence, matched timeframes, entry/TP/SL, reason;
- per-timeframe indicator/strategy features actually calculated by the live code;
- microstructure fields such as ATR percentage, volume ratio, and wick-trap only where computed and available;
- BTC regime fields only where available;
- OHLCV candles using the repository Candle units and timestamp convention;
- data_quality metadata: missing fields, available timeframes, candle counts, candle state when determinable;
- provenance: source engine, extractor version, strategy/config version or safe fingerprint.

Do not invent fields such as Bollinger band values, portfolio context, risk/reward, mark price, or ticker volume if they are not passed to the capture point. Either trace and pass the real source value without changing strategy behavior, or mark it unavailable and document why.

## Implementation requirements

1. Add a dedicated package/module for market memory. Keep it independent of the strategy implementation.
2. Add a schema validator/normalizer and adapters for standalone and embedded signals.
3. Add a persistence interface with the backend selected from verified repository configuration. Do not introduce PostgreSQL solely because it was mentioned in conversation.
4. Prefer append-only snapshot records. Add a unique idempotency constraint/key based on the real signal identity and source.
5. Capture the exact candle set used by the evaluation, not a newly fetched later set. Preserve original timestamps and OHLCV units.
6. Keep the write path non-blocking or tightly bounded. Catch/log capture errors without changing the signal result.
7. Make capture opt-in or safely disabled by default until explicitly configured. Document the environment/config switch and default.
8. Avoid duplicate writes if a signal passes through both an embedded and shared publishing path.
9. Do not add API endpoints unless needed for an existing internal operational requirement; no public endpoint is required for this phase.

## Tests

- Schema accepts a complete valid snapshot.
- Missing optional fields remain null/absent and are listed in data_quality.
- Actual numeric zero is preserved as zero.
- Timestamp conversion is correct and UTC-aware.
- Candle timestamps remain milliseconds if that is the source convention.
- Both scanner adapters map their actual payloads correctly.
- Duplicate signal capture is idempotent.
- Simulated storage failure does not alter or suppress the signal.
- No future candle/outcome data is included.
- Existing strategy tests still pass.

## Deliverables

Code, tests, configuration documentation, and the normative schema document. Then write a short Phase 1 report and continue to Phase 2 if all gates pass.


## Global orchestration contract

This document is a subordinate workstream specification governed by `00_PROJECT_ORCHESTRATOR.md` and `TASK_QUEUE.md`. It is not an instruction to run independently or in parallel with other queued work.

- Execute only when this workstream is the active queue item.
- Complete preflight, planning, scoped work, validation, diff review, and reporting before marking it complete.
- Do not proceed past a failed acceptance gate or unresolved data-loss/security risk.
- Preserve all global IBO-TS invariants and authorization boundaries in the project orchestrator.
- Later owner-supplied requirements must be added as new queue items; do not anticipate or invent them.
- Creating or editing this prompt pack does not itself authorize implementation, deployment, production changes, or external account actions.
