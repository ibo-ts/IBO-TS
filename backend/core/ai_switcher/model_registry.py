"""
AI Model Registry & Live Free/AI Tier Auto-Discovery Catalog
=============================================================
Catalogs and dynamically refreshes the latest free models and AI System-1
engines across OpenRouter (AI + :free) and Google Gemini.
"""

import json
import re
import time
import logging
from pathlib import Path
from typing import Dict, Any, List, Optional
import httpx

logger = logging.getLogger("AIModelRegistry")

BASE_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = BASE_DIR.parent.parent.parent
MODEL_CACHE_FILE = PROJECT_ROOT / "ai_models_cache.json"
CACHE_TTL_SECONDS = 6 * 3600

# Baseline verified catalog (dynamically augmented by live API discovery)
FREE_MODELS_CATALOG: List[Dict[str, Any]] = [
    # --- TYPESAFE AI SYSTEM-1 DECISION ENGINE (OpenRouter Alpha Decisions) ---
    {
        "id": "typesafe/ai-1.14",
        "provider": "openrouter",
        "endpoint_type": "ai_decisions",
        "tier": "AI-System1",
        "category": "System-1 Semantic Decision & Tail-Risk Engine",
        "description": "TypeSafe AI 1.14 on OpenRouter /api/alpha/decisions",
        "quality_score": 100,
        "is_free": True,
        "requires_paid_credits": True,
    },
    # --- LATEST GEMINI FREE MODELS (Verified Live v1beta/models) ---
    {
        "id": "gemini-3.5-flash-lite",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "High Speed / Reasoning",
        "description": "Google Gemini 3.5 Flash Lite - ultra-fast free tier",
        "quality_score": 99,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemini-3.5-flash",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "Advanced Reasoning",
        "description": "Google Gemini 3.5 Flash - flagship fast reasoning",
        "quality_score": 99,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemini-3.1-flash-lite",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "High Throughput",
        "description": "Google Gemini 3.1 Flash Lite",
        "quality_score": 98,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemini-flash-lite-latest",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "Rolling Latest Alias",
        "description": "Google Gemini Flash Lite Latest auto-alias",
        "quality_score": 98,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemini-flash-latest",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "Rolling Latest Alias",
        "description": "Google Gemini Flash Latest auto-alias",
        "quality_score": 97,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemini-2.5-flash",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-1",
        "category": "Reliable Reasoning",
        "description": "Google Gemini 2.5 Flash",
        "quality_score": 96,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "gemma-4-31b-it",
        "provider": "gemini",
        "endpoint_type": "gemini_generate",
        "tier": "Tier-2",
        "category": "Open Weights on Gemini API",
        "description": "Google Gemma 4 31B IT via Gemini API",
        "quality_score": 92,
        "is_free": True,
        "requires_paid_credits": False,
    },
    # --- LATEST OPENROUTER :FREE MODELS (Verified Live) ---
    {
        "id": "nvidia/nemotron-3.5-lightning:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-1",
        "category": "Fast Reasoning & Structured Output",
        "description": "Nvidia Nemotron 3.5 Lightning (:free)",
        "quality_score": 96,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "google/gemma-4-31b-it:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-1",
        "category": "Reasoning & Analysis",
        "description": "Google Gemma 4 31B Instruct (:free)",
        "quality_score": 95,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "google/gemma-4-26b-a4b-it:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-1",
        "category": "MoE Speed & Accuracy",
        "description": "Google Gemma 4 26B A4B Instruct (:free)",
        "quality_score": 94,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "cohere/north-mini-code:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-1",
        "category": "Dedicated Coding",
        "description": "Cohere North Mini Code (:free)",
        "quality_score": 94,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-2",
        "category": "Mega Reasoning",
        "description": "Nvidia Nemotron 3 Ultra 550B (:free)",
        "quality_score": 93,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-2",
        "category": "Reasoning & Math",
        "description": "Nvidia Nemotron 3 Nano Omni Reasoning (:free)",
        "quality_score": 91,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "liquid/lfm-3-1.7b:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-2",
        "category": "Ultra-Low Latency Edge",
        "description": "Liquid LFM 3 1.7B (:free)",
        "quality_score": 90,
        "is_free": True,
        "requires_paid_credits": False,
    },
    {
        "id": "liquid/lfm-2.5-2.6b:free",
        "provider": "openrouter",
        "endpoint_type": "chat_completions",
        "tier": "Tier-2",
        "category": "Edge & Speed",
        "description": "Liquid LFM 2.5 2.6B (:free)",
        "quality_score": 89,
        "is_free": True,
        "requires_paid_credits": False,
    },
    # --- HUGGINGFACE MODELS (Requires Prepaid Credits on HF Router) ---
    {
        "id": "meta-llama/Llama-3.1-8B-Instruct:fastest",
        "provider": "huggingface",
        "endpoint_type": "chat_completions",
        "tier": "Tier-2",
        "category": "Open Source",
        "description": "Meta Llama 3.1 8B via HF Inference Router",
        "quality_score": 89,
        "is_free": False,
        "requires_paid_credits": True,
    },
]

_LIVE_DISCOVERED_MODELS: List[Dict[str, Any]] = []
_LAST_DISCOVERY_TS: float = 0.0


def _score_discovered_gemini(model_id: str) -> int:
    low = model_id.lower()
    if any(bad in low for bad in ("tts", "image", "audio", "robotics", "embedding", "veo", "banana")):
        return 0
    base = 88
    m = re.search(r"gemini-(\d+(?:\.\d+)?)", low)
    if m:
        ver = float(m.group(1))
        base = min(99, 90 + int(ver * 2))
    elif "gemma-4" in low:
        base = 92
    if "latest" in low:
        base += 2
    if "flash-lite" in low:
        base += 1
    if "preview" in low:
        base -= 1
    return min(99, base)


def _merge_models(base: List[Dict[str, Any]], discovered: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    by_key = {(m["provider"], m["id"]): dict(m) for m in base}
    for m in discovered:
        k = (m["provider"], m["id"])
        if k not in by_key or int(m.get("quality_score", 0)) > int(by_key[k].get("quality_score", 0)):
            by_key[k] = dict(m)
    return list(by_key.values())


def _load_cached_discovery() -> List[Dict[str, Any]]:
    global _LIVE_DISCOVERED_MODELS, _LAST_DISCOVERY_TS
    if _LIVE_DISCOVERED_MODELS and (time.time() - _LAST_DISCOVERY_TS) < CACHE_TTL_SECONDS:
        return _LIVE_DISCOVERED_MODELS
    if MODEL_CACHE_FILE.is_file():
        try:
            payload = json.loads(MODEL_CACHE_FILE.read_text(encoding="utf-8"))
            if (time.time() - float(payload.get("updated_at", 0))) < CACHE_TTL_SECONDS:
                _LIVE_DISCOVERED_MODELS = payload.get("models", [])
                _LAST_DISCOVERY_TS = float(payload.get("updated_at", 0))
                return _LIVE_DISCOVERED_MODELS
        except Exception as exc:
            logger.debug("suppressed exception in model_registry.py: %s", exc)
            pass
    return _LIVE_DISCOVERED_MODELS


async def refresh_live_catalog(gemini_key: Optional[str] = None, force: bool = False) -> Dict[str, Any]:
    """Fetch latest free models & AI entries live from OpenRouter and Gemini APIs."""
    global _LIVE_DISCOVERED_MODELS, _LAST_DISCOVERY_TS
    now = time.time()
    if not force and _LIVE_DISCOVERED_MODELS and (now - _LAST_DISCOVERY_TS) < CACHE_TTL_SECONDS:
        return {"refreshed": False, "count": len(_LIVE_DISCOVERED_MODELS)}

    discovered: List[Dict[str, Any]] = []
    errors: List[str] = []

    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            resp = await client.get("https://openrouter.ai/api/v1/models")
            if resp.status_code == 200:
                for item in resp.json().get("data", []):
                    mid = str(item.get("id", ""))
                    if not mid:
                        continue
                    pricing = item.get("pricing") or {}
                    is_zero = str(pricing.get("prompt", "")) in ("0", "0.0") and str(pricing.get("completion", "")) in ("0", "0.0")
                    if mid.endswith(":free") or (is_zero and ":free" not in mid and "openrouter/free" in mid):
                        score = 95 if any(x in mid for x in ("nemotron-3.5", "gemma-4-31b", "north-mini-code")) else 90
                        discovered.append({
                            "id": mid,
                            "provider": "openrouter",
                            "endpoint_type": "chat_completions",
                            "tier": "Tier-Live",
                            "category": "Live Discovered Free",
                            "description": item.get("name", mid),
                            "quality_score": score,
                            "is_free": True,
                            "requires_paid_credits": False,
                        })
                    elif mid.startswith("typesafe/ai-") and "router" not in mid:
                        discovered.append({
                            "id": mid,
                            "provider": "openrouter",
                            "endpoint_type": "ai_decisions",
                            "tier": "AI-System1",
                            "category": "Live Discovered AI",
                            "description": item.get("name", mid),
                            "quality_score": 100,
                            "is_free": True,
                            "requires_paid_credits": True,
                        })
        except Exception as exc:
            errors.append(f"openrouter_discovery: {exc}")

        if gemini_key:
            try:
                rg = await client.get(f"https://generativelanguage.googleapis.com/v1beta/models?key={gemini_key}")
                if rg.status_code == 200:
                    for gm in rg.json().get("models", []):
                        methods = gm.get("supportedGenerationMethods", [])
                        if "generateContent" not in methods:
                            continue
                        mid = str(gm.get("name", "")).replace("models/", "")
                        score = _score_discovered_gemini(mid)
                        if score <= 0:
                            continue
                        discovered.append({
                            "id": mid,
                            "provider": "gemini",
                            "endpoint_type": "gemini_generate",
                            "tier": "Tier-Live",
                            "category": "Live Discovered Gemini Free",
                            "description": gm.get("displayName", mid),
                            "quality_score": score,
                            "is_free": True,
                            "requires_paid_credits": False,
                        })
            except Exception as exc:
                errors.append(f"gemini_discovery: {exc}")

    if discovered:
        _LIVE_DISCOVERED_MODELS = discovered
        _LAST_DISCOVERY_TS = now
        try:
            MODEL_CACHE_FILE.write_text(
                json.dumps({"updated_at": now, "models": discovered}, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
        except Exception as exc:
            logger.warning(f"Failed writing model cache: {exc}")

    return {"refreshed": True, "count": len(discovered), "errors": errors}


def get_ranked_free_models(
    preferred_provider: Optional[str] = None,
    include_ai_alpha: bool = False,
) -> List[Dict[str, Any]]:
    """Return ranked free models (optionally including AI decision endpoints first)."""
    combined = _merge_models(FREE_MODELS_CATALOG, _load_cached_discovery())
    models = [
        m for m in combined
        if m.get("is_free", True)
        and (include_ai_alpha or m.get("endpoint_type") != "ai_decisions")
    ]
    if preferred_provider:
        models.sort(
            key=lambda m: (m["provider"] == preferred_provider, int(m.get("quality_score", 0))),
            reverse=True,
        )
    else:
        models.sort(key=lambda m: int(m.get("quality_score", 0)), reverse=True)
    return models


def get_ai_decision_models() -> List[Dict[str, Any]]:
    """Return all registered/discovered AI /api/alpha/decisions models ranked newest first."""
    combined = _merge_models(FREE_MODELS_CATALOG, _load_cached_discovery())
    ais = [m for m in combined if m.get("endpoint_type") == "ai_decisions"]

    def _ver_key(item: Dict[str, Any]) -> tuple:
        m = re.search(r"(\d+)\.(\d+)", item["id"])
        ver = (int(m.group(1)), int(m.group(2))) if m else (0, 0)
        return (int(item.get("quality_score", 0)), ver)

    ais.sort(key=_ver_key, reverse=True)
    return ais

