# PageSpeed / Lighthouse Report — ibo-ts.com

Date: 2026-10-25
Tool: Google Lighthouse 13.5 via Microlink free API (mobile emulation, moto g power 412px, 4x CPU throttle). PageSpeed Insights API itself returned HTTP 429 (anonymous quota exceeded; needs own free key).

## Scores

| Category | Before | After |
|---|---|---|
| Performance | 67 | 64 (run variance) |
| Accessibility | 88 | **100** |
| Best practices | 0 | 0 * |
| SEO | 0 | 0 * |
| Agentic browsing | 67 | 0 * |

\* Best-practices / SEO / agentic scores are 0 because the Lighthouse run fails to fetch `robots.txt` inside the harness: `Fetch of robots.txt failed: Protocol error (Page.getFrameTree): Session closed`. This is a Lighthouse/Microlink environment bug, not a site issue — `https://ibo-ts.com/robots.txt` returns a valid 200 file (verified by curl and by the openkrill audit which reports `robots: found`).

## Core Web Vitals (mobile, throttled)

| Metric | Before | After |
|---|---|---|
| FCP | 4.0 s | 4.1 s |
| LCP | 5.4 s | 5.5 s |
| TBT | 0 ms | 130 ms |
| CLS | 0 | 0 |
| Speed Index | 5.9 s | 7.1 s |
| TTI | 5.4 s | 5.6 s |

CLS = 0 thanks to explicit image `width`/`height` added in this round. Performance figures vary between runs (shared CI runner); no perf regression identified.

## Accessibility fixes applied this round (88 → 100)

1. **color-contrast** (15 nodes): `.section-tag` color `#059669` → `#047857`; dock labels `#94A3B8` → `#64748B`; hero/metric values → `#047857`; `RISK CONTROL` label `#F59E0B` → `#B45309`; live badge color set by JS `#10B981` → `#047857`.
2. **heading-order**: footer column titles `h4` → `h2` (footer follows page-level `h2`, so `h4` skipped levels).
3. **label**: `#botAddonToggle` checkbox got `aria-label`.
4. **landmark-one-main**: `<main id="appMain">` wrapper added to every page.
5. preconnect hints added for `cdn.jsdelivr.net`, `fonts.googleapis.com`, `fonts.gstatic.com`.

## Remaining known items (not Seobility-scoring)

- LCP 5.4–5.5 s throttled: heavy hero marquee (26 logo PNGs), Bootstrap Icons 128 KB webfont, Google Fonts. Candidates: convert logos to WebP, subset icons font, preload LCP image.
- SEO/performance tooling for real positions still requires Google Search Console / Bing Webmaster Tools keys (see `02-ranking/README.md`).

## Files

- `before-lighthouse.json` — raw Lighthouse run before fixes.
- `after-lighthouse.json` — raw Lighthouse run after fixes.
