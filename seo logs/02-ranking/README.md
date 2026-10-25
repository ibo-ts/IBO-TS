# Ranking Check — ibo-ts.com

Date: 2026-10-25

## Seobility Ranking Checker

Not executed: Seobility free tools return "0 of max checks left today" for this IP. `app.seobility.net` requires login; the Seobility MCP requires a paid plan. Needs a free Seobility Basic account (5 checks/day, no card) or its session cookie.

## Search-engine checks attempted from the audit host

| Engine | Result |
|---|---|
| DuckDuckGo HTML | HTTP 202 anti-bot challenge |
| DuckDuckGo Lite | HTTP 202 anti-bot challenge |
| Google | JS redirect / consent wall, no results |
| Bing | HTTP 200 but unrelated results (datacenter IP filtering) |
| Brave Search | captcha |
| Mojeek | captcha |
| Yandex | HTTP 302 to captcha |

Conclusion: no reliable SERP position can be measured from this host. No ranking number is claimed.

## What was verified instead (indexation readiness)

- Every canonical page returns HTTP 200.
- `robots.txt` allows crawling and declares the sitemap.
- `sitemap.xml` contains 12 URLs with `lastmod`.
- All pages are indexable (`<meta name="robots" content="index, follow">` on home; no noindex).
- Canonicals are self-referencing on all pages.
- Internal links: 10 crawlable links on every page (static nav), no orphans.
- IndexNow submission: HTTP 202 accepted for 10 URLs on 2026-10-25.
- Structured data: Organization, SoftwareApplication, FAQPage, WebSite, AboutPage, WebPage.

## To get real positions (free)

1. **Google Search Console** — verify `ibo-ts.com` (DNS TXT via Cloudflare or HTML file), submit sitemap. Gives queries, impressions, average position.
2. **Bing Webmaster Tools** — add site (or import from GSC), open AI Performance report.
3. **SerpAPI / SearchApi.io** — free trial keys if programmatic rank tracking is needed.
4. **Seobility Basic** — free account for the exact Ranking Checker the user requested.

## Files

- `before-ranking.txt` — this report (baseline; no positions measurable).
- Search-engine raw responses are not stored because all were challenges, not results.
