"""SEO Supervisor Analytics Adapters — GSC, GA4, Cloudflare with durable snapshots."""

from __future__ import annotations
import asyncio
import uuid
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

import httpx
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from core.vault.database import async_session
from core.seo_supervisor.models import DomainProfile, AnalyticsSnapshot
from core.config import settings

logger = logging.getLogger(__name__)


class AnalyticsAdapter:
    """Base class for analytics adapters."""

    SOURCE: str = "base"

    def __init__(self, domain_profile: DomainProfile):
        self.domain = domain_profile

    async def fetch(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Fetch data for date range. Must be implemented by subclass."""
        raise NotImplementedError

    async def store_snapshot(self, data: Dict[str, Any], start_date: datetime, end_date: datetime, watermark: Optional[str] = None) -> AnalyticsSnapshot:
        """Store analytics snapshot in database."""
        snapshot = AnalyticsSnapshot(
            id=str(uuid.uuid4()),
            domain_profile_id=self.domain.id,
            source=self.SOURCE,
            date_range_start=start_date,
            date_range_end=end_date,
            retrieved_at=datetime.now(timezone.utc),
            data=data,
            watermark=watermark,
        )
        async with async_session() as db:
            db.add(snapshot)
            await db.commit()
        return snapshot

    async def sync(self, days_back: int = 7) -> List[AnalyticsSnapshot]:
        """Sync recent data. Override for incremental sync."""
        end_date = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        start_date = end_date - timedelta(days=days_back)
        snapshots = []

        # Sync day by day for better granularity
        current = start_date
        while current < end_date:
            next_day = current + timedelta(days=1)
            try:
                data = await self.fetch(current, next_day)
                snapshot = await self.store_snapshot(data, current, next_day)
                snapshots.append(snapshot)
                logger.info(f"Synced {self.SOURCE} for {self.domain.primary_domain} on {current.date()}")
            except Exception as e:
                logger.error(f"Failed to sync {self.SOURCE} for {self.domain.primary_domain} on {current.date()}: {e}")
            current = next_day

        return snapshots


class GSCAdapter(AnalyticsAdapter):
    """Google Search Console adapter using Search Analytics API."""

    SOURCE = "gsc"

    def __init__(self, domain_profile: DomainProfile):
        super().__init__(domain_profile)
        self._service = None

    def _get_service(self):
        """Get authenticated GSC service."""
        if self._service:
            return self._service

        import os
        creds_file = os.getenv("GSC_CREDENTIALS_FILE")

        if not creds_file:
            raise ValueError("GSC credentials file not configured (set GSC_CREDENTIALS_FILE env var)")

        credentials = service_account.Credentials.from_service_account_file(
            creds_file,
            scopes=["https://www.googleapis.com/auth/webmasters.readonly"]
        )
        self._service = build("searchconsole", "v1", credentials=credentials)
        return self._service

    async def fetch(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Fetch GSC search analytics for date range."""
        service = self._get_service()
        site_url = self.domain.gsc_site_url or f"sc-domain:{self.domain.primary_domain}"

        # Run in thread pool since googleapiclient is synchronous
        loop = asyncio.get_event_loop()

        def _fetch():
            request = {
                "startDate": start_date.strftime("%Y-%m-%d"),
                "endDate": end_date.strftime("%Y-%m-%d"),
                "dimensions": ["query", "page", "country", "device", "searchAppearance"],
                "rowLimit": 25000,
                "startRow": 0,
            }
            return service.searchanalytics().query(siteUrl=site_url, body=request).execute()

        try:
            result = await loop.run_in_executor(None, _fetch)
            return {
                "rows": result.get("rows", []),
                "response_aggregation_type": result.get("responseAggregationType"),
            }
        except HttpError as e:
            logger.error(f"GSC API error for {self.domain.primary_domain}: {e}")
            raise


class GA4Adapter(AnalyticsAdapter):
    """Google Analytics 4 adapter using Data API (GA4)."""

    SOURCE = "ga4"

    def __init__(self, domain_profile: DomainProfile):
        super().__init__(domain_profile)
        self._client = None

    def _get_client(self):
        """Get GA4 Data API client."""
        if self._client:
            return self._client

        import os
        creds_file = os.getenv("GA4_CREDENTIALS_FILE")
        if not creds_file:
            raise ValueError("GA4 credentials not configured (set GA4_CREDENTIALS_FILE env var)")

        from google.analytics.data_v1beta import BetaAnalyticsDataClient
        from google.oauth2 import service_account

        credentials = service_account.Credentials.from_service_account_file(creds_file)
        self._client = BetaAnalyticsDataClient(credentials=credentials)
        return self._client

    async def fetch(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Fetch GA4 report for date range."""
        client = self._get_client()
        property_id = self.domain.ga4_property_id

        if not property_id:
            raise ValueError("GA4 property ID not configured")

        loop = asyncio.get_event_loop()

        def _fetch():
            from google.analytics.data_v1beta.types import (
                RunReportRequest, DateRange, Dimension, Metric
            )
            request = RunReportRequest(
                property=f"properties/{property_id}",
                date_ranges=[DateRange(
                    start_date=start_date.strftime("%Y-%m-%d"),
                    end_date=end_date.strftime("%Y-%m-%d")
                )],
                dimensions=[
                    Dimension(name="pagePath"),
                    Dimension(name="sessionSource"),
                    Dimension(name="sessionMedium"),
                    Dimension(name="deviceCategory"),
                    Dimension(name="country"),
                ],
                metrics=[
                    Metric(name="sessions"),
                    Metric(name="totalUsers"),
                    Metric(name="engagedSessions"),
                    Metric(name="engagementRate"),
                    Metric(name="averageSessionDuration"),
                    Metric(name="screenPageViews"),
                    Metric(name="conversions"),
                ],
                limit=10000,
            )
            return client.run_report(request)

        try:
            response = await loop.run_in_executor(None, _fetch)
            rows = []
            for row in response.rows:
                rows.append({
                    "dimensions": [dv.value for dv in row.dimension_values],
                    "metrics": [mv.value for mv in row.metric_values],
                })
            return {
                "rows": rows,
                "dimension_headers": [dh.name for dh in response.dimension_headers],
                "metric_headers": [mh.name for mh in response.metric_headers],
            }
        except Exception as e:
            logger.error(f"GA4 API error for {self.domain.primary_domain}: {e}")
            raise


class CloudflareAdapter(AnalyticsAdapter):
    """Cloudflare Analytics adapter using GraphQL API."""

    SOURCE = "cloudflare"

    def __init__(self, domain_profile: DomainProfile):
        super().__init__(domain_profile)
        self._client: Optional[httpx.AsyncClient] = None

    async def _get_client(self) -> httpx.AsyncClient:
        """Get authenticated Cloudflare client."""
        if self._client:
            return self._client

        import os
        api_token = os.getenv("CLOUDFLARE_API_TOKEN")
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
        zone_id = self.domain.cloudflare_zone_id or os.getenv("CLOUDFLARE_ZONE_ID")

        if not api_token or not account_id:
            raise ValueError("Cloudflare credentials not configured")

        self._client = httpx.AsyncClient(
            base_url="https://api.cloudflare.com/client/v4",
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
            timeout=30.0,
        )
        return self._client

    async def fetch(self, start_date: datetime, end_date: datetime) -> Dict[str, Any]:
        """Fetch Cloudflare analytics for date range."""
        client = await self._get_client()
        account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")

        # Convert to nanoseconds for Cloudflare API
        start_ns = int(start_date.timestamp() * 1e9)
        end_ns = int(end_date.timestamp() * 1e9)

        query = """
        query($zoneTag: String!, $filter: ZoneHttpRequestsAdaptiveGroupsFilter!) {
            viewer {
                zones(filter: {zoneTag: $zoneTag}) {
                    httpRequestsAdaptiveGroups(
                        limit: 10000
                        filter: $filter
                        orderBy: [date_ASC]
                    ) {
                        dimensions { date }
                        sum { requests bytes cachedRequests threats }
                        avg { responseTime }
                    }
                }
            }
        }
        """

        variables = {
            "zoneTag": self.domain.cloudflare_zone_id,
            "filter": {
                "datetime_geq": start_date.strftime("%Y-%m-%d"),
                "datetime_leq": end_date.strftime("%Y-%m-%d"),
            }
        }

        try:
            response = await client.post("/graphql", json={"query": query, "variables": variables})
            response.raise_for_status()
            data = response.json()

            if data.get("errors"):
                raise ValueError(f"Cloudflare GraphQL errors: {data['errors']}")

            groups = data.get("data", {}).get("viewer", {}).get("zones", [{}])[0].get("httpRequestsAdaptiveGroups", [])
            return {
                "groups": groups,
                "date_range": {"start": start_date.isoformat(), "end": end_date.isoformat()},
            }
        except Exception as e:
            logger.error(f"Cloudflare API error for {self.domain.primary_domain}: {e}")
            raise


class AnalyticsOrchestrator:
    """Orchestrates sync for all configured adapters across domains."""

    def __init__(self):
        self._adapters: Dict[str, AnalyticsAdapter] = {}

    def get_adapter(self, domain: DomainProfile, source: str) -> Optional[AnalyticsAdapter]:
        """Get or create adapter for domain/source."""
        key = f"{domain.id}:{source}"
        if key in self._adapters:
            return self._adapters[key]

        adapter_map = {
            "gsc": GSCAdapter,
            "ga4": GA4Adapter,
            "cloudflare": CloudflareAdapter,
        }

        adapter_class = adapter_map.get(source)
        if not adapter_class:
            return None

        adapter = adapter_class(domain)
        self._adapters[key] = adapter
        return adapter

    async def sync_domain(self, domain: DomainProfile, days_back: int = 7) -> Dict[str, List[AnalyticsSnapshot]]:
        """Sync all configured sources for a domain."""
        results = {}

        # Check which sources are configured
        sources = []
        if domain.gsc_site_url:
            sources.append("gsc")
        if domain.ga4_property_id:
            sources.append("ga4")
        if domain.cloudflare_zone_id:
            sources.append("cloudflare")

        for source in sources:
            adapter = self.get_adapter(domain, source)
            if adapter:
                try:
                    snapshots = await adapter.sync(days_back)
                    results[source] = snapshots
                except Exception as e:
                    logger.error(f"Failed to sync {source} for {domain.primary_domain}: {e}")
                    results[source] = []

        return results

    async def sync_all_domains(self, days_back: int = 7) -> Dict[str, Dict[str, List[AnalyticsSnapshot]]]:
        """Sync all active domains."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(DomainProfile).where(DomainProfile.is_active == True)
            result = await db.execute(stmt)
            domains = result.scalars().all()

        all_results = {}
        for domain in domains:
            all_results[domain.id] = await self.sync_domain(domain, days_back)

        return all_results


# Global orchestrator instance
analytics_orchestrator = AnalyticsOrchestrator()
