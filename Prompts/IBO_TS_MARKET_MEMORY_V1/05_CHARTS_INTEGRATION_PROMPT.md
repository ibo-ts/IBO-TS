# IBO-TS Chart System Integration — Master Execution Prompt

**Status:** Analysis-first; implementation is gated by the approval rules below.  
**Source archive:** `Prompts/IBO_TS_MARKET_MEMORY_V1/templates.zip`  
**Target repository:** `irancoincfb-star/IBO-TS`  
**Target branch:** `main`

## 1. Mission

Inspect the chart-focused template contained in `templates.zip`, compare it with the real current IBO-TS frontend, and prepare a safe, minimal integration of the reusable chart presentation layer into the existing IBO-TS dashboard and performance/analytics views.

The source archive is a reference implementation, not a replacement application. Reuse only chart-rendering components, chart-specific styles, and the minimum adapter logic needed to connect them to existing IBO-TS data. Do not transplant the sample dashboard as a whole.

## 2. Verified source-archive inventory

The ZIP contains these 8 entries:

- `templates/css/dashboard.css`
- `templates/css/pages.css`
- `templates/index.html`
- `templates/js/charts.js`
- `templates/js/dashboard.js`
- plus the `templates/` and `templates/css/`, `templates/js/` directories.

The archive has a chart kit documented in its source as dependency-free SVG. The chart primitives exported through `window.Charts` are:

1. `area` — multi-series line/area chart with crosshair and tooltip
2. `bars` — vertical bars, positive/negative-aware
3. `barLine` — bars plus percentage line / secondary scale
4. `hbars` — horizontal, diverging-aware bars
5. `stacked` — stacked horizontal comparison bars
6. `donut` — donut chart with legend and optional center label
7. `radar` — radar/web chart
8. `heat` — 24-column heat map
9. `scatter` — scatter/bubble chart
10. `gauge` — semi-circular gauge
11. `funnel` — funnel chart

The sample's `dashboard.js` has 21 named chart adapters/renderers built on those primitives:

- `equity`: cumulative equity/performance curve
- `dd`: drawdown curve
- `radar`: multi-axis performance radar
- `donut`: TP / SL / open-signal distribution
- `gaugeJev`: Jev approval percentage gauge
- `gaugeWin`: win-rate gauge
- `tfPnl`: PnL by timeframe
- `tfWin`: win rate by timeframe
- `conf`: confidence buckets, count bars plus win-rate line
- `heat`: signal-count heat map by weekday/hour
- `topSym`: best-performing symbols
- `botSym`: worst-performing symbols
- `dir`: direction and signal-kind win/loss comparison
- `hist`: PnL distribution histogram
- `hold`: holding-duration distribution
- `scatter`: confidence versus trade outcome
- `daily`: daily PnL
- `timeline`: signal-count timeline
- `grade`: grade distribution
- `funnel`: signal-processing funnel
- `edPerf`: performance by edition

The sample page references `/static/css/dashboard.css`, `/static/css/pages.css`, `/static/js/charts.js`, and `/static/js/dashboard.js`. The chart kit itself uses browser SVG/DOM APIs and exports `window.Charts`; it does not require a third-party charting package. Its chart styling includes `.cv`, `.cv-tip`, `.cv-empty`, and chart-host sizing rules. The sample dashboard's broader CSS and JavaScript contain unrelated dashboard, exchange, risk, settings, API, and auto-trading functionality; those parts are not approved for copying.

Treat this inventory as an initial source inspection. Re-open and inspect the actual ZIP contents and relevant source sections before implementation; do not rely only on this summary.

## 3. Hard safety boundaries — non-negotiable

This task is chart UI integration only.

**Do not modify, replace, remove, rename, or alter the behavior of:**

- exchange API clients, API keys/secrets, credential storage, or exchange connection flows;
- signal generation, scanner logic, strategies, filters, timeframes, indicators, or market-data ingestion;
- order placement, order management, leverage, margin, TP/SL, risk calculations, or auto-trading;
- authentication, registration, login, Google/social login, sessions, permissions, or user roles;
- payment gateways, card-to-card payment, crypto payment, Cafe Bazaar/Myket billing, subscription products, entitlement checks, renewals, or pricing;
- databases, schemas, migrations, historical records, trade journals, user data, or subscription records;
- existing API contracts, routes, background jobs, monitoring, deployment configuration, or environment variables;
- unrelated dashboard pages, navigation, branding, or existing features.

Do not copy the sample's API routes, trading controls, forms, credentials logic, backend assumptions, or entire `dashboard.js` / `index.html`. Do not enable, trigger, or test real order execution. Use mock/fixture data for visual tests.

If chart integration appears to require changing any protected area, stop and report the exact dependency and proposed minimal alternative. Do not make that change without explicit approval.

## 4. Phase 0 — repository and source inspection (read-only)

Before editing anything:

1. Read the repository instructions and project documentation, including `AGENTS.md`, `GEMINI.md`, relevant frontend/backend architecture notes, and existing chart/performance documentation.
2. Inspect the complete ZIP file and record:
   - file names, sizes, and structure;
   - chart primitives and renderer adapters;
   - DOM host IDs and the sample's chart-page layout;
   - chart-specific CSS selectors and design tokens;
   - all imports, globals, browser APIs, and runtime assumptions;
   - data fields consumed by every renderer;
   - any licensing, attribution, or ownership notices.
3. Inspect the current IBO-TS frontend and locate:
   - the actual dashboard page and performance/analytics page;
   - existing chart libraries, chart components, data stores, and rendering lifecycle;
   - existing chart-related endpoints and response schemas;
   - the source of each metric needed by the proposed charts;
   - responsive behavior, RTL conventions, theme handling, and current CSS tokens.
4. Build a source-to-target mapping table. For every one of the 21 renderers, state:
   - whether the target already has an equivalent;
   - whether it is safe and useful to integrate;
   - the exact existing target data source (or mark it unavailable);
   - any transformation/aggregation required;
   - the target page and proposed host/component;
   - dependencies and risks.
5. Identify the canonical owner of each metric. Do not invent values or infer unavailable metrics. Never use sample/mock values as production data.
6. Check chart-kit licensing and repository ownership policy before copying code. Report any uncertainty.

**Phase 0 deliverables:** source inventory, target inventory, 21-row mapping matrix, dependency graph, licensing notes, risk list, and a proposed minimal file-change plan. No source files may be changed in Phase 0.

## 5. Phase 1 — integration design and approval gate

Prepare a design that reuses only the chart renderer layer and the minimum chart-specific styles.

Preferred direction, subject to repository inspection:

- Keep the chart engine isolated as a small frontend module, for example a namespaced IBO-TS chart module rather than blindly introducing a global `window.Charts` collision.
- Reuse the SVG primitives where appropriate, but adapt naming, lifecycle, theme tokens, and error handling to the existing IBO-TS architecture.
- Use existing IBO-TS data and API contracts. Add no endpoint unless the audit proves one is essential; if a new endpoint is required, document why and wait for approval.
- Keep chart components presentation-only. They must not place orders, mutate trading state, or write business data.
- Use existing page routing and component lifecycle. Clean up event listeners, observers, and tooltips when a chart unmounts or rerenders.
- Preserve RTL layout while keeping numeric axes and chart geometry correctly LTR where required.
- Support current light/dark theme behavior without forcing the sample's palette or page-wide design.
- Make charts responsive, accessible, and usable on narrow Android WebView screens.
- Provide meaningful loading, empty, stale-data, and error states.
- Avoid unsafe HTML injection in tooltips; escape or create text nodes for all API/user-provided content.
- Avoid duplicate polling or extra requests if existing IBO-TS data is already available.

Create a file-by-file implementation plan and acceptance criteria. Then **stop and request explicit user approval before Phase 2**. Do not treat the existence of this prompt as approval to modify application code.

## 6. Phase 2 — implementation (only after approval)

After approval:

1. Create a dedicated working branch from the current intended base branch.
2. Implement only the approved chart files/components and chart-specific styles.
3. Integrate charts into the existing IBO-TS dashboard and performance/analytics page according to the approved mapping.
4. Bind every chart to verified, existing IBO-TS data. If a metric is unavailable, omit that chart or show a truthful unavailable state; do not fabricate it.
5. Preserve existing navigation, page behavior, branding, fonts, colors, and responsive layout except for explicitly approved chart-specific changes.
6. Do not change backend, database, payment, subscription, authentication, scanner, strategy, or trading files unless separately approved.
7. Keep changes small and reviewable. Do not reformat or rewrite unrelated files.

## 7. Phase 3 — validation

Use fixtures or mocked responses only. Do not connect to live exchange credentials or send orders.

Required checks:

- chart module loads without console errors;
- each implemented renderer handles empty, malformed, partial, and normal data safely;
- no chart crashes when labels and values have different lengths;
- no duplicate SVGs, duplicate IDs, tooltip leaks, or event-listener leaks after repeated rerenders/navigation;
- axes, tooltips, and labels remain readable in RTL and LTR contexts;
- light and dark themes remain legible;
- mobile and Android WebView widths do not cause horizontal overflow;
- chart updates do not trigger extra network polling or mutate business state;
- existing dashboard, authentication, subscription, payment, exchange-connection, scanner, signal, and trading flows remain unchanged;
- run the repository's relevant tests, lint, type checks, and build checks where available.

Record exact commands, results, failures, and any tests that could not be run. Never claim a test passed unless it was actually executed.

## 8. Phase 4 — delivery and rollback

Provide:

- changed-file list with reasons;
- renderer mapping: implemented / skipped / unavailable, with explanations;
- screenshots or visual test evidence for desktop and mobile;
- test/build report;
- confirmation that protected subsystems were not changed;
- known limitations;
- commit SHA and branch name;
- rollback instructions.

Do not merge into the production/default branch or deploy automatically. Wait for explicit approval for merge/deployment.

## 9. Acceptance criteria

The work is acceptable only when:

- the integrated charts use real, verified IBO-TS data;
- chart code is isolated from trading/business logic;
- only approved chart-related files are changed;
- all existing protected functionality remains intact;
- responsive, RTL, and theme behavior are verified;
- no live order or payment action was triggered;
- test evidence and rollback steps are supplied;
- the user has approved the implementation plan before any code modification.

## 10. Required communication format

Report in clear Persian. Use English digits in code, filenames, dates, metrics, and technical identifiers. Separate facts confirmed from source inspection, assumptions, unavailable data, and recommendations. Do not say “completed” when only analysis or a plan has been produced.

**Start now with Phase 0 only. Inspect the ZIP and the current IBO-TS repository read-only, then deliver the evidence-based mapping and proposed integration plan. Stop at the approval gate.**
