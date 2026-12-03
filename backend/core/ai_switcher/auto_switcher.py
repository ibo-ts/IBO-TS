"""
Autonomous AI Free Models & AI Multi-Provider Switcher
=======================================================
Dynamically selects and rotates across OpenRouter AI System-1
(/api/alpha/decisions), OpenRouter :free models, and latest Google Gemini free
models. Distinguishes 402 credit depletion from 401/403 key revocation and 429
rate limits so free tiers keep running without interruption.
"""

import os
import re
import ssl
import time
import json
import asyncio
import logging
import threading
import httpx
from pathlib import Path
from typing import Dict, Any, List, Optional, Set
from datetime import datetime, timezone

from .model_registry import (
    get_ranked_free_models,
    get_ai_decision_models,
    refresh_live_catalog,
)
from .key_vault import key_vault

logger = logging.getLogger("AutoSwitcher")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
KILO_CONFIG_FILE = PROJECT_ROOT / ".kilo" / "config.json"

_SHARED_SSL_CTX: Optional[ssl.SSLContext] = None


def _get_ssl_context() -> ssl.SSLContext:
    """Cache Windows root certificate store once instead of reloading per request."""
    global _SHARED_SSL_CTX
    if _SHARED_SSL_CTX is None:
        _SHARED_SSL_CTX = ssl.create_default_context()
    return _SHARED_SSL_CTX


def _parse_retry_after(resp: httpx.Response, default_seconds: int = 60) -> int:
    hdr = resp.headers.get("Retry-After") or resp.headers.get("retry-after")
    if hdr and hdr.isdigit():
        return max(5, min(3600, int(hdr)))
    return default_seconds


def _extract_json_object(raw_text: str) -> Optional[Dict[str, Any]]:
    """Extract first valid JSON object from an LLM text response."""
    txt = (raw_text or "").strip()
    if not txt:
        return None
    if txt.startswith("```"):
        txt = re.sub(r"^```(?:json)?\s*|\s*```$", "", txt, flags=re.IGNORECASE | re.DOTALL).strip()
    try:
        obj = json.loads(txt)
        return obj if isinstance(obj, dict) else None
    except Exception as exc:
        logger.debug("suppressed exception in auto_switcher.py: %s", exc)
        pass
    m = re.search(r"\{.*\}", txt, flags=re.DOTALL)
    if m:
        try:
            obj = json.loads(m.group(0))
            return obj if isinstance(obj, dict) else None
        except Exception as exc:
            logger.debug("suppressed exception in auto_switcher.py: %s", exc)
            return None
    return None


def _normalize_fallback_answers(
    parsed: Dict[str, Any],
    questions: Dict[str, Any],
) -> Dict[str, Dict[str, Any]]:
    """Convert structured LLM JSON output into TypeSafe AI typed answers format."""
    answers: Dict[str, Dict[str, Any]] = {}
    for qid, qspec in questions.items():
        qtype = str(qspec.get("type", "noul")).lower()
        val = parsed.get(qid)
        if isinstance(val, dict) and qtype in val:
            val = val[qtype]
        if qtype == "choice":
            criteria = qspec.get("criteria")
            if isinstance(criteria, dict) and criteria:
                choices = [str(c) for c in criteria.keys()]
            else:
                choices = [str(c) for c in (qspec.get("choices") or [])]
            chosen = str(val) if val is not None and str(val) in choices else (choices[0] if choices else "")
            answers[qid] = {"type": "choice", "choice": chosen}
        elif qtype == "score":
            try:
                num = float(val)
            except Exception as exc:
                logger.debug("suppressed exception in auto_switcher.py: %s", exc)
                num = 0.5
            answers[qid] = {"type": "score", "score": round(max(0.0, min(1.0, num)), 4)}
        else:
            try:
                num = float(val)
            except Exception as exc:
                logger.debug("suppressed exception in auto_switcher.py: %s", exc)
                num = 0.5
            answers[qid] = {"type": "noul", "noul": round(max(0.0, min(1.0, num)), 4)}
    return answers


class AIAutoSwitcher:
    """Intelligent dynamic router for AI System-1 and free LLM models."""

    def __init__(self):
        self.vault = key_vault
        self.active_provider: str = "gemini"
        self.active_model: str = "gemini-3.5-flash-lite"
        self.active_ai_model: str = "typesafe/ai-1.14"
        self._catalog_refresh_attempted: bool = False
        # Deep-thinking / speed mode selection.  `mode` is one of:
        #   "speed"       — fastest free tier (gemini-flash-lite-latest, nemotron-lightning:free)
        #   "balanced"    — default reasoning depth (gemini-3.5-flash-lite)
        #   "deep"        — slowest free reasoning (gemini-2.5-flash, gemma-4-31b-it:free)
        self.active_mode: str = "balanced"
        self._sync_kilo_config()

    def set_mode(self, mode: str) -> str:
        """Switches the active reasoning mode: 'speed' | 'balanced' | 'deep'."""
        mode = (mode or "balanced").strip().lower()
        if mode not in ("speed", "balanced", "deep"):
            mode = "balanced"
        self.active_mode = mode
        self._sync_kilo_config()
        return self.active_mode

    def get_current_active_engine(self) -> Dict[str, str]:
        return {
            "provider": self.active_provider,
            "model": self.active_model,
            "ai_model": self.active_ai_model,
            "mode": self.active_mode,
            "status": "ONLINE",
        }

    def _sync_kilo_config(self):
        """Synchronizes lightweight routing metadata without hardcoding provider fallbacks."""
        try:
            KILO_CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
            # Mode-aware fallback chain: speed / balanced / deep
            if self.active_mode == "speed":
                chain = [
                    {"provider": "openrouter", "model": "nvidia/nemotron-3.5-lightning:free"},
                    {"provider": "gemini", "model": "gemini-flash-lite-latest"},
                    {"provider": "gemini", "model": "gemini-3.5-flash-lite"},
                ]
            elif self.active_mode == "deep":
                chain = [
                    {"provider": "openrouter", "model": "google/gemma-4-31b-it:free"},
                    {"provider": "gemini", "model": "gemini-2.5-flash"},
                    {"provider": "gemini", "model": "gemma-4-31b-it"},
                ]
            else:  # balanced
                chain = [
                    {"provider": "openrouter", "model": "typesafe/ai-1.14"},
                    {"provider": "openrouter", "model": "nvidia/nemotron-3.5-lightning:free"},
                    {"provider": "gemini", "model": "gemini-3.5-flash-lite"},
                    {"provider": "gemini", "model": "gemini-3.5-flash"},
                    {"provider": "gemini", "model": "gemini-flash-lite-latest"},
                ]
            kilo_cfg = {
                "version": "3.0",
                "active_provider": self.active_provider,
                "active_model": self.active_model,
                "active_ai_model": self.active_ai_model,
                "active_mode": self.active_mode,
                "auto_switch_enabled": True,
                "free_tier_priority": True,
                "fallback_chain": chain,
                "last_synced": datetime.now(timezone.utc).isoformat(),
            }
            KILO_CONFIG_FILE.write_text(json.dumps(kilo_cfg, indent=2), encoding="utf-8")
        except Exception as exc:
            logger.debug("suppressed exception in auto_switcher.py: %s", exc)
            pass

    async def ensure_fresh_catalog(self, force: bool = False) -> None:
        if self._catalog_refresh_attempted and not force:
            return
        self._catalog_refresh_attempted = True
        try:
            gkey = self.vault.get_next_healthy_key("gemini")
            await refresh_live_catalog(gemini_key=gkey, force=force)
        except Exception as exc:
            logger.debug(f"Live model discovery skipped: {exc}")

    async def execute_ai_decision(
        self,
        state: Dict[str, Any],
        questions: Dict[str, Any],
        model_id: Optional[str] = None,
        timeout: float = 5.5,
        allow_free_llm_fallback: bool = True,
    ) -> Dict[str, Any]:
        """Run TypeSafe AI System-1 decision query, rotating keys & falling back cleanly."""
        start_time = time.time()
        ai_candidates = (
            [{"id": model_id, "provider": "openrouter"}]
            if model_id
            else get_ai_decision_models()
        )
        errors: List[str] = []

        # 1. Native AI System-1 Endpoint (/api/alpha/decisions) across rotating OpenRouter keys
        async with httpx.AsyncClient(timeout=timeout, verify=_get_ssl_context()) as client:
            for cand in ai_candidates:
                m_id = cand["id"]
                tried_keys: Set[str] = set()
                max_keys = max(1, len(self.vault.get_all_keys_by_provider("openrouter")))

                for _ in range(max_keys):
                    key = self.vault.get_next_healthy_key(
                        "openrouter", exclude_keys=tried_keys, require_paid_credits=True
                    )
                    if not key:
                        break
                    tried_keys.add(key)

                    try:
                        resp = await client.post(
                            "https://openrouter.ai/api/alpha/decisions",
                            headers={
                                "Authorization": f"Bearer {key}",
                                "Content-Type": "application/json",
                            },
                            json={"model": m_id, "state": state, "questions": questions},
                        )
                        if resp.status_code == 200:
                            payload = resp.json()
                            answers = payload.get("answers")
                            if isinstance(answers, dict) and answers:
                                self.vault.mark_healthy("openrouter", key)
                                self.active_ai_model = str(payload.get("model") or m_id)
                                self._sync_kilo_config()
                                return {
                                    "ok": True,
                                    "is_live_ai": True,
                                    "is_ai_native": True,
                                    "provider": "openrouter_ai",
                                    "model": self.active_ai_model,
                                    "answers": answers,
                                    "usage": payload.get("usage", {}),
                                    "latency_ms": int((time.time() - start_time) * 1000),
                                }
                            errors.append(f"ai empty answers from {m_id}")
                        elif resp.status_code == 402:
                            self.vault.mark_credits_exhausted(
                                "openrouter", key, reason=f"AI 402: {resp.text[:80]}"
                            )
                            errors.append(f"402 on {key[:10]}")
                        elif resp.status_code == 429:
                            self.vault.mark_rate_limited(
                                "openrouter", key, cooldown_seconds=_parse_retry_after(resp)
                            )
                            errors.append(f"429 on {key[:10]}")
                        elif resp.status_code in (401, 403):
                            self.vault.mark_burned(
                                "openrouter", key, reason=f"HTTP {resp.status_code}: {resp.text[:80]}"
                            )
                            errors.append(f"{resp.status_code} burned {key[:10]}")
                        elif resp.status_code == 400 and "not a valid model" in resp.text.lower():
                            errors.append(f"invalid model {m_id}")
                            break
                        else:
                            errors.append(f"HTTP {resp.status_code}: {resp.text[:80]}")
                    except Exception as exc:
                        errors.append(f"ai net err: {str(exc)[:80]}")

        # 2. Automatic Fallback to Free Structured LLMs (OpenRouter :free & Gemini Free)
        if allow_free_llm_fallback:
            sys_prompt = (
                "You are a quantitative System-1 trading signal auditor. "
                "Respond ONLY with a single compact JSON object matching the question IDs."
            )
            prompt = json.dumps({"state": state, "questions": questions}, ensure_ascii=False)
            fb = await self.execute_completion(
                prompt=prompt,
                system_prompt=sys_prompt,
                preferred_provider="gemini",
                max_tokens=280,
                timeout=timeout,
            )
            if fb.get("ok") and fb.get("is_live_ai"):
                parsed = _extract_json_object(fb.get("text", ""))
                if parsed:
                    answers = _normalize_fallback_answers(parsed, questions)
                    return {
                        "ok": True,
                        "is_live_ai": True,
                        "is_ai_native": False,
                        "provider": fb["provider"],
                        "model": fb["model"],
                        "answers": answers,
                        "latency_ms": int((time.time() - start_time) * 1000),
                    }
                errors.append(f"unparseable JSON from fallback {fb.get('model')}")

        return {
            "ok": False,
            "is_live_ai": False,
            "is_ai_native": False,
            "provider": "none",
            "model": "none",
            "answers": {},
            "errors": errors,
            "latency_ms": int((time.time() - start_time) * 1000),
        }

    def execute_ai_decision_sync(
        self,
        state: Dict[str, Any],
        questions: Dict[str, Any],
        timeout: float = 5.0,
        allow_free_llm_fallback: bool = True,
    ) -> Dict[str, Any]:
        """Thread-safe synchronous wrapper for background scanner worker threads."""
        try:
            asyncio.get_running_loop()
            box: Dict[str, Any] = {}

            def _runner():
                box["res"] = asyncio.run(
                    self.execute_ai_decision(
                        state=state,
                        questions=questions,
                        timeout=timeout,
                        allow_free_llm_fallback=allow_free_llm_fallback,
                    )
                )

            t = threading.Thread(target=_runner, daemon=True)
            t.start()
            t.join(timeout=timeout + 2.0)
            return box.get("res") or {"ok": False, "is_live_ai": False, "answers": {}, "errors": ["sync timeout"]}
        except RuntimeError:
            return asyncio.run(
                self.execute_ai_decision(
                    state=state,
                    questions=questions,
                    timeout=timeout,
                    allow_free_llm_fallback=allow_free_llm_fallback,
                )
            )

    async def execute_completion(
        self,
        prompt: str,
        system_prompt: str = "",
        preferred_provider: Optional[str] = None,
        max_tokens: int = 1000,
        timeout: float = 15.0,
    ) -> Dict[str, Any]:
        """Execute completion rotating across all healthy keys per provider & auto-discovered free models."""
        start_time = time.time()
        await self.ensure_fresh_catalog()
        ranked_models = get_ranked_free_models(preferred_provider=preferred_provider)
        errors: List[str] = []

        async with httpx.AsyncClient(timeout=timeout, verify=_get_ssl_context()) as client:
            for candidate in ranked_models:
                provider = candidate["provider"]
                model_id = candidate["id"]
                if provider == "kilo":
                    continue

                total_keys = len(self.vault.get_all_keys_by_provider(provider))
                if total_keys == 0:
                    continue

                tried_keys: Set[str] = set()
                require_paid = bool(candidate.get("requires_paid_credits", False))
                for _ in range(total_keys):
                    key = self.vault.get_next_healthy_key(
                        provider, exclude_keys=tried_keys, require_paid_credits=require_paid
                    )
                    if not key:
                        break
                    tried_keys.add(key)

                    try:
                        result = await self._call_provider(
                            provider, model_id, key, prompt, system_prompt, max_tokens,
                            timeout=timeout, client=client,
                        )
                        if result.get("ok"):
                            self.vault.mark_healthy(provider, key)
                            self.active_provider = provider
                            self.active_model = model_id
                            self._sync_kilo_config()
                            return {
                                "ok": True,
                                "is_live_ai": True,
                                "is_fallback": False,
                                "text": result.get("text"),
                                "provider": provider,
                                "model": model_id,
                                "latency_ms": int((time.time() - start_time) * 1000),
                            }

                        code = result.get("status_code")
                        if code == 429:
                            err_low = str(result.get("error", "")).lower()
                            if "temporarily rate-limited upstream" in err_low:
                                errors.append(f"{provider}/{model_id}: 429 upstream busy")
                                break  # switch model immediately without cooling down the key
                            retry_s = int(result.get("retry_after", 60))
                            self.vault.mark_rate_limited(provider, key, cooldown_seconds=retry_s)
                            errors.append(f"{provider}/{model_id}: 429")
                            continue
                        if code == 402:
                            self.vault.mark_credits_exhausted(
                                provider, key, reason=f"402 on {model_id}: {result.get('error', '')[:80]}"
                            )
                            errors.append(f"{provider}/{model_id}: 402")
                            continue
                        if code in (401, 403):
                            reason = f"HTTP {code}: {result.get('error', '')[:100]}"
                            self.vault.mark_burned(provider, key, reason)
                            errors.append(f"{provider}/{model_id}: {code}")
                            continue
                        if code == 404:
                            errors.append(f"{provider}/{model_id}: 404 model unavailable")
                            break
                        errors.append(f"{provider}/{model_id}: HTTP {code}")
                    except Exception as exc:
                        errors.append(f"{provider}/{model_id}: {str(exc)[:80]}")
                        continue

        return {
            "ok": False,
            "is_live_ai": False,
            "is_fallback": True,
            "text": "",
            "provider": "none",
            "model": "none",
            "latency_ms": int((time.time() - start_time) * 1000),
            "errors": errors,
        }

    async def _call_provider(
        self,
        provider: str,
        model_id: str,
        key: Optional[str],
        prompt: str,
        system_prompt: str,
        max_tokens: int,
        timeout: float = 15.0,
        client: Optional[httpx.AsyncClient] = None,
    ) -> Dict[str, Any]:
        """Dispatches call to specific provider protocol."""
        if client is None:
            async with httpx.AsyncClient(timeout=timeout, verify=_get_ssl_context()) as owned:
                return await self._call_provider(
                    provider, model_id, key, prompt, system_prompt, max_tokens, timeout=timeout, client=owned
                )

        if provider == "gemini":
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_id}:generateContent?key={key}"
            full_text = f"{system_prompt}\n\n{prompt}".strip() if system_prompt else prompt
            resp = await client.post(
                url,
                json={
                    "contents": [{"parts": [{"text": full_text}]}],
                    "generationConfig": {"maxOutputTokens": max_tokens, "temperature": 0.2},
                },
            )
            if resp.status_code == 200:
                candidates = resp.json().get("candidates", [])
                parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                txt = "".join(str(p.get("text", "")) for p in parts).strip()
                return {"ok": bool(txt), "text": txt, "status_code": 200}
            return {
                "ok": False,
                "status_code": resp.status_code,
                "retry_after": _parse_retry_after(resp),
                "error": resp.text,
            }

        elif provider == "openrouter":
            url = "https://openrouter.ai/api/v1/chat/completions"
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            resp = await client.post(
                url,
                headers=headers,
                json={"model": model_id, "messages": messages, "max_tokens": max_tokens},
            )
            if resp.status_code == 200:
                choices = resp.json().get("choices", [])
                txt = choices[0].get("message", {}).get("content", "") if choices else ""
                return {"ok": bool(txt), "text": txt, "status_code": 200}
            return {
                "ok": False,
                "status_code": resp.status_code,
                "retry_after": _parse_retry_after(resp),
                "error": resp.text,
            }

        elif provider == "huggingface":
            url = "https://router.huggingface.co/v1/chat/completions"
            headers = {"Authorization": f"Bearer {key}", "Content-Type": "application/json"}
            messages = []
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            messages.append({"role": "user", "content": prompt})
            resp = await client.post(
                url,
                headers=headers,
                json={"model": model_id, "messages": messages, "max_tokens": max_tokens},
            )
            if resp.status_code == 200:
                choices = resp.json().get("choices", [])
                txt = choices[0].get("message", {}).get("content", "") if choices else ""
                return {"ok": True, "text": txt, "status_code": 200}
            return {"ok": False, "status_code": resp.status_code, "error": resp.text}

        return {"ok": False, "status_code": 400, "error": f"Unknown provider: {provider}"}


auto_switcher = AIAutoSwitcher()


