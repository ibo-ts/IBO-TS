import logging
from typing import Dict, Any
try:
    from ..tools.code_auditor import MyketCodeAuditor
except (ImportError, ValueError):
    from tools.code_auditor import MyketCodeAuditor

logger = logging.getLogger("ComplianceOfficerSubAgent")


class ComplianceOfficerSubAgent:
    """Sub-Agent responsible for executing deep compliance audits across

    the IBO-TS repository against Myket developer regulations and Android security best practices.
    """

    def __init__(self):
        self.auditor = MyketCodeAuditor()

    def run_compliance_audit(self) -> Dict[str, Any]:
        """Runs the audit suite and produces structured diagnostics."""
        results = self.auditor.audit_all()
        return {
            "status": "success",
            "compliance_score": results["compliance_score"],
            "overall_status": results["overall_status"],
            "issue_count": len(results["issues"]),
            "issues": results["issues"],
            "recommendations": results["recommendations"],
            "details": {
                "manifest": results["manifest_audit"],
                "gradle": results["gradle_audit"],
                "billing": results["billing_audit"],
                "disclaimers": results["disclaimers_audit"],
            },
        }
