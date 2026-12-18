# PHASE 1 — Scrawly Source Validation, License Review, and Fork/Import

## Upstream Repository Analysis
- **Canonical upstream**: `https://github.com/IliasSami/scrawly-seo-crawler`
- **Owner**: Ilias Sami (IliasSami)
- **License**: MIT License (compatible with IBO-TS — permissive, allows commercial use, modification, distribution)
- **Fork status**: `abalfazljam/scrawly-seo-crawler` is a fork of upstream (same MIT license)
- **Default branch**: `main`
- **Latest commit**: `8fdebcf` (2026-10-10) - "docs: embed 5 branded SEO architecture graphics and multi-cloud portal links"
- **Language**: Python 3.11+ (core engine), TypeScript/React (desktop UI — not needed for server-side)
- **Architecture**: Desktop app with local HTTP engine (`sentinelseo` package) + Electron/Tauri UI

## Core Engine Structure (server-usable)
The `src/sentinelseo/` package is the core crawl/audit engine and is **independent of the desktop UI**:
- `crawl/` — HTTP fetcher, browser rendering (Playwright), parser, models, robots, sitemaps
- `audit/` — 250+ check implementations (technical SEO, GEO, AEO, performance, etc.)
- `agentic/` — Agentic web probes (WebMCP, commerce detection, etc.)
- `ai/` — Embeddings, AI provider integration (for AI writer)
- `prompts/` — Agent fix prompts
- `mcp/server.py` — MCP server for AI assistants (read-only inspection interface)
- `web/crawl_gate.py` — Web API gateway
- `wp/` — WordPress connector plugin (optional)

## Key Classes for Production Use
1. **`Crawler`** (`sentinelseo.crawl.fetcher.Crawler`) — Main crawl orchestrator
   - Configurable: concurrency, depth, render, robots, sitemap, limits, rate limits
   - Supports headless Chromium via Playwright
   - Returns `URLRow` dataclasses with comprehensive page data

2. **`URLRow`** (`sentinelseo.crawl.models.URLRow`) — Complete page audit record
   - 80+ fields: status, redirect chain, title, meta, canonical, headings, hreflang, structured data, CWV, etc.

3. **`ScheduledAudit`** (`scripts/scheduled_audit.py`) — CLI for cron/Task Scheduler
   - Communicates with running desktop app's local engine
   - Not directly usable as-is for headless service (needs adaptation)

3. **`AgenticAudit`** (`sentinelseo.agentic.engine.run_agentic_audit`) — GEO/AEO probes
   - Runs origin-level probes (fixed cost ~25 requests)
   - Supports browser-based probes (WebMCP)

## Production Adaptation Requirements
Per directive §2.1, §2.2, §2.3:
- **Must not run desktop UI** — Extract `sentinelseo` package only
- **Must run as headless, server-side, long-lived service** — Wrap `Crawler` in async service with durable state
- **Must have durable scheduler, job queue, storage** — Build on top of `Crawler`
- **Must persist crawl history, diffs, analytics** — Add PostgreSQL schema
- **Must not depend on OpenCode** — Independent Railway service

## Fork Decision
**Action**: Fork `IliasSami/scrawly-seo-crawler` → `ibo-ts/scrawly-seo-crawler` (preserving upstream attribution and MIT license)
**Rationale**: 
- Upstream is the canonical source (not a fork)
- MIT license permits commercial use and modification
- IBO-TS will maintain its own fork with production adaptations
- Preserve upstream remote for future sync

## Import Strategy
1. Fork upstream to `ibo-ts/scrawly-seo-crawler`
2. Add as git submodule or copy `src/sentinelseo` into IBO-TS repo under `backend/core/seo_crawler/`
3. Add `sentinelseo` dependencies to `backend/requirements.txt`
4. Create `SEOSupervisor` service that uses `Crawler` class programmatically
5. Build scheduler, storage, adapters on top

## Dependencies (from pyproject.toml)
Need to verify and add:
- `httpx`, `playwright`, `protego`, `tenacity`, `pydantic`, `dataclasses-json` (or similar)
- `beautifulsoup4`, `lxml` (parser)
- `rich` (CLI output — optional for service)
- `click` (CLI — optional)

## Next Steps (Phase 2+)
- Map IBO-TS existing patterns (database, Telegram, config, health checks)
- Design durable schema for crawl runs, URL rows, issues, diffs, analytics
- Create domain profiles for ibo-ts.com and ibo-ts.ir
- Implement scheduler with 1/4/6-hour intervals + daily full + weekly deep
