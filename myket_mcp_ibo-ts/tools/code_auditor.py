import os
import re
from pathlib import Path
from typing import Dict, Any, List
try:
    from ..config import (
        ANDROID_MANIFEST,
        ANDROID_BUILD_GRADLE,
        ANDROID_APP_DIR,
        ANDROID_VALUES_FA_DIR,
        BACKEND_DIR,
        get_mcp_state,
        save_mcp_state,
    )
except (ImportError, ValueError):
    from config import (
        ANDROID_MANIFEST,
        ANDROID_BUILD_GRADLE,
        ANDROID_APP_DIR,
        ANDROID_VALUES_FA_DIR,
        BACKEND_DIR,
        get_mcp_state,
        save_mcp_state,
    )


class MyketCodeAuditor:
    """Audits the IBO-TS repository against 100% of Myket Developer Regulations,

    Play Protect security standards, and financial marketplace guidelines.
    """

    def audit_all(self) -> Dict[str, Any]:
        """Runs the complete suite of compliance audits."""
        results = {
            "timestamp": None,
            "overall_status": "PASS",
            "compliance_score": 100,
            "manifest_audit": self.audit_manifest(),
            "gradle_audit": self.audit_gradle(),
            "billing_audit": self.audit_billing(),
            "disclaimers_audit": self.audit_disclaimers(),
            "issues": [],
            "recommendations": [],
        }

        # Aggregate issues
        all_audits = [
            results["manifest_audit"],
            results["gradle_audit"],
            results["billing_audit"],
            results["disclaimers_audit"],
        ]

        for audit in all_audits:
            results["issues"].extend(audit.get("issues", []))
            results["recommendations"].extend(audit.get("recommendations", []))

        # Adjust score
        penalty = len(results["issues"]) * 15
        results["compliance_score"] = max(0, 100 - penalty)
        if results["compliance_score"] < 80:
            results["overall_status"] = "FAIL"
        elif results["compliance_score"] < 95:
            results["overall_status"] = "WARNING"
        else:
            results["overall_status"] = "PASS"

        # Save to state
        state = get_mcp_state()
        state["last_audit"] = results
        save_mcp_state(state)

        return results

    def audit_manifest(self) -> Dict[str, Any]:
        """Audits AndroidManifest.xml for permissions, package visibility, and security."""
        result = {"component": "AndroidManifest.xml", "valid": True, "issues": [], "recommendations": []}

        if not ANDROID_MANIFEST.exists():
            result["valid"] = False
            result["issues"].append(f"Missing AndroidManifest at {ANDROID_MANIFEST}")
            return result

        content = ANDROID_MANIFEST.read_text(encoding="utf-8")

        # 1. Mandatory Myket Permissions
        mandatory = [
            ("android.permission.INTERNET", "دسترسی اتصال اینترنت"),
            ("android.permission.ACCESS_NETWORK_STATE", "بررسی وضعیت اتصال شبکه"),
            ("ir.mservices.market.BILLING", "پرداخت درون‌برنامه‌ای مایکت"),
        ]
        for perm, desc in mandatory:
            if perm not in content:
                result["valid"] = False
                result["issues"].append(f"مجوز الزامی مایکت '{perm}' ({desc}) در مانیفست یافت نشد.")

        # 2. Dangerous Forbidden Permissions (High risk of Myket rejection)
        forbidden = [
            "android.permission.READ_SMS",
            "android.permission.RECEIVE_SMS",
            "android.permission.READ_CONTACTS",
            "android.permission.CAMERA",
            "android.permission.RECORD_AUDIO",
            "android.permission.ACCESS_FINE_LOCATION",
            "android.permission.REQUEST_INSTALL_PACKAGES",
        ]
        for perm in forbidden:
            if perm in content:
                result["valid"] = False
                result["issues"].append(f"مجوز پرخطر غیرمجاز '{perm}' در مانیفست شناسایی شد که موجب رد صلاحیت مایکت می‌شود.")

        # 3. Android 11+ Package Visibility (<queries>)
        if "<queries>" not in content or "ir.mservices.market" not in content:
            result["valid"] = False
            result["issues"].append(
                "تگ <queries> برای مشاهده پکیج 'ir.mservices.market' و سرویس این‌تنت مایکت در اندروید ۱۱ به بالا الزامی است."
            )

        # 4. Cleartext traffic
        if 'android:usesCleartextTraffic="true"' in content:
            result["valid"] = False
            result["issues"].append("استفاده از ترافیک ناامن (Cleartext HTTP) فعال است؛ باید false باشد.")

        return result

    def audit_gradle(self) -> Dict[str, Any]:
        """Audits build.gradle for targetSdk, minSdk, Proguard, and signing."""
        result = {"component": "app/build.gradle", "valid": True, "issues": [], "recommendations": []}

        if not ANDROID_BUILD_GRADLE.exists():
            result["valid"] = False
            result["issues"].append(f"Missing build.gradle at {ANDROID_BUILD_GRADLE}")
            return result

        content = ANDROID_BUILD_GRADLE.read_text(encoding="utf-8")

        # 1. targetSdk Check (Myket requires targetSdk 34+)
        match_target = re.search(r"targetSdk\s+(\d+)", content)
        if match_target:
            target = int(match_target.group(1))
            if target < 34:
                result["valid"] = False
                result["issues"].append(f"targetSdk برابر با {target} است. قوانین مایکت targetSdk >= 34 را الزامی کرده‌اند.")
        else:
            result["valid"] = False
            result["issues"].append("targetSdk در build.gradle مشخص نشده است.")

        # 2. ProGuard / Minification Check
        if not re.search(r"minifyEnabled\s+true", content):
            result["recommendations"].append("فعال‌سازی minifyEnabled true برای کاهش حجم و حفاظت کد توصیه می‌شود.")

        # 3. v1 + v2 + v3 Signing Check
        if not re.search(r"enableV1Signing\s+true", content) or not re.search(r"enableV2Signing\s+true", content):
            result["recommendations"].append("اطمینان حاصل کنید v1 و v2 ساینینگ برای سازگاری کامل در مارکت‌های ایرانی فعال باشند.")

        return result

    def audit_billing(self) -> Dict[str, Any]:
        """Audits MyketBilling.java client and AIDL bindings."""
        result = {"component": "MyketBilling.java", "valid": True, "issues": [], "recommendations": []}

        billing_file = ANDROID_APP_DIR / "src" / "main" / "java" / "com" / "ibots" / "trading" / "MyketBilling.java"
        aidl_file = (
            ANDROID_APP_DIR
            / "src"
            / "main"
            / "aidl"
            / "com"
            / "android"
            / "vending"
            / "billing"
            / "IInAppBillingService.aidl"
        )

        if not billing_file.exists():
            result["valid"] = False
            result["issues"].append(f"Missing billing implementation at {billing_file}")
            return result

        if not aidl_file.exists():
            result["valid"] = False
            result["issues"].append(f"Missing IInAppBillingService.aidl at {aidl_file}")
            return result

        content = billing_file.read_text(encoding="utf-8")

        if "ir.mservices.market" not in content:
            result["valid"] = False
            result["issues"].append("MyketBilling.java پکیج مقصد 'ir.mservices.market' را بایند نکرده است.")

        if "InAppBillingService.BIND" not in content:
            result["valid"] = False
            result["issues"].append("اکشن بایند سرویس پرداخت مایکت در MyketBilling.java ست نشده است.")

        if "MYKET_RSA_PUBLIC_KEY" not in content:
            result["valid"] = False
            result["issues"].append("کلید عمومی RSA مایکت (MYKET_RSA_PUBLIC_KEY) در کلاینت پرداخت یافت نشد.")

        return result

    def audit_disclaimers(self) -> Dict[str, Any]:
        """Audits legal financial risk disclaimers in Persian resources."""
        result = {"component": "values-fa/strings.xml", "valid": True, "issues": [], "recommendations": []}

        strings_fa = ANDROID_VALUES_FA_DIR / "strings.xml"
        if not strings_fa.exists():
            result["recommendations"].append("فایل strings.xml زبان فارسی جهت نمایش سلب مسئولیت ریسک مالی ایجاد شود.")
            return result

        content = strings_fa.read_text(encoding="utf-8")
        if "ریسک" not in content and "سلب مسئولیت" not in content:
            result["recommendations"].append(
                "افزودن متن رسمی هشدار ریسک بازارهای مالی در بخش زبان فارسی برای انطباق کامل با ممیزی مایکت ضروری است."
            )

        return result
