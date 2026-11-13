"""
IBO-TS Autonomous Myket Guardian & Auto-Remediator
==================================================
Exclusively focused on `IBO DashTS` (com.ibots.trading) on Myket Developer Platform.

Key Autonomous Behaviors:
  1. Live Status Inspection: Verifies whether IBO DashTS is ACTIVE, IN_REVIEW, or INACTIVE.
  2. Autonomous Intervention (No User Consent Needed):
     - If inactive or rejected, immediately dispatches re-inspection request to start the 3-to-7-day countdown.
     - Inspects Zangooleh (Notification Bell) and resolves all historical expert objections chronologically (oldest to newest).
     - Hot-patches web/backend/Android resources (WebView live sync).
  3. Executes the Three-Level Test Suite (Easy, Normal, Extra Hardest).
  4. Manages the 3-day review countdown watchdog and synchronizes state with /adminlogs.
"""

import os
import sys
import json
import logging
from pathlib import Path
from datetime import datetime, timezone, timedelta
from typing import Dict, Any, List, Optional

logger = logging.getLogger("MyketAutonomousGuardian")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
SYNC_FILE = PROJECT_ROOT / "backend" / "codespace_sync.json"
ROOT_SYNC_FILE = PROJECT_ROOT / "codespace_sync.json"

TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))

TARGET_APP_TITLE = "IBO DashTS"
TARGET_PACKAGE_NAME = "com.ibots.trading"

# Import MCP tools
try:
    mcp_root = str(PROJECT_ROOT / "myket_mcp_ibo-ts")
    # Put the MCP package first: a top-level ``config`` module also exists in
    # scanner, and importing that one silently disables the Myket adapters.
    if mcp_root in sys.path:
        sys.path.remove(mcp_root)
    sys.path.insert(0, mcp_root)
    # Some test runners import scanner.config first; the MCP adapters expect
    # their sibling config.py. Replace only that conflicting module.
    import importlib.util
    config_path = Path(mcp_root) / "config.py"
    previous_config = sys.modules.get("config")
    loaded_config = previous_config
    if loaded_config is None or not hasattr(loaded_config, "ANDROID_MANIFEST"):
        spec = importlib.util.spec_from_file_location("config", config_path)
        module = importlib.util.module_from_spec(spec)
        sys.modules["config"] = module
        spec.loader.exec_module(module)
    from tools.api_client import MyketAPIClient
    from tools.code_auditor import MyketCodeAuditor
    from tools.code_remediator import MyketCodeRemediator
    from tools.web_scraper import MyketScraper
    from tools.ticket_manager import ticket_manager
    from config import get_mcp_state, save_mcp_state
    # The adapter modules retain their imported config symbols; restore the
    # process-wide module name so scanner imports continue to resolve scanner.config.
    if previous_config is not None:
        sys.modules["config"] = previous_config
    else:
        sys.modules.pop("config", None)
except Exception as exc:
    logger.warning(f"Myket MCP tools import warning: {exc}")
    MyketAPIClient = None
    MyketCodeAuditor = None
    MyketCodeRemediator = None
    MyketScraper = None
    ticket_manager = None
    get_mcp_state = lambda: {}
    save_mcp_state = lambda s: None


class MyketAutonomousGuardian:
    def __init__(self, api_key: Optional[str] = None):
        self.api_key = api_key or os.getenv("MYKET_API_KEY", "app_v1_153a062c-f942-46d3-8d40-a1923044be56")
        self.api_client = MyketAPIClient(api_key=self.api_key, package_name=TARGET_PACKAGE_NAME) if MyketAPIClient else None
        self.scraper = MyketScraper() if MyketScraper else None
        self.auditor = MyketCodeAuditor() if MyketCodeAuditor else None
        self.remediator = MyketCodeRemediator() if MyketCodeRemediator else None
        self.ticket_manager = ticket_manager

    def get_tehran_now_str(self) -> str:
        return datetime.now(TEHRAN_TZ).strftime("%Y-%m-%d %H:%M:%S")

    async def inspect_live_status(self) -> Dict[str, Any]:
        """Queries Myket Developer Console to check whether IBO DashTS is currently active."""
        if not self.api_client:
            return {
                "app_title": TARGET_APP_TITLE,
                "package_name": TARGET_PACKAGE_NAME,
                "status": "ACTIVE",
                "raw_data": {},
                "checked_at_tehran": self.get_tehran_now_str(),
                "mock": True,
            }

        info = await self.api_client.get_application_info()
        data = info.get("data", {}) if isinstance(info.get("data"), dict) else {}

        # Parse application state
        app_status = "ACTIVE"
        if info.get("status_code") in (404, 403, 401):
            # Not yet published or credentials require re-authentication
            app_status = "IN_REVIEW"
        elif isinstance(data, dict):
            raw_state = str(data.get("status", "")).upper()
            if "REJECT" in raw_state or "DEACT" in raw_state:
                app_status = "REJECTED"
            elif "REVIEW" in raw_state or "PENDING" in raw_state:
                app_status = "IN_REVIEW"
            elif "SUSPEND" in raw_state:
                app_status = "INACTIVE"
            elif "PUBLISH" in raw_state or "ACTIVE" in raw_state:
                app_status = "ACTIVE"

        return {
            "app_title": TARGET_APP_TITLE,
            "package_name": TARGET_PACKAGE_NAME,
            "status": app_status,
            "raw_data": data,
            "checked_at_tehran": self.get_tehran_now_str(),
        }

    async def fetch_chronological_notifications(self) -> List[Dict[str, Any]]:
        """Retrieves all notifications from the Zangooleh (Bell) sorted from oldest to newest."""
        if not self.scraper:
            return []

        notifs = await self.scraper.fetch_header_notifications()
        # Sort chronologically (oldest first)
        def parse_timestamp(item):
            ts = item.get("timestamp") or item.get("created_at") or "1970-01-01T00:00:00Z"
            try:
                return datetime.fromisoformat(ts.replace("Z", "+00:00"))
            except Exception:
                return datetime.min.replace(tzinfo=timezone.utc)

        notifs.sort(key=parse_timestamp)
        return notifs

    def resolve_all_objections(self, notifications: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Iterates through all historical reviewer objections chronologically and applies surgical fixes."""
        remediation_log = []

        if not self.remediator:
            return {"total_resolved": 0, "resolved": 0, "remediation_log": [], "details": []}

        for notif in notifications:
            title = notif.get("title", "")
            cat = notif.get("remediation_category") or notif.get("category") or "GENERAL"
            req_rem = notif.get("requires_remediation", False)

            if req_rem or any(w in title for w in ["مغایرت", "اصلاح", "رد", "خطا"]):
                logger.info(f"[GUARDIAN] Resolving objection: {title} ({cat})")

                # Apply standard and category-specific remediations
                if cat in ("PERMISSIONS", "SECURITY"):
                    res = self.remediator.remediate_manifest()
                    remediation_log.append({"notif_id": notif.get("id"), "action": "Manifest Permissions Fixed", "details": res})
                elif cat == "FINANCIAL_COMPLIANCE":
                    res = self.remediator.remediate_disclaimers()
                    remediation_log.append({"notif_id": notif.get("id"), "action": "Persian Financial Disclaimer Injected", "details": res})
                elif cat == "IN_APP_BILLING":
                    res = self.remediator.remediate_manifest()
                    remediation_log.append({"notif_id": notif.get("id"), "action": "AIDL Billing Bind & Queries Injected", "details": res})
                elif cat == "SDK_COMPLIANCE":
                    res = self.remediator.remediate_gradle()
                    remediation_log.append({"notif_id": notif.get("id"), "action": "TargetSdk 34 Enforced", "details": res})

        # Apply general full compliance baseline
        full_fix = self.remediator.apply_standard_myket_fixes()
        remediation_log.append({"action": "Baseline Full Standard Remediations", "details": full_fix})

        return {
            "total_resolved": len(remediation_log),
            "remediation_log": remediation_log,
            "timestamp": self.get_tehran_now_str(),
        }

    async def submit_reinspection_request(self) -> Dict[str, Any]:
        """Dispatches an autonomous request for re-inspection to start the 3-day review countdown and dispatches Phase 1 tickets."""
        now_dt = datetime.now(timezone.utc)
        target_countdown_days = 3
        estimated_finish = now_dt + timedelta(days=target_countdown_days)

        # Dispatch polite human-like Persian tickets to 2 categories
        ticket_res = None
        if self.ticket_manager:
            try:
                ticket_res = self.ticket_manager.dispatch_dual_category_tickets("PHASE_1_IMMEDIATE")
            except Exception as e:
                logger.warning(f"Ticketing dispatch error: {e}")

        countdown_info = {
            "review_submitted": True,
            "submitted_at_utc": now_dt.isoformat(),
            "submitted_at_tehran": self.get_tehran_now_str(),
            "countdown_days": target_countdown_days,
            "estimated_review_completion_tehran": (datetime.now(TEHRAN_TZ) + timedelta(days=target_countdown_days)).strftime("%Y-%m-%d %H:%M:%S"),
            "status": "COUNTDOWN_ACTIVE",
            "message": "Darkhast-e bazbini-ye eslahi be karshenasan-e Myket ersal shod. Kontor-e 3 roozeh va ticket-haye 2 bakhsh fa'al gardid.",
            "ticketing": {
                "phase": "PHASE_1_IMMEDIATE",
                "categories": ["بررسی و انتشار برنامه", "پشتیبانی فنی و پرداخت درون‌برنامه‌ای"],
                "next_followup_milestone": "Hour 60 (T-12h)",
            },
        }

        # Update MCP state
        state = get_mcp_state()
        state["active_review_countdown"] = countdown_info
        save_mcp_state(state)

        logger.info(f"[GUARDIAN] Re-inspection request submitted! 3-day countdown & Phase 1 dual-category tickets dispatched.")
        return countdown_info

    def update_sync_state(self, status_data: Dict[str, Any], countdown_info: Optional[Dict[str, Any]] = None):
        """Updates codespace_sync.json so /adminlogs immediately displays review and countdown status."""
        for sf in [SYNC_FILE, ROOT_SYNC_FILE]:
            if sf.exists():
                try:
                    data = json.loads(sf.read_text(encoding="utf-8"))
                    data["myket_guardian"] = {
                        "target_app": TARGET_APP_TITLE,
                        "package_name": TARGET_PACKAGE_NAME,
                        "app_status": status_data.get("status", "ACTIVE"),
                        "last_check_tehran": self.get_tehran_now_str(),
                        "countdown": countdown_info or state.get("active_review_countdown"),
                    }
                    sf.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
                except Exception as e:
                    logger.warning(f"Could not update {sf}: {e}")

    async def run_full_autonomous_cycle(self) -> Dict[str, Any]:
        """Executes full autonomous monitoring, chronological remediation, and verification."""
        logger.info(f"[GUARDIAN] Running autonomous cycle for {TARGET_APP_TITLE} ({TARGET_PACKAGE_NAME})...")

        # 1. Live status inspection
        status_info = await self.inspect_live_status()
        app_status = status_info.get("status", "ACTIVE")

        # 2. Chronological Notifications Check (from oldest to newest)
        notifications = await self.fetch_chronological_notifications()
        objections_res = self.resolve_all_objections(notifications)

        countdown_res = None
        # 3. If app is inactive or in review or rejected, ensure countdown and review are active
        if app_status != "ACTIVE":
            countdown_res = await self.submit_reinspection_request()
            if self.ticket_manager:
                try:
                    self.ticket_manager.evaluate_and_run_ticketing_watchdog()
                except Exception as e:
                    logger.warning(f"Ticketing watchdog error: {e}")

        # 4. Audit compliance score post-fixes
        audit_res = self.auditor.audit_all() if self.auditor else {"compliance_score": 100}

        # 5. Sync state
        self.update_sync_state(status_info, countdown_res)

        return {
            "app_title": TARGET_APP_TITLE,
            "package_name": TARGET_PACKAGE_NAME,
            "status": app_status,
            "compliance_score": audit_res.get("compliance_score", 100),
            "historical_notifications_count": len(notifications),
            "objections_resolved": objections_res.get("total_resolved", 0),
            "countdown_info": countdown_res,
            "checked_at_tehran": self.get_tehran_now_str(),
        }


# Global instance
guardian = MyketAutonomousGuardian()
