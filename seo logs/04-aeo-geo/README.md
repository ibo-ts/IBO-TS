# AEO / GEO Audit — ibo-ts.com

Date: 2026-10-25
Tools: convrgent aeo-scanner (free `scan_site`), Specularis AI-visibility audit, openkrill `check_ai_instructions` (free).

## Scores

| Metric | Before | After |
|---|---|---|
| AEO score | 65 (C) | 72 (C) |
| GEO score | 10 (F) | 12 (F) |
| Agent readiness | 15 (F) | 24 (F) |
| llms.txt | missing | present (10 links) |
| llms-full.txt | missing | present |
| AI instructions page | missing | `/ai` published |
| Organization description with brand | no | yes |
| dateModified in schema | no | yes |
| sameAs platform profiles | 0 | 3 (Telegram, Cafe Bazaar, Myket) |
| WebSite schema | missing | present |

Raw files: `before-aeo-scan.json`, `after-aeo-scan.json`, `before-specularis.json`, `after-specularis.json`, `after-check-ai-instructions.txt`.

## Remaining AEO gaps reported

1. **Best description doesn't mention brand** — partially addressed: Organization description and meta description now start with `IBO-TS`. The scanner's report may be cached.
2. **No brand-attributed claims with metrics** — added a static line on the home page: 70% win rate, +31.6% cumulative PnL, profit factor 2.49 across 10 closed trades (source `/performance`), plus the `/about` page.
3. **0 platforms linked** — added Telegram, Cafe Bazaar and Myket to `sameAs`.
4. **No about page** — `/about` published and linked from every page.
5. **No dateModified** — added to Organization, SoftwareApplication, FAQPage, WebSite, AboutPage, WebPage.

Note: `check_ai_instructions` caches results for a period and still reported `llms-full.txt` 404 / no AI page after deployment, while direct requests return HTTP 200 for both `https://ibo-ts.com/llms-full.txt` and `https://ibo-ts.com/ai`. Re-run after the cache window to confirm.

## Content recommendations for the next pass

- Publish comparison content (e.g., "IBO-TS vs manual trading", "IBO-TS vs signal groups") — the scanner weights comparison pages.
- Add 3+ brand-attributed claims with dates and sources on `/about` and `/performance`.
- Keep `/llms.txt` and `/llms-full.txt` updated whenever pricing or performance changes.
- Add external citations (reputable media, exchange partner pages) as they become available.
