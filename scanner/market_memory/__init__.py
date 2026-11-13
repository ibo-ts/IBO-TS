"""Observational market-memory subsystem; disabled unless explicitly enabled."""

from .service import MarketMemoryService, get_market_memory

__all__ = ["MarketMemoryService", "get_market_memory"]
