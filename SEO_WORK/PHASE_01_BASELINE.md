# PHASE 01 — Project Discovery and Baseline Audit (Read-Only)

**Status**: PASS (baseline captured; no application code changed)  
**Date (env)**: Fri Dec 04 2026  
**Repo**: `/workspaces/IBO-TS` (`main...origin/main [ahead 13]`)  
**Uncommitted/untracked at audit start**: `?? Prompt/SEO_PROMPT_PACK/`, `?? full-mix-prmpt.txt` (left untouched)

## 0. Mandatory Preflight (executed)

- Read in full: `Prompt/SEO_PROMPT_PACK/00_MANDATORY_SKILLS_AND_AGENTIC_WORKFLOW.txt`, `00B_MANDATORY_PROJECT_OWNED_AUTOMATION_POLICY.txt`, `00C_MANDATORY_PERSISTENT_AUTOMATION_ARCHITECTURE.txt`, `01_01_PROJECT_DISCOVERY_AND_BASELINE.txt`.
- **OpenCode capabilities**: single-agent CLI session (no independent subagents spawned). Tools: bash/read/glob/grep/edit/write/webfetch; no Task delegation used.
- **Skills discovery**: available skill `customize-opencode` (not relevant). No SEO/QA/security skill files loaded; no installs performed. Any global/paid/sensitive Skill install requires owner approval.
- **Agentic roles (checklist only, not independent agents)**: Orchestrator/Repo Analyst/SEO/Frontend-i18n/QA/Security-Regression/Independent Reviewer performed as internal checklist.
- **Safety**: read-only audit; no app code/config changed; no commit/push/deploy/DNS/Cloudflare; no secrets exposed.

## 1. Architecture & Relevant File Map

| Area | Evidence | Notes |
|---|---|---|
| Backend | `backend/main.py`, `backend/api/app.py` (FastAPI 2.1.0, uvicorn, lifespan), `backend/requirements.txt` | Serves SPA/static; API under `/api/v1/*`; SEO routes exist (`seo_routes.py`, `exchange_seo_routes.py`). |
| Frontend source | `frontend/` (React 18.3.1, Vite 5, TS 5.6, Tailwind 3.4, Vitest 2) | `vite build` outputs to `backend/static/dist`; `scripts/sync-dist.mjs` runs after build. |
| Built SPA/static served | `backend/static/index.html`, `backend/static/dist/`, `assets/`, `manifest*.json`, `robots.txt`, `sitemap*.xml`, `sw.js` | Same shell served for both domains; domain-aware script in head adjusts canonical/hreflang/og/locale/manifest/lang/dir. |
| Nginx | `nginx/nginx.conf`, `nginx/security_headers.conf` | Native upstream `127.0.0.1:3001`; separate 443 server blocks for `ibo-ts.ir` and `ibo-ts.com`; HTTP->HTTPS redirect; `/sitemap.xml` on .ir serves `sitemap.ir.xml`. |
| Cloudflare | `docs/cloudflare-live-actions.md`, `docs/cloudflare-email-dns.md`, workflows `deploy-cloudflare-pages.yml` | Public domains behind Cloudflare; Pages deployment workflow exists (not executed). |
| Tests | `backend/tests/*` (pytest), `frontend/src/tests/*` (vitest) | SEO parity/geo/splash backend tests passed in this audit; frontend vitest not installed in env. |

## 2. Public/Private Route Inventory

**Public SPA routes (from `frontend/src/App.tsx` `ROUTE_TO_TAB`)**: `/dashboard`(default/home intent?), `/signals`, `/performance`, `/settings`, `/pricing`, `/affiliate`, `/profile`, `/download`, `/support`, `/features`, `/about`, `/faq`, `/terms`, `/privacy`, `/ai`. `features/*` maps to features tab. `admin*` maps to `admin-affiliate` (admin-gated UI).

**Private/admin/API (must not be in public SEO nav/sitemap)**: `/api/*`, `/admin/*`, `/settings` (disallowed in robots), `/ws/*`, authenticated dashboard behavior, admin CMS views, vault/trading/auth endpoints.

**Sitemap URLs (both domains, identical path set)**: `/`, `/features`, `/signals`, `/performance`, `/pricing`, `/affiliate`, `/faq`, `/support`, `/download`, `/about`, `/ai`, `/terms`, `/privacy`. Missing from sitemap but present as routes: `/settings`, `/profile` (private/auth - correct to exclude), `/dashboard`? sitemap has `/` not `/dashboard`.

## 3. Locale & Domain Resolution

- **Runtime JS (index.html, frontend/src/i18n/index.tsx)**: domain-first. `ibo-ts.ir` => `fa`, `ibo-ts.com` => `en`; localhost falls back to `localStorage ibo_lang` or `fa`. APK uses session-only toggle, resets to FA on reopen.
- **HTML root default**: `<html lang="fa" dir="rtl">` in static source; inline script sets `lang/dir` and adjusts canonical/hreflang/og/manifest by hostname.
- **Risk**: static initial HTML is Persian-oriented before JS; .com crawlers may see fa/rtl shell and Persian metadata unless server-side/domain-aware HTML is delivered. Live curl of both domains returned identical FA title/description/canonical pointing to `.com` (see §7).

## 4. Current Metadata by Domain/Page (observed)

| Source | Observation |
|---|---|
| `backend/static/index.html` (source) | Title FA: "IBO-TS — ربات اتوتریدر هوشمند و سیگنال کریپتو..." Description FA long; canonical/hreflang tags present but default to `.com`; OG/Twitter mostly FA/com URLs; keywords/geo meta present; large JSON-LD graph (Org, FinancialService, SoftwareApplication, FAQPage, BreadcrumbList partial in view). |
| Live `https://ibo-ts.com/` (curl, 2026-12-04) | HTTP 200 via Cloudflare. Raw HTML shows `lang="fa" dir="rtl"`, canonical `https://ibo-ts.com/`, hreflang en/com, fa-IR/ir, x-default com; title/description/OG/Twitter FA; OG locale `fa_IR`. Same shell behavior. |
| Live `https://ibo-ts.ir/` (curl, 2026-12-04) | HTTP 200 via Cloudflare. Raw HTML identical initial FA metadata/canonical `.com` as .com response; JS later mutates, but crawler-visible raw HTML is not domain-localized. |
| Route-level metadata | SPA client-side; no evidence of per-route server-rendered unique titles/descriptions in static shell. `exchange_seo_routes.py` provides programmatic `/exchange/{slug}` HTML (good pattern) with domain-aware canonical/hreflang/schema. |

## 5. Rendering / Crawlability

- **Rendering strategy**: CSR SPA (Vite React) with static HTML shell; no SSR/SSG/prerender pipeline found in frontend build. Nginx serves `/dist/index.html` catch-all.
- **Raw HTML content**: body text estimate ~33 words, mostly splash/loading (“در حال راه‌اندازی... Initializing... 18 EXCHANGES • SHARPE: 12.82”). No meaningful H1/paragraph/content links in raw HTML. Confirms historical audit signal.
- **Internal links**: in raw shell, no crawlable nav/content anchors visible; React renders links after hydration.
- **Sitemaps/robots reachable in repo**; live reachability not fully crawled beyond homepage headers/body spot-check.

## 6. Sitemap / Robots / Redirect / Hosting

- **robots.txt**: allows `/`, disallows `/api/`, `/admin/`, `/admin`, `/settings`, `/settings.html`; references both `https://ibo-ts.com/sitemap.xml` and `https://ibo-ts.ir/sitemap.ir.xml`. Good dual reference; may need per-domain behavior review.
- **Sitemaps**: both include same 13 public URLs with reciprocal hreflang and x-default to .com; lastmod `2026-12-04`. Domain-specific locs used correctly.
- **Nginx redirects**: HTTP->HTTPS for both domains/www; .ir serves `/sitemap.xml` as `sitemap.ir.xml` fallback. Canonical host redirect www/non-www configured at server_name level? explicit www->non-www redirect rules not obvious in snippet; needs live/header verification in later phase.
- **Security headers**: HSTS, nosniff, DENY frame, referrer, permissions-policy, COOP/CORP present via include.
- **PWA/SW**: `sw.js` present (cache-first/static strategies); manifests `manifest.json` (fa) and `manifest.en.json` (en). Inline script switches manifest on .com.

## 7. Confirmed Defects vs Unverified Risks

### Confirmed (repo/live evidence)
1. **Raw HTML not crawlable/meaningful**: homepage raw body ~33 words, no H1, no semantic public content links; content is JS-rendered.
2. **Domain metadata mismatch in raw HTML**: both .com and .ir return initial FA title/description, `lang=fa dir=rtl`, `og:locale=fa_IR`, canonical/og/twitter pointing to `.com` in static shell. JS patches after load, but crawlers may not see intended domain-localized metadata/content.
3. **No favicon/apple-touch-icon link tags** found in `frontend/index.html` or `backend/static/index.html`; `favicon.ico` exists at `backend/static/favicon.ico` and icons under `assets/icons/`, but HTML head lacks explicit icon links.
4. **Title/description not aligned to Phase 04 approved master**; current copy contains promotional/claim-heavy language (e.g., “18 صرافی... نسبت شارپ 12.82... AES-256”, 15% instant commission) that must be verified against product evidence/owner approval before reuse.
5. **Sitemap coverage gaps by design/needs review**: private routes correctly excluded; public route coverage should be revalidated against actual indexable pages and canonical strategy.
6. **Missing H1/semantic landmarks in initial HTML**: SPA shell splash only.
7. **Possible duplicate/contradictory SEO signals**: static canonical/hreflang default to .com while JS rewrites; needs single consistent domain-aware strategy.

### Unverified / Needs Phase Investigation
- Live www/non-www redirect behavior and status chains (not fully probed).
- Whether Cloudflare serves different cached HTML by domain/edge rules.
- Per-route metadata behavior after hydration for all public routes.
- Accessibility, CWV/field performance, visual regressions.
- Structured data validity/warnings in rich result tests.
- Whether `/exchange/{slug}` pages are included in sitemap and discoverable.
- Historical PDF scores (58%/44%) not reproducible here; treat as historical baseline only.

## 8. Proposed Minimal File Changes (later phases, after approval)

- **Phase 03/09/10/11**: domain-aware metadata source of truth in SPA shell/build pipeline or server-side injection; ensure `.com` raw HTML is EN/LTR with correct canonical/hreflang/OG/Twitter.
- **Phase 05/06/07**: add crawlable semantic public content (prerender/SSG or server-rendered public marketing HTML) without changing app behavior; preserve protected systems.
- **Phase 08**: ensure real `<a href>` nav/footer/internal links in initial HTML.
- **Phase 13/14**: verify robots/sitemaps per domain; add favicon/apple-touch-icon/manifest links and assets with existing branding.
- **Phase 15**: config-level redirect consistency only if repo-owned; otherwise report BLOCKED for infra.
- **Phase 16/17**: tests, visual/accessibility/perf/SEO crawl audits.

## 9. Protected Files/Modules (Do Not Touch for SEO)

- `backend/core/trading*`, `backend/core/scanner_service.py`, signal generation, exchange adapters, order execution, auth/payment/subscription/affiliate business logic, vault/db models, admin behavior, API contracts.
- Any strategy/scanner logic under `scanner/` and trading-related backend routes.
- User data/migrations except explicitly approved SEO-safe metadata-only needs (none expected).

## 10. Baseline Test Commands & Results

| Command | Result | Notes |
|---|---:|---|
| `git status --short --branch` | PASS | `main...origin/main [ahead 13]`, untracked: `Prompt/SEO_PROMPT_PACK/`, `full-mix-prmpt.txt` |
| `python -m pytest backend/tests/test_seo_dual_domain_parity.py backend/tests/test_seo_geo_optimizer.py backend/tests/test_seo_splash.py -q` | PASS | `14 passed in 5.51s` |
| `cd frontend && npm test -- --run` | BLOCKED | `vitest: not found` (node_modules not installed in env) |
| `curl -sS -I https://ibo-ts.com/` / `.ir` | PASS (probe) | Both HTTP 200 via Cloudflare; raw HTML metadata observed identical FA/com-default shell |
| Live SEO crawl/full audit | BLOCKED | No authorized external crawl tooling/run beyond simple curl probes; Phase 17 required later |

## Phase 01 Decision

**PASS / BASELINE CAPTURED** — Read-only discovery complete. No application code, production config, deployment, commit, or push performed.  
**Next step (requires explicit owner approval): Phase 02 — Safe Worktree & Change Plan.**
