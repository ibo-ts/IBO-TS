"""
On Notification Event Hook
==========================
Triggered when a review objection, rejection, or developer console alert is detected.
"""
from typing import Dict, Any
from ..tools.code_remediator import MyketCodeRemediator


def on_notification_received(notification: Dict[str, Any], auto_remediate: bool = True) -> Dict[str, Any]:
    print(f"\n[EVENT] Notification received: {notification.get('title')}")
    print(f"Severity: {notification.get('severity')} | Category: {notification.get('category')}")

    remediation_result = None
    if auto_remediate and notification.get("requires_remediation"):
        print("[ACTION] Triggering automated surgical remediation...")
        remediator = MyketCodeRemediator()
        remediation_result = remediator.apply_standard_myket_fixes()
        print(f"[REMEDIATION APPLIED] {remediation_result.get('count')} fixes applied.")

    return {
        "notification_id": notification.get("id"),
        "handled": True,
        "remediation": remediation_result,
    }

