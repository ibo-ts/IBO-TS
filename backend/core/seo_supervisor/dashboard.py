"""SEO Supervisor Dashboard — Internal operator API and status endpoints."""

from __future__ import annotations
import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timezone, timedelta

from fastapi import APIRouter, Query, HTTPException, Depends
from pydantic import BaseModel

from core.vault.database import async_session
from core.seo_supervisor.models import (
    DomainProfile, CrawlRun, URLInventory, SEOIssue,
    AnalyticsSnapshot, SchedulerState, HealthCheck, TelegramReportQueue
)
from core.vault.models import User
from api.routes.auth_routes import get_current_user

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/seo-supervisor", tags=["SEO Supervisor"])


# Pydantic models for API
class DomainProfileResponse(BaseModel):
    id: str
    name: str
    primary_domain: str
    base_url: str
    language: str
    is_active: bool
    crawl_interval_hours: int
    incremental_cron: str
    daily_full_cron: str
    weekly_deep_cron: str
    gsc_configured: bool
    ga4_configured: bool
    cloudflare_configured: bool
    created_at: datetime
    updated_at: datetime


class CrawlRunResponse(BaseModel):
    id: str
    domain_profile_id: str
    crawl_type: str
    status: str
    started_at: Optional[datetime]
    completed_at: Optional[datetime]
    duration_seconds: Optional[float]
    urls_discovered: int
    urls_crawled: int
    urls_failed: int
    issues_critical: int
    issues_high: int
    issues_medium: int
    issues_low: int
    issues_info: int
    issues_new: int
    issues_resolved: int
    issues_regressed: int
    error_message: Optional[str]


class IssueResponse(BaseModel):
    id: str
    domain_profile_id: str
    category: str
    subcategory: Optional[str]
    severity: str
    status: str
    title: str
    description: Optional[str]
    recommendation: Optional[str]
    confidence: float
    affected_urls_count: int
    sample_url: Optional[str]
    first_seen_at: datetime
    last_seen_at: datetime
    recurrence_count: int
    remediation_status: str


class HealthCheckResponse(BaseModel):
    component: str
    status: str
    message: Optional[str]
    details: Optional[Dict[str, Any]]
    checked_at: datetime


class SchedulerStatusResponse(BaseModel):
    domain_id: str
    next_incremental_run: Optional[datetime]
    next_daily_full_run: Optional[datetime]
    next_weekly_deep_run: Optional[datetime]
    last_tick: Optional[datetime]
    is_leader: bool


# Helper functions
def _serialize_domain(domain: DomainProfile) -> DomainProfileResponse:
    return DomainProfileResponse(
        id=domain.id,
        name=domain.name,
        primary_domain=domain.primary_domain,
        base_url=domain.base_url,
        language=domain.language,
        is_active=domain.is_active,
        crawl_interval_hours=domain.crawl_interval_hours,
        incremental_cron=domain.incremental_cron,
        daily_full_cron=domain.daily_full_cron,
        weekly_deep_cron=domain.weekly_deep_cron,
        gsc_configured=bool(domain.gsc_site_url),
        ga4_configured=bool(domain.ga4_property_id),
        cloudflare_configured=bool(domain.cloudflare_zone_id),
        created_at=domain.created_at,
        updated_at=domain.updated_at,
    )


def _serialize_crawl_run(run: CrawlRun) -> CrawlRunResponse:
    return CrawlRunResponse(
        id=run.id,
        domain_profile_id=run.domain_profile_id,
        crawl_type=run.crawl_type,
        status=run.status,
        started_at=run.started_at,
        completed_at=run.completed_at,
        duration_seconds=run.duration_seconds,
        urls_discovered=run.urls_discovered,
        urls_crawled=run.urls_crawled,
        urls_failed=run.urls_failed,
        issues_critical=run.issues_critical,
        issues_high=run.issues_high,
        issues_medium=run.issues_medium,
        issues_low=run.issues_low,
        issues_info=run.issues_info,
        issues_new=run.issues_new,
        issues_resolved=run.issues_resolved,
        issues_regressed=run.issues_regressed,
        error_message=run.error_message,
    )


def _serialize_issue(issue: SEOIssue) -> IssueResponse:
    return IssueResponse(
        id=issue.id,
        domain_profile_id=issue.domain_profile_id,
        category=issue.category,
        subcategory=issue.subcategory,
        severity=issue.severity,
        status=issue.status,
        title=issue.title,
        description=issue.description,
        recommendation=issue.recommendation,
        confidence=issue.confidence,
        affected_urls_count=len(issue.affected_urls) if issue.affected_urls else 0,
        sample_url=issue.sample_url,
        first_seen_at=issue.first_seen_at,
        last_seen_at=issue.last_seen_at,
        recurrence_count=issue.recurrence_count,
        remediation_status=issue.remediation_status,
    )


# API Endpoints

@router.get("/health", response_model=List[HealthCheckResponse])
async def get_health_status(
    current_user: User = Depends(get_current_user),
) -> List[HealthCheckResponse]:
    """Get health status of all components."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(HealthCheck).order_by(HealthCheck.component)
        result = await db.execute(stmt)
        checks = result.scalars().all()

    return [
        HealthCheckResponse(
            component=c.component,
            status=c.status,
            message=c.message,
            details=c.details,
            checked_at=c.checked_at,
        )
        for c in checks
    ]


@router.get("/domains", response_model=List[DomainProfileResponse])
async def list_domains(
    current_user: User = Depends(get_current_user),
) -> List[DomainProfileResponse]:
    """List all configured domain profiles."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(DomainProfile).where(DomainProfile.is_active == True)
        result = await db.execute(stmt)
        domains = result.scalars().all()

    return [_serialize_domain(d) for d in domains]


@router.post("/domains", response_model=DomainProfileResponse)
async def create_domain(
    domain_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
) -> DomainProfileResponse:
    """Create a new domain profile (admin only)."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin required")

    async with async_session() as db:
        domain = DomainProfile(
            id=domain_data["id"],
            name=domain_data["name"],
            primary_domain=domain_data["primary_domain"],
            base_url=domain_data["base_url"],
            language=domain_data["language"],
            crawl_interval_hours=domain_data.get("crawl_interval_hours", 4),
            max_depth=domain_data.get("max_depth", 3),
            max_pages=domain_data.get("max_pages", 500),
            concurrency=domain_data.get("concurrency", 10),
        )
        db.add(domain)
        await db.commit()
        await db.refresh(domain)

    return _serialize_domain(domain)


@router.get("/domains/{domain_id}/crawl-runs", response_model=List[CrawlRunResponse])
async def list_crawl_runs(
    domain_id: str,
    limit: int = Query(50, le=200),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[CrawlRunResponse]:
    """List crawl runs for a domain."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(CrawlRun).where(
            CrawlRun.domain_profile_id == domain_id
        ).order_by(CrawlRun.created_at.desc()).limit(limit).offset(offset)
        result = await db.execute(stmt)
        runs = result.scalars().all()

    return [_serialize_crawl_run(r) for r in runs]


@router.post("/domains/{domain_id}/crawl", response_model=CrawlRunResponse)
async def trigger_manual_crawl(
    domain_id: str,
    crawl_type: str = Query("manual", pattern="^(incremental|daily_full|weekly_deep|manual)$"),
    current_user: User = Depends(get_current_user),
) -> CrawlRunResponse:
    """Trigger a manual crawl for a domain."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin required")

    from core.seo_supervisor.crawler import run_crawl_for_domain
    crawl_run = await run_crawl_for_domain(domain_id, crawl_type)
    return _serialize_crawl_run(crawl_run)


@router.get("/domains/{domain_id}/issues", response_model=List[IssueResponse])
async def list_issues(
    domain_id: str,
    severity: Optional[str] = Query(None, pattern="^(critical|high|medium|low|info)$"),
    status: Optional[str] = Query(None, pattern="^(open|resolved|regressed|ignored)$"),
    category: Optional[str] = None,
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[IssueResponse]:
    """List SEO issues for a domain with filters."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(SEOIssue).where(SEOIssue.domain_profile_id == domain_id)

        if severity:
            stmt = stmt.where(SEOIssue.severity == severity)
        if status:
            stmt = stmt.where(SEOIssue.status == status)
        if category:
            stmt = stmt.where(SEOIssue.category == category)

        stmt = stmt.order_by(SEOIssue.severity.desc(), SEOIssue.last_seen_at.desc()).limit(limit).offset(offset)
        result = await db.execute(stmt)
        issues = result.scalars().all()

    return [_serialize_issue(i) for i in issues]


@router.get("/domains/{domain_id}/issues/{issue_id}")
async def get_issue_detail(
    domain_id: str,
    issue_id: str,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Get detailed issue information including evidence and affected URLs."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(SEOIssue).where(
            SEOIssue.id == issue_id,
            SEOIssue.domain_profile_id == domain_id
        )
        result = await db.execute(stmt)
        issue = result.scalar_one_or_none()

        if not issue:
            raise HTTPException(status_code=404, detail="Issue not found")

        return {
            "id": issue.id,
            "category": issue.category,
            "subcategory": issue.subcategory,
            "severity": issue.severity,
            "status": issue.status,
            "title": issue.title,
            "description": issue.description,
            "recommendation": issue.recommendation,
            "confidence": issue.confidence,
            "affected_urls": issue.affected_urls,
            "sample_url": issue.sample_url,
            "evidence": issue.evidence,
            "first_seen_at": issue.first_seen_at,
            "last_seen_at": issue.last_seen_at,
            "recurrence_count": issue.recurrence_count,
            "remediation_status": issue.remediation_status,
            "remediation_notes": issue.remediation_notes,
            "first_seen_run_id": issue.first_seen_run_id,
            "last_seen_run_id": issue.last_seen_run_id,
        }


@router.patch("/domains/{domain_id}/issues/{issue_id}")
async def update_issue_status(
    domain_id: str,
    issue_id: str,
    update_data: Dict[str, Any],
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Update issue status (admin only)."""
    if current_user.role != "admin":
        raise HTTPException(status_code=403, detail="Admin required")

    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(SEOIssue).where(
            SEOIssue.id == issue_id,
            SEOIssue.domain_profile_id == domain_id
        )
        result = await db.execute(stmt)
        issue = result.scalar_one_or_none()

        if not issue:
            raise HTTPException(status_code=404, detail="Issue not found")

        if "status" in update_data:
            issue.status = update_data["status"]
            if update_data["status"] == "resolved":
                issue.resolved_at = datetime.now(timezone.utc)
                issue.resolved_run_id = update_data.get("resolved_run_id")

        if "remediation_status" in update_data:
            issue.remediation_status = update_data["remediation_status"]
            issue.remediated_by = current_user.email
            issue.remediated_at = datetime.now(timezone.utc)

        if "remediation_notes" in update_data:
            issue.remediation_notes = update_data["remediation_notes"]

        await db.commit()
        await db.refresh(issue)

    return _serialize_issue(issue).dict()


@router.get("/scheduler/status", response_model=List[SchedulerStatusResponse])
async def get_scheduler_status(
    current_user: User = Depends(get_current_user),
) -> List[SchedulerStatusResponse]:
    """Get scheduler status for all domains."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(SchedulerState).where(SchedulerState.id != "global")
        result = await db.execute(stmt)
        states = result.scalars().all()

    return [
        SchedulerStatusResponse(
            domain_id=s.id,
            next_incremental_run=s.next_incremental_run,
            next_daily_full_run=s.next_daily_full_run,
            next_weekly_deep_run=s.next_weekly_deep_run,
            last_tick=s.last_tick,
            is_leader=s.lock_owner is not None,
        )
        for s in states
    ]


@router.get("/analytics/snapshots")
async def list_analytics_snapshots(
    domain_id: str,
    source: Optional[str] = Query(None, pattern="^(gsc|ga4|cloudflare|bing)$"),
    limit: int = Query(50, le=200),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """List analytics snapshots for a domain."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(AnalyticsSnapshot).where(
            AnalyticsSnapshot.domain_profile_id == domain_id
        )

        if source:
            stmt = stmt.where(AnalyticsSnapshot.source == source)

        stmt = stmt.order_by(AnalyticsSnapshot.date_range_start.desc()).limit(limit)
        result = await db.execute(stmt)
        snapshots = result.scalars().all()

    return [
        {
            "id": s.id,
            "source": s.source,
            "date_range_start": s.date_range_start,
            "date_range_end": s.date_range_end,
            "retrieved_at": s.retrieved_at,
            "watermark": s.watermark,
            "data_keys": list(s.data.keys()) if s.data else [],
        }
        for s in snapshots
    ]


@router.get("/telegram/queue")
async def get_telegram_queue(
    status: Optional[str] = Query(None, pattern="^(queued|sending|sent|failed|dead_letter)$"),
    limit: int = Query(50, le=200),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Get Telegram delivery queue status."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(TelegramReportQueue)

        if status:
            stmt = stmt.where(TelegramReportQueue.status == status)

        stmt = stmt.order_by(
            TelegramReportQueue.priority.desc(),
            TelegramReportQueue.created_at.desc()
        ).limit(limit)
        result = await db.execute(stmt)
        queue = result.scalars().all()

    return [
        {
            "id": q.id,
            "report_type": q.report_type,
            "domain_profile_id": q.domain_profile_id,
            "status": q.status,
            "priority": q.priority,
            "subject": q.subject,
            "attempts": q.attempts,
            "max_attempts": q.max_attempts,
            "last_error": q.last_error,
            "created_at": q.created_at,
            "sent_at": q.sent_at,
        }
        for q in queue
    ]


@router.get("/url-inventory")
async def search_url_inventory(
    domain_id: str,
    url_contains: Optional[str] = None,
    crawl_status: Optional[str] = Query(None, pattern="^(pending|crawled|skipped|failed|orphan)$"),
    is_indexable: Optional[bool] = None,
    limit: int = Query(100, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
) -> List[Dict[str, Any]]:
    """Search URL inventory for a domain."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(URLInventory).where(URLInventory.domain_profile_id == domain_id)

        if url_contains:
            stmt = stmt.where(URLInventory.url.contains(url_contains))
        if crawl_status:
            stmt = stmt.where(URLInventory.crawl_status == crawl_status)
        if is_indexable is not None:
            stmt = stmt.where(URLInventory.is_indexable == is_indexable)

        stmt = stmt.order_by(URLInventory.last_crawled_at.desc().nullslast()).limit(limit).offset(offset)
        result = await db.execute(stmt)
        urls = result.scalars().all()

    return [
        {
            "id": u.id,
            "url": u.url,
            "normalized_url": u.normalized_url,
            "source": u.source,
            "depth": u.depth,
            "crawl_status": u.crawl_status,
            "http_status": u.http_status,
            "is_indexable": u.is_indexable,
            "indexability_reason": u.indexability_reason,
            "title": u.title,
            "last_crawled_at": u.last_crawled_at,
            "content_language": u.content_language,
            "lcp_s": u.lcp_s,
            "cls": u.cls,
        }
        for u in urls
    ]


@router.get("/stats/summary")
async def get_summary_stats(
    domain_id: Optional[str] = None,
    current_user: User = Depends(get_current_user),
) -> Dict[str, Any]:
    """Get summary statistics across domains or for a specific domain."""
    async with async_session() as db:
        from sqlalchemy import select, func

        domain_filter = []
        if domain_id:
            domain_filter.append(DomainProfile.id == domain_id)

        # Domain count
        domain_stmt = select(func.count(DomainProfile.id)).where(DomainProfile.is_active == True)
        if domain_filter:
            domain_stmt = domain_stmt.where(*domain_filter)
        domain_count = await db.scalar(domain_stmt)

        # Crawl runs (last 30 days)
        since = datetime.now(timezone.utc) - timedelta(days=30)
        run_stmt = select(func.count(CrawlRun.id)).where(CrawlRun.created_at >= since)
        if domain_filter:
            run_stmt = run_stmt.where(CrawlRun.domain_profile_id == domain_id)
        run_count = await db.scalar(run_stmt)

        # Issues by severity
        issue_stmt = select(
            SEOIssue.severity,
            func.count(SEOIssue.id)
        ).where(SEOIssue.status == "open")
        if domain_filter:
            issue_stmt = issue_stmt.where(SEOIssue.domain_profile_id == domain_id)
        issue_stmt = issue_stmt.group_by(SEOIssue.severity)
        issue_result = await db.execute(issue_stmt)
        issues_by_severity = dict(issue_result.all())

        # Total URLs
        url_stmt = select(func.count(URLInventory.id))
        if domain_filter:
            url_stmt = url_stmt.where(URLInventory.domain_profile_id == domain_id)
        total_urls = await db.scalar(url_stmt)

        # Indexable URLs
        indexable_stmt = select(func.count(URLInventory.id)).where(
            URLInventory.is_indexable == True
        )
        if domain_filter:
            indexable_stmt = indexable_stmt.where(URLInventory.domain_profile_id == domain_id)
        indexable_urls = await db.scalar(indexable_stmt)

        return {
            "domains": domain_count or 0,
            "crawl_runs_30d": run_count or 0,
            "total_urls": total_urls or 0,
            "indexable_urls": indexable_urls or 0,
            "issues_by_severity": issues_by_severity,
            "timestamp": datetime.now(timezone.utc),
        }
