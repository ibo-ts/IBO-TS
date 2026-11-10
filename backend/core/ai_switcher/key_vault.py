"""
AI Key Vault & State Manager
============================
Securely persists API keys, monitors real-time health, tracks rate-limit cooldowns,
and isolates burned / expired keys for immediate operator replacement.
"""

import os
import json
import time
import logging
import threading
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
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


def _infer_provider(token: str) -> Optional[str]:
    """Infer provider name from an API key token prefix."""
    t = token.strip()
    if t.startswith("sk-or-v1-"):
        return "openrouter"
    if t.startswith("AQ.") or t.startswith("AIza"):
        return "gemini"
    if t.startswith("hf_"):
        return "huggingface"
    return None


def _collect_external_keys() -> Dict[str, List[str]]:
    """Collect extra API keys from gitignored key files (ai_keys_override.txt / xxx.txt) or env vars."""
    collected: Dict[str, List[str]] = {"gemini": [], "openrouter": [], "huggingface": []}
    for env_var, prov in (
        ("GEMINI_API_KEYS", "gemini"),
        ("OPENROUTER_API_KEYS", "openrouter"),
        ("HF_API_KEYS", "huggingface"),
    ):
        raw = os.getenv(env_var, "")
        for part in raw.replace(";", ",").split(","):
            tok = part.strip()
            if tok and tok not in collected[prov]:
                collected[prov].append(tok)

    candidate_files = [
        PROJECT_ROOT / "ai_keys_override.txt",
        PROJECT_ROOT / "xxx.txt",
        BASE_DIR / "ai_keys_override.txt",
    ]
    custom_path = os.getenv("AI_KEYS_FILE", "").strip()
    if custom_path:
        candidate_files.insert(0, Path(custom_path))

    for fp in candidate_files:
        if not fp.is_file():
            continue
        try:
            for line in fp.read_text(encoding="utf-8", errors="ignore").splitlines():
                tok = line.strip()
                if not tok or tok.startswith("#"):
                    continue
                prov = _infer_provider(tok)
                if prov and tok not in collected[prov]:
                    collected[prov].append(tok)
        except Exception as exc:
            logger.warning(f"Failed reading external key file {fp}: {exc}")
    return collected


class AIKeyVault:
    def __init__(self):
        self._lock = threading.RLock()
        self._last_flush_ts: float = 0.0
        self.data: Dict[str, Any] = self._load_or_initialize()

    @staticmethod
    def _new_key_entry(key: str) -> Dict[str, Any]:
        return {
            "key": key,
            "key_masked": key[:8] + "..." + key[-4:] if len(key) > 12 else key[:4] + "...",
            "status": "UNTESTED",
            "burn_reason": None,
            "rate_limited_until": None,
            "paid_credits_exhausted": False,
            "credits_exhausted_until": None,
            "last_used": None,
            "last_tested": None,
            "total_calls": 0,
            "successful_calls": 0,
        }

    def _merge_configured_keys(self, payload: Dict[str, Any]) -> bool:
        """Merge DEFAULT_KEYS plus any external override keys without duplicates."""
        changed = False
        providers = payload.setdefault("providers", {})
        external = _collect_external_keys()
        for provider in set(DEFAULT_KEYS.keys()) | set(external.keys()):
            items = providers.setdefault(provider, [])
            known = {item.get("key") for item in items}
            for k in list(DEFAULT_KEYS.get(provider, [])) + list(external.get(provider, [])):
                if k and k not in known:
                    items.append(self._new_key_entry(k))
                    known.add(k)
                    changed = True
        return changed

    def _load_or_initialize(self) -> Dict[str, Any]:
        if VAULT_STORAGE_FILE.exists():
            try:
                loaded = json.loads(VAULT_STORAGE_FILE.read_text(encoding="utf-8"))
                if self._merge_configured_keys(loaded):
                    self._save(loaded)
                return loaded
            except Exception as e:
                logger.error(f"Error loading {VAULT_STORAGE_FILE}: {e}")

        initial_payload = {
            "version": "2.0.0",
            "last_audit": None,
            "providers": {prov: [] for prov in DEFAULT_KEYS},
            "burned_keys_alert": [],
        }
        self._merge_configured_keys(initial_payload)
        self._save(initial_payload)
        return initial_payload

    def _save(self, data: Optional[Dict[str, Any]] = None):
        payload = data or self.data
        with self._lock:
            try:
                VAULT_STORAGE_FILE.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
                self._last_flush_ts = time.time()
            except Exception as e:
                logger.error(f"Error saving {VAULT_STORAGE_FILE}: {e}")

    def reload_external_keys(self) -> int:
        """Re-scan gitignored override key files and register any new tokens."""
        with self._lock:
            before = sum(len(v) for v in self.data.get("providers", {}).values())
            if self._merge_configured_keys(self.data):
                self._save()
            after = sum(len(v) for v in self.data.get("providers", {}).values())
            return max(0, after - before)

    def get_all_keys_by_provider(self, provider: str) -> List[Dict[str, Any]]:
        with self._lock:
            return self.data.get("providers", {}).get(provider, [])

    def get_next_healthy_key(
        self,
        provider: str,
        exclude_keys: Optional[Set[str]] = None,
        require_paid_credits: bool = False,
    ) -> Optional[str]:
        """Return least-recently-used healthy key for provider, rotating cleanly across all keys."""
        now = datetime.now(timezone.utc)
        excluded = exclude_keys or set()
        with self._lock:
            keys = self.get_all_keys_by_provider(provider)
            candidates = []
            dirty = False

            for item in keys:
                key_val = item.get("key")
                if not key_val or key_val in excluded:
                    continue
                status = item.get("status")
                if status == "BURNED":
                    continue

                rl_until = item.get("rate_limited_until")
                if rl_until:
                    try:
                        if now < datetime.fromisoformat(rl_until):
                            continue
                        item["rate_limited_until"] = None
                        if status == "RATE_LIMITED":
                            item["status"] = "ACTIVE"
                        dirty = True
                    except Exception:
                        pass

                cred_until = item.get("credits_exhausted_until")
                if cred_until:
                    try:
                        if now < datetime.fromisoformat(cred_until):
                            if require_paid_credits:
                                continue
                        else:
                            item["credits_exhausted_until"] = None
                            item["paid_credits_exhausted"] = False
                            dirty = True
                    except Exception:
                        pass
                elif require_paid_credits and item.get("paid_credits_exhausted"):
                    continue

                candidates.append(item)

            if not candidates:
                if dirty:
                    self._save()
                return None

            # Fair round-robin / LRU rotation across all healthy keys for this provider
            selected = min(
                candidates,
                key=lambda x: (
                    x.get("last_used") is not None,
                    x.get("last_used") or "",
                    int(x.get("total_calls", 0) or 0),
                ),
            )
            selected["last_used"] = now.isoformat()
            selected["total_calls"] = int(selected.get("total_calls", 0) or 0) + 1
            if dirty or (time.time() - getattr(self, "_last_flush_ts", 0.0)) >= 5.0:
                self._save()
            return selected["key"]

    def mark_rate_limited(self, provider: str, key: str, cooldown_seconds: int = 60):
        """Mark a key as temporarily rate-limited (429) without burning it."""
        now = datetime.now(timezone.utc)
        cooldown = now + timedelta(seconds=max(5, int(cooldown_seconds)))
        with self._lock:
            for item in self.get_all_keys_by_provider(provider):
                if item["key"] == key:
                    item["status"] = "RATE_LIMITED"
                    item["rate_limited_until"] = cooldown.isoformat()
                    logger.warning(f"Key {item['key_masked']} marked RATE_LIMITED for {cooldown_seconds}s.")
                    self._save()
                    break

    def mark_credits_exhausted(
        self,
        provider: str,
        key: str,
        reason: str = "402 credits exhausted",
        cooldown_seconds: int = 86400,
    ):
        """Pause only paid-credit models (e.g. OpenRouter Jev alpha) on 402; keeps :free models active."""
        now = datetime.now(timezone.utc)
        cooldown = now + timedelta(seconds=max(60, int(cooldown_seconds)))
        with self._lock:
            for item in self.get_all_keys_by_provider(provider):
                if item["key"] == key:
                    item["paid_credits_exhausted"] = True
                    item["credits_exhausted_until"] = cooldown.isoformat()
                    item["credits_exhausted_reason"] = reason[:140]
                    logger.warning(
                        f"Key {item['key_masked']} marked paid-credits exhausted for {cooldown_seconds}s "
                        f"(:free quota preserved)."
                    )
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

