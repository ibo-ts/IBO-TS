# PHASE 02 — Safe Worktree, Backup & Change Plan

**Status**: PASS (planning only; no application code changed)  
**Date (env)**: Fri Dec 04 2026  
**Repo**: `/workspaces/IBO-TS` | Branch: `main` | HEAD: `fd10a70b` (`fix(ws): F-09 harden portfolio ws auth with cookie and logged query fallback`)  
**Remote**: `origin https://github.com/ibo-ts/IBO-TS`

## 0. Mandatory Preflight

- Read in full: `00_MANDATORY_SKILLS_AND_AGENTIC_WORKFLOW.txt`, `00B_MANDATORY_PROJECT_OWNED_AUTOMATION_POLICY.txt`, `00C_MANDATORY_PERSISTENT_AUTOMATION_ARCHITECTURE.txt`, `02_02_SAFE_WORKTREE_AND_CHANGE_PLAN.txt`.
- Skills: `customize-opencode` available but not relevant; no SEO/QA/security skill loaded; no installs. Owner approval required for any global/paid/sensitive Skill install.
- Agentic: single-agent execution; no independent subagents spawned. Roles applied as checklist.
- Safety: no app/config/code changes; no commit/push/deploy/DNS/Cloudflare; existing user/untracked work preserved.

## 1. Worktree Safety & Baseline

| Check | Result |
|---|---|
| `git status --short --branch` | `main...origin/main [ahead 13]`; untracked only: `Prompt/SEO_PROMPT_PACK/`, `SEO_WORK/`, `full-mix-prmpt.txt` |
| `git diff --name-only` / staged | Empty |
| Existing user changes | None modified/staged; untracked files left untouched |
| Backup/rollback baseline | Git revert/restore by file possible for future tracked edits; untracked SEO docs can be removed only with owner approval. No stash/reset/discard performed. |

## 2. Build/Test Commands (confirmed)

| Area | Command | Baseline |
|---|---|---|
| Backend tests | `cd /workspaces/IBO-TS && python -m pytest backend/tests -q` (or targeted) | Targeted SEO tests PASS: `14 passed in 5.51s` (`test_seo_dual_domain_parity.py`, `test_seo_geo_optimizer.py`, `test_seo_splash.py`) |
| Frontend build | `cd frontend && npm run build` (tsc -b + vite build + sync-dist.mjs) | Not run this phase; build pipeline present in `frontend/package.json` |
| Frontend tests | `cd frontend && npm test -- --run` | BLOCKED in env: `vitest: not found`, `frontend/node_modules` missing |
| Lint/typecheck | No dedicated lint script in frontend package; TS checked by build | Needs confirmation before implementation phases |
| Live probes | `curl -sS -I/GET https://ibo-ts.com/` `.ir` | HTTP 200; raw HTML domain metadata mismatch observed |

## 3. Visual Regression Baseline

- **Existing screenshot tooling**: none found in repo config (`playwright/cypress` configs absent). `puppeteer-core` devDependency exists in `frontend/package.json`, but node_modules not installed.
- **Existing screenshots**: `backend/data/trade_screenshots/*.png` are product/trade artifacts, not UI visual baselines.
- **Limitation**: no approved visual baseline captured. In Phase 16, capture lightweight DOM/HTML snapshots and, if owner approves installing deps, Playwright/Puppeteer screenshots; otherwise report BLOCKED for pixel-visual diff.

## 4. Domain/Shared Architecture (SEO-relevant)

| Concern | Current | Risk |
|---|---|---|
| Domains | `ibo-ts.com` (EN intended), `ibo-ts.ir` (FA intended) | Raw HTML identical FA/com defaults on live probes |
| Shared SPA shell | `frontend/index.html` -> built `backend/static/dist/index.html` and/or `backend/static/index.html` served by nginx/FastAPI | Changes affect both domains; must be domain-aware |
| Locale logic | `frontend/src/i18n/index.tsx`, inline head script | JS mutates after load; crawlers may see wrong initial metadata/lang/dir |
| Metadata | static head tags + JS mutation + JSON-LD in index; `seo_routes.py`, `exchange_seo_routes.py` | Conflicting/duplicated metadata risk |
| Sitemaps/robots | `backend/static/robots.txt`, `sitemap.xml`, `sitemap.ir.xml`; nginx maps `.ir /sitemap.xml` | Need domain-correct, canonical-only public URLs |
| PWA/icons | `manifest.json`, `manifest.en.json`, `sw.js`, `assets/icons/*`, `favicon.ico` | Missing HTML icon/apple-touch links; must not break PWA/WebView |

## 5. SEO Requirement -> Exact Files / Tests Map

| Phase | Requirement | Candidate files (minimal) | Tests / Validation |
|---|---|---|---|
| 03 | Domain-based locale/direction | `frontend/index.html`, `frontend/src/i18n/index.tsx`, `App.tsx` (if needed), tests | Unit tests for host resolution; curl raw HTML lang/dir; no forced cross-domain redirect |
| 04 | Public copy master | `SEO_WORK/*` content map only | Owner review; no unsupported claims |
| 05 | Page localization | `frontend/src/i18n/translations.ts`, `englishDictionary.ts`, page components | grep for mixed-language placeholders; build/test |
| 06 | Semantic HTML/headings | page components, shell/layout | DOM outline checks, accessibility smoke |
| 07 | Crawlable initial HTML | `frontend/index.html`, Vite/prerender strategy or backend HTML injection/static route templates | raw curl HTML contains H1/meaningful copy/links; compare raw vs rendered |
| 08 | Crawlable internal links/nav | `Header.tsx`, `NavigationMenuSheet.tsx`, `Footer.tsx`, page content | link crawler/script; no JS-only nav for public pages |
| 09 | Unique per-route metadata | head/meta manager, route config, `App.tsx`/route hooks | route table assertions, raw/rendered title+description checks |
| 10 | Canonical/hreflang | head/meta manager, sitemap parity, exchange SEO routes | reciprocal/self/canonical tests; URL 200 checks |
| 11 | OG/Twitter | head/meta manager, verified image assets | tag assertions per domain/route |
| 12 | Structured data | JSON-LD in index/route templates | JSON parse + schema validator; no fake ratings/address |
| 13 | Robots/sitemaps | `backend/static/robots.txt`, `sitemap.xml`, `sitemap.ir.xml`, nginx rules if needed | XML validation, URL inventory diff, curl fetch |
| 14 | Favicon/PWA assets | `frontend/index.html`, manifests, icons assets refs | curl asset 200, manifest parse, icon dimensions |
| 15 | Redirects/host canonical | nginx config / Cloudflare docs only if repo-owned and safe | curl -I status/location matrix; infra changes BLOCKED without approval |
| 16 | A11y/perf/visual QA | tests, CSS non-visual only if needed | vitest/pytest/build, axe if available, screenshots if approved |
| 17 | Full SEO crawl & acceptance | `SEO_WORK` report | crawl raw HTML, metadata, links, schema, sitemap/robots |
| 18 | Final handover | `SEO_WORK` final report | build/test status, rollback, checklist; no deploy |

## 6. Protected Systems (Must Not Change)

- Trading strategy/scanner/signal generation/order execution/exchange adapters/risk controls.
- Auth, payments/subscriptions, affiliate calculations, user data models, admin/private dashboard business logic.
- API contracts and protected endpoints.
- Secrets, deployment credentials, Cloudflare/GitHub production settings.

## 7. Rollback Method

- Tracked code changes (future phases): `git diff -- <file>` review; `git restore --source=HEAD -- <file>` for uncommitted rollback; no reset of user work.
- Docs/untracked SEO files: keep under `SEO_WORK/` and `Prompt/SEO_PROMPT_PACK/`; delete only with explicit owner approval.
- Deploy rollback: out of scope; no deploy authorized.

## 8. Test Plan (execution order per future phase)

1. `git status --short --branch` before/after each phase.
2. Targeted pytest for touched backend SEO/static behavior.
3. Frontend build: `cd frontend && npm run build` (requires deps). If deps missing, report BLOCKED for build validation.
4. Raw HTML checks: `curl -sS https://ibo-ts.com/...` and `.ir/...` for lang/dir/title/desc/canonical/hreflang/OG/H1/content links.
5. Sitemap/robots/icon URL fetch checks.
6. A11y/visual/perf smoke where tooling exists; otherwise explicit limitation.

## 9. Risks / Owner Decisions Needed

- **Frontend deps missing**: cannot run vitest/build without install. Installing node_modules affects workspace; request approval before `npm ci/install`.
- **CSR shell currently dominant**: achieving crawlable raw HTML may require prerender/build-time HTML generation or server template injection; choose smallest compatible approach after Phase 03-06 design.
- **Claims in existing copy**: “18 exchanges”, “Sharpe 12.82”, “AES-256”, “15% instant commission” appear in metadata/schema/UI; Phase 04 must verify or flag for owner approval before publishing.
- **Infra redirects/Cloudflare**: repo has nginx config, but live edge behavior may be Cloudflare-controlled; config-only changes cannot be claimed live until deployed.

## Phase 02 Decision

**PASS (Planning Complete)** — No application code changed.  
**Blocked for later execution until approved**: frontend dependency install/build/visual baseline tooling, any live infra verification beyond simple curl.  
**Next step (requires explicit owner approval): Phase 03 — Domain-Based Locale and Direction.**
