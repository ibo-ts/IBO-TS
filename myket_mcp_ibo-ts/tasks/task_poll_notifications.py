"""
Scheduled Task: Poll Myket Notifications
========================================
Periodically queries the notification bell from developer console and dispatches review events.
"""
import asyncio
from ..tools.web_scraper import MyketScraper
from ..hooks.on_notification_event import on_notification_received


async def poll_myket_notifications(session_cookie: str = None, interval_seconds: int = 300):
    scraper = MyketScraper(session_cookie=session_cookie)
    print(f"[TASK] Starting Myket notification polling (Interval: {interval_seconds}s)...")

    while True:
        try:
            notifications = await scraper.fetch_header_notifications(session_cookie)
            for notif in notifications:
                if notif.get("requires_remediation"):
                    on_notification_received(notif, auto_remediate=True)
        except Exception as e:
            print(f"[POLL ERROR] {e}")

        await asyncio.sleep(interval_seconds)


if __name__ == "__main__":
    asyncio.run(poll_myket_notifications())

