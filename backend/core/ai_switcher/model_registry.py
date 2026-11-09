"""
AI Model Registry & Free Tier Catalog
=====================================
Catalogs and ranks the latest free models across Gemini, OpenRouter,
HuggingFace, and Kilo Native engines based on performance, coding alpha, and latency.
"""

from typing import Dict, Any, List

# Ranked list of the best and latest free models across providers
FREE_MODELS_CATALOG: List[Dict[str, Any]] = [
    # --- GEMINI FREE MODELS ---
    {
        "id": "gemini-flash-lite-latest",
        "provider": "gemini",
        "tier": "Tier-1",
        "category": "High Speed / General",
        "description": "Google Gemini Flash Lite - ultra-low latency & high throughput",
        "quality_score": 99,
        "is_free": True,
    },
    {
        "id": "nvidia/nemotron-3.5-lightning:free",
        "provider": "openrouter",
        "tier": "Tier-1",
        "category": "Coding & General",
        "description": "Nvidia Nemotron 3.5 Lightning - state-of-the-art open weights",
        "quality_score": 98,
        "is_free": True,
    },
    {
        "id": "cohere/north-mini-code:free",
        "provider": "openrouter",
        "tier": "Tier-1",
        "category": "Dedicated Coding",
        "description": "Cohere North Mini Code - optimized for software development",
        "quality_score": 97,
        "is_free": True,
    },
    {
        "id": "gemini-flash-latest",
        "provider": "gemini",
        "tier": "Tier-1",
        "category": "Coding & Reasoning",
        "description": "Google Gemini Flash - multimodal & advanced reasoning",
        "quality_score": 96,
        "is_free": True,
    },
    {
        "id": "liquid/lfm-2.5-2.6b:free",
        "provider": "openrouter",
        "tier": "Tier-2",
        "category": "Edge & Speed",
        "description": "Liquid LFM 2.5 - dynamic fluid neural network architecture",
        "quality_score": 90,
        "is_free": True,
    },
    {
        "id": "nvidia/nemotron-3-nano-omni-30b-a3b-reasoning:free",
        "provider": "openrouter",
        "tier": "Tier-2",
        "category": "Reasoning & Math",
        "description": "Nvidia Nemotron 3 Nano Omni Reasoning",
        "quality_score": 91,
        "is_free": True,
    },
    {
        "id": "nvidia/nemotron-3-ultra-550b-a55b:free",
        "provider": "openrouter",
        "tier": "Tier-2",
        "category": "Mega Model",
        "description": "Nvidia Nemotron 3 Ultra 550B - massive capability",
        "quality_score": 92,
        "is_free": True,
    },

    # --- KILO NATIVE FREE MODELS ---
    {
        "id": "kilo/free-tier",
        "provider": "kilo",
        "tier": "Tier-1",
        "category": "Native Kilo Orchestrator",
        "description": "Kilo CLI default free model tier",
        "quality_score": 95,
        "is_free": True,
    },
    {
        "id": "kilo/auto-best",
        "provider": "kilo",
        "tier": "Tier-1",
        "category": "Native Dynamic Best",
        "description": "Kilo CLI auto-switched optimal free engine",
        "quality_score": 97,
        "is_free": True,
    },

    # --- HUGGINGFACE MODELS ---
    {
        "id": "meta-llama/Llama-3.1-8B-Instruct:fastest",
        "provider": "huggingface",
        "tier": "Tier-2",
        "category": "Open Source",
        "description": "Meta Llama 3.1 8B via HF Inference Router",
        "quality_score": 89,
        "is_free": False,  # Requires pre-paid credits on HF
    },
]


def get_ranked_free_models(preferred_provider: str = None) -> List[Dict[str, Any]]:
    """Returns free models sorted by quality score descending."""
    models = [m for m in FREE_MODELS_CATALOG if m.get("is_free", True)]
    if preferred_provider:
        models.sort(
            key=lambda m: (m["provider"] == preferred_provider, m["quality_score"]),
            reverse=True
        )
    else:
        models.sort(key=lambda m: m["quality_score"], reverse=True)
    return models
