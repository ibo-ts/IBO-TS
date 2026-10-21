"""
IBO-TS TRADING SIGNALS - API Key & Secret Key Security Manager
===============================================================
Official Platform: ibo-ts.com (api.ibo-ts.com)
Cryptographic key management, HMAC-SHA256 signature verification,
and permissions control for trading bots and external backend systems.
"""

import os
import sys
import json
import time
import hmac
import hashlib
import secrets
import threading
from typing import Dict, List, Optional, Tuple, Any

current_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Persist keys with the mutable scanner state (snapshot/restore), not in the
# read-only code dir — otherwise every restart silently regenerates all keys.
KEYS_FILE_PATH = os.path.join(os.environ.get("SCANNER_DATA_DIR") or current_dir,
                              "api_keys.json")

# Legacy hardcoded master pair from the repo — must never be honored again
# (it was public in git, so anyone could sign bot API requests with it).
_LEGACY_MASTER_API_KEY = "ibo_live_master_2026_key"
_LEGACY_MASTER_SECRET = "ibo_sec_89f7a2d1e04b5c6d3e1a7b9c2d4e6f80a91e3b5d"


class APIKeyManager:
    def __init__(self, file_path: str = KEYS_FILE_PATH):
        self.file_path = file_path
        self._lock = threading.Lock()
        self.keys: List[Dict[str, Any]] = []
        self._load_or_init()

    def _load_or_init(self):
        with self._lock:
            if os.path.exists(self.file_path):
                try:
                    with open(self.file_path, "r", encoding="utf-8") as f:
                        self.keys = json.load(f)
                    if isinstance(self.keys, list) and len(self.keys) > 0:
                        # Drop the public legacy credentials if present.
                        before = len(self.keys)
                        self.keys = [k for k in self.keys
                                     if k.get("api_key") != _LEGACY_MASTER_API_KEY]
                        if len(self.keys) != before:
                            self._save_to_disk()
                            print("[APIKeyManager] removed legacy hardcoded master key from store")
                        if self.keys:
                            return
                except Exception:
                    self.keys = []

            # First run: seed a RANDOM master key (never a public constant).
            default_key = {
                "id": "key_master_001",
                "name": "کلید اصلی ربات تریدر و بریج الگوریتمی (Master Bot Key)",
                "api_key": "ibo_live_" + secrets.token_hex(16),
                "secret_key": "ibo_sec_" + secrets.token_hex(24),
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "permissions": ["read_signals", "read_portfolio", "read_scanner", "stream"],
                "is_active": True,
                "last_used": None,
                "total_requests": 0
            }
            self.keys = [default_key]
            self._save_to_disk()
            print(f"[APIKeyManager] generated new master key {default_key['api_key']} "
                  f"(secret stored in {self.file_path})")

    def _save_to_disk(self):
        try:
            parent = os.path.dirname(self.file_path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(self.file_path, "w", encoding="utf-8") as f:
                json.dump(self.keys, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"[APIKeyManager] Error saving keys to disk: {e}")

    def list_keys(self, hide_secret: bool = False) -> List[Dict[str, Any]]:
        with self._lock:
            result = []
            for k in self.keys:
                item = dict(k)
                if hide_secret:
                    sec = item.get("secret_key", "")
                    item["secret_key_masked"] = sec[:8] + "..." + sec[-6:] if len(sec) > 14 else "********"
                result.append(item)
            return result

    def create_key(self, name: str, permissions: Optional[List[str]] = None) -> Dict[str, Any]:
        with self._lock:
            name = (name or "").strip() or f"ربات تریدر {len(self.keys) + 1}"
            api_key = "ibo_live_" + secrets.token_hex(16)
            secret_key = "ibo_sec_" + secrets.token_hex(24)
            key_id = f"key_{secrets.token_hex(4)}"

            if not permissions:
                permissions = ["read_signals", "read_portfolio", "read_scanner", "stream"]

            new_record = {
                "id": key_id,
                "name": name,
                "api_key": api_key,
                "secret_key": secret_key,
                "created_at": time.strftime("%Y-%m-%d %H:%M:%S"),
                "permissions": permissions,
                "is_active": True,
                "last_used": None,
                "total_requests": 0
            }
            self.keys.insert(0, new_record)
            self._save_to_disk()
            return new_record

    def revoke_key(self, key_id: str) -> bool:
        with self._lock:
            before_len = len(self.keys)
            self.keys = [k for k in self.keys if k.get("id") != key_id and k.get("api_key") != key_id]
            if len(self.keys) < before_len:
                self._save_to_disk()
                return True
            return False

    def toggle_key(self, key_id: str, is_active: Optional[bool] = None) -> bool:
        with self._lock:
            for k in self.keys:
                if k.get("id") == key_id or k.get("api_key") == key_id:
                    if is_active is None:
                        k["is_active"] = not k.get("is_active", True)
                    else:
                        k["is_active"] = bool(is_active)
                    self._save_to_disk()
                    return True
            return False

    def regenerate_secret(self, key_id: str) -> Optional[str]:
        with self._lock:
            for k in self.keys:
                if k.get("id") == key_id or k.get("api_key") == key_id:
                    new_secret = "ibo_sec_" + secrets.token_hex(24)
                    k["secret_key"] = new_secret
                    self._save_to_disk()
                    return new_secret
            return None

    def verify_request_auth(
        self,
        api_key: Optional[str],
        secret_key: Optional[str] = None,
        timestamp: Optional[str] = None,
        signature: Optional[str] = None,
        method: str = "GET",
        path: str = ""
    ) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Validates request authentication.
        Supports:
        1. API Key + Secret Key headers:
           X-IBO-API-KEY & X-IBO-API-SECRET
        2. HMAC-SHA256 Signature (Exchange Standard):
           X-IBO-API-KEY, X-IBO-TIMESTAMP, X-IBO-SIGNATURE
           Signature payload: timestamp + method.upper() + path
        """
        if not api_key:
            return False, "کلید دسترسی (API Key) ارسال نشده است. لطفاً هدر X-IBO-API-KEY را تنظیم کنید.", None

        with self._lock:
            matched = None
            for k in self.keys:
                if k.get("api_key") == api_key:
                    matched = k
                    break

            if not matched:
                return False, "کلید دسترسی (API Key) نامعتبر است.", None

            if not matched.get("is_active", True):
                return False, "این کلید API غیرفعال یا منقضی شده است.", None

            expected_secret = matched.get("secret_key", "")

            # Path A: HMAC Signature provided
            if signature and timestamp:
                try:
                    ts_val = int(timestamp)
                    now_val = int(time.time() * 1000)
                    # Allow 5 minutes clock skew
                    if abs(now_val - ts_val) > 300000:
                        return False, "تایم‌استمپ امضا منقضی شده است (حداکثر اختلاف مجاز ۵ دقیقه است).", None

                    payload = f"{timestamp}{method.upper()}{path}"
                    computed_sig = hmac.new(
                        expected_secret.encode("utf-8"),
                        payload.encode("utf-8"),
                        hashlib.sha256
                    ).hexdigest()

                    if not hmac.compare_digest(computed_sig.lower(), signature.lower()):
                        return False, "امضای دیجیتال HMAC-SHA256 نامعتبر است.", None
                except Exception as e:
                    return False, f"خطا در پردازش امضای دیجیتال: {str(e)}", None

            # Path B: Direct Secret Key comparison
            elif secret_key:
                if not hmac.compare_digest(expected_secret, secret_key):
                    return False, "کلید امنیتی (Secret Key) نامعتبر است.", None
            else:
                return False, "کلید امنیتی (Secret Key یا Signature) الزامی است. لطفاً هدر X-IBO-API-SECRET را تنظیم کنید.", None

            # Update usage telemetry
            matched["last_used"] = time.strftime("%Y-%m-%d %H:%M:%S")
            matched["total_requests"] = matched.get("total_requests", 0) + 1
            # Save occasionally (every 10 requests) or simply keep in-memory until change
            if matched["total_requests"] % 10 == 0:
                self._save_to_disk()

            return True, "احراز هویت موفقیت‌آمیز بود.", matched

# Global singleton
api_auth_manager = APIKeyManager()
