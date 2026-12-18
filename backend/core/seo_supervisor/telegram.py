"""SEO Supervisor Telegram Reporter — Durable queue with separate SEO/GEO/AEO identities."""

from __future__ import annotations
import asyncio
import uuid
import json
import logging
from datetime import datetime, timezone, timedelta
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

import httpx

from core.vault.database import async_session
from core.seo_supervisor.models import (
    DomainProfile, CrawlRun, SEOIssue, TelegramReportQueue, HealthCheck
)
from core.config import settings

logger = logging.getLogger(__name__)


@dataclass
class TelegramConfig:
    bot_token: str
    channel_id: Optional[str] = None
    enabled: bool = True
    api_url: str = "https://api.telegram.org/bot"


class TelegramReporter:
    """Durable Telegram report delivery with separate streams."""

    def __init__(self, config: TelegramConfig):
        self.config = config
        self._running = False
        self._client: Optional[httpx.AsyncClient] = None
        self._delivery_task: Optional[asyncio.Task] = None

    async def start(self) -> None:
        """Start the delivery worker."""
        if not self.config.enabled or not self.config.bot_token:
            logger.warning("Telegram reporter disabled or not configured")
            return

        self._running = True
        self._client = httpx.AsyncClient(
            base_url=f"{self.config.api_url}{self.config.bot_token}",
            timeout=30.0,
        )
        self._delivery_task = asyncio.create_task(self._delivery_loop())
        logger.info("Telegram reporter started")

    async def stop(self) -> None:
        """Stop the delivery worker."""
        self._running = False
        if self._delivery_task:
            self._delivery_task.cancel()
            try:
                await self._delivery_task
            except asyncio.CancelledError:
                pass
        if self._client:
            await self._client.aclose()
        logger.info("Telegram reporter stopped")

    async def _delivery_loop(self) -> None:
        """Process queued messages."""
        while self._running:
            try:
                await self._process_queue()
            except Exception as e:
                logger.error(f"Telegram delivery loop error: {e}")
            await asyncio.sleep(5)  # Check queue every 5 seconds

    async def _process_queue(self) -> None:
        """Send pending messages."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(TelegramReportQueue).where(
                TelegramReportQueue.status.in_(["queued", "sending"]),
                TelegramReportQueue.attempts < TelegramReportQueue.max_attempts
            ).order_by(
                TelegramReportQueue.priority.desc(),
                TelegramReportQueue.created_at.asc()
            ).limit(10)
            result = await db.execute(stmt)
            messages = result.scalars().all()

            for msg in messages:
                await self._send_message(msg)

    async def _send_message(self, msg: TelegramReportQueue) -> None:
        """Send a single message with retry logic."""
        if not self._client:
            return

        msg.status = "sending"
        msg.attempts += 1
        msg.last_attempt_at = datetime.now(timezone.utc)

        try:
            chat_id = msg.telegram_chat_id or self.config.channel_id
            if not chat_id:
                msg.status = "failed"
                msg.last_error = "No chat_id configured"
                await self._save_message(msg)
                return

            payload = {
                "chat_id": chat_id,
                "text": msg.body,
                "parse_mode": msg.parse_mode,
                "disable_web_page_preview": True,
            }

            response = await self._client.post("/sendMessage", json=payload)
            response.raise_for_status()
            data = response.json()

            if data.get("ok"):
                msg.status = "sent"
                msg.sent_at = datetime.now(timezone.utc)
                msg.telegram_message_id = str(data.get("result", {}).get("message_id"))
                logger.info(f"Telegram message sent: {msg.report_type} for {msg.domain_profile_id}")
            else:
                raise ValueError(f"Telegram API error: {data}")

        except Exception as e:
            msg.last_error = str(e)
            if msg.attempts >= msg.max_attempts:
                msg.status = "dead_letter"
                logger.error(f"Telegram message dead-lettered after {msg.attempts} attempts: {e}")
            else:
                msg.status = "queued"
                # Exponential backoff
                await asyncio.sleep(min(2 ** msg.attempts, 60))

        await self._save_message(msg)

    async def _save_message(self, msg: TelegramReportQueue) -> None:
        """Persist message state."""
        async with async_session() as db:
            from sqlalchemy import select
            stmt = select(TelegramReportQueue).where(TelegramReportQueue.id == msg.id)
            result = await db.execute(stmt)
            existing = result.scalar_one_or_none()
            if existing:
                existing.status = msg.status
                existing.attempts = msg.attempts
                existing.last_attempt_at = msg.last_attempt_at
                existing.last_error = msg.last_error
                existing.telegram_message_id = msg.telegram_message_id
                existing.sent_at = msg.sent_at
            else:
                db.add(msg)
            await db.commit()


class SEOReportGenerator:
    """Generates formatted reports for SEO/GEO/AEO streams."""

    @staticmethod
    def generate_executive_summary(
        domain: DomainProfile,
        crawl_run: CrawlRun,
        issues: List[SEOIssue],
    ) -> str:
        """Generate executive summary report."""
        total_issues = sum([
            crawl_run.issues_critical,
            crawl_run.issues_high,
            crawl_run.issues_medium,
            crawl_run.issues_low,
            crawl_run.issues_info,
        ])

        lines = [
            f"📊 <b>IBO-TS | SEO REPORT</b>",
            f"🌐 Domain: <b>{domain.primary_domain}</b> ({domain.name})",
            f"🆔 Run ID: <code>{crawl_run.id[:8]}</code>",
            f"⏱ Type: {crawl_run.crawl_type} | {crawl_run.started_at.strftime('%Y-%m-%d %H:%M')} – {crawl_run.completed_at.strftime('%H:%M') if crawl_run.completed_at else 'N/A'} UTC",
            f"📈 Status: {crawl_run.status.upper()}",
            "",
            f"📄 <b>Crawl Summary</b>",
            f"  • Discovered: {crawl_run.urls_discovered}",
            f"  • Crawled: {crawl_run.urls_crawled}",
            f"  • Failed: {crawl_run.urls_failed}",
            f"  • New URLs: {crawl_run.urls_new}",
            "",
            f"🔍 <b>Issues ({total_issues} total)</b>",
            f"  🔴 Critical: {crawl_run.issues_critical}",
            f"  🟠 High: {crawl_run.issues_high}",
            f"  🟡 Medium: {crawl_run.issues_medium}",
            f"  🟢 Low: {crawl_run.issues_low}",
            f"  ⚪ Info: {crawl_run.issues_info}",
            "",
        ]

        # Top issues by severity
        critical_issues = [i for i in issues if i.severity == "critical"][:5]
        if critical_issues:
            lines.append("🔴 <b>Top Critical Issues:</b>")
            for issue in critical_issues:
                lines.append(f"  • {issue.title} (<code>{issue.sample_url[:80]}</code>)")

        high_issues = [i for i in issues if i.severity == "high"][:5]
        if high_issues:
            lines.append("🟠 <b>Top High Issues:</b>")
            for issue in high_issues:
                lines.append(f"  • {issue.title} (<code>{issue.sample_url[:80]}</code>)")

        lines.extend([
            "",
            f"🔄 <b>Changes vs Previous Run</b>",
            f"  • New: {crawl_run.issues_new}",
            f"  • Resolved: {crawl_run.issues_resolved}",
            f"  • Regressed: {crawl_run.issues_regressed}",
        ])

        return "\n".join(lines)

    @staticmethod
    def generate_geo_report(
        domain: DomainProfile,
        crawl_run: CrawlRun,
        issues: List[SEOIssue],
    ) -> str:
        """Generate GEO-specific report."""
        geo_issues = [i for i in issues if i.category == "geo"]

        lines = [
            f"🤖 <b>IBO-TS | GEO REPORT</b>",
            f"🌐 Domain: <b>{domain.primary_domain}</b> ({domain.name})",
            f"🆔 Run ID: <code>{crawl_run.id[:8]}</code>",
            f"⏱ {crawl_run.started_at.strftime('%Y-%m-%d %H:%M')} UTC",
            "",
            f"🎯 <b>Generative Engine Optimization Findings</b>",
            f"  • Total GEO issues: {len(geo_issues)}",
        ]

        for issue in geo_issues[:10]:
            emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢", "info": "⚪"}.get(issue.severity, "⚪")
            lines.append(f"  {emoji} {issue.title}")

        if not geo_issues:
            lines.append("  ✅ No GEO issues detected")

        lines.extend([
            "",
            "📋 <b>Key GEO Checks:</b>",
            "  • AI crawler access (GPTBot, ClaudeBot, PerplexityBot, Google-Extended)",
            "  • llms.txt presence and quality",
            "  • Entity clarity and structured data for AI",
            "  • Content extractability for answer engines",
        ])

        return "\n".join(lines)

    @staticmethod
    def generate_aeo_report(
        domain: DomainProfile,
        crawl_run: CrawlRun,
        issues: List[SEOIssue],
    ) -> str:
        """Generate AEO-specific report."""
        aeo_issues = [i for i in issues if i.category == "aeo"]

        lines = [
            f"💡 <b>IBO-TS | AEO REPORT</b>",
            f"🌐 Domain: <b>{domain.primary_domain}</b> ({domain.name})",
            f"🆔 Run ID: <code>{crawl_run.id[:8]}</code>",
            f"⏱ {crawl_run.started_at.strftime('%Y-%m-%d %H:%M')} UTC",
            "",
            f"❓ <b>Answer Engine Optimization Findings</b>",
            f"  • Total AEO issues: {len(aeo_issues)}",
        ]

        for issue in aeo_issues[:10]:
            emoji = {"critical": "🔴", "high": "🟠", "medium": "🟡", "low": "🟢", "info": "⚪"}.get(issue.severity, "⚪")
            lines.append(f"  {emoji} {issue.title}")

        if not aeo_issues:
            lines.append("  ✅ No AEO issues detected")

        lines.extend([
            "",
            "📋 <b>Key AEO Checks:</b>",
            "  • Direct answer quality and formatting",
            "  • FAQ/How-to schema eligibility",
            "  • Question intent coverage",
            "  • Persian/English answer naturalness",
        ])

        return "\n".join(lines)

    @staticmethod
    def generate_alert(
        domain: DomainProfile,
        crawl_run: CrawlRun,
        alert_type: str,
        message: str,
    ) -> str:
        """Generate critical alert message."""
        return (
            f"🚨 <b>IBO-TS | SEO ALERT</b>\n"
            f"🌐 Domain: <b>{domain.primary_domain}</b>\n"
            f"🆔 Run: <code>{crawl_run.id[:8]}</code>\n"
            f"⚠️ Type: {alert_type}\n"
            f"📝 {message}\n"
            f"⏱ {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M:%S')} UTC"
        )


async def queue_report(
    report_type: str,
    domain: DomainProfile,
    crawl_run: CrawlRun,
    issues: List[SEOIssue],
    priority: int = 0,
) -> None:
    """Queue a report for delivery."""
    generator = SEOReportGenerator()

    if report_type == "executive":
        body = generator.generate_executive_summary(domain, crawl_run, issues)
        subject = f"SEO Report - {domain.primary_domain}"
    elif report_type == "geo":
        body = generator.generate_geo_report(domain, crawl_run, issues)
        subject = f"GEO Report - {domain.primary_domain}"
    elif report_type == "aeo":
        body = generator.generate_aeo_report(domain, crawl_run, issues)
        subject = f"AEO Report - {domain.primary_domain}"
    else:
        return

    msg = TelegramReportQueue(
        id=str(uuid.uuid4()),
        report_type=report_type,
        domain_profile_id=domain.id,
        crawl_run_id=crawl_run.id,
        priority=priority,
        subject=subject,
        body=body,
    )

    async with async_session() as db:
        db.add(msg)
        await db.commit()


async def queue_alert(
    domain: DomainProfile,
    crawl_run: CrawlRun,
    alert_type: str,
    message: str,
) -> None:
    """Queue a critical alert for immediate delivery."""
    generator = SEOReportGenerator()
    body = generator.generate_alert(domain, crawl_run, alert_type, message)

    msg = TelegramReportQueue(
        id=str(uuid.uuid4()),
        report_type="alert",
        domain_profile_id=domain.id,
        crawl_run_id=crawl_run.id,
        priority=100,  # Highest priority
        subject=f"🚨 ALERT: {alert_type}",
        body=body,
    )

    async with async_session() as db:
        db.add(msg)
        await db.commit()


# Global reporter instance
telegram_config = TelegramConfig(
    bot_token=getattr(settings, 'TELEGRAM_BOT_TOKEN', ''),
    channel_id=getattr(settings, 'TELEGRAM_CHANNEL_ID', None),
    enabled=getattr(settings, 'TELEGRAM_ENABLED', False),
)
telegram_reporter = TelegramReporter(telegram_config)
