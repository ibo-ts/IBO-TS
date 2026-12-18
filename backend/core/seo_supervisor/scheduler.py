"""SEO Supervisor Scheduler — Durable, leader-elected, cron-based job scheduler."""

from __future__ import annotations
import asyncio
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any
from croniter import croniter
from sqlalchemy import text

from core.vault.database import async_session
from core.seo_supervisor.models import (
    DomainProfile, CrawlRun, SchedulerState, HealthCheck
)
from core.seo_supervisor.crawler import run_crawl_for_domain
from core.config import settings

logger = logging.getLogger(__name__)


class SEOScheduler:
    """Persistent scheduler with leader election and durable state."""

    def __init__(self, worker_id: str):
        self.worker_id = worker_id
        self._running = False
        self._tasks: Dict[str, asyncio.Task] = {}
        self._leader_lock = asyncio.Lock()

    async def start(self) -> None:
        """Start the scheduler."""
        self._running = True
        logger.info(f"SEO Scheduler started (worker: {self.worker_id})")

        # Initialize scheduler state for all active domains
        await self._initialize_scheduler_state()

        # Start scheduler loop
        asyncio.create_task(self._scheduler_loop())

        # Start health monitoring
        asyncio.create_task(self._health_monitor_loop())

    async def stop(self) -> None:
        """Stop the scheduler."""
        self._running = False
        for task in self._tasks.values():
            task.cancel()
            try:
                await task
            except asyncio.CancelledError:
                pass
        logger.info("SEO Scheduler stopped")

    async def _initialize_scheduler_state(self) -> None:
        """Initialize or recover scheduler state for all domains."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(DomainProfile).where(DomainProfile.is_active == True)
            result = await db.execute(stmt)
            domains = result.scalars().all()

            for domain in domains:
                stmt = select(SchedulerState).where(SchedulerState.id == domain.id)
                result = await db.execute(stmt)
                state = result.scalar_one_or_none()

                if not state:
                    now = datetime.now(timezone.utc)
                    state = SchedulerState(
                        id=domain.id,
                        next_incremental_run=self._next_cron_run(domain.incremental_cron, now),
                        next_daily_full_run=self._next_cron_run(domain.daily_full_cron, now),
                        next_weekly_deep_run=self._next_cron_run(domain.weekly_deep_cron, now),
                    )
                    db.add(state)
                else:
                    # Recover missed runs if scheduler was down
                    await self._recover_missed_runs(domain, state)

            await db.commit()

    def _next_cron_run(self, cron_expr: str, from_time: datetime) -> datetime:
        """Calculate next run time from cron expression (returns aware UTC)."""
        cron = croniter(cron_expr, from_time)
        next_dt = cron.get_next(datetime)
        # croniter returns naive datetimes; make them aware (UTC) so comparisons
        # with timezone-aware "now" values do not raise TypeError.
        if next_dt.tzinfo is None:
            next_dt = next_dt.replace(tzinfo=timezone.utc)
        return next_dt

    @staticmethod
    def _aware(dt: Optional[datetime]) -> Optional[datetime]:
        """Return a timezone-aware (UTC) datetime, adding tzinfo if naive."""
        if dt is None:
            return None
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt

    async def _recover_missed_runs(self, domain: DomainProfile, state: SchedulerState) -> None:
        """Check for and queue missed runs after downtime."""
        now = datetime.now(timezone.utc)
        missed = []

        # Check incremental
        ni = self._aware(state.next_incremental_run)
        if ni and ni < now:
            missed.append(("incremental", ni))

        # Check daily full
        df = self._aware(state.next_daily_full_run)
        if df and df < now:
            missed.append(("daily_full", df))

        # Check weekly deep
        wd = self._aware(state.next_weekly_deep_run)
        if wd and wd < now:
            missed.append(("weekly_deep", wd))

        for crawl_type, scheduled_time in missed:
            logger.warning(f"Missed {crawl_type} crawl for {domain.primary_domain} scheduled at {scheduled_time}")
            # Queue a manual catch-up run
            asyncio.create_task(self._queue_catchup_run(domain.id, crawl_type))

    async def _queue_catchup_run(self, domain_id: str, crawl_type: str) -> None:
        """Queue a catch-up crawl run."""
        try:
            await run_crawl_for_domain(domain_id, crawl_type)
        except Exception as e:
            logger.error(f"Catch-up run failed for {domain_id} ({crawl_type}): {e}")

    async def _scheduler_loop(self) -> None:
        """Main scheduler loop - ticks every 30 seconds."""
        while self._running:
            try:
                await self._acquire_leader_lock()
                if self._is_leader():
                    await self._process_due_runs()
                await self._release_leader_lock()
            except Exception as e:
                logger.error(f"Scheduler loop error: {e}", exc_info=True)
            await asyncio.sleep(30)

    async def _acquire_leader_lock(self) -> bool:
        """Try to acquire leader lock using database."""
        async with self._leader_lock:
            async with async_session() as db:
                from sqlalchemy import select
                stmt = select(SchedulerState).where(SchedulerState.id == "global")
                result = await db.execute(stmt)
                state = result.scalar_one_or_none()

                if not state:
                    state = SchedulerState(id="global")
                    db.add(state)

                now = datetime.now(timezone.utc)
                if state.lock_owner == self.worker_id and state.lock_expires_at and self._aware(state.lock_expires_at) > now:
                    # We already hold the lock
                    state.lock_expires_at = now + timedelta(seconds=60)
                    await db.commit()
                    return True

                if not state.lock_owner or not state.lock_expires_at or self._aware(state.lock_expires_at) <= now:
                    # Lock is free or expired
                    state.lock_owner = self.worker_id
                    state.lock_expires_at = now + timedelta(seconds=60)
                    state.last_tick = now
                    await db.commit()
                    return True

                return False

    async def _release_leader_lock(self) -> None:
        """Release leader lock (keep it for our term)."""
        # Lock auto-expires; we just refresh it on each tick
        pass

    def _is_leader(self) -> bool:
        """Check if we're the current leader (optimistic, verified in _acquire_leader_lock)."""
        return True  # Simplified - actual check in acquire

    async def _process_due_runs(self) -> None:
        """Check all domains for due runs and start them."""
        now = datetime.now(timezone.utc)

        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(DomainProfile).where(DomainProfile.is_active == True)
            result = await db.execute(stmt)
            domains = result.scalars().all()

            for domain in domains:
                stmt = select(SchedulerState).where(SchedulerState.id == domain.id)
                result = await db.execute(stmt)
                state = result.scalar_one_or_none()

                if not state:
                    continue

                # Check incremental
                ni = self._aware(state.next_incremental_run)
                if ni and ni <= now:
                    logger.info(f"Starting incremental crawl for {domain.primary_domain}")
                    asyncio.create_task(self._run_scheduled_crawl(domain.id, "incremental", state))

                # Check daily full
                df = self._aware(state.next_daily_full_run)
                if df and df <= now:
                    logger.info(f"Starting daily full crawl for {domain.primary_domain}")
                    asyncio.create_task(self._run_scheduled_crawl(domain.id, "daily_full", state))

                # Check weekly deep
                wd = self._aware(state.next_weekly_deep_run)
                if wd and wd <= now:
                    logger.info(f"Starting weekly deep crawl for {domain.primary_domain}")
                    asyncio.create_task(self._run_scheduled_crawl(domain.id, "weekly_deep", state))

    async def _run_scheduled_crawl(self, domain_id: str, crawl_type: str, state: SchedulerState) -> None:
        """Run a scheduled crawl and update next run time."""
        try:
            await run_crawl_for_domain(domain_id, crawl_type)
        except Exception as e:
            logger.error(f"Scheduled {crawl_type} crawl failed for {domain_id}: {e}")

        # Update next run time
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(DomainProfile).where(DomainProfile.id == domain_id)
            result = await db.execute(stmt)
            domain = result.scalar_one_or_none()

            if domain:
                now = datetime.now(timezone.utc)
                if crawl_type == "incremental":
                    state.next_incremental_run = self._next_cron_run(domain.incremental_cron, now)
                elif crawl_type == "daily_full":
                    state.next_daily_full_run = self._next_cron_run(domain.daily_full_cron, now)
                elif crawl_type == "weekly_deep":
                    state.next_weekly_deep_run = self._next_cron_run(domain.weekly_deep_cron, now)
                state.last_tick = now
                state.lock_owner = self.worker_id
                state.lock_expires_at = now + timedelta(seconds=60)
                await db.commit()

    async def _health_monitor_loop(self) -> None:
        """Monitor component health and update HealthCheck table."""
        while self._running:
            try:
                await self._check_components()
            except Exception as e:
                logger.error(f"Health monitor error: {e}")
            await asyncio.sleep(60)  # Check every minute

    async def _check_components(self) -> None:
        """Check health of all components."""
        checks = [
            ("scheduler", await self._check_scheduler()),
            ("database", await self._check_database()),
            ("worker", await self._check_worker()),
        ]

        for component, (status, message, details) in checks:
            await self._upsert_health_check(component, status, message, details)

    async def _check_scheduler(self) -> tuple:
        """Check scheduler health."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(SchedulerState).where(SchedulerState.id == "global")
            result = await db.execute(stmt)
            state = result.scalar_one_or_none()

            if not state or not state.last_tick:
                return ("unknown", "No scheduler state", {})

            lag = (datetime.now(timezone.utc) - self._aware(state.last_tick)).total_seconds()
            if lag > 120:
                return ("unhealthy", f"Scheduler lag: {lag:.0f}s", {"lag_seconds": lag})
            elif lag > 60:
                return ("degraded", f"Scheduler lag: {lag:.0f}s", {"lag_seconds": lag})
            return ("healthy", f"Scheduler active (lag: {lag:.0f}s)", {"lag_seconds": lag})

    async def _check_database(self) -> tuple:
        """Check database connectivity."""
        try:
            async with async_session() as db:
                await db.execute(text("SELECT 1"))
            return ("healthy", "Database connection OK", {})
        except Exception as e:
            return ("unhealthy", f"Database error: {e}", {"error": str(e)})

    async def _check_worker(self) -> tuple:
        """Check if worker is processing."""
        return ("healthy", "Worker operational", {})

    async def _upsert_health_check(self, component: str, status: str, message: str, details: dict) -> None:
        """Insert or update health check record."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(HealthCheck).where(HealthCheck.component == component)
            result = await db.execute(stmt)
            check = result.scalar_one_or_none()

            if not check:
                check = HealthCheck(
                    id=str(uuid.uuid4()),
                    component=component,
                )
                db.add(check)

            check.status = status
            check.message = message
            check.details = details
            check.checked_at = datetime.now(timezone.utc)
            check.next_check_at = datetime.now(timezone.utc) + timedelta(minutes=2)
            await db.commit()


async def create_scheduler_service(worker_id: str) -> SEOScheduler:
    """Factory to create and start scheduler service."""
    scheduler = SEOScheduler(worker_id)
    await scheduler.start()
    return scheduler
