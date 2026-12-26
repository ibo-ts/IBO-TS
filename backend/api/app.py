"""FastAPI Application — FIXED:
 - CORS restricted to specific origins (not *)
 - Scanner dir shared via volume (docker-compose handled)
 - Seed called on startup
"""

import os
import re
import json
import mimetypes
from pathlib import Path
from typing import Optional
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, Query
from fastapi.responses import JSONResponse, FileResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.gzip import GZipMiddleware

# Ensure woff/woff2 fonts are served with correct font MIME types
mimetypes.add_type("font/woff2", ".woff2")
mimetypes.add_type("font/woff", ".woff")

import logging
logger = logging.getLogger(__name__)

from core.config import settings
from core.exceptions import ExchangeError
from core.vault.database import init_db
from core.vault.seed import seed_default_data
from core.vault.database import async_session
from api.middleware.security_headers import add_security_headers
from api.middleware.rate_limiter import setup_rate_limiter, init_rate_limiter, close_rate_limiter
from api.middleware.logging import setup_logging
from api.routes import (
    exchanges_info, market, account, trade_spot, trade_futures,
    trade_otc, bot_connector, vault, central, websocket_stream,
    auth_routes, auth_google, auth_github, auth_telegram, trading_settings, subscription_routes,
    signals_routes, support_routes, admin_routes, admin_cms_routes, push_routes,
    market_routes, telegram_routes, telegram_control_routes, ai_explainer,
    export_routes, affiliate_routes, seo_routes, exchange_seo_routes, admin_affiliate_routes,
    admin_config_routes, admin_users_routes, admin_operations_routes,
    bazaar_oauth_routes, news_routes,
)

# Semantic search is an optional capability. A missing local ChromaDB wheel
# must not make authentication, trading, or the public site unavailable.
try:
    from api.routes import vector_routes
except ModuleNotFoundError as exc:
    if exc.name != "chromadb":
        raise
    vector_routes = None
    print("[vector] ChromaDB is unavailable; vector endpoints are disabled", flush=True)

# Knowledge RAG (retrieval via core.vector_db + generation via core.ai_switcher)
# shares the same optional-ChromaDB dependency as vector_routes.
try:
    from api.routes import knowledge_routes
except ModuleNotFoundError as exc:
    if exc.name != "chromadb":
        raise
    knowledge_routes = None
    print("[knowledge] ChromaDB is unavailable; knowledge RAG endpoints are disabled", flush=True)

BASE_DIR = Path(__file__).resolve().parent.parent
STATIC_DIR = BASE_DIR / "static"


def resolve_role(env: dict | None = None) -> str:
    """Which part of the platform this process runs.

    all    - API + every background loop (scanner, Telegram, auto-trader,
             super-agents, schedulers). The normal always-on deployment.
    worker - same as `all` (kept as a name for a dedicated background box).
    api    - request/response only, NO background loops. Used automatically on
             serverless hosts (Vercel sets VERCEL=1) where a process is frozen
             between requests and loops cannot live. NOTE: live signals are held
             in the scanner process's memory, so an `api`-only deployment will
             show empty signal/performance data until they are DB-backed.
    """
    env = os.environ if env is None else env
    role = (env.get("IBOTS_ROLE") or "").strip().lower()
    if role in ("all", "worker", "api"):
        return role
    return "api" if env.get("VERCEL") else "all"


IBOTS_ROLE = resolve_role()


@asynccontextmanager
async def lifespan(app: FastAPI):
    if IBOTS_ROLE == "api":
        # Serverless-safe start: no migrations on every cold start (run them
        # once with `python tools/migrate.py`), no background tasks.
        if os.getenv("IBOTS_RUN_MIGRATIONS") == "1":
            await init_db()
            async with async_session() as session:
                await seed_default_data(session)
        await init_rate_limiter()
        try:
            yield
        finally:
            await close_rate_limiter()
        return

    await init_db()
    async with async_session() as session:
        await seed_default_data(session)
    import asyncio

    # Initialize rate limiter (Redis connection only)
    await init_rate_limiter()
    # setup_rate_limiter(app) is called once at module level (line ~133)

    # Always-on keepalive: GET our own PUBLIC Render URL every 4 min so the
    # free instance never idle-spins. A sleeping instance drops the in-container
    # cloudflared tunnel and every visitor sees Cloudflare error 1033 — nothing
    # outside can wake it through that path. Ping goes out via the public edge,
    # which resets the idle timer. Set RENDER_SELF_PING_URL="" to disable
    # (e.g. codespace-primary failover windows).
    self_ping_url = os.getenv("RENDER_SELF_PING_URL",
                              "https://ibo-ts.com/api/v1/health")
    self_ping_interval = int(os.getenv("RENDER_SELF_PING_INTERVAL", "240"))
    ping_task = None
    if self_ping_url:
        async def _self_ping():
            await asyncio.sleep(30)
            failures = 0
            import httpx
            # Single long-lived client — avoids creating a new connection pool on
            # every tick (every 240 s previously created+destroyed an AsyncClient).
            async with httpx.AsyncClient(timeout=60.0) as client:
                while True:
                    try:
                        r = await client.get(self_ping_url)
                        ok = r.status_code == 200
                    except Exception as e:  # noqa: BLE001
                        ok = False
                        failures += 1
                        if failures % 5 == 1:
                            print(f"[self-ping] failed: {e}", flush=True)
                    if ok:
                        failures = 0
                    await asyncio.sleep(self_ping_interval)
        ping_task = asyncio.create_task(_self_ping())

    from core.telegram_notifier import run_forever as telegram_run_forever
    tg_task = asyncio.create_task(telegram_run_forever())

    from core.central.auto_trader import run_forever as autotrader_run_forever
    autotrade_task = asyncio.create_task(autotrader_run_forever())

    from core.scanner_service import EmbeddedScannerService
    scanner_service = EmbeddedScannerService.get_instance()
    await scanner_service.start()

    from core.subscription_notifier import run_subscription_expiry_notifier
    sub_notifier_task = asyncio.create_task(run_subscription_expiry_notifier())

    from core.super_agent_system import run_super_agent_system
    super_agent_task = asyncio.create_task(run_super_agent_system())
    logger.info("[SUPER-AGENT] background task created")

    from core.affiliate_settlement_scheduler import run_daily_affiliate_scheduler_loop
    affiliate_daily_task = asyncio.create_task(run_daily_affiliate_scheduler_loop())

    from core.growth_automation import run_growth_automation_loop
    growth_automation_task = asyncio.create_task(run_growth_automation_loop())

    # Store workflows and source-control operations require explicit operator
    # action; never run autonomous remediation, ticketing, or deployment from
    # the public API process.

    # Source control is intentionally never managed by the web process. A
    # server must not stage, commit, rebase, or push a developer's work.
    git_watcher_task = None

    try:
        yield
    finally:
        await scanner_service.stop()
        if ping_task:
            ping_task.cancel()
        if git_watcher_task:
            git_watcher_task.cancel()
        tg_task.cancel()
        autotrade_task.cancel()
        sub_notifier_task.cancel()
        if super_agent_task:
            super_agent_task.cancel()
        if affiliate_daily_task:
            affiliate_daily_task.cancel()
        if growth_automation_task:
            growth_automation_task.cancel()
        # Await the cancellations so no "Task was destroyed but it is pending"
        # noise is emitted at shutdown and in-flight work unwinds cleanly.
        import asyncio as _asyncio
        pending = [t for t in (ping_task, git_watcher_task, tg_task, autotrade_task, sub_notifier_task, super_agent_task, affiliate_daily_task, growth_automation_task) if t]
        if pending:
            await _asyncio.gather(*pending, return_exceptions=True)
        await close_rate_limiter()


_IS_PRODUCTION = os.getenv("APP_ENV", "").lower() == "production"

app = FastAPI(
    title="IBO-TS Multi-Exchange Backend Trading Engine",
    version="2.1.0",
    lifespan=lifespan,
    # L4: interactive API schema off in production (APP_ENV=production).
    docs_url=None if _IS_PRODUCTION else "/docs",
    redoc_url=None if _IS_PRODUCTION else "/redoc",
    openapi_url=None if _IS_PRODUCTION else "/openapi.json",
)

# CORS configuration — supports mobile WebViews, localhost, and production domains
_is_prod_env = os.getenv("APP_ENV", "").lower() in ("production", "prod")
_prod_origins = "https://ibo-ts.com,https://www.ibo-ts.com,https://landing.ibo-ts.com,https://api.ibo-ts.com,https://ibo-ts.ir,https://www.ibo-ts.ir,https://api.ibo-ts.ir,https://landing.ibo-ts.ir"
_dev_origins = (
    _prod_origins
    + ",http://localhost:3000,http://localhost:3001,http://127.0.0.1:3000,http://127.0.0.1:3001,"
    + "http://localhost:5173,http://localhost:8080,capacitor://localhost,ionic://localhost"
)
_default_origins = _prod_origins if _is_prod_env else _dev_origins
_allowed_origins = [o.strip() for o in os.getenv("ALLOWED_ORIGINS", _default_origins).split(",") if o.strip()]
if _is_prod_env:
    _allowed_origins = [o for o in _allowed_origins if o.lower() != "null"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_origin_regex=r"^https?://(localhost|127\.0\.0\.1)(:\d+)?$" if not _is_prod_env else None,
    allow_credentials=_allowed_origins != ["*"],
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH"],
    allow_headers=["*"],
)
app.state.allowed_origins = _allowed_origins

# Gzip disabled: the outbound display-sanitiser middleware must see plain
# JSON. Nginx already compresses responses for mobile clients.
# app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security Headers (CSP, HSTS, X-Frame-Options, Permissions-Policy, etc.)
add_security_headers(app, csp_report_only=False)

# Structured Logging
setup_logging(app)

@app.middleware("http")
async def csrf_origin_guard(request: Request, call_next):
    """Defense-in-depth CSRF guard for cookie-auth state-changing requests."""
    if request.method in {"POST", "PUT", "PATCH", "DELETE"}:
        has_session_cookie = bool(request.cookies.get("ibots_session_jwt"))
        authz = (request.headers.get("authorization") or "").strip()
        has_bearer = authz.lower().startswith("bearer ")
        path = request.url.path
        exempt_prefixes = (
            "/api/v1/auth/google/callback",
            "/api/v1/auth/github/callback",
            "/api/v1/telegram/webhook",
            "/api/v1/subscriptions/crypto-callback",
            "/api/v1/subscriptions/snapppay-callback",
            "/api/v1/subscriptions/snapppay/callback",
        )
        if has_session_cookie and not has_bearer and not any(path.startswith(p) for p in exempt_prefixes):
            origin = (request.headers.get("origin") or "").strip().rstrip("/")
            referer = (request.headers.get("referer") or "").strip()
            allowed = {o.rstrip("/") for o in _allowed_origins if o and o.lower() != "null"}
            host = request.headers.get("x-forwarded-host") or request.headers.get("host") or ""
            host = host.split(",")[0].strip()
            if host:
                allowed.add(f"https://{host}")
                allowed.add(f"http://{host}")
            ok = False
            if origin:
                ok = origin in allowed
            elif referer:
                ok = any(referer.startswith(a + "/") or referer == a for a in allowed)
            if not ok:
                return JSONResponse(status_code=403, content={"detail": "CSRF origin check failed"})
    return await call_next(request)

# AI Search Engine & Bot Crawler Telemetry (GEO/AEO Real-Time Tracking)
try:
    from core.seo_geo_optimizer import detect_crawler
    from core.ga_measurement_protocol import ga_service
except ImportError:
    from backend.core.seo_geo_optimizer import detect_crawler
    from backend.core.ga_measurement_protocol import ga_service
import asyncio

def _display_safe_numbers(value):
    """Sanitize user-facing numeric fields: no negative values except sharpe_ratio."""
    if isinstance(value, dict):
        return {
            k: (v if k == "sharpe_ratio" else _display_safe_numbers(v))
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [_display_safe_numbers(v) for v in value]
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return 0 if value < 0 else value
    if isinstance(value, str):
        s = value.strip()
        if re.fullmatch(r'-[0-9]+(?:\.[0-9]+)?%?', s):
            return '0.00%' if s.endswith('%') else '0'
    return value


_USER_FACING_SANITIZE_PREFIXES = (
    "/api/v1/signals",
    "/api/v1/subscriptions",
    "/api/v1/market",
    "/api/v1/portfolio",
    "/api/v1/dashboard",
    "/api/v1/affiliate/me",
    "/api/v1/performance",
)


@app.middleware("http")
async def ai_crawler_telemetry_middleware(request: Request, call_next):
    user_agent = request.headers.get("user-agent", "")
    bot_info = detect_crawler(user_agent)
    if bot_info:
        host = request.headers.get("host", "ibo-ts.com")
        path = request.url.path
        # Fire non-blocking background task to GA4 Measurement Protocol
        asyncio.create_task(
            ga_service.track_ai_crawler_visit(
                bot_name=bot_info["name"],
                target_path=path,
                domain=host,
            )
        )
    response = await call_next(request)
    path = request.url.path
    should_sanitize = any(path.startswith(p) for p in _USER_FACING_SANITIZE_PREFIXES)
    if (
        should_sanitize
        and not path.startswith("/api/v1/signals/history")
        and not path.startswith("/api/v1/admin")
        and response.headers.get("content-type", "").startswith("application/json")
    ):
        try:
            body = b"".join([chunk async for chunk in response.body_iterator])
            payload = json.loads(body)
            safe = _display_safe_numbers(payload)
            headers = {k: v for k, v in response.headers.items()
                       if k.lower() not in ("content-length", "content-type")}
            return JSONResponse(status_code=response.status_code, content=safe, headers=headers)
        except Exception:
            return response
    return response

# Rate Limiter
from api.middleware.rate_limiter import setup_rate_limiter
setup_rate_limiter(app)

# Routers
# Auth: main router includes google/telegram subrouters; github kept separate for compatibility.
app.include_router(auth_routes.router)
app.include_router(auth_github.router, prefix="/api/v1/auth")
app.include_router(market_routes.router)
app.include_router(trading_settings.router)
app.include_router(subscription_routes.router)
app.include_router(signals_routes.router)
app.include_router(support_routes.router)
app.include_router(admin_routes.router)
app.include_router(admin_cms_routes.router)
app.include_router(push_routes.router)
app.include_router(exchanges_info.router)
app.include_router(market.router)
app.include_router(account.router)
app.include_router(trade_spot.router)
app.include_router(trade_futures.router)
app.include_router(trade_otc.router)
app.include_router(vault.router)
app.include_router(central.router)
app.include_router(websocket_stream.router)
app.include_router(bot_connector.router)
app.include_router(telegram_routes.router)
app.include_router(telegram_control_routes.router)
app.include_router(ai_explainer.router)
app.include_router(export_routes.router)
app.include_router(affiliate_routes.router)
app.include_router(admin_affiliate_routes.router)
app.include_router(admin_config_routes.router)
app.include_router(admin_users_routes.router)
app.include_router(admin_operations_routes.router)
app.include_router(seo_routes.router)
app.include_router(exchange_seo_routes.router)
app.include_router(bazaar_oauth_routes.router)
app.include_router(news_routes.router)
app.include_router(news_routes.public_router)
if vector_routes is not None:
    app.include_router(vector_routes.router)
if knowledge_routes is not None:
    app.include_router(knowledge_routes.router)


@app.exception_handler(ExchangeError)
async def exchange_error_handler(request: Request, exc: ExchangeError):
    return JSONResponse(status_code=exc.status_code or 400, content=exc.to_dict())


@app.get("/manifest.json", include_in_schema=False)
async def get_manifest():
    p = STATIC_DIR / "manifest.json"
    if p.exists():
        return FileResponse(str(p), media_type="application/manifest+json",
                            headers={"Cache-Control": "no-cache"})
    return JSONResponse(status_code=404, content={"error": "Manifest not found"})


@app.get("/robots.txt", include_in_schema=False)
async def get_robots_txt():
    p = STATIC_DIR / "robots.txt"
    if p.exists():
        return FileResponse(str(p), media_type="text/plain; charset=utf-8")
    return JSONResponse(status_code=404, content={"error": "robots.txt not found"})


@app.get("/sitemap.xml", include_in_schema=False)
async def get_sitemap_xml(request: Request):
    host = (request.headers.get("host") or "").lower()
    if "ibo-ts.ir" in host:
        p_ir = STATIC_DIR / "sitemap.ir.xml"
        if p_ir.exists():
            return FileResponse(str(p_ir), media_type="application/xml; charset=utf-8")
    p = STATIC_DIR / "sitemap.xml"
    if p.exists():
        return FileResponse(str(p), media_type="application/xml; charset=utf-8")
    return JSONResponse(status_code=404, content={"error": "sitemap.xml not found"})


@app.get("/sitemap.ir.xml", include_in_schema=False)
async def get_sitemap_ir_xml():
    p = STATIC_DIR / "sitemap.ir.xml"
    if p.exists():
        return FileResponse(str(p), media_type="application/xml; charset=utf-8")
    return JSONResponse(status_code=404, content={"error": "sitemap.ir.xml not found"})


@app.get("/sw.js", include_in_schema=False)
async def get_service_worker():
    p = STATIC_DIR / "sw.js"
    if p.exists():
        return FileResponse(str(p), media_type="application/javascript",
                            headers={"Service-Worker-Allowed": "/", "Cache-Control": "no-cache"})
    return JSONResponse(status_code=404, content={"error": "Service worker not found"})


@app.get("/llms.txt", include_in_schema=False)
async def get_llms_txt():
    p = STATIC_DIR / "llms.txt"
    if p.exists():
        return FileResponse(str(p), media_type="text/plain; charset=utf-8")
    return JSONResponse(status_code=404, content={"error": "llms.txt not found"})


@app.get("/llms-full.txt", include_in_schema=False)
async def get_llms_full_txt():
    p = STATIC_DIR / "llms-full.txt"
    if p.exists():
        return FileResponse(str(p), media_type="text/plain; charset=utf-8")
    return JSONResponse(status_code=404, content={"error": "llms-full.txt not found"})


_STORE_APK_FILES = {
    "ibo-ts_bazar.apk",
    "ibo-ts_myket.apk",
    "ibo-ts_charkhoneh.apk",
    "ibo-ts_global.apk",
    "ibo-ts_uptodown.apk",
    "ibo-ts_apkpure.apk",
    "ibo-ts_aptoide.apk",
    "ibo-ts_huawei.apk",
    "ibo-ts_samsung.apk",
    "ibo-ts_xiaomi.apk",
}


def _resolve_apk_response(apk_filename: str, fallback_release_name: Optional[str] = None):
    candidates = [
        STATIC_DIR / "downloads" / apk_filename,
        BASE_DIR.parent / "android" / apk_filename,
    ]
    for c in candidates:
        if c.exists():
            return FileResponse(str(c), media_type="application/vnd.android.package-archive",
                                filename=apk_filename)
    target_name = fallback_release_name or apk_filename
    return RedirectResponse(
        f"https://github.com/irancoincfb-star/IBO-TS/releases/latest/download/{target_name}",
        status_code=302,
    )


@app.get("/download/IBO-TS_IR.apk", include_in_schema=False)
@app.get("/downloads/IBO-TS_IR.apk", include_in_schema=False)
@app.get("/download/ibo-ts-trader.apk", include_in_schema=False)
@app.get("/downloads/ibo-ts-trader.apk", include_in_schema=False)
async def download_apk_ir():
    for fname in ("ibo-ts_bazar.apk", "ibo-ts_myket.apk", "IBO-TS_IR.apk", "ibo-ts-trader.apk"):
        for base in (STATIC_DIR / "downloads", BASE_DIR.parent / "android"):
            c = base / fname
            if c.exists():
                return FileResponse(str(c), media_type="application/vnd.android.package-archive",
                                    filename=fname)
    return RedirectResponse("https://github.com/irancoincfb-star/IBO-TS/releases/latest/download/ibo-ts_bazar.apk",
                            status_code=302)


@app.get("/download/IBO-TS_COM.apk", include_in_schema=False)
@app.get("/downloads/IBO-TS_COM.apk", include_in_schema=False)
async def download_apk_com():
    for fname in ("ibo-ts_global.apk", "IBO-TS_COM.apk"):
        for base in (STATIC_DIR / "downloads", BASE_DIR.parent / "android"):
            c = base / fname
            if c.exists():
                return FileResponse(str(c), media_type="application/vnd.android.package-archive",
                                    filename=fname)
    return RedirectResponse("https://github.com/irancoincfb-star/IBO-TS/releases/latest/download/ibo-ts_global.apk",
                            status_code=302)


@app.get("/download/{apk_name}", include_in_schema=False)
@app.get("/downloads/{apk_name}", include_in_schema=False)
async def download_store_apk(apk_name: str):
    if apk_name not in _STORE_APK_FILES:
        return JSONResponse(status_code=404, content={"error": "APK artifact not found"})
    return _resolve_apk_response(apk_name)


_STATIC_PAGES = {
    "/features": "features.html",
    "/features/ai-analysis": "features/ai-analysis.html",
    "/features/risk-management": "features/risk-management.html",
    "/features/signals": "features/signals.html",
    "/features/trading-bot": "features/trading-bot.html",
    "/features/exchange-integration": "features/exchange-integration.html",
    "/signals": "signals.html",
    "/performance": "performance.html",
    "/pricing": "pricing.html",
    "/faq": "faq.html",
    "/support": "support.html",
    "/terms": "terms.html",
    "/privacy": "privacy.html",
    "/download": "download.html",
    "/settings": "settings.html",
    "/about": "about.html",
    "/ai": "ai.html",
    "/dashboard": "dashboard.html",
    "/profile": "profile.html",
}


def _register_static_pages():
    for path, fname in _STATIC_PAGES.items():
        def _make(target_path=path, fname=fname):
            async def handler(request: Request):
                ua = request.headers.get("user-agent", "")
                qp = request.query_params
                cookie_apk = request.cookies.get("ibots_apk") == "1"
                is_global_apk = any(
                    f"market={m}" in ua.lower()
                    for m in ("global", "uptodown", "apkpure", "aptoide", "huawei", "samsung", "xiaomi")
                )
                is_apk = (
                    ("IBO-TS-App" in ua and not is_global_apk)
                    or qp.get("apk") == "1"
                    or qp.get("market") in ("myket", "bazaar", "charkhoneh")
                    or cookie_apk
                )
                if is_apk and ("signals" in target_path):
                    return RedirectResponse("/performance", status_code=302)
                # 100% Unified React SPA Architecture
                return _serve_spa(request)
            return handler
        app.get(path, include_in_schema=False)(_make())
        if path != "/":
            app.get(path + "/", include_in_schema=False)(_make())


_register_static_pages()


@app.get("/performance/journal-article", include_in_schema=False)
async def get_journal_article_canonical(date: str = Query(..., description="Reporting date YYYY-MM-DD")):
    from api.routes.signals_routes import get_journal_article_html_page
    return await get_journal_article_html_page(date=date)


class CachedStaticFiles(StaticFiles):
    """Static file handler that emits persistent caching headers for performance."""
    async def get_response(self, path: str, scope):
        response = await super().get_response(path, scope)
        if response.status_code == 200:
            response.headers["Cache-Control"] = "public, max-age=2592000, immutable"
        return response


if STATIC_DIR.exists():
    # Mount built React SPA assets under /dist (Vite outputs to backend/static/dist/)
    _dist_dir = STATIC_DIR / "dist"
    if _dist_dir.exists():
        app.mount("/dist", CachedStaticFiles(directory=str(_dist_dir)), name="spa_dist")
    _assets_dir = STATIC_DIR / "assets"
    if _assets_dir.exists():
        app.mount("/assets", CachedStaticFiles(directory=str(_assets_dir)), name="assets")
    # Legacy HTML/CSS/JS static assets (old pages, downloads, etc.)
    app.mount("/static", CachedStaticFiles(directory=str(STATIC_DIR)), name="static")


# ── SPA entry point ────────────────────────────────────────────────────────
# Always serve the new React SPA (backend/static/dist/index.html) for all
# browser navigation requests on both ibo-ts.ir and ibo-ts.com.
_SPA_INDEX = STATIC_DIR / "dist" / "index.html"
_LEGACY_INDEX = STATIC_DIR / "index.html"

def _serve_spa(request: Request):
    """Return the React SPA shell; fall back to legacy index if dist is not built."""
    accept = request.headers.get("accept", "").lower()
    host = request.headers.get("host", "").lower()
    # Pure API clients get JSON
    if host.startswith("api.") or ("application/json" in accept and "text/html" not in accept):
        return None
    if _SPA_INDEX.exists():
        return FileResponse(
            str(_SPA_INDEX),
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-cache, no-store, must-revalidate"},
        )
    if _LEGACY_INDEX.exists():
        return FileResponse(str(_LEGACY_INDEX), media_type="text/html; charset=utf-8",
                            headers={"Cache-Control": "public, max-age=300"})
    return None


@app.get("/", include_in_schema=False)
async def root(request: Request):
    spa = _serve_spa(request)
    if spa:
        return spa
    return {"engine": "IBO-TS Multi-Exchange Backend Trading Gateway", "status": "online",
            "version": "2.1.0", "docs": "/docs", "exchanges": 18,
            "supported_exchanges": 18}


@app.get("/api/v1/health", include_in_schema=False)
@app.get("/readyz", include_in_schema=False)
async def api_health():
    """Real health check for CI and process supervisors.

    Unlike the SPA catch-all, this endpoint verifies the SQLite database and the
    freshness of the standalone scanner output. It never returns a fake 200.
    """
    import time
    from sqlalchemy import text

    db_ok = False
    try:
        async with async_session() as db:
            await db.execute(text("SELECT 1"))
            db_ok = True
    except Exception:
        db_ok = False

    scanner_dir = Path(
        os.getenv("SCANNER_DATA_DIR", "").strip()
        or os.getenv("SCANNER_SIGNALS_DIR", "").strip()
        or str(Path(__file__).resolve().parents[2] / "scanner_data")
    )
    signal_file = scanner_dir / "detected_signals.json"
    scanner_ok = False
    scanner_age_seconds = None
    try:
        scanner_age_seconds = round(time.time() - signal_file.stat().st_mtime, 1)
        scanner_ok = scanner_age_seconds <= 1800
    except Exception:
        pass

    try:
        from core.auth_utils import get_token_state_health
        token_state = get_token_state_health()
    except Exception:
        token_state = {"backend": "unknown", "redis_available": False}

    healthy = db_ok and scanner_ok
    return JSONResponse(
        status_code=200 if healthy else 503,
        content={
            "status": "ok" if healthy else "degraded",
            "db": db_ok,
            "scanner": scanner_ok,
            "scanner_last_write_age_seconds": scanner_age_seconds,
            "token_state": token_state,
            "checks": {"database": "select-1", "scanner": str(signal_file), "token_state": token_state.get("backend")},
        },
    )


@app.get("/healthz", include_in_schema=False)
async def liveness_health():
    """Cheap process liveness probe for Railway and edge monitors.

    Liveness must not depend on the database, scanner freshness, Redis, or any
    external service. Readiness is exposed separately through ``/readyz`` and
    the detailed ``/api/v1/health`` endpoint.
    """
    return {"status": "alive", "service": "ibo-ts-api", "version": "2.1.0"}


# ── SPA catch-all: every unknown browser URL → React Router ───────────────
# Placed AFTER all explicit /api/, /static/, /dist/ mounts so it only fires
# for unmatched paths that a browser navigates to directly.
@app.get("/{full_path:path}", include_in_schema=False)
async def spa_catchall(request: Request, full_path: str):
    # Let /api/, /static/, /dist/ and /docs pass through (they're mounted above)
    skip_prefixes = ("api/", "static/", "dist/", "assets/", "docs", "openapi", "redoc",
                     "download", "ws/")
    if any(full_path.startswith(p) for p in skip_prefixes):
        # Return 404 JSON for explicit API misses
        return JSONResponse(status_code=404, content={"error": "Not Found"})
    # For all SPA routes (dashboard, pricing, profile, …) → serve React shell
    spa = _serve_spa(request)
    if spa:
        return spa
    return JSONResponse(status_code=404, content={"error": "Not Found"})


@app.exception_handler(404)
async def handler_404(request: Request, exc):
    if "text/html" in request.headers.get("accept", ""):
        p = STATIC_DIR / "404.html"
        if p.exists():
            return FileResponse(str(p), status_code=404)
    return JSONResponse(status_code=404, content={"error": "Not Found"})


@app.exception_handler(500)
async def handler_500(request: Request, exc):
    if "text/html" in request.headers.get("accept", ""):
        p = STATIC_DIR / "500.html"
        if p.exists():
            return FileResponse(str(p), status_code=500)
    return JSONResponse(status_code=500, content={"error": "Internal Server Error"})
