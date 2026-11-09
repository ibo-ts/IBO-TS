import logging
from typing import Dict, Any, List, Optional
try:
    from ..tools.web_scraper import MyketScraper
except (ImportError, ValueError):
    from tools.web_scraper import MyketScraper

logger = logging.getLogger("NotificationWatcherSubAgent")


class NotificationWatcherSubAgent:
    """Sub-Agent responsible for monitoring, reading, and triaging notifications from

    the Myket Developer Console Header Notification Bell and Tickets.
    """

    def __init__(self, session_cookie: Optional[str] = None):
        self.scraper = MyketScraper(session_cookie=session_cookie)

    async def check_bell_notifications(self, session_cookie: Optional[str] = None) -> Dict[str, Any]:
        """Scrapes and parses notifications from the header bell."""
        notifications = await self.scraper.fetch_header_notifications(session_cookie)
        critical_alerts = [n for n in notifications if n.get("severity") == "CRITICAL" or n.get("requires_remediation")]

        return {
            "status": "success",
            "total_notifications": len(notifications),
            "critical_alerts_count": len(critical_alerts),
            "critical_alerts": critical_alerts,
            "all_notifications": notifications,
        }

    def ingest_manual_review_rejection(self, title: str, comments: str) -> Dict[str, Any]:
        """Ingests reviewer comments directly when manually provided by developer or console."""
        parsed = self.scraper.record_manual_expert_review(title, comments)
        return {
            "status": "success",
            "message": "Reviewer comment recorded and parsed into actionable remediation task.",
            "parsed_notification": parsed,
        }
