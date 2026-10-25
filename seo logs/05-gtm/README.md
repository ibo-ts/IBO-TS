# GTM / Tag Audit — ibo-ts.com

Date: 2026-10-25

## Result

**No Google Tag Manager container and no Google Analytics tag is installed.**

Detected technologies (DetectZeStack demo, `detectzestack-ibo-ts.json`):

- Cloudflare (CDN)
- Cloudflare Browser Insights (Analytics/RUM)
- Fastly (CDN)
- GitHub Pages (hosting)
- Google Sign-in (authentication)
- HTTP/3
- Let's Encrypt
- Varnish (caching)

TagManifest MCP is configured but disabled until `TM_API_KEY` is provided. No GTM scan was possible without the key; the DetectZeStack demo covers the same question (which tags/technologies run on the page).

## If GTM is wanted

1. Create a container at https://tagmanager.google.com (free).
2. Add the GTM snippet to every page head (or via `template.js` once, since all pages include it).
3. Add GA4 tag if analytics is required (Cloudflare Browser Insights already provides privacy-friendly pageview/RUM data).
4. Re-run TagManifest after setting `TM_API_KEY` to verify container, tags and consent mode.

## Files

- `detectzestack-ibo-ts.json` — raw technology detection output.
