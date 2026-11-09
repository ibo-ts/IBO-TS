"""
Scheduled / On-Demand Task: Full Compliance Audit
=================================================
Performs a comprehensive audit and emits structured JSON report.
"""
import json
from ..tools.code_auditor import MyketCodeAuditor


def run_audit_task():
    auditor = MyketCodeAuditor()
    report = auditor.audit_all()
    print(json.dumps(report, indent=2, ensure_ascii=False))
    return report


if __name__ == "__main__":
    run_audit_task()

