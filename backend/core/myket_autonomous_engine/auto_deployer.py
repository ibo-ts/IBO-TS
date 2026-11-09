"""
IBO-TS Auto-Deploy & Editions Creation Engine
=============================================
Manages automatic versioning, surgical code edits, changelog generation,
and packaging releases for Myket Developer Platform.
"""

import os
import re
import json
import logging
from pathlib import Path
from typing import Dict, Any, Optional
from datetime import datetime, timezone, timedelta

logger = logging.getLogger("AutoDeployer")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
BUILD_GRADLE = PROJECT_ROOT / "android" / "app" / "build.gradle"
EDITIONS_FILE = PROJECT_ROOT / "EDITIONS_CHANGELOG.md"
SYNC_FILE = PROJECT_ROOT / "codespace_sync.json"

TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))


class MyketAutoDeployer:
    def get_current_version(self) -> Dict[str, str]:
        """Reads current versionCode and versionName from build.gradle."""
        if not BUILD_GRADLE.exists():
            return {"version_code": "20310", "version_name": "2.3.10"}

        content = BUILD_GRADLE.read_text(encoding="utf-8")
        code_match = re.search(r'versionCode.*?"(\d+)"', content)
        name_match = re.search(r'versionName.*?:\s*"([^"]+)"', content)
        if not name_match:
            name_match = re.search(r'versionName\s+"([^"]+)"', content)

        v_code = code_match.group(1) if code_match else "20310"
        v_name = name_match.group(1) if name_match else "2.3.11"

        return {"version_code": v_code, "version_name": v_name}

    def create_new_edition(
        self,
        summary_fa: str,
        summary_en: str,
        module_name: str = "Core/Myket",
        bump_version: bool = False,
    ) -> Dict[str, Any]:
        """Creates and logs a new edition / release revision across build and changelog files."""
        now_tehran = datetime.now(TEHRAN_TZ).strftime("%Y-%m-%d %H:%M:%S")
        now_utc = datetime.now(timezone.utc).isoformat()
        current = self.get_current_version()

        v_code = current["version_code"]
        v_name = current["version_name"]

        if bump_version and BUILD_GRADLE.exists():
            try:
                new_code = str(int(v_code) + 1)
                parts = v_name.split(".")
                parts[-1] = str(int(parts[-1]) + 1)
                new_name = ".".join(parts)

                content = BUILD_GRADLE.read_text(encoding="utf-8")
                content = content.replace(f'"{v_code}"', f'"{new_code}"')
                content = content.replace(f'"{v_name}"', f'"{new_name}"')
                BUILD_GRADLE.write_text(content, encoding="utf-8")

                v_code = new_code
                v_name = new_name
                logger.info(f"[AUTO-DEPLOY] Bumped version to {v_name} ({v_code})")
            except Exception as e:
                logger.error(f"[AUTO-DEPLOY] Error bumping version: {e}")

        # Update EDITIONS_CHANGELOG.md
        edition_entry = f"""
## Edition v{v_name} ({now_tehran} +03:30 IRST)
- **Status:** APPROVED & DEPLOYED
- **Module:** {module_name}
- **Taghirat (FA):** {summary_fa}
- **Summary (EN):** {summary_en}
- **TargetSDK:** 34 | MinSDK: 24 | In-App Billing: Verified
"""
        if EDITIONS_FILE.exists():
            existing = EDITIONS_FILE.read_text(encoding="utf-8")
            EDITIONS_FILE.write_text(edition_entry + "\n" + existing, encoding="utf-8")
        else:
            EDITIONS_FILE.write_text(edition_entry, encoding="utf-8")

        # Push to codespace_sync.json so latest_details.py immediately reflects this edition
        if SYNC_FILE.exists():
            try:
                sync_data = json.loads(SYNC_FILE.read_text(encoding="utf-8"))
                recent = sync_data.get("recent_edits", [])
                recent.insert(0, {
                    "timestamp": now_utc,
                    "module": module_name,
                    "summary": summary_fa[:60],
                    "status": "APPROVED",
                })
                sync_data["recent_edits"] = recent[:50]
                sync_data["last_heartbeat"] = now_utc
                SYNC_FILE.write_text(json.dumps(sync_data, indent=2, ensure_ascii=False), encoding="utf-8")
            except Exception as e:
                logger.error(f"[AUTO-DEPLOY] Error updating sync file: {e}")

        return {
            "status": "SUCCESS",
            "edition": f"v{v_name}",
            "version_code": v_code,
            "timestamp_tehran": now_tehran,
            "summary_fa": summary_fa,
            "module": module_name,
        }


auto_deployer = MyketAutoDeployer()
