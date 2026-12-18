"""SEO Supervisor Database Models — Durable State for Crawl Runs, Issues, Analytics."""

from __future__ import annotations
import datetime
from sqlalchemy import (
    Column, String, Boolean, DateTime, Integer, Text, ForeignKey,
    UniqueConstraint, Index, Float, Enum as SQLEnum, JSON, BigInteger
)
from sqlalchemy.orm import relationship
from core.vault.database import Base
import enum


def get_utc_now():
    return datetime.datetime.now(datetime.timezone.utc)


class DomainProfile(Base):
    """Configuration for a domain being monitored (ibo-ts.com, ibo-ts.ir)."""
    __tablename__ = "seo_domain_profiles"

    id = Column(String(64), primary_key=True)  # e.g., "com", "ir"
    name = Column(String(100), nullable=False)  # "International / EN", "Persian / FA"
    primary_domain = Column(String(255), nullable=False, unique=True)  # "ibo-ts.com"
    base_url = Column(String(255), nullable=False)  # "https://ibo-ts.com"
    language = Column(String(10), nullable=False)  # "en", "fa"
    is_active = Column(Boolean, default=True)

    # Crawl configuration
    crawl_interval_hours = Column(Integer, default=4)  # 1, 4, or 6
    max_depth = Column(Integer, default=3)
    max_pages = Column(Integer, default=500)
    concurrency = Column(Integer, default=10)
    render_enabled = Column(Boolean, default=True)
    respect_robots = Column(Boolean, default=True)
    discover_sitemap = Column(Boolean, default=True)
    sitemap_only = Column(Boolean, default=False)
    user_agent = Column(String(255), default="IBO-TS-SEOBot/1.0")
    max_requests_per_sec = Column(Float, default=0.0)

    # Schedules (stored as cron expressions in UTC)
    incremental_cron = Column(String(100), default="0 */4 * * *")  # every 4 hours
    daily_full_cron = Column(String(100), default="0 3 * * *")    # 03:00 UTC daily
    weekly_deep_cron = Column(String(100), default="0 4 * * 0")   # 04:00 UTC Sunday

    # Analytics property IDs (masked in dashboards)
    gsc_site_url = Column(String(500), nullable=True)
    ga4_property_id = Column(String(100), nullable=True)
    ga4_measurement_id = Column(String(100), nullable=True)
    cloudflare_zone_id = Column(String(100), nullable=True)

    # Telegram reporting
    telegram_report_enabled = Column(Boolean, default=True)
    telegram_chat_id = Column(String(100), nullable=True)

    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    crawl_runs = relationship("CrawlRun", back_populates="domain_profile", cascade="all, delete-orphan")
    url_inventory = relationship("URLInventory", back_populates="domain_profile", cascade="all, delete-orphan")
    issues = relationship("SEOIssue", back_populates="domain_profile", cascade="all, delete-orphan")
    analytics_snapshots = relationship("AnalyticsSnapshot", back_populates="domain_profile", cascade="all, delete-orphan")


class CrawlRun(Base):
    """A single crawl execution with metadata and results summary."""
    __tablename__ = "seo_crawl_runs"

    id = Column(String(64), primary_key=True)
    domain_profile_id = Column(String(64), ForeignKey("seo_domain_profiles.id"), nullable=False, index=True)
    crawl_type = Column(SQLEnum("incremental", "daily_full", "weekly_deep", "manual", name="crawl_type_enum"), nullable=False)
    status = Column(SQLEnum("queued", "running", "completed", "partial", "failed", name="crawl_status_enum"), default="queued")
    config_snapshot = Column(JSON, nullable=True)
    started_at = Column(DateTime(timezone=True), nullable=True)
    completed_at = Column(DateTime(timezone=True), nullable=True)
    duration_seconds = Column(Float, nullable=True)
    urls_discovered = Column(Integer, default=0)
    urls_crawled = Column(Integer, default=0)
    urls_skipped = Column(Integer, default=0)
    urls_failed = Column(Integer, default=0)
    urls_new = Column(Integer, default=0)
    issues_critical = Column(Integer, default=0)
    issues_high = Column(Integer, default=0)
    issues_medium = Column(Integer, default=0)
    issues_low = Column(Integer, default=0)
    issues_info = Column(Integer, default=0)
    issues_new = Column(Integer, default=0)
    issues_resolved = Column(Integer, default=0)
    issues_regressed = Column(Integer, default=0)
    error_message = Column(Text, nullable=True)
    error_traceback = Column(Text, nullable=True)
    worker_id = Column(String(64), nullable=True)
    worker_pid = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)

    domain_profile = relationship("DomainProfile", back_populates="crawl_runs")
    url_results = relationship("URLResult", back_populates="crawl_run", cascade="all, delete-orphan")


class URLInventory(Base):
    """Master inventory of all known URLs for a domain (sitemap + discovered)."""
    __tablename__ = "seo_url_inventory"

    id = Column(Integer, primary_key=True, autoincrement=True)
    domain_profile_id = Column(String(64), ForeignKey("seo_domain_profiles.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False)
    normalized_url = Column(String(2048), nullable=False, index=True)
    source = Column(SQLEnum("sitemap", "internal_link", "external_ref", "manual", name="url_source_enum"), default="sitemap")
    depth = Column(Integer, nullable=True)
    parent_url = Column(String(2048), nullable=True)
    is_canonical = Column(Boolean, default=True)
    canonical_url = Column(String(2048), nullable=True)
    hreflang_alternates = Column(JSON, nullable=True)
    in_sitemap = Column(Boolean, default=False)
    sitemap_url = Column(String(2048), nullable=True)
    last_crawled_at = Column(DateTime(timezone=True), nullable=True)
    last_crawl_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=True)
    crawl_status = Column(SQLEnum("pending", "crawled", "skipped", "failed", "orphan", name="crawl_status_enum"), default="pending")
    http_status = Column(Integer, nullable=True)
    content_hash = Column(String(64), nullable=True)
    redirect_chain = Column(JSON, nullable=True)
    is_indexable = Column(Boolean, nullable=True)
    indexability_reason = Column(String(500), nullable=True)
    title = Column(String(500), nullable=True)
    meta_description = Column(String(1000), nullable=True)
    h1 = Column(String(500), nullable=True)
    canonical_tag = Column(String(2048), nullable=True)
    meta_robots = Column(String(200), nullable=True)
    x_robots_tag = Column(String(200), nullable=True)
    word_count = Column(Integer, nullable=True)
    content_language = Column(String(10), nullable=True)
    lcp_s = Column(Float, nullable=True)
    cls = Column(Float, nullable=True)
    inp_ms = Column(Float, nullable=True)
    jsonld_types = Column(JSON, nullable=True)
    structured_data_valid = Column(Boolean, nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)

    __table_args__ = (
        UniqueConstraint("domain_profile_id", "normalized_url", name="uq_domain_normalized_url"),
        Index("ix_url_inventory_domain_crawl", "domain_profile_id", "crawl_status"),
    )

    domain_profile = relationship("DomainProfile", back_populates="url_inventory")


class URLResult(Base):
    """Per-URL result for a specific crawl run (point-in-time snapshot)."""
    __tablename__ = "seo_url_results"

    id = Column(Integer, primary_key=True, autoincrement=True)
    crawl_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=False, index=True)
    url_inventory_id = Column(BigInteger, ForeignKey("seo_url_inventory.id"), nullable=False, index=True)
    url = Column(String(2048), nullable=False)
    http_status = Column(Integer, nullable=True)
    redirect_chain = Column(JSON, nullable=True)
    response_time_ms = Column(Float, nullable=True)
    content_type = Column(String(200), nullable=True)
    content_length = Column(Integer, nullable=True)
    content_hash = Column(String(64), nullable=True)
    title = Column(String(500), nullable=True)
    meta_description = Column(String(1000), nullable=True)
    h1 = Column(JSON, nullable=True)
    h2 = Column(JSON, nullable=True)
    canonical_tag = Column(String(2048), nullable=True)
    meta_robots = Column(String(200), nullable=True)
    x_robots_tag = Column(String(200), nullable=True)
    word_count = Column(Integer, nullable=True)
    content_language = Column(String(10), nullable=True)
    is_indexable = Column(Boolean, nullable=True)
    indexability_reason = Column(String(500), nullable=True)
    internal_links = Column(JSON, nullable=True)
    external_links = Column(JSON, nullable=True)
    broken_internal_links = Column(JSON, nullable=True)
    images = Column(JSON, nullable=True)
    jsonld = Column(JSON, nullable=True)
    microdata_types = Column(JSON, nullable=True)
    rdfa_types = Column(JSON, nullable=True)
    structured_data_errors = Column(JSON, nullable=True)
    html_raw = Column(Text, nullable=True)
    html_rendered = Column(Text, nullable=True)
    render_diff = Column(JSON, nullable=True)
    render_ms = Column(Float, nullable=True)
    lcp_s = Column(Float, nullable=True)
    cls = Column(Float, nullable=True)
    inp_ms = Column(Float, nullable=True)
    ttfb_ms = Column(Float, nullable=True)
    js_errors = Column(JSON, nullable=True)
    crawl_status = Column(SQLEnum("success", "skipped", "failed", "timeout", "error", name="result_status_enum"), default="success")
    error_message = Column(Text, nullable=True)
    crawled_at = Column(DateTime(timezone=True), default=get_utc_now)

    crawl_run = relationship("CrawlRun", back_populates="url_results")


class SEOIssue(Base):
    """Canonical issue with history across crawl runs."""
    __tablename__ = "seo_issues"

    id = Column(String(64), primary_key=True)
    domain_profile_id = Column(String(64), ForeignKey("seo_domain_profiles.id"), nullable=False, index=True)
    category = Column(String(100), nullable=False, index=True)
    subcategory = Column(String(100), nullable=True)
    severity = Column(SQLEnum("critical", "high", "medium", "low", "info", name="severity_enum"), nullable=False, index=True)
    status = Column(SQLEnum("open", "resolved", "regressed", "ignored", name="issue_status_enum"), default="open", index=True)
    title = Column(String(500), nullable=False)
    description = Column(Text, nullable=True)
    recommendation = Column(Text, nullable=True)
    confidence = Column(Float, default=1.0)
    affected_urls = Column(JSON, nullable=False)
    sample_url = Column(String(2048), nullable=True)
    evidence = Column(JSON, nullable=True)
    first_seen_at = Column(DateTime(timezone=True), default=get_utc_now)
    last_seen_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)
    resolved_at = Column(DateTime(timezone=True), nullable=True)
    recurrence_count = Column(Integer, default=1)
    first_seen_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=True)
    last_seen_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=True)
    resolved_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=True)
    remediation_status = Column(SQLEnum("pending", "in_progress", "done", "blocked", name="remediation_status_enum"), default="pending")
    remediation_notes = Column(Text, nullable=True)
    remediated_by = Column(String(100), nullable=True)
    remediated_at = Column(DateTime(timezone=True), nullable=True)

    domain_profile = relationship("DomainProfile", back_populates="issues")


class AnalyticsSnapshot(Base):
    """Dated snapshot of search/analytics data from GSC, GA4, Cloudflare."""
    __tablename__ = "seo_analytics_snapshots"

    id = Column(String(64), primary_key=True)
    domain_profile_id = Column(String(64), ForeignKey("seo_domain_profiles.id"), nullable=False, index=True)
    source = Column(SQLEnum("gsc", "ga4", "cloudflare", "bing", name="analytics_source_enum"), nullable=False)
    date_range_start = Column(DateTime(timezone=True), nullable=False)
    date_range_end = Column(DateTime(timezone=True), nullable=False)
    retrieved_at = Column(DateTime(timezone=True), default=get_utc_now)
    data = Column(JSON, nullable=False)
    watermark = Column(String(200), nullable=True)

    __table_args__ = (
        UniqueConstraint("domain_profile_id", "source", "date_range_start", "date_range_end", name="uq_analytics_snapshot"),
        Index("ix_analytics_domain_source_date", "domain_profile_id", "source", "date_range_start"),
    )

    domain_profile = relationship("DomainProfile", back_populates="analytics_snapshots")


class TelegramReportQueue(Base):
    """Durable queue for Telegram report delivery."""
    __tablename__ = "seo_telegram_report_queue"

    id = Column(String(64), primary_key=True)
    report_type = Column(SQLEnum("seo", "geo", "aeo", "executive", "alert", name="report_type_enum"), nullable=False)
    domain_profile_id = Column(String(64), ForeignKey("seo_domain_profiles.id"), nullable=True, index=True)
    crawl_run_id = Column(String(64), ForeignKey("seo_crawl_runs.id"), nullable=True)
    priority = Column(Integer, default=0)
    status = Column(SQLEnum("queued", "sending", "sent", "failed", "dead_letter", name="delivery_status_enum"), default="queued", index=True)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    parse_mode = Column(String(20), default="HTML")
    attempts = Column(Integer, default=0)
    max_attempts = Column(Integer, default=5)
    last_attempt_at = Column(DateTime(timezone=True), nullable=True)
    last_error = Column(Text, nullable=True)
    telegram_message_id = Column(String(100), nullable=True)
    telegram_chat_id = Column(String(100), nullable=True)
    created_at = Column(DateTime(timezone=True), default=get_utc_now)
    sent_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_telegram_queue_status_priority", "status", "priority"),
    )


class SchedulerState(Base):
    """Persistent scheduler state for recovery after restart."""
    __tablename__ = "seo_scheduler_state"

    id = Column(String(64), primary_key=True)
    next_incremental_run = Column(DateTime(timezone=True), nullable=True)
    next_daily_full_run = Column(DateTime(timezone=True), nullable=True)
    next_weekly_deep_run = Column(DateTime(timezone=True), nullable=True)
    last_tick = Column(DateTime(timezone=True), nullable=True)
    lock_owner = Column(String(100), nullable=True)
    lock_expires_at = Column(DateTime(timezone=True), nullable=True)
    updated_at = Column(DateTime(timezone=True), default=get_utc_now, onupdate=get_utc_now)


class HealthCheck(Base):
    """Component health checks for dashboard."""
    __tablename__ = "seo_health_checks"

    id = Column(String(64), primary_key=True)
    component = Column(String(100), nullable=False, index=True)
    status = Column(SQLEnum("healthy", "degraded", "unhealthy", "unknown", name="health_status_enum"), nullable=False)
    message = Column(Text, nullable=True)
    details = Column(JSON, nullable=True)
    checked_at = Column(DateTime(timezone=True), default=get_utc_now)
    next_check_at = Column(DateTime(timezone=True), nullable=True)

    __table_args__ = (
        Index("ix_health_component_status", "component", "status"),
    )
