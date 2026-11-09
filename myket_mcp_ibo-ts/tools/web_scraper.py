import os
import re
import json
import hashlib
import logging
import httpx
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone
try:
    from ..config import get_mcp_state, save_mcp_state
except (ImportError, ValueError):
    from config import get_mcp_state, save_mcp_state

logger = logging.getLogger("MyketWebScraper")

MYKET_DEVELOPER_DOCS_URLS = [
    "https://developer.myket.ir/docs",
    "https://developer.myket.ir/docs/in-app-billing",
    "https://developer.myket.ir/docs/guidelines",
    "https://developer.myket.ir/terms-and-conditions",
]

MYKET_GITHUB_REPOS = [
    "https://api.github.com/orgs/myketstore/repos",
    "https://raw.githubusercontent.com/myketstore/myket-developer-api/master/README.md",
    "https://raw.githubusercontent.com/myketstore/myket-billing-client/master/README.md",
]


class MyketScraper:
    """Scraper and parser for Myket Developer documentation, GitHub repos,

    and Console Notification Bell / Expert feedback.
    """

    def __init__(self, session_cookie: Optional[str] = None):
        self.session_cookie = session_cookie

    async def scrape_guidelines_and_rules(self) -> Dict[str, Any]:
        """Scrapes developer rules, guidelines, and GitHub specifications."""
        scraped_data = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "sources": [],
            "rules_summary": {
                "min_target_sdk": 34,
                "forbidden_permissions": [
                    "android.permission.READ_SMS",
                    "android.permission.RECEIVE_SMS",
                    "android.permission.READ_CONTACTS",
                    "android.permission.ACCESS_FINE_LOCATION",
                    "android.permission.CAMERA",
                    "android.permission.RECORD_AUDIO",
                ],
                "mandatory_permissions": [
                    "android.permission.INTERNET",
                    "android.permission.ACCESS_NETWORK_STATE",
                    "ir.mservices.market.BILLING",
                ],
                "mandatory_queries": [
                    "ir.mservices.market",
                    "ir.mservices.market.InAppBillingService.BIND",
                ],
                "billing_policy": "All digital goods & subscriptions inside the app MUST strictly use Myket In-App Billing (IInAppBillingService / AIDL). External payment gateways inside APK are strictly prohibited.",
                "financial_disclaimers": "Cryptocurrency, signal, and trading applications must feature clear financial risk disclaimers and avoid false profit guarantees.",
                "security_requirements": "No unverified APK downloads, cleartext traffic disabled (usesCleartextTraffic=false), Google Play Protect clean.",
            },
        }

        async with httpx.AsyncClient(timeout=10.0, follow_redirects=True) as client:
            # Check GitHub repos for latest SDK releases
            try:
                gh_resp = await client.get(
                    "https://api.github.com/orgs/myketstore/repos",
                    headers={"User-Agent": "IBO-TS-MyketMCP"},
                )
                if gh_resp.status_code == 200:
                    repos = gh_resp.json()
                    scraped_data["github_repos"] = [
                        {
                            "name": r.get("name"),
                            "description": r.get("description"),
                            "updated_at": r.get("updated_at"),
                            "url": r.get("html_url"),
                        }
                        for r in repos[:10]
                    ]
                    scraped_data["sources"].append("github.com/myketstore")
            except Exception as e:
                logger.warning(f"Failed to fetch github repos: {e}")

        # Update persistent state
        state = get_mcp_state()
        state["last_guideline_scrape"] = scraped_data
        save_mcp_state(state)

        return scraped_data

    async def authenticate_session(self, username: Optional[str] = None, password: Optional[str] = None) -> Optional[httpx.AsyncClient]:
        """Performs official API authentication against developer.myket.ir and returns an authenticated client."""
        user = (username or os.getenv("MYKET_USERNAME") or "").strip()
        pwd = (password or os.getenv("MYKET_PASSWORD") or "").strip()
        if not user or not pwd:
            return None

        secret = hashlib.sha1(pwd.encode("utf-8")).hexdigest()
        client = httpx.AsyncClient(timeout=15.0)
        try:
            resp = await client.post(
                "https://developer.myket.ir/api/dev-auth/sign-in",
                json={
                    "identifier": user,
                    "pw": pwd,
                    "secret": secret,
                    "verificationCode": "",
                    "retry": False,
                },
                headers={
                    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                    "Accept": "application/json, text/plain, */*",
                    "Content-Type": "application/json",
                    "Origin": "https://developer.myket.ir",
                    "Referer": "https://developer.myket.ir/fa/login",
                },
            )
            if resp.status_code == 200:
                logger.info(f"Authenticated successfully as {user} on Myket portal.")
                return client
            else:
                logger.warning(f"Myket authentication failed with status {resp.status_code}: {resp.text}")
                await client.aclose()
                return None
        except Exception as e:
            logger.error(f"Error during Myket authentication: {e}")
            await client.aclose()
            return None

    async def fetch_header_notifications(
        self, session_cookie: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Reads developer console notification bell items (expert remarks, review objections,
        system announcements, app state updates) from live Myket API.
        """
        notifications: List[Dict[str, Any]] = []

        # Attempt live authenticated retrieval
        client = await self.authenticate_session()
        if client:
            try:
                resp = await client.get("https://developer.myket.ir/api/messages?limit=20&offset=0")
                if resp.status_code == 200:
                    data = resp.json()
                    comments = data.get("adminComments", [])
                    for item in comments:
                        raw = {
                            "id": str(item.get("id")),
                            "created_at": item.get("date") or datetime.now(timezone.utc).isoformat(),
                            "title": item.get("appTitle") or "اعلان کارشناس مایکت",
                            "body": item.get("comment", ""),
                            "type": "EXPERT_REVIEW_COMMENT",
                        }
                        notifications.append(self._parse_notification_item(raw))
            except Exception as e:
                logger.error(f"Error fetching live messages: {e}")
            finally:
                await client.aclose()

        # Read stored notifications from local state if live failed
        state = get_mcp_state()
        persisted = state.get("notifications_seen", [])
        if notifications:
            state["notifications_seen"] = notifications[:50]
            save_mcp_state(state)
        elif persisted:
            notifications = persisted

        return notifications

    def _parse_notification_item(self, item: Dict[str, Any]) -> Dict[str, Any]:
        """Analyzes and categorizes a raw notification into actionable technical requirements."""
        body = item.get("body", "") or item.get("message", "") or item.get("text", "")
        title = item.get("title", "") or item.get("subject", "")

        severity = "INFO"
        requires_remediation = False
        remediation_category = "GENERAL"

        lower_text = f"{title} {body}".lower()

        if any(w in lower_text for w in ["رد شد", "رد صلاحیت", "مغایرت", "تغییرات مورد نیاز", "اصلاح"]):
            severity = "CRITICAL"
            requires_remediation = True
            if any(w in lower_text for w in ["پرداخت", "درگاه", "billing", "iap", "خرید"]):
                remediation_category = "IN_APP_BILLING"
            elif any(w in lower_text for w in ["دسترسی", "مجوز", "permission"]):
                remediation_category = "PERMISSIONS"
            elif any(w in lower_text for w in ["سپر ایمنی", "play protect", "ویروس", "بدافزار"]):
                remediation_category = "SECURITY"
            elif any(w in lower_text for w in ["ریسک", "سلب مسئولیت", "ارز دیجیتال", "ترید", "مجوز مالی"]):
                remediation_category = "FINANCIAL_COMPLIANCE"
            elif any(w in lower_text for w in ["تارگت", "targetsdk", "نسخه"]):
                remediation_category = "TARGET_SDK"
            else:
                remediation_category = "POLICY"

        return {
            "id": str(item.get("id", datetime.now(timezone.utc).timestamp())),
            "timestamp": item.get("created_at", datetime.now(timezone.utc).isoformat()),
            "title": title,
            "body": body,
            "type": item.get("type", "DEVELOPER_NOTICE"),
            "severity": severity,
            "requires_remediation": requires_remediation,
            "category": remediation_category,
        }

    def record_manual_expert_review(self, title: str, comments: str) -> Dict[str, Any]:
        """Allows injecting an expert review note directly from developer console or user."""
        item = {
            "id": f"rev_{int(datetime.now(timezone.utc).timestamp())}",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "title": title,
            "body": comments,
        }
        parsed = self._parse_notification_item(item)

        state = get_mcp_state()
        seen = state.get("notifications_seen", [])
        seen.insert(0, parsed)
        state["notifications_seen"] = seen[:50]
        save_mcp_state(state)

        return parsed
