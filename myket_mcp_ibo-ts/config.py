import os
import json
from pathlib import Path
from typing import Optional

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent
ANDROID_ROOT = PROJECT_ROOT / "android"
ANDROID_APP_DIR = ANDROID_ROOT / "app"
ANDROID_MANIFEST = ANDROID_APP_DIR / "src" / "main" / "AndroidManifest.xml"
ANDROID_BUILD_GRADLE = ANDROID_APP_DIR / "build.gradle"
ANDROID_VALUES_DIR = ANDROID_APP_DIR / "src" / "main" / "res" / "values"
ANDROID_VALUES_FA_DIR = ANDROID_APP_DIR / "src" / "main" / "res" / "values-fa"
BACKEND_DIR = PROJECT_ROOT / "backend"

VAULT_KEY_FILE = BASE_DIR / ".ai_key.vault"
STATE_FILE = BASE_DIR / ".mcp_state.json"

# Default configuration
MYKET_API_BASE_URL = os.getenv("MYKET_API_BASE_URL", "https://developer.myket.ir/api")
MYKET_PACKAGE_NAME = os.getenv("MYKET_PACKAGE_NAME", "com.ibots.trading")
MYKET_API_KEY = os.getenv("MYKET_API_KEY", "")
MYKET_RSA_PUBLIC_KEY = os.getenv(
    "MYKET_RSA_PUBLIC_KEY",
    "MIGfMA0GCSqGSIb3DQEBAQUAA4GNADCBiQKBgQDZso5W7X6vHD1eGFDQ+34j2ClXOAGUbhK2K7UIWCIBeavIoeyUzPgUgFdi6X7DVRqfZRn6zTNAN3FjVwalraSscfJi6Xqu/SwcrH64/PKHbJsf9DGbGuRQh6p13E2TYA4/4ySqyR8sJprfGvU8nrp4dVdigv+4R5xZJkb8SIZikwIDAQAB"
)


def get_active_ai_key() -> Optional[str]:
    """Retrieve the current active AI orchestrator key from the secure vault file."""
    if not VAULT_KEY_FILE.exists():
        return None
    try:
        data = json.loads(VAULT_KEY_FILE.read_text(encoding="utf-8"))
        return data.get("active_key")
    except Exception:
        return None


def get_mcp_state() -> dict:
    """Retrieve runtime state (notifications cache, audit results, last sync)."""
    if not STATE_FILE.exists():
        return {
            "last_audit": None,
            "notifications_seen": [],
            "remediation_history": [],
            "last_guideline_scrape": None,
        }
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_mcp_state(state: dict) -> None:
    """Persist runtime state to disk."""
    try:
        STATE_FILE.write_text(json.dumps(state, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception as e:
        print(f"[CONFIG ERROR] Failed to save state: {e}")

