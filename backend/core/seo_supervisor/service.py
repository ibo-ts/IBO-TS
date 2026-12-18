"""SEO Supervisor Service — Main entry point for independent Railway service."""

from __future__ import annotations
import asyncio
import logging
import os
import signal
import uuid
from datetime import datetime, timezone
from sqlalchemy import text

from fastapi import FastAPI
from fastapi.responses import JSONResponse

from core.vault.database import async_session, init_db
from core.seo_supervisor.models import DomainProfile
from core.seo_supervisor.scheduler import create_scheduler_service
from core.seo_supervisor.analytics import analytics_orchestrator
from core.seo_supervisor.telegram import telegram_reporter
from core.seo_supervisor.dashboard import router as dashboard_router
from core.config import settings

# Configure logging
logging.basicConfig(
    level=getattr(logging, os.getenv("LOG_LEVEL", "INFO")),
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ibo.seo_supervisor")


# FastAPI app for health checks and internal API
app = FastAPI(
    title="IBO-TS SEO/GEO/AEO Supervisor",
    version="1.0.0",
    docs_url="/docs" if os.getenv("APP_ENV") != "production" else None,
    redoc_url="/redoc" if os.getenv("APP_ENV") != "production" else None,
)

app.include_router(dashboard_router)


# Global service instances
scheduler_service = None
worker_id = str(uuid.uuid4())[:8]


@app.on_event("startup")
async def startup():
    """Initialize database, domain profiles, and start all background services."""
    global scheduler_service

    logger.info("=" * 60)
    logger.info("IBO-TS SEO/GEO/AEO Supervisor starting up")
    logger.info(f"Worker ID: {worker_id}")
    logger.info("=" * 60)

    # Initialize database (runs migrations)
    await init_db()

    # Ensure domain profiles exist
    await _ensure_domain_profiles()

    # Start Telegram reporter
    if getattr(settings, 'TELEGRAM_ENABLED', False) and getattr(settings, 'TELEGRAM_BOT_TOKEN', ''):
        await telegram_reporter.start()
        logger.info("Telegram reporter started")
    else:
        logger.warning("Telegram reporter disabled or not configured")

    # Start scheduler
    scheduler_service = await create_scheduler_service(worker_id)
    logger.info("Scheduler started")

    # Start analytics sync loop
    asyncio.create_task(_analytics_sync_loop())
    logger.info("Analytics sync loop started")

    # Start health check endpoint
    logger.info("SEO Supervisor startup complete")


@app.on_event("shutdown")
async def shutdown():
    """Graceful shutdown of all services."""
    logger.info("Shutting down SEO Supervisor...")

    if scheduler_service:
        await scheduler_service.stop()

    await telegram_reporter.stop()

    logger.info("SEO Supervisor shutdown complete")


async def _ensure_domain_profiles():
    """Create default domain profiles if they don't exist."""
    async with async_session() as db:
        from sqlalchemy import select

        # Check for existing profiles
        for domain_id, name, primary_domain, base_url, language in [
            ("com", "International / EN", "ibo-ts.com", "https://ibo-ts.com", "en"),
            ("ir", "Persian / FA", "ibo-ts.ir", "https://ibo-ts.ir", "fa"),
        ]:
            stmt = select(DomainProfile).where(DomainProfile.id == domain_id)
            result = await db.execute(stmt)
            existing = result.scalar_one_or_none()

            if not existing:
                domain = DomainProfile(
                    id=domain_id,
                    name=name,
                    primary_domain=primary_domain,
                    base_url=base_url,
                    language=language,
                    is_active=True,
                    crawl_interval_hours=4,
                    incremental_cron="0 */4 * * *",
                    daily_full_cron="0 3 * * *",
                    weekly_deep_cron="0 4 * * 0",
                )
                db.add(domain)
                logger.info(f"Created domain profile: {primary_domain}")

        await db.commit()


async def _analytics_sync_loop():
    """Periodic analytics synchronization."""
    while True:
        try:
            logger.info("Starting scheduled analytics sync...")
            results = await analytics_orchestrator.sync_all_domains(days_back=2)
            total_snapshots = sum(
                len(snapshots)
                for domain_results in results.values()
                for snapshots in domain_results.values()
            )
            logger.info(f"Analytics sync complete: {total_snapshots} snapshots stored")
        except Exception as e:
            logger.error(f"Analytics sync error: {e}", exc_info=True)

        # Sync every 6 hours
        await asyncio.sleep(6 * 60 * 60)


# Health check endpoints
@app.get("/health/live", include_in_schema=False)
async def liveness_check():
    """Liveness probe - process is alive."""
    return JSONResponse({"status": "alive", "worker_id": worker_id})


@app.get("/health/ready", include_in_schema=False)
async def readiness_check():
    """Readiness probe - service is ready to handle requests."""
    try:
        async with async_session() as db:
            await db.execute(text("SELECT 1"))

        # Check if scheduler is running
        scheduler_ok = scheduler_service is not None and scheduler_service._running

        return JSONResponse({
            "status": "ready" if scheduler_ok else "degraded",
            "worker_id": worker_id,
            "database": "connected",
            "scheduler": "running" if scheduler_ok else "stopped",
            "timestamp": datetime.now(timezone.utc).isoformat(),
        })
    except Exception as e:
        return JSONResponse(
            {"status": "not_ready", "error": str(e)},
            status_code=503
        )


@app.get("/status", include_in_schema=False)
async def detailed_status():
    """Detailed service status for dashboard."""
    async with async_session() as db:
        from sqlalchemy import select, func

        # Get domain profiles
        domains_stmt = select(DomainProfile).where(DomainProfile.is_active == True)
        domains_result = await db.execute(domains_stmt)
        domains = domains_result.scalars().all()

        # Get recent crawl runs
        runs_stmt = select(func.count(DomainProfile.id)).where(DomainProfile.is_active == True)
        domain_count = await db.scalar(runs_stmt)

        # Get scheduler state
        scheduler_stmt = select(func.count(DomainProfile.id)).where(DomainProfile.is_active == True)

    return {
        "service": "ibo-ts-seo-supervisor",
        "version": "1.0.0",
        "worker_id": worker_id,
        "domains_configured": domain_count or 0,
        "scheduler_running": scheduler_service is not None and scheduler_service._running,
        "telegram_configured": bool(getattr(settings, 'TELEGRAM_BOT_TOKEN', '')),
        "uptime_seconds": 0,  # TODO: track startup time
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


# Signal handlers for graceful shutdown
def _setup_signal_handlers():
    """Setup signal handlers for graceful shutdown."""
    def signal_handler(signum, frame):
        logger.info(f"Received signal {signum}, initiating shutdown...")
        asyncio.create_task(shutdown())

    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)


_setup_signal_handlers()


# Main entry point
if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("SEO_SUPERVISOR_PORT", "8080"))
    host = os.getenv("SEO_SUPERVISOR_HOST", "0.0.0.0")

    logger.info(f"Starting SEO Supervisor on {host}:{port}")
    uvicorn.run(app, host=host, port=port, reload=False)
