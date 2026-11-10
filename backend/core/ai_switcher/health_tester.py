"""
Automated AI Health & Performance Diagnostics Engine
====================================================
Tests every configured API key against live endpoints and actual text generation.
Categorizes errors into temporary rate limits vs permanent burned keys (SOKHTEH).
"""

import logging
import httpx
from typing import Dict, Any, List
from datetime import datetime, timezone

from .key_vault import key_vault

logger = logging.getLogger("AIHealthTester")


class AIHealthTester:
    def __init__(self):
        self.vault = key_vault

    async def test_all_keys(self) -> Dict[str, Any]:
        """Executes full diagnostic suite across all providers and keys."""
        results = {
            "tested_at": datetime.now(timezone.utc).isoformat(),
            "providers": {},
            "burned_keys": [],
            "rate_limited_keys": [],
            "healthy_keys": [],
        }

        # 1. Test Gemini Keys
        gemini_results = await self.test_gemini_keys()
        results["providers"]["gemini"] = gemini_results

        # 2. Test OpenRouter Keys
        or_results = await self.test_openrouter_keys()
        results["providers"]["openrouter"] = or_results

        # 3. Test HuggingFace Keys
        hf_results = await self.test_huggingface_keys()
        results["providers"]["huggingface"] = hf_results

        # Consolidate alerts
        summary = self.vault.get_summary()
        results["summary"] = summary
        results["burned_keys"] = summary["burned_list"]

        # Update last audit timestamp in vault
        self.vault.data["last_audit"] = results["tested_at"]
        self.vault._save()

        return results

    async def test_gemini_keys(self) -> List[Dict[str, Any]]:
        keys = self.vault.get_all_keys_by_provider("gemini")
        results = []

        async with httpx.AsyncClient(timeout=15.0) as client:
            for item in keys:
                key = item["key"]
                masked = item["key_masked"]
                url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.5-flash-lite:generateContent?key={key}"
                try:
                    resp = await client.post(url, json={"contents": [{"parts": [{"text": "Ping"}]}]})
                    if resp.status_code == 200:
                        self.vault.mark_healthy("gemini", key)
                        results.append({"key": masked, "status": "HEALTHY", "code": 200, "provider": "gemini"})
                    elif resp.status_code == 429:
                        self.vault.mark_rate_limited("gemini", key, cooldown_seconds=60)
                        results.append({"key": masked, "status": "RATE_LIMITED", "code": 429, "provider": "gemini"})
                    else:
                        reason = f"HTTP {resp.status_code}: {resp.text[:100]}"
                        self.vault.mark_burned("gemini", key, reason)
                        results.append({"key": masked, "status": "BURNED", "reason": reason, "provider": "gemini"})
                except Exception as e:
                    reason = f"Network Exception: {str(e)[:100]}"
                    # Temporary network errors are not marked burned
                    results.append({"key": masked, "status": "NETWORK_ERROR", "reason": reason, "provider": "gemini"})

        return results

    async def test_openrouter_keys(self) -> List[Dict[str, Any]]:
        keys = self.vault.get_all_keys_by_provider("openrouter")
        results = []

        async with httpx.AsyncClient(timeout=15.0) as client:
            for item in keys:
                key = item["key"]
                masked = item["key_masked"]
                url = "https://openrouter.ai/api/v1/chat/completions"
                headers = {"Authorization": f"Bearer {key}"}
                body = {
                    "model": "nvidia/nemotron-3.5-lightning:free",
                    "messages": [{"role": "user", "content": "Ping"}],
                    "max_tokens": 5,
                }
                try:
                    resp = await client.post(url, headers=headers, json=body)
                    if resp.status_code == 200:
                        self.vault.mark_healthy("openrouter", key)
                        results.append({"key": masked, "status": "HEALTHY", "code": 200, "provider": "openrouter"})
                    elif resp.status_code == 429:
                        self.vault.mark_rate_limited("openrouter", key, cooldown_seconds=60)
                        results.append({"key": masked, "status": "RATE_LIMITED", "code": 429, "provider": "openrouter"})
                    elif resp.status_code == 402:
                        reason = f"402 credits exhausted: {resp.text[:80]}"
                        self.vault.mark_credits_exhausted("openrouter", key, reason=reason)
                        results.append({"key": masked, "status": "CREDITS_EXHAUSTED", "code": 402, "provider": "openrouter"})
                    else:
                        reason = f"HTTP {resp.status_code}: {resp.text[:100]}"
                        self.vault.mark_burned("openrouter", key, reason)
                        results.append({"key": masked, "status": "BURNED", "reason": reason, "provider": "openrouter"})
                except Exception as e:
                    results.append({"key": masked, "status": "NETWORK_ERROR", "reason": str(e)[:100], "provider": "openrouter"})

        return results

    async def test_huggingface_keys(self) -> List[Dict[str, Any]]:
        keys = self.vault.get_all_keys_by_provider("huggingface")
        results = []

        async with httpx.AsyncClient(timeout=15.0) as client:
            for item in keys:
                key = item["key"]
                masked = item["key_masked"]
                url = "https://router.huggingface.co/v1/chat/completions"
                headers = {"Authorization": f"Bearer {key}"}
                body = {
                    "model": "meta-llama/Llama-3.1-8B-Instruct:fastest",
                    "messages": [{"role": "user", "content": "Ping"}],
                    "max_tokens": 5,
                }
                try:
                    resp = await client.post(url, headers=headers, json=body)
                    if resp.status_code == 200:
                        self.vault.mark_healthy("huggingface", key)
                        results.append({"key": masked, "status": "HEALTHY", "code": 200, "provider": "huggingface"})
                    elif resp.status_code == 429:
                        self.vault.mark_rate_limited("huggingface", key, cooldown_seconds=60)
                        results.append({"key": masked, "status": "RATE_LIMITED", "code": 429, "provider": "huggingface"})
                    elif resp.status_code == 402:
                        reason = "402 Etebar-e Inference Nadarad (Requires Paid Credits) -> SOKHTEH"
                        self.vault.mark_burned("huggingface", key, reason)
                        results.append({"key": masked, "status": "BURNED", "reason": reason, "provider": "huggingface"})
                    else:
                        reason = f"HTTP {resp.status_code}: {resp.text[:100]}"
                        self.vault.mark_burned("huggingface", key, reason)
                        results.append({"key": masked, "status": "BURNED", "reason": reason, "provider": "huggingface"})
                except Exception as e:
                    results.append({"key": masked, "status": "NETWORK_ERROR", "reason": str(e)[:100], "provider": "huggingface"})

        return results


health_tester = AIHealthTester()

