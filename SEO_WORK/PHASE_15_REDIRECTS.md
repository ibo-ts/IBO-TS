# PHASE 15 — HTTPS & Preferred-Host Redirect Consistency

**Status**: BLOCKED (live verification shows issue; infra fix requires owner approval)  
**Date**: Fri Dec 04 2026

## Repo config (inspected)
- `nginx/nginx.conf`: HTTP 80 redirects `ibo-ts.com/www.ibo-ts.com/ibo-ts.ir/www.ibo-ts.ir` to `https://$host$request_uri`. HTTPS server blocks exist for `ibo-ts.ir www.ibo-ts.ir` and `ibo-ts.com www.ibo-ts.com`, but **no explicit www->non-www 301 inside HTTPS**; canonical host depends on edge behavior.

## Live probes (curl -I)
- `http://ibo-ts.com/` -> `301 Location: https://ibo-ts.com/` (PASS)
- `https://www.ibo-ts.com/` -> `301 Location: https://ibo-ts.com/` (PASS)
- `http://ibo-ts.ir/` -> `301 Location: https://ibo-ts.ir/` (PASS)
- `https://www.ibo-ts.ir/` -> **530** Cloudflare error (FAIL/BLOCKED)

## Required action (owner/infra approval needed)
- Fix Cloudflare/DNS/origin for `www.ibo-ts.ir` (530 indicates origin/Cloudflare host config issue). Repo nginx already includes www.ibo-ts.ir server_name; live edge still failing.
- After fix, verify: `http/https www/non-www` for both domains, nested paths, query preservation, no loops/chains, no cross-domain redirect.

**No DNS/Cloudflare/settings changed by agent.**
