"""
AI Auto Switcher & Model Registry Package
=========================================
"""

from .model_registry import (
    FREE_MODELS_CATALOG,
    get_ranked_free_models,
    get_jev_decision_models,
    refresh_live_catalog,
)
from .key_vault import key_vault, AIKeyVault
from .health_tester import health_tester, AIHealthTester
from .auto_switcher import auto_switcher, AIAutoSwitcher

__all__ = [
    "FREE_MODELS_CATALOG",
    "get_ranked_free_models",
    "get_jev_decision_models",
    "refresh_live_catalog",
    "key_vault",
    "AIKeyVault",
    "health_tester",
    "AIHealthTester",
    "auto_switcher",
    "AIAutoSwitcher",
]

