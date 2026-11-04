# IBO-TS — Performance Review & Prioritized Fixes

Date: 2026-11-04 (analysis of commit `dd91633`)

## Scope & Method
Reviewed backend (FastAPI), scanner (Flask), static SPA, and shared I/O paths. Evidence gathered via source inspection, repository search, and `pytest` (51/51 passing). No production profiling was run; findings are code-evidenced.

## Summary
- **P0 (blocking / correctness under load):** synchronous blocking I/O inside async handlers; per-request full-table scans for simple counts.
- **P1 (high impact):** repeated synchronous file reads in hot endpoints; no caching of large JSON/CSV journals; oversized frontend bundles and 10s polling.
- **P2 (medium):** N+1-ish patterns in notifier/admin; SQLite concurrency; unbounded threads.
- **P3 (low):** micro-optimizations, lazy-loading, code splitting.

---

## P0 — Fix Immediately (done in this pass)

### P0-1 Blocking SMTP/HTTP in async handlers
- **Evidence:** `backend/api/routes/telegram_routes.py` called `send_system_email(...)` (urllib) and `send_support_reply_email(...)` synchronously inside `async` handlers (lines ~475, ~499). `email_service.py` uses `urllib.request.urlopen` with up to 12s timeouts — would stall the event loop.
- **Fix applied:** wrapped both calls in `asyncio.to_thread(...)`. Added `import asyncio`.

### P0-2 Full-table load for counts
- **Evidence:** `telegram_routes.py` `/stats` ran `select(User)` and `select(Subscription ...)` then `len(...)` — loading every row just to count.
- **Fix applied:** replaced with `select(func.count())` (SQL `COUNT`), no row materialization.

---

## P1 — High Impact (recommended next)

### P1-1 Repeated synchronous file reads on hot paths
- **Evidence:** `signals_routes.py` endpoints read `DETECTED_SIGNALS_PATH`, `LIVE_TRADES_PATH`, `LIVE_TRADES_CSV_PATH` synchronously via `read_text()`/`open()` on every request (`_load_journal_signals`, `_load_local_trades`, `engine-status`, `health`). These files grow unbounded and are read in the event loop.
- **Impact:** event-loop stalls; O(file size) per request.
- **Fix:** move reads to `asyncio.to_thread`/`run_in_executor`, or switch to `aiofiles`; add mtime-based caching with short TTL (e.g. 5s) for the journal.

### P1-2 Missing caching for scanner analytics
- **Evidence:** `_scanner_analytics` already has a 15s TTL + circuit breaker — good pattern. But `_load_local_trades` and `_load_journal_signals` have no cache; dashboard polls every ~10s (frontend `LIVE_SIGNALS_REFRESH_MS`).
- **Fix:** apply the same TTL cache + invalidation-by-mtime to local trade/journal loaders.

### P1-3 Oversized frontend bundles
- **Evidence:** `backend/static/vendor` ~ 818 KB; `chart.umd.min.js` 208 KB; `telegram-web-app.js` 120 KB; `app.js` 111 KB unminified; `bootstrap-icons` 98/86 KB. `app.js` is a single 110 KB global-state file.
- **Impact:** slow first paint on mobile (Android WebView).
- **Fix:** code-split by route; lazy-load Chart.js only on dashboard/signals; ship only used icon subset; minify + gzip/brotli in nginx; add `defer`/`async` to non-critical scripts.

### P1-4 Aggressive polling
- **Evidence:** `scanner/static/js/app.js` polls every 1.5s; `smart_dashboard.html` telemetry 600ms + analytics 1000ms; backend dashboard fetches multiple endpoints in parallel on load.
- **Fix:** consolidate into one aggregated endpoint; increase intervals to 5-10s where real-time isn't required; use `visibilitychange` to pause when tab hidden.

---

## P2 — Medium Impact

### P2-1 N+1 / over-fetch in notifier & admin
- **Evidence:** `telegram_notifier.py` and `telegram_routes.py` issue multiple `select(...)` per message; `/stats` fixed. `push_service.py` loads all `PushSubscription` rows.
- **Fix:** batch queries; add pagination/limits; reuse a shared session scope.

### P2-2 SQLite concurrency
- **Evidence:** `data/vault.db` SQLite in prod; migrations add indexes but SQLite serializes writes. Scanner + backend + admin all write.
- **Fix:** migrate to PostgreSQL (compose profile exists); enable WAL mode for dev SQLite; keep transactions short.

### P2-3 Unbounded thread pools
- **Evidence:** scanner uses up to 64 threads (`cpu_count * 4` capped 64) and 16 active workers; `ThreadPoolExecutor` per scan cycle shut down with `wait=False`.
- **Fix:** bound pools to a fixed size; reuse a single executor; avoid per-cycle creation.

### P2-4 Synchronous JSON serialization in WebSocket broadcast
- **Evidence:** `websocket_stream.py` `json.dumps(message)` per connection in broadcast loop.
- **Fix:** serialize once per broadcast; cache serialized payload.

---

## P3 — Low Impact / Polish

- **P3-1** `initAOS()` runs `querySelectorAll('[data-fade]')` on every page; cache selectors.
- **P3-2** `document.querySelectorAll` repeated in loops (template.js profile chips) — hoist and update text only.
- **P3-3** Inline `import re` inside `_symbol_logo` (called per signal) — move to module top.
- **P3-4** `datetime.datetime.now(...)` called per row in some endpoints — compute once per request.
- **P3-5** Chart.js vendor could be served from CDN with SRI instead of 208KB local.

---

## Already in Place (good)
- `_scanner_analytics` 15s TTL + exponential backoff circuit breaker.
- Alembic migration `34e78d6801fa` adds partial/composite/BRIN indexes.
- Connection pooling configured for PostgreSQL profile.
- Scanner throttling (`min_interval`, cooldown) and bounded retries.

---

## Prioritized Fix Order
1. P0 (done): blocking I/O + count queries.
2. P1-1/P1-2: offload + cache file reads (highest runtime impact).
3. P1-3/P1-4: bundle splitting + polling consolidation (UX).
4. P2-2: PostgreSQL migration (scale).
5. P2-1/P2-3/P2-4: notifier batching, thread pool reuse, WS serialization.
6. P3: micro-optimizations.

## Validation
- `cd backend && .venv/Scripts/python -m pytest -q` -> **51 passed** after P0 changes.
- Recommend adding: load test (k6) for `/api/v1/signals/live` and `/performance` with 50-200 VUs to quantify P1 gains before/after.