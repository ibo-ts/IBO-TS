# Decision Locks and Acceptance Gates

This file records decisions already made for the IBO-TS Market Memory V1 workstream. The implementation agent must treat them as constraints, not open design questions.

## Locked decisions

1. The memory belongs to the trading strategy/signal experience domain, not the general MCP agent memory.
2. Both standalone and embedded scanner paths must be supported.
3. Snapshot is captured at signal evaluation time from the exact data used by that evaluation.
4. Later trade outcomes are attached separately through stable signal identity.
5. Numeric market-state features are the primary similarity representation.
6. Semantic text embeddings are supplementary and optional.
7. First release is observational/logging plus shadow evaluation.
8. No changes to existing strategy decisions, filters, scores, signal delivery, trade execution, TP/SL, leverage, or risk controls.
9. No production deployment or production restart is included.
10. Persistence must follow the repository's actual current configuration; do not assume PostgreSQL. Repository notes currently describe SQLite and JSON/JSONL.
11. Missing data is explicitly missing, never fabricated as zero.
12. The implementation must be reversible, isolated, versioned, idempotent, and covered by tests.

## Forbidden changes

- Editing Bollinger strategy rules or tuning thresholds.
- Feeding historical outcome labels into original-time feature vectors.
- Using future/in-progress candle data that was not available to the original evaluation.
- Letting memory errors block or delay signal generation.
- Enabling a live AI veto, auto-ranking, signal-confidence adjustment, or autonomous trade execution.
- Adding secrets or customer-identifying information to the memory store.
- Deploying, restarting services, merging to the default branch, or modifying production data as part of this work.

## Acceptance checklist

### Phase 1
- [ ] Both scanner adapters are covered by tests.
- [ ] Exact evaluated candles are captured without refetching.
- [ ] Schema and extractor versions are recorded.
- [ ] Missing/zero distinction is tested.
- [ ] Duplicate capture is idempotent.
- [ ] Capture failure does not affect emitted signals.

### Phase 2
- [ ] Existing journal remains authoritative.
- [ ] Outcome is separate from snapshot.
- [ ] Signal identity cannot cross-link different engines/signals.
- [ ] Duplicate and corrected outcomes are handled safely.
- [ ] Unmatched outcomes are observable and recoverable.

### Phase 3
- [ ] Numeric similarity baseline is deterministic and versioned.
- [ ] Outcome leakage is prevented by feature allowlist/tests.
- [ ] Evaluation is chronological/walk-forward.
- [ ] Shadow mode is independently switchable.
- [ ] Similarity subsystem cannot alter live decisions.

### Final
- [ ] Relevant existing tests pass, or pre-existing failures are documented.
- [ ] No secrets or generated runtime datasets are committed.
- [ ] Diff contains only scoped files.
- [ ] Documentation matches actual implementation.
- [ ] Final report lists verified commands/results and confirms no deployment or live-strategy change.
