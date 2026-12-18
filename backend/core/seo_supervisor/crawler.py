"""SEO Supervisor Crawler Wrapper — Uses sentinelseo Crawler with IBO-TS integration."""

from __future__ import annotations
import asyncio
import uuid
import json
import logging
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Set
from urllib.parse import urlparse

import httpx
from sentinelseo.crawl.fetcher import Crawler as SentinelseoCrawler
from sentinelseo.crawl.models import URLRow
from sentinelseo.crawl.parser import parse_html

from core.vault.database import async_session
from core.seo_supervisor.models import (
    DomainProfile, CrawlRun, URLInventory, URLResult, SEOIssue, SchedulerState
)
from core.config import settings

logger = logging.getLogger(__name__)


class SEOCrawlerService:
    """Wraps sentinelseo Crawler for production use with durable state."""

    def __init__(self, domain_profile: DomainProfile, crawl_run: CrawlRun):
        self.domain_profile = domain_profile
        self.crawl_run = crawl_run
        self.crawler: Optional[SentinelseoCrawler] = None
        self._url_queue: asyncio.Queue[str] = asyncio.Queue()
        self._seen_urls: Set[str] = set()
        self._results: List[URLRow] = []
        self._semaphore: Optional[asyncio.Semaphore] = None

    def _build_crawler(self) -> SentinelseoCrawler:
        """Create sentinelseo Crawler with domain profile config."""
        return SentinelseoCrawler(
            concurrency=self.domain_profile.concurrency,
            max_depth=self.domain_profile.max_depth,
            user_agent=self.domain_profile.user_agent,
            render=self.domain_profile.render_enabled,
            respect_robots=self.domain_profile.respect_robots,
            render_sample=0,
            include_patterns="",
            exclude_patterns="",
            max_pages=self.domain_profile.max_pages,
            max_requests_per_sec=self.domain_profile.max_requests_per_sec,
            max_url_length=0,
            max_query_params=0,
            max_links_per_page=0,
            max_folder_depth=0,
            max_redirects=5,
            discover_sitemap=self.domain_profile.discover_sitemap,
            sitemap_only=self.domain_profile.sitemap_only,
            robots_mode="respect",
            robots_user_agent=self.domain_profile.user_agent,
            remove_parameters="utm_source,utm_medium,utm_campaign,utm_term,utm_content,fbclid,gclid,msclkid",
            regex_replace=None,
            lowercase_urls=True,
            crawl_fragment_identifiers=False,
        )

    async def _persist_url_result(self, row: URLRow, crawl_run_id: str) -> None:
        """Save a URLRow to database as URLResult and update URLInventory."""
        async with async_session() as db:
            # Find or create URLInventory entry
            from sqlalchemy import select
            from core.seo_supervisor.models import URLInventory

            stmt = select(URLInventory).where(
                URLInventory.domain_profile_id == self.domain_profile.id,
                URLInventory.normalized_url == self._normalize_url(row.address)
            )
            result = await db.execute(stmt)
            inv = result.scalar_one_or_none()

            if not inv:
                inv = URLInventory(
                    domain_profile_id=self.domain_profile.id,
                    url=row.address,
                    normalized_url=self._normalize_url(row.address),
                    source="internal_link",
                    depth=row.depth,
                )
                db.add(inv)
                await db.flush()

            # Update inventory with latest data
            inv.last_crawled_at = datetime.now(timezone.utc)
            inv.last_crawl_run_id = crawl_run_id
            inv.crawl_status = "crawled" if row.status < 400 else "failed"
            inv.http_status = row.status
            inv.content_hash = row.content_hash
            inv.redirect_chain = row.redirect_chain
            inv.is_indexable = row.indexable
            inv.indexability_reason = row.indexability_reason
            inv.title = row.title
            inv.meta_description = row.meta_desc
            inv.h1 = row.h1[0] if row.h1 else None
            inv.canonical_tag = row.canonical
            inv.meta_robots = row.meta_robots
            inv.x_robots_tag = row.x_robots
            inv.word_count = row.word_count
            inv.content_language = row.lang
            inv.lcp_s = row.lcp_s
            inv.cls = row.cls
            inv.inp_ms = row.inp_ms
            inv.jsonld_types = [sd.get("type") for sd in row.jsonld] if row.jsonld else None
            inv.structured_data_valid = all(sd.get("valid", False) for sd in row.jsonld) if row.jsonld else None

            # Create URLResult snapshot
            url_result = URLResult(
                crawl_run_id=crawl_run_id,
                url_inventory_id=inv.id,
                url=row.address,
                http_status=row.status,
                redirect_chain=row.redirect_chain,
                response_time_ms=row.ttfb * 1000 if row.ttfb else None,
                content_type=row.content_type,
                content_length=row.size,
                content_hash=row.content_hash,
                title=row.title,
                meta_description=row.meta_desc,
                h1=row.h1,
                h2=row.h2,
                canonical_tag=row.canonical,
                meta_robots=row.meta_robots,
                x_robots_tag=row.x_robots,
                word_count=row.word_count,
                content_language=row.lang,
                is_indexable=row.indexable,
                indexability_reason=row.indexability_reason,
                internal_links=row.internal_links,
                external_links=row.external_links,
                broken_internal_links=[l for l in row.internal_links if False],  # TODO: detect broken
                images=[{"src": i.src, "alt": i.alt, "bytes": i.bytes} for i in row.images],
                jsonld=row.jsonld,
                microdata_types=row.microdata_types,
                rdfa_types=row.rdfa_types,
                structured_data_errors=[e for sd in row.jsonld for e in sd.get("jsonld_parse_errors", [])],
                html_raw=row.html_response,
                html_rendered=row.html_render,
                render_diff=row.render_diff if hasattr(row, 'render_diff') else None,
                render_ms=row.render_ms,
                lcp_s=row.lcp_s,
                cls=row.cls,
                inp_ms=row.inp_ms,
                ttfb_ms=row.ttfb * 1000 if row.ttfb else None,
                js_errors=row.js_errors,
                crawl_status="success" if row.status < 400 else "failed",
            )
            db.add(url_result)

            # Generate issues from this page
            await self._generate_issues_from_row(db, row, inv, crawl_run_id)

            await db.commit()

    def _normalize_url(self, url: str) -> str:
        """Normalize URL for dedup (matches sentinelseo logic)."""
        from urllib.parse import urlsplit, urlunsplit, parse_qsl, urlencode
        import re
        s = urlsplit(url)
        query = ""
        if s.query:
            kept = [(k, v) for k, v in parse_qsl(s.query, keep_blank_values=True)
                    if not re.match(r"^(utm_|fbclid$|gclid$|replytocom$|sessionid$|sid$|msclkid$)", k, re.I)]
            query = urlencode(kept)
        path = re.sub(r"/{2,}", "/", s.path) or "/"
        return urlunsplit((s.scheme.lower(), s.netloc.lower(), path, query, ""))

    async def _generate_issues_from_row(self, db, row: URLRow, inv, crawl_run_id: str) -> None:
        """Generate SEOIssue records from a crawled page."""
        issues_to_create = []

        # Critical: 4xx/5xx status
        if row.status >= 400:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="crawlability",
                subcategory="http_error",
                severity="critical",
                status="open",
                title=f"HTTP {row.status} error",
                description=f"Page returned {row.status} status code",
                recommendation="Fix server error or add proper redirect",
                confidence=1.0,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                evidence={"status_code": row.status, "redirect_chain": row.redirect_chain},
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # High: Missing title
        if not row.title or not row.title.strip():
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="missing_title",
                severity="high",
                status="open",
                title="Missing page title",
                description="Page has no <title> tag or it's empty",
                recommendation="Add a descriptive, unique title (50-60 chars)",
                confidence=1.0,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # High: Duplicate title (check inventory)
        if row.title:
            from sqlalchemy import select, func
            stmt = select(func.count(URLInventory.id)).where(
                URLInventory.domain_profile_id == self.domain_profile.id,
                URLInventory.title == row.title,
                URLInventory.id != inv.id
            )
            count = await db.scalar(stmt)
            if count and count > 0:
                issues_to_create.append(SEOIssue(
                    id=str(uuid.uuid4()),
                    domain_profile_id=self.domain_profile.id,
                    category="onpage",
                    subcategory="duplicate_title",
                    severity="high",
                    status="open",
                    title="Duplicate page title",
                    description=f"Title '{row.title[:100]}' appears on {count} other page(s)",
                    recommendation="Make each page title unique and descriptive",
                    confidence=0.9,
                    affected_urls=[self._normalize_url(row.address)],
                    sample_url=row.address,
                    first_seen_run_id=crawl_run_id,
                    last_seen_run_id=crawl_run_id,
                ))

        # High: Missing meta description
        if not row.meta_desc or not row.meta_desc.strip():
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="missing_meta_description",
                severity="high",
                status="open",
                title="Missing meta description",
                description="Page has no meta description tag",
                recommendation="Add a compelling meta description (150-160 chars)",
                confidence=1.0,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Medium: Missing H1
        if not row.h1:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="missing_h1",
                severity="medium",
                status="open",
                title="Missing H1 heading",
                description="Page has no H1 tag",
                recommendation="Add a single, descriptive H1 matching page intent",
                confidence=1.0,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Medium: Multiple H1s
        if len(row.h1) > 1:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="multiple_h1",
                severity="medium",
                status="open",
                title="Multiple H1 headings",
                description=f"Page has {len(row.h1)} H1 tags",
                recommendation="Use only one H1 per page; use H2-H6 for subheadings",
                confidence=1.0,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Medium: Canonical issues
        if row.canonical:
            canon_norm = self._normalize_url(row.canonical)
            page_norm = self._normalize_url(row.address)
            if canon_norm != page_norm:
                # Check if canonical target is indexable
                issues_to_create.append(SEOIssue(
                    id=str(uuid.uuid4()),
                    domain_profile_id=self.domain_profile.id,
                    category="crawlability",
                    subcategory="canonical_mismatch",
                    severity="medium",
                    status="open",
                    title="Canonical URL differs from page URL",
                    description=f"Canonical points to {row.canonical} but page is {row.address}",
                    recommendation="Ensure canonical matches preferred indexable URL",
                    confidence=0.8,
                    affected_urls=[page_norm, canon_norm],
                    sample_url=row.address,
                    first_seen_run_id=crawl_run_id,
                    last_seen_run_id=crawl_run_id,
                ))

        # Low: Missing alt text on images
        images_no_alt = [i for i in row.images if not i.alt or not i.alt.strip()]
        if images_no_alt:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="missing_alt_text",
                severity="low",
                status="open",
                title=f"{len(images_no_alt)} image(s) missing alt text",
                description="Images without descriptive alt attributes",
                recommendation="Add descriptive alt text for all content images",
                confidence=0.9,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                evidence={"images_no_alt": len(images_no_alt)},
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Low: Thin content
        if row.word_count is not None and row.word_count < 200:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="onpage",
                subcategory="thin_content",
                severity="low",
                status="open",
                title="Thin content",
                description=f"Page has only {row.word_count} words",
                recommendation="Expand content with valuable, unique information",
                confidence=0.7,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                evidence={"word_count": row.word_count},
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Performance issues
        if row.lcp_s and row.lcp_s > 2.5:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="performance",
                subcategory="poor_lcp",
                severity="high",
                status="open",
                title="Poor Largest Contentful Paint (LCP)",
                description=f"LCP is {row.lcp_s:.2f}s (threshold: 2.5s)",
                recommendation="Optimize LCP element, reduce server response time, preload critical assets",
                confidence=0.9,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                evidence={"lcp_s": row.lcp_s, "threshold": 2.5},
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        if row.cls is not None and row.cls > 0.1:
            issues_to_create.append(SEOIssue(
                id=str(uuid.uuid4()),
                domain_profile_id=self.domain_profile.id,
                category="performance",
                subcategory="poor_cls",
                severity="medium",
                status="open",
                title="Poor Cumulative Layout Shift (CLS)",
                description=f"CLS is {row.cls:.3f} (threshold: 0.1)",
                recommendation="Reserve space for images/ads/embeds, avoid late layout shifts",
                confidence=0.9,
                affected_urls=[self._normalize_url(row.address)],
                sample_url=row.address,
                evidence={"cls": row.cls, "threshold": 0.1},
                first_seen_run_id=crawl_run_id,
                last_seen_run_id=crawl_run_id,
            ))

        # Structured data errors
        if row.jsonld:
            for sd in row.jsonld:
                if not sd.get("valid", True):
                    errors = sd.get("jsonld_parse_errors", [])
                    missing_req = sd.get("missing_required", [])
                    issues_to_create.append(SEOIssue(
                        id=str(uuid.uuid4()),
                        domain_profile_id=self.domain_profile.id,
                        category="structured_data",
                        subcategory="invalid_jsonld",
                        severity="medium",
                        status="open",
                        title="Invalid JSON-LD structured data",
                        description=f"Schema type {sd.get('type', 'unknown')} has validation errors",
                        recommendation="Fix JSON-LD syntax and include all required properties",
                        confidence=0.9,
                        affected_urls=[self._normalize_url(row.address)],
                        sample_url=row.address,
                        evidence={"type": sd.get("type"), "errors": errors, "missing_required": missing_req},
                        first_seen_run_id=crawl_run_id,
                        last_seen_run_id=crawl_run_id,
                    ))

        # Add all issues to session
        for issue in issues_to_create:
            db.add(issue)

    async def run_crawl(self) -> CrawlRun:
        """Execute the crawl and persist all results."""
        self.crawler = self._build_crawler()
        crawl_run_id = self.crawl_run.id

        logger.info(f"Starting crawl {crawl_run_id} for domain {self.domain_profile.primary_domain}")

        # Update crawl run status
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(CrawlRun).where(CrawlRun.id == crawl_run_id)
            result = await db.execute(stmt)
            cr = result.scalar_one_or_none()
            if cr:
                cr.status = "running"
                cr.started_at = datetime.now(timezone.utc)
                await db.commit()

        try:
            # Run sentinelseo crawl (crawl_site returns tuple: urls, diffs, images, sds)
            crawl_result = await self.crawler.crawl_site(self.domain_profile.base_url)
            crawl_results = crawl_result[0]  # URLRow list

            # Process results
            urls_crawled = 0
            urls_failed = 0
            issues_by_severity = {"critical": 0, "high": 0, "medium": 0, "low": 0, "info": 0}

            for row in crawl_results:
                await self._persist_url_result(row, crawl_run_id)
                urls_crawled += 1
                if row.status >= 400:
                    urls_failed += 1

            # Count issues by severity
            async with async_session() as db:
                from sqlalchemy import select, func
                for sev in issues_by_severity.keys():
                    stmt = select(func.count(SEOIssue.id)).where(
                        SEOIssue.domain_profile_id == self.domain_profile.id,
                        SEOIssue.severity == sev,
                        SEOIssue.status == "open"
                    )
                    issues_by_severity[sev] = await db.scalar(stmt) or 0

            # Update crawl run with results
            async with async_session() as db:
                stmt = select(CrawlRun).where(CrawlRun.id == crawl_run_id)
                result = await db.execute(stmt)
                cr = result.scalar_one_or_none()
                if cr:
                    cr.status = "completed"
                    cr.completed_at = datetime.now(timezone.utc)
                    if cr.started_at:
                        started = cr.started_at
                        if started.tzinfo is None:
                            started = started.replace(tzinfo=timezone.utc)
                        cr.duration_seconds = (cr.completed_at - started).total_seconds()
                    else:
                        cr.duration_seconds = 0
                    cr.urls_crawled = urls_crawled
                    cr.urls_failed = urls_failed
                    cr.issues_critical = issues_by_severity["critical"]
                    cr.issues_high = issues_by_severity["high"]
                    cr.issues_medium = issues_by_severity["medium"]
                    cr.issues_low = issues_by_severity["low"]
                    cr.issues_info = issues_by_severity["info"]
                    await db.commit()

            logger.info(f"Crawl {crawl_run_id} completed: {urls_crawled} URLs, {sum(issues_by_severity.values())} issues")
            return self.crawl_run

        except Exception as e:
            logger.error(f"Crawl {crawl_run_id} failed: {e}", exc_info=True)
            async with async_session() as db:
                from sqlalchemy import select
                stmt = select(CrawlRun).where(CrawlRun.id == crawl_run_id)
                result = await db.execute(stmt)
                cr = result.scalar_one_or_none()
                if cr:
                    cr.status = "failed"
                    cr.completed_at = datetime.now(timezone.utc)
                    cr.error_message = str(e)
                    cr.error_traceback = str(e.__traceback__) if e.__traceback__ else None
                    await db.commit()
            raise


async def run_crawl_for_domain(domain_profile_id: str, crawl_type: str = "incremental") -> CrawlRun:
    """Entry point to run a crawl for a domain profile."""
    async with async_session() as db:
        from sqlalchemy import select
        stmt = select(DomainProfile).where(DomainProfile.id == domain_profile_id)
        result = await db.execute(stmt)
        domain_profile = result.scalar_one_or_none()

        if not domain_profile:
            raise ValueError(f"Domain profile {domain_profile_id} not found")

        # Create crawl run
        crawl_run = CrawlRun(
            id=str(uuid.uuid4()),
            domain_profile_id=domain_profile_id,
            crawl_type=crawl_type,
            status="queued",
            config_snapshot={
                "max_depth": domain_profile.max_depth,
                "max_pages": domain_profile.max_pages,
                "concurrency": domain_profile.concurrency,
                "render_enabled": domain_profile.render_enabled,
                "respect_robots": domain_profile.respect_robots,
            }
        )
        db.add(crawl_run)
        await db.commit()
        await db.refresh(crawl_run)

    # Run crawl
    service = SEOCrawlerService(domain_profile, crawl_run)
    return await service.run_crawl()
