# SEO / GEO / AEO / GTM Audit Log — ibo-ts.com

Date: 2026-10-25
Domain: https://ibo-ts.com
Repo: irancoincfb-star/IBO-TS

## Tooling status

| Tool | Status | Notes |
|---|---|---|
| Seobility SEO Check | Blocked | Free tools return "0 of max checks left today" for this IP. app.seobility.net requires login; Seobility MCP requires a paid plan. A free Seobility Basic account (5 checks/day, no card) or its session cookie is needed to run the exact Seobility report. |
| Seobility Ranking Checker | Blocked | Same IP quota. |
| Seobility Backlink Checker | Blocked | Same IP quota. |
| openkrill seoaudit (MCP) | Used | Free, no key. `audit_site` crawls up to 15 pages, robots-aware, no JS. 60 req/min, 5000/day shared. |
| aeo-scanner (MCP) | Used | Free `scan_site` only. Paid audit/fix tools (x402) were not used. |
| specularis (MCP) | Used | Free AI-visibility audit. |
| TagManifest (MCP) | Pending key | `TM_API_KEY` not yet provided. No GTM container is installed on the site. |
| PageSpeed Insights API | Pending key | Free 25k/day, no billing; key required. |

## Baseline (before) — 2026-10-25

Source: `01-seo-audit/before-openkrill-audit-site.txt` (13 pages crawled, sitemap 10 URLs).

| Metric | Before |
|---|---|
| Home title length | 72 chars |
| Home meta description | 221 chars |
| Images without width/height | 26 of 26 |
| Internal links on home | 4 |
| Broken internal links | `/cdn-cgi/l/email-protection` (404, high) |
| Duplicate URL | `/?auth=login` (duplicate title/meta/content, non-self canonical) |
| Orphan pages | `/features`, `/signals` (nav is JS-injected, invisible to crawlers) |
| JS-only links | 3 `javascript:` links |
| OG image | missing on `/terms`, `/privacy` |
| llms.txt | 404 |
| Sitemap lastmod | absent |

## Fixes applied

1. Cloudflare Email Address Obfuscation disabled for the zone → removes the `/cdn-cgi/l/email-protection` 404 link from served HTML.
2. Login links changed from `/?auth=login` to `/#login`; app.js accepts both hash and legacy query. Removes the duplicate crawlable URL.
3. Static, screen-reader-only site nav added to every HTML page (mirrors the visible JS nav) → `/features` and `/signals` are no longer orphans and every page links to all key pages.
4. `javascript:void(0)` auth links replaced with `#register`/`#login` + `preventDefault()`.
5. Titles shortened to ≤65 chars on `/`, `/signals`, `/pricing`, `/download`.
6. Meta descriptions shortened to ≤160 chars on `/`, `/features`, `/signals`, `/pricing`, `/download`, `/privacy`, `/performance`.
7. `width`/`height` added to all 26 home-page images (24×24 logos, 88×88 hero logo).
8. Heading hierarchy fixed (hidden H2/H3 where cards start at H3).
9. `og:image`/`og:type`/`og:site_name`/`og:locale` + Twitter tags added to `/terms` and `/privacy`.
10. `hreflang` (fa + x-default) added to every page.
11. `llms.txt` published for AEO/LLM crawlers.
12. Sitemap `<lastmod>` added.
13. IndexNow key file published and URLs submitted to Bing/IndexNow.

## After — 2026-10-25

Source: `01-seo-audit/after-openkrill-audit-site.txt` (0 findings), `01-seo-audit/after-summary.json`.

| Metric | Before | After |
|---|---|---|
| openkrill audit findings | 2 high, 5 medium, 6 low | **0** |
| Home title length | 72 | 53 |
| Home meta description | 221 | 115 |
| Images without width/height | 26 of 26 | **0 of 26** |
| Crawlable internal links on home | 4 | 17 |
| Broken internal links | 1 (HTTP 404) | 0 |
| Duplicate crawlable URL (`?auth=login`) | yes | no |
| Orphan pages | 2 | 0 |
| `javascript:` links | 3 | 0 |
| Heading skips | 6 pages | 0 |
| OG image missing | /terms, /privacy | fixed |
| llms.txt / llms-full.txt | 404 / 404 | 200 / 200 |
| Sitemap URLs with lastmod | 0 | 12 |
| IndexNow | not submitted | HTTP 202 accepted |
| AEO / GEO / Agent score | 65 / 10 / 15 | 72 / 12 / 24 |

## Stage folders

- `01-seo-audit/` — full-site crawl, before/after summaries, raw HTML and robots/sitemap snapshots.
- `02-ranking/` — Seobility ranking blocker + indexation-readiness evidence.
- `03-backlinks/` — Seobility backlink blocker + entity/platform profiles added.
- `04-aeo-geo/` — AEO/GEO scores, Specularis snapshots, AI-instructions check.
- `05-gtm/` — GTM/tag detection (no GTM container installed).
- `06-pagespeed/` — Lighthouse before/after (accessibility 88 → 100, CLS 0).

## Lighthouse

Accessibility 88 → **100** after contrast, heading-order, label and main-landmark fixes; CLS = 0; AI-instructions check **6 pass / 0 warn / 0 fail**. See `06-pagespeed/` and `04-aeo-geo/final-check-ai-instructions.txt`.

## Pending external actions

- Seobility account (free) for the official Seo Check / Ranking / Backlink reports.
- Google Search Console + Bing Webmaster Tools verification (DNS or HTML file) for indexing and AI Performance data.
- PageSpeed Insights API key (optional; free).
- TagManifest API key (optional; GTM scan; note: no GTM container currently installed).
