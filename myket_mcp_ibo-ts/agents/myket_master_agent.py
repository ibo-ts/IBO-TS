import logging
from typing import Dict, Any, Optional, List
try:
    from .notification_watcher_subagent import NotificationWatcherSubAgent
    from .compliance_officer_subagent import ComplianceOfficerSubAgent
    from .remediation_patcher_subagent import RemediationPatcherSubAgent
    from .publishing_pipeline_subagent import PublishingPipelineSubAgent
    from ..tools.web_scraper import MyketScraper
except (ImportError, ValueError):
    from agents.notification_watcher_subagent import NotificationWatcherSubAgent
    from agents.compliance_officer_subagent import ComplianceOfficerSubAgent
    from agents.remediation_patcher_subagent import RemediationPatcherSubAgent
    from agents.publishing_pipeline_subagent import PublishingPipelineSubAgent
    from tools.web_scraper import MyketScraper

logger = logging.getLogger("MyketMasterAgent")


class MyketMasterAgent:
    """Master Super-Agent orchestrating full Myket compliance, notification monitoring,

    expert feedback remediation, and API publishing for IBO-TS.
    """

    def __init__(self, api_key: Optional[str] = None, session_cookie: Optional[str] = None):
        self.notification_watcher = NotificationWatcherSubAgent(session_cookie=session_cookie)
        self.compliance_officer = ComplianceOfficerSubAgent()
        self.remediation_patcher = RemediationPatcherSubAgent()
        self.publishing_pipeline = PublishingPipelineSubAgent(api_key=api_key)
        self.scraper = MyketScraper(session_cookie=session_cookie)

    async def execute_full_lifecycle_review(
        self, session_cookie: Optional[str] = None, auto_fix: bool = True
    ) -> Dict[str, Any]:
        """Executes a full lifecycle review:

        1. Polls header notification bell & reviewer objections.
        2. Scrapes latest Myket rules & guidelines.
        3. Audits IBO-TS codebase against 100% of rules.
        4. (Optional) Applies surgical compliant remediations.
        5. Reports post-audit compliance score.
        """
        # Step 1: Notifications
        notif_report = await self.notification_watcher.check_bell_notifications(session_cookie)

        # Step 2: Guidelines refresh
        guidelines = await self.scraper.scrape_guidelines_and_rules()

        # Step 3: Initial audit
        audit_pre = self.compliance_officer.run_compliance_audit()

        # Step 4: Remediation if requested or critical issues found
        remediation_res = None
        audit_post = audit_pre
        if auto_fix:
            remediation_res = self.remediation_patcher.fix_all_violations()
            audit_post = self.compliance_officer.run_compliance_audit()

        return {
            "status": "success",
            "lifecycle_state": "COMPLETED",
            "compliance_score_initial": audit_pre["compliance_score"],
            "compliance_score_final": audit_post["compliance_score"],
            "critical_notifications": notif_report["critical_alerts"],
            "remediation_summary": remediation_res,
            "final_audit": audit_post,
            "guidelines_scraped": guidelines["rules_summary"],
        }
