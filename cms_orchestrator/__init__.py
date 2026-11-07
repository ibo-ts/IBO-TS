"""
IBO-TS Multi-Provider AI Engine & Free-Tier Auto-Switcher
Provides continuous key rotation and model fallback cascade across:
- Google AI Studio (Gemini 3.5 Flash, 3.5 Flash Lite)
- OpenRouter (Nemotron 3.5, Super VL, North Mini Code, Liquid LFM)
- Hugging Face Serverless Inference
"""
from .llm_provider_pool import ai_pool, LLMProviderPool, AGENT_MODEL_ROUTES
from .orchestrator_core import orchestrator, OrchestratorEngine

__all__ = ["ai_pool", "LLMProviderPool", "AGENT_MODEL_ROUTES", "orchestrator", "OrchestratorEngine"]


