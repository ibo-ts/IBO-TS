# IBO-TS Charts Integration — Phase 0 Evidence Report

Date: 2026-11-13
Status: read-only inspection complete; implementation intentionally not started.

## Source inventory

`templates.zip` contains 5 files and 3 directory entries. The relevant implementation is dependency-free SVG in `templates/js/charts.js` (11 primitives) and `templates/js/dashboard.js` (21 adapters). CSS is in `templates/css/dashboard.css` and `templates/css/pages.css`. No license or attribution notice was found in the archive; provenance is therefore unresolved and code copying is not approved yet.

The source uses `window.Charts`, direct DOM/SVG APIs, document-level tooltip nodes, and sample dashboard IDs. It assumes browser globals and does not provide a module/unmount lifecycle.

## Target inventory

The existing target has `backend/static/performance.html`, `backend/static/js/performance.js`, and an existing read-only endpoint `/api/v1/signals/performance`. That endpoint already exposes `equity_curve`, `drawdown`, `timeframes`, `confidence_buckets`, `daily_table`, `histogram`, `holding_duration`, `symbol_performance`, `direction_performance`, and funnel-like totals. The target uses static SPA assets and RTL layout; no third-party chart library was found in the inspected frontend.

## 21-renderer mapping

| Renderer | Existing target data | Safe/useful now | Proposed host | Notes |
|---|---|---:|---|---|
| equity | `equity_curve` | Yes | performance chart area | direct mapping |
| dd | `equity_curve.drawdown_pct` | Yes | performance chart area | normalize sign/labels |
| radar | summary scores | Maybe | performance metrics | only verified score fields |
| donut | TP/SL/open totals | Yes | performance summary | existing totals |
| gaugeJev | unavailable in endpoint | No | — | truthful unavailable state |
| gaugeWin | `win_rate` | Yes | performance summary | direct metric |
| tfPnl | `timeframes[].pnl_pct` | Yes | timeframe section | direct mapping |
| tfWin | `timeframes[].win_rate` | Yes | timeframe section | direct mapping |
| conf | `confidence_buckets` | Yes | confidence section | verify field names |
| heat | unavailable | No | — | no canonical heat source |
| topSym | `symbol_performance` | Yes | symbols section | sort server data only |
| botSym | `symbol_performance` | Yes | symbols section | reverse/sort existing data |
| dir | `direction_performance` | Yes | direction section | direct mapping |
| hist | `histogram` | Yes | distribution section | direct mapping |
| hold | `holding_duration` | Yes | distribution section | direct mapping |
| scatter | unavailable | No | — | no verified paired confidence/outcome array |
| daily | `daily_table` | Yes | daily section | direct mapping |
| timeline | unavailable | No | — | no canonical count timeline |
| grade | unavailable | No | — | no grade field in response |
| funnel | aggregate totals | Maybe | summary section | only if response totals remain canonical |
| edPerf | unavailable | No | — | no edition metric |

## Dependency and risk notes

- Keep the renderer isolated under a namespaced module; do not introduce global `window.Charts`.
- Existing API and business logic must remain unchanged. No new endpoint is justified by Phase 0 evidence.
- Tooltip content must use text nodes/escaping; source uses direct DOM content and needs hardening.
- RTL layout, light/dark tokens, mobile WebView width, rerender cleanup, and empty/error states require new adapter work.
- No live exchange credentials or order paths are needed for chart validation; fixtures are sufficient.
- Archive licensing is unknown. Obtain provenance/permission before copying source code; otherwise reimplement the small SVG primitives from behavior only.

## Minimal Phase 1 design (approval gate)

1. Confirm chart-kit provenance/licensing.
2. Create a namespaced presentation-only module and copy/reimplement only the approved SVG primitives.
3. Add adapters for the 13 renderers with verified data above; render truthful unavailable states for the other 8.
4. Integrate only into the existing performance page, with no backend/schema/auth/trading changes.
5. Add fixture-based DOM tests for rerender cleanup, malformed/empty data, RTL, themes, and narrow widths.

Implementation is intentionally paused here because the chart prompt requires explicit approval before Phase 2.
