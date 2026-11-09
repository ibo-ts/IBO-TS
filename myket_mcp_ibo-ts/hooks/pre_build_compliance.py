"""
Pre-Build Compliance Hook
=========================
Executes automated pre-flight checks before building release APK/AAB.
Ensures zero compliance errors reach Myket reviewers.
"""
import sys
from ..tools.code_auditor import MyketCodeAuditor


def run_pre_build_check() -> bool:
    auditor = MyketCodeAuditor()
    results = auditor.audit_all()

    print("\n[HOOK] Running Myket Pre-Build Compliance Check...")
    print(f"Compliance Score: {results['compliance_score']}/100 | Status: {results['overall_status']}")

    if results["issues"]:
        print("\n[CRITICAL ISSUES DETECTED]:")
        for idx, issue in enumerate(results["issues"], 1):
            print(f"  {idx}. {issue}")
        print("\nBuild aborted to prevent store rejection. Run remediation first.")
        return False

    print("[SUCCESS] Codebase 100% compliant with Myket requirements. Proceeding to build.")
    return True


if __name__ == "__main__":
    success = run_pre_build_check()
    sys.exit(0 if success else 1)

