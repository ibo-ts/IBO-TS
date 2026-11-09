"""
AI Key Vault & State Manager
============================
Securely persists API keys, monitors real-time health, tracks rate-limit cooldowns,
and isolates burned / expired keys for immediate operator replacement.
"""

import os
import json
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
from datetime import datetime, timezone, timedelta

logger = logging.getLogger("AIKeyVault")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
VAULT_STORAGE_FILE = PROJECT_ROOT / "ai_keys_status.json"

DEFAULT_KEYS = {
    "gemini": [
        "AQ.Ab8RN6KRVtrMYjct65GS42CQPtW4hi3VPkQjFp71A0rGs5JDNA",
        "AQ.Ab8RN6L1k-kfIybJxPtk5t-ra6CYBBiJZjHOtCFOw1bZBeq6Jw",
        "AQ.Ab8RN6KftzaJ9m7cXjIZipCnKifJghfpfrbvA0FsaMJL8Fr78g",
        "AQ.Ab8RN6KT4pwXxHkN81ZWclEo_x_sLIdmWQV0aLbk5iBlClHlSg",
    ],
    "openrouter": [
        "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",
        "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",
        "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",
    ],
    "huggingface": [
        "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",
        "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",
    ],
}


class AIKeyVault:
    def __init__(self):
        self.data: Dict[str, Any] = self._load_or_initialize()

    def _load_or_initialize(self) -> Dict[str, Any]:
        if VAULT_STORAGE_FILE.exists():
            try:
                return json.loads(VAULT_STORAGE_FILE.read_text(encoding="utf-8"))
            except Exception as e:
                logger.error(f"Error loading {VAULT_STORAGE_FILE}: {e}")

        # Initialize fresh state
        keys_state = {}
        for provider, keys in DEFAULT_KEYS.items():
            keys_state[provider] = []
            for k in keys:
                keys_state[provider].append({
                    "key": k,
                    "key_masked": k[:8] + "..." + k[-4:],
                    "status": "UNTESTED",
                    "burn_reason": None,
                    "rate_limited_until": None,
                    "last_used": None,
                    "last_tested": None,
                    "total_calls": 0,
                    "successful_calls": 0,
                })

        initial_payload = {
            "version": "1.0.0",
            "last_audit": None,
            "providers": keys_state,
            "burned_keys_alert": [],
        }
        self._save(initial_payload)
        return initial_payload

    def _save(self, data: Optional[Dict[str, Any]] = None):
        payload = data or self.data
        try:
            VAULT_STORAGE_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
        except Exception as e:
            logger.error(f"Error saving {VAULT_STORAGE_FILE}: {e}")

    def get_all_keys_by_provider(self, provider: str) -> List[Dict[str, Any]]:
        return self.data.get("providers", {}).get(provider, [])

    def get_next_healthy_key(self, provider: str) -> Optional[str]:
        """Returns the next healthy, non-rate-limited, non-burned key for a provider."""
        now = datetime.now(timezone.utc)
        keys = self.get_all_keys_by_provider(provider)

        for item in keys:
            status = item.get("status")
            if status == "BURNED":
                continue

            # Check if temporary rate-limit has expired
            rl_until = item.get("rate_limited_until")
            if rl_until:
                try:
                    rl_dt = datetime.fromisoformat(rl_until)
                    if now < rl_dt:
                        continue  # Still in cooldown
                    else:
                        item["rate_limited_until"] = None
                        if status == "RATE_LIMITED":
                            item["status"] = "ACTIVE"
                except Exception:
                    pass

            item["last_used"] = now.isoformat()
            item["total_calls"] = item.get("total_calls", 0) + 1
            self._save()
            return item["key"]

        return None

    def mark_rate_limited(self, provider: str, key: str, cooldown_seconds: int = 60):
        """Marks a key as temporarily rate-limited (429) - NOT burned."""
        now = datetime.now(timezone.utc)
        cooldown = now + timedelta(seconds=cooldown_seconds)
        for item in self.get_all_keys_by_provider(provider):
            if item["key"] == key:
                item["status"] = "RATE_LIMITED"
                item["rate_limited_until"] = cooldown.isoformat()
                logger.warning(f"Key {item['key_masked']} marked RATE_LIMITED for {cooldown_seconds}s.")
                self._save()
                break

    def mark_burned(self, provider: str, key: str, reason: str):
        """Marks a key permanently as BURNED (SOKHTEH) requiring operator replacement."""
        now = datetime.now(timezone.utc)
        masked = key[:8] + "..." + key[-4:]
        for item in self.get_all_keys_by_provider(provider):
            if item["key"] == key:
                item["status"] = "BURNED"
                item["burn_reason"] = reason
                item["last_tested"] = now.isoformat()
                logger.critical(f"Key {masked} marked BURNED! Reason: {reason}")
                break

        # Record in burned keys alert list
        alerts = self.data.get("burned_keys_alert", [])
        if not any(a.get("key") == key for a in alerts):
            alerts.append({
                "provider": provider,
                "key": key,
                "key_masked": masked,
                "burn_reason": reason,
                "burned_at": now.isoformat(),
            })
            self.data["burned_keys_alert"] = alerts

        self._save()

    def mark_healthy(self, provider: str, key: str):
        """Marks a key as 100% HEALTHY and ACTIVE."""
        now = datetime.now(timezone.utc)
        for item in self.get_all_keys_by_provider(provider):
            if item["key"] == key:
                item["status"] = "ACTIVE"
                item["burn_reason"] = None
                item["rate_limited_until"] = None
                item["last_tested"] = now.isoformat()
                item["successful_calls"] = item.get("successful_calls", 0) + 1
                break

        # Remove from burned alerts if previously listed
        alerts = self.data.get("burned_keys_alert", [])
        self.data["burned_keys_alert"] = [a for a in alerts if a.get("key") != key]

        self._save()

    def get_summary(self) -> Dict[str, Any]:
        """Provides status count across all providers."""
        summary = {
            "total_keys": 0,
            "active_keys": 0,
            "rate_limited_keys": 0,
            "burned_keys": 0,
            "burned_list": self.data.get("burned_keys_alert", []),
            "by_provider": {},
        }

        for provider, keys in self.data.get("providers", {}).items():
            p_active = sum(1 for k in keys if k.get("status") == "ACTIVE")
            p_rl = sum(1 for k in keys if k.get("status") == "RATE_LIMITED")
            p_burned = sum(1 for k in keys if k.get("status") == "BURNED")
            p_untested = sum(1 for k in keys if k.get("status") == "UNTESTED")

            summary["total_keys"] += len(keys)
            summary["active_keys"] += p_active
            summary["rate_limited_keys"] += p_rl
            summary["burned_keys"] += p_burned

            summary["by_provider"][provider] = {
                "total": len(keys),
                "active": p_active,
                "rate_limited": p_rl,
                "burned": p_burned,
                "untested": p_untested,
            }

        return summary


key_vault = AIKeyVault()

