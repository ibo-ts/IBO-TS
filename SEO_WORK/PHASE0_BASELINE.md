# PHASE 0 — Repository & Production Discovery (Baseline)

## Git / Repo
- Remote: `https://github.com/ibo-ts/IBO-TS.git` (origin)
- Branch: `main` (clean working tree at start)
- HEAD: `7105adec Merge pull request #13 from ibo-ts/docs/add-super-agent-directive`
- Recent commits:
  - 7105adec Merge pull request #13 from ibo-ts/docs/add-super-agent-directive
  - 2a68bf8c Replace Hermes remnants with Super-Agent and harden Telegram admin sessions
  - 06cef5ae Replace SEO_WORK with unified SEO GEO AEO master directive

## Runtime / Tooling (workspace)
- Python: 3.12.3 (`python3`)
- Node: v26.14.0
- Docker: 29.1.2
- Railway CLI: 5.89.0, authenticated as `a0939084131@gmail.com`
- pytest/pip not installed in system python (will use venv for tests)

## Existing IBO-TS architecture (observed)
- Backend: FastAPI (`backend/main.py` -> `api.app:app`), port 3001, uvicorn. DB: SQLAlchemy async + Alembic; default SQLite `sqlite+aiosqlite:///./data/vault.db`, supports Postgres via `DATABASE_URL`.
- Scanner: Flask `scanner/smart_server.py` on port 5500 (separate process). Backend also has embedded scanner service (`core/scanner_service.py`).
- Frontend: static SPA in `backend/static` served by nginx/FastAPI. React dist also present under `backend/static/dist`.
- Nginx: `nginx/nginx.conf` serves ibo-ts.com/ibo-ts.ir, proxies /api to backend, /admin/hermes to local 9119, static/dist.
- Systemd units: `scripts/systemd/ibots-backend.service`, `scripts/systemd/ibots-scanner.service` (user ibots, /var/www/ibo-ts).
- No Dockerfile/docker-compose/railway.toml in repo (only `.git/refs/railway-recovery`).

## Existing SEO/GEO/AEO code (pre-existing, limited)
- `backend/core/seo_geo_optimizer.py` — schema graph + direct facts + crawler detection + growth ideation matrix (static, no crawl/scheduler/storage).
- `backend/api/routes/seo_routes.py` — public endpoints: /api/v1/seo/status, /aeo-geo-schema, /direct-facts, /ideation-matrix, /faq.
- `backend/api/routes/exchange_seo_routes.py` — exchange SEO routes.
- `backend/tests/test_seo_geo_optimizer.py` (+ parity/splash tests) — unit tests exist.
- `tools/seo_geo_aeo_optimizer.py`, `tools/hermes_seo_aeo_checker.py` — local tools.
- Static SEO assets: `backend/static/sitemap.xml`, `sitemap.ir.xml`, `robots.txt`, `robots.ir.txt`, `llms.txt`, `llms-full.txt`.
- SEO docs: `SEO_WORK/original seo geo AEO.md`, `docs/audit/*seo*`.

## Existing Telegram integration
- `backend/core/telegram_notifier.py` — polls scanner journal, sends signals to channel/subscribers; uses TELEGRAM_BOT_TOKEN/TELEGRAM_CHANNEL_ID/TELEGRAM_ENABLED.
- `backend/core/telegram_control_plane.py`, `telegram_bot_adapter.py`, routes present.
- Env template includes TELEGRAM_* vars.

## Railway (observed via CLI, read-only)
- `railway whoami`: authenticated as `a0939084131@gmail.com`
- `railway status`: Project resources show `IBO-TS` service (Online, https://api.ibo-ts.com), `cloudflared` (Online), `Postgres` (Online, postgres-volume).
- No separate SEO supervisor service observed.

## Live domain baseline (to be verified by crawler/tests later)
- Targets mandated: https://ibo-ts.com (EN/intl), https://ibo-ts.ir (FA/IR)
- Nginx maps both domains; sitemaps/robots exist in static.

## Gaps vs directive (initial)
- No independent SEO supervisor service/process.
- No durable crawl queue/scheduler/job state/history/diff engine.
- No real crawling of both domains, no URL inventory, no technical SEO audit engine.
- No GEO/AEO specialist workflow producing evidence-based findings.
- No GSC/GA4/Cloudflare analytics adapters with snapshots/watermarks.
- No separate SEO/GEO/AEO Telegram report streams with delivery queue.
- No SEO supervisor dashboard/health/operator controls.
- No deployment artifact for independent supervisor.
- No OpenCode-offline independence proof.
