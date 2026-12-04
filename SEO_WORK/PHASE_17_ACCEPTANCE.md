# PHASE 17 — Full SEO Crawl & Acceptance (Limited Live Crawl)

**Status**: FAIL / BLOCKED (live deployment not reflecting repo; major crawlability failures)  
**Date**: Fri Dec 04 2026  
**Method**: `curl` raw HTML/status checks on live domains; repo inspection. Non-like-for-like vs historical Seobility PDFs.

## Live results (critical)

| URL | .com status | .ir status | Raw HTML finding |
|---|---:|---:|---|
| `/` | 200 | 200 | Initial shell FA/lang-fa/dir-rtl on both; canonical/hreflang present but static defaults; limited crawlable content in live deployed version |
| `/features` | 404 | 404 | 404 page, noindex-prone/error content |
| `/signals` | 404 | 404 | 404 |
| `/performance` | 404 | 404 | 404 |
| `/pricing` | 404 | 404 | 404 |
| `/affiliate` | 404 | 404 | 404 |
| `/faq` | 404 | 404 | 404 |
| `/support` | 404 | 404 | 404 |
| `/download` | 404 | 404 | 404 |
| `/about` | 404 | 404 | 404 |
| `/ai` | 404 | 404 | 404 |
| `/terms` | 404 | 404 | 404 |
| `/privacy` | 404 | 404 | 404 |

## Live SEO files observed
- `robots.txt` live on .com is older/different from repo (still has `/admin`, `/settings.html`; references `.../sitemap.ir.xml` style differs from repo edits).
- `sitemap.xml` live is older simple sitemap (no hreflang, old lastmod).
- `https://www.ibo-ts.ir/` returns **530** (Phase 15 blocker).

## Acceptance
- Raw crawlable public routes: **FAIL** on live (404 for all non-home routes).
- Canonical/hreflang/metadata: **FAIL/BLOCKED** live vs intended; repo has partial fixes but not deployed.
- Sitemaps/robots live: **FAIL** (stale/misaligned with repo).
- Structured data live: **BLOCKED** (not fully validated against deployed HTML after changes).
- Visual/a11y/CWV: **BLOCKED** (no browser tooling/screenshot baseline).

## Comparison to historical baseline
Historical Seobility 58%/.com, 44%/.ir (2026-12-03) is **not comparable** to this curl-based acceptance. Current live state appears worse for route availability (404s) and still has domain-metadata/crawlability issues.

**No deployment performed. Owner review required before any publish.**
