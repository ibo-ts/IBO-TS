"""
Multi-exchange public market discovery for IBO-TS scanner.
Each class exposes discover_symbols(market_type) -> List[str]
using FREE public endpoints (no API key required).
All network calls are wrapped with try/except so one dead exchange
never stops the wheel.
"""

from __future__ import annotations

import time
import logging
from typing import List, Optional, Dict, Any
import requests

logger = logging.getLogger("multi_exchange_discovery")

# --------------------------------------------------------------------------- #
# Base helper
# --------------------------------------------------------------------------- #

def _safe_get(url: str, timeout: int = 8) -> Optional[Dict[str, Any]]:
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent": "IBO-TS-Scanner/1.0"})
        if r.status_code == 200:
            return r.json()
    except Exception as exc:
        logger.debug("Discovery GET failed %s: %s", url, exc)
    return None


def _normalize_symbol(raw: str) -> str:
    """Return symbol in BASE/QUOTE format (e.g. BTC/USDT)."""
    s = raw.strip().upper().replace("-", "/").replace("_", "/")
    if "/" not in s and s.endswith("USDT"):
        s = s[:-4] + "/USDT"
    return s


def _dedup(seq: List[str]) -> List[str]:
    seen = set()
    uniq: List[str] = []
    for s in seq:
        if s not in seen:
            seen.add(s)
            uniq.append(s)
    return uniq


# --------------------------------------------------------------------------- #
# Bitunix (spot + futures) — public endpoints
# --------------------------------------------------------------------------- #

class BitunixDiscovery:
    BASE = "https://fapi.bitunix.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{BitunixDiscovery.BASE}/api/v1/futures/market/trading_pairs", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol") or item.get("pair")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("Bitunix futures discovery failed: %s", exc)

        try:
            data = _safe_get(f"{BitunixDiscovery.BASE}/api/v1/spot/market/trading_pairs", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol") or item.get("pair")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# CoinEx (spot + futures)
# --------------------------------------------------------------------------- #

class CoinExDiscovery:
    BASE = "https://api.coinex.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{CoinExDiscovery.BASE}/v1/market/ticker/all", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), dict):
                for pair in data["data"].keys():
                    out.append(_normalize_symbol(pair))
        except Exception as exc:
            logger.warning("CoinEx spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{CoinExDiscovery.BASE}/v1/futures/ticker?market_type=all", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("market") or item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)