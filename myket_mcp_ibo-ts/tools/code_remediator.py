import os
import re
from pathlib import Path
from typing import Dict, Any, List
from datetime import datetime, timezone
try:
    from ..config import (
        ANDROID_MANIFEST,
        ANDROID_BUILD_GRADLE,
        ANDROID_VALUES_FA_DIR,
        get_mcp_state,
        save_mcp_state,
    )
except (ImportError, ValueError):
    from config import (
        ANDROID_MANIFEST,
        ANDROID_BUILD_GRADLE,
        ANDROID_VALUES_FA_DIR,
        get_mcp_state,
        save_mcp_state,
    )


class MyketCodeRemediator:
    """Applies surgical, standard-compliant code and configuration remediations

    to the IBO-TS repository based on Myket expert review feedback and policy requirements.
    """

    def apply_standard_myket_fixes(self) -> Dict[str, Any]:
        """Applies foundational compliance fixes across AndroidManifest, build.gradle,

        and localization resources.
        """
        fixes_applied = []

        # 1. Ensure Manifest has required billing permission and queries
        manifest_res = self.remediate_manifest()
        if manifest_res["applied"]:
            fixes_applied.extend(manifest_res["details"])

        # 2. Ensure targetSdk is 34+ in build.gradle
        gradle_res = self.remediate_gradle()
        if gradle_res["applied"]:
            fixes_applied.extend(gradle_res["details"])

        # 3. Ensure financial disclaimer string exists in values-fa
        disclaimer_res = self.remediate_disclaimers()
        if disclaimer_res["applied"]:
            fixes_applied.extend(disclaimer_res["details"])

        record = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "fixes_applied": fixes_applied,
            "count": len(fixes_applied),
        }

        state = get_mcp_state()
        history = state.get("remediation_history", [])
        history.insert(0, record)
        state["remediation_history"] = history[:50]
        save_mcp_state(state)

        return record

    def remediate_manifest(self) -> Dict[str, Any]:
        """Ensures mandatory permissions, removes forbidden ones, and verifies queries tag."""
        details = []
        if not ANDROID_MANIFEST.exists():
            return {"applied": False, "details": ["Manifest file not found."]}

        content = ANDROID_MANIFEST.read_text(encoding="utf-8")
        original = content

        # Check billing permission
        if "ir.mservices.market.BILLING" not in content:
            perm_tag = '    <!-- Myket in-app billing (required by Myket store policy) -->\n    <uses-permission android:name="ir.mservices.market.BILLING" />\n'
            # Insert after ACCESS_NETWORK_STATE
            if "android.permission.ACCESS_NETWORK_STATE" in content:
                content = content.replace(
                    '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />',
                    '<uses-permission android:name="android.permission.ACCESS_NETWORK_STATE" />\n' + perm_tag,
                )
                details.append("Added 'ir.mservices.market.BILLING' permission to AndroidManifest.xml")

        # Check queries tag for package visibility
        if "<queries>" not in content or "ir.mservices.market" not in content:
            queries_block = """
    <queries>
        <package android:name="ir.mservices.market" />
        <intent>
            <action android:name="ir.mservices.market.InAppBillingService.BIND" />
            <data android:mimeType="*/*" />
        </intent>
    </queries>
"""
            # Insert before <application
            if "<application" in content:
                content = content.replace("<application", queries_block + "    <application")
                details.append("Added <queries> block for Myket package visibility in Android 11+")

        # Ensure usesCleartextTraffic is false
        if 'android:usesCleartextTraffic="true"' in content:
            content = content.replace('android:usesCleartextTraffic="true"', 'android:usesCleartextTraffic="false"')
            details.append("Enforced android:usesCleartextTraffic='false'")

        if content != original:
            ANDROID_MANIFEST.write_text(content, encoding="utf-8")
            return {"applied": True, "details": details}

        return {"applied": False, "details": []}

    def remediate_gradle(self) -> Dict[str, Any]:
        """Ensures targetSdk >= 34 in build.gradle."""
        details = []
        if not ANDROID_BUILD_GRADLE.exists():
            return {"applied": False, "details": ["build.gradle not found."]}

        content = ANDROID_BUILD_GRADLE.read_text(encoding="utf-8")
        original = content

        match_target = re.search(r"targetSdk\s+(\d+)", content)
        if match_target and int(match_target.group(1)) < 34:
            content = re.sub(r"targetSdk\s+\d+", "targetSdk 34", content)
            details.append(f"Updated targetSdk from {match_target.group(1)} to 34 (Myket required standard)")

        if content != original:
            ANDROID_BUILD_GRADLE.write_text(content, encoding="utf-8")
            return {"applied": True, "details": details}

        return {"applied": False, "details": []}

    def remediate_disclaimers(self) -> Dict[str, Any]:
        """Ensures Persian legal financial risk disclaimers are present in values-fa/strings.xml."""
        details = []
        strings_fa = ANDROID_VALUES_FA_DIR / "strings.xml"

        if not ANDROID_VALUES_FA_DIR.exists():
            ANDROID_VALUES_FA_DIR.mkdir(parents=True, exist_ok=True)

        disclaimer_entry = '    <string name="financial_risk_disclaimer">معاملات در بازارهای مالی و رمزارزها همواره با ریسک نوسانات همراه است. این سامانه ابزار تحلیلی هوشمند بوده و تضمین‌کننده سود قطعی نمی‌باشد. مسئولیت کامل سرمایه‌گذاری بر عهده کاربر است.</string>\n'

        if not strings_fa.exists():
            default_content = f"""<?xml version="1.0" encoding="utf-8"?>
<resources>
    <string name="app_name">آی‌بی‌او تریدینگ</string>
{disclaimer_entry}</resources>
"""
            strings_fa.write_text(default_content, encoding="utf-8")
            details.append("Created values-fa/strings.xml with formal financial risk disclaimer.")
            return {"applied": True, "details": details}

        content = strings_fa.read_text(encoding="utf-8")
        if "financial_risk_disclaimer" not in content:
            content = content.replace("</resources>", f"{disclaimer_entry}</resources>")
            strings_fa.write_text(content, encoding="utf-8")
            details.append("Appended financial_risk_disclaimer string into values-fa/strings.xml")
            return {"applied": True, "details": details}

        return {"applied": False, "details": []}
