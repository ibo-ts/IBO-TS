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

# --------------------------------------------------------------------------- #
# LBank (spot + futures)
# --------------------------------------------------------------------------- #

class LBankDiscovery:
    BASE = "https://api.lbank.info"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{LBankDiscovery.BASE}/v1/currencyPairs.do", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("symbol") or item.get("pair")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("LBank spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{LBankDiscovery.BASE}/v2/futures/market/symbols.do", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("symbol") or item.get("pair")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)

# --------------------------------------------------------------------------- #
# Toobit (spot + futures)
# --------------------------------------------------------------------------- #

class ToobitDiscovery:
    BASE = "https://api.toobit.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{ToobitDiscovery.BASE}/v1/spot/ticker/price", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("Toobit spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{ToobitDiscovery.BASE}/v1/futures/ticker/price", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# Bitget (spot + futures)
# --------------------------------------------------------------------------- #

class BitgetDiscovery:
    BASE = "https://api.bitget.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{BitgetDiscovery.BASE}/api/v2/spot/market/symbols", timeout=10)
            if data and data.get("code") == "00000" and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbolName") or item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("Bitget spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{BitgetDiscovery.BASE}/api/v2/mix/market/contracts?productType=USDT-FUTURES", timeout=10)
            if data and data.get("code") == "00000" and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbolName") or item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# KuCoin (spot + futures)
# --------------------------------------------------------------------------- #

class KuCoinDiscovery:
    BASE = "https://api.kucoin.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{KuCoinDiscovery.BASE}/api/v1/symbols", timeout=10)
            if data and data.get("code") == "200000" and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("KuCoin spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{KuCoinDiscovery.BASE}/api/v1/contracts/active", timeout=10)
            if data and data.get("code") == "200000" and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# MEXC (spot + futures)
# --------------------------------------------------------------------------- #

class MexcDiscovery:
    BASE = "https://api.mexc.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []

# --------------------------------------------------------------------------- #
# OKX (spot + futures/swap)
# --------------------------------------------------------------------------- #

class OkxDiscovery:
    BASE = "https://www.okx.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        for inst_type in ("SPOT", "FUTURES", "SWAP"):
            try:
                data = _safe_get(
                    f"{OkxDiscovery.BASE}/api/v5/public/instruments?instType={inst_type}",
                    timeout=10,
                )
                if data and data.get("code") == "0" and isinstance(data.get("data"), list):
                    for item in data["data"]:
                        sym = item.get("instId")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
            except Exception:
                pass
        return _dedup(out)


# --------------------------------------------------------------------------- #
# Bybit (spot + linear futures)
# --------------------------------------------------------------------------- #

class BybitDiscovery:
    BASE = "https://api.bybit.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        for category in ("spot", "linear"):
            try:
                data = _safe_get(
                    f"{BybitDiscovery.BASE}/v5/market/instruments-info?category={category}",
                    timeout=10,
                )
                if data and data.get("retCode") == 0 and isinstance(data.get("result"), dict):
                    items = data["result"].get("list", [])
                    for item in items:
                        sym = item.get("symbol")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
            except Exception:
                pass
        return _dedup(out)


# --------------------------------------------------------------------------- #
# Binance (spot + futures)
# --------------------------------------------------------------------------- #

class BinanceDiscovery:
    BASE = "https://api.binance.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{BinanceDiscovery.BASE}/api/v3/exchangeInfo", timeout=10)
            if data and isinstance(data.get("symbols"), list):
                for item in data["symbols"]:
                    if item.get("status") == "TRADING":
                        sym = item.get("symbol")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("Binance spot discovery failed: %s", exc)

        try:
            data = _safe_get(
                f"{BinanceDiscovery.BASE}/fapi/v1/exchangeInfo", timeout=10
            )
            if data and isinstance(data.get("symbols"), list):
                for item in data["symbols"]:
                    if item.get("status") == "TRADING":
                        sym = item.get("symbol")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# Gate.io (spot + futures)
# --------------------------------------------------------------------------- #

class GateioDiscovery:
    BASE = "https://api.gateio.ws"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{GateioDiscovery.BASE}/api/v4/spot/currency_pairs", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("id") or item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("Gate.io spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{GateioDiscovery.BASE}/api/v4/futures/usdt/contracts", timeout=10)
            if isinstance(data, list):
                for item in data:
                    sym = item.get("id") or item.get("name") or item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# Registry
# --------------------------------------------------------------------------- #

DISCOVERY_REGISTRY: Dict[str, Any] = {
    "bitunix": BitunixDiscovery,
    "coinex": CoinExDiscovery,
    "lbank": LBankDiscovery,
    "bingx": BingXDiscovery,
    "toobit": ToobitDiscovery,
    "bitget": BitgetDiscovery,
    "kucoin": KuCoinDiscovery,
    "mexc": MexcDiscovery,
    "okx": OkxDiscovery,
    "bybit": BybitDiscovery,
    "binance": BinanceDiscovery,
    "gateio": GateioDiscovery,
}


def list_discovery_classes() -> List[str]:
    return sorted(DISCOVERY_REGISTRY.keys())


def discover_all_symbols(exchange_ids: Optional[List[str]] = None) -> Dict[str, List[str]]:
    """
    Run discovery for each exchange in registry (or subset) and return
    {exchange_id: [symbols,...]}. Failed exchanges return [].
    """
    targets = exchange_ids or list(DISCOVERY_REGISTRY.keys())
    results: Dict[str, List[str]] = {}
    for ex_id in targets:
        cls = DISCOVERY_REGISTRY.get(ex_id.lower())
        if cls is None:
            results[ex_id] = []
            continue
        try:
            syms = cls.discover("all")
            results[ex_id] = syms
        except Exception as exc:
            logger.exception("Discovery crashed for %s: %s", ex_id, exc)
            results[ex_id] = []
    return results
        try:
            data = _safe_get(f"{MexcDiscovery.BASE}/v3/exchangeInfo", timeout=10)
            if data and isinstance(data.get("symbols"), list):
                for item in data["symbols"]:
                    if item.get("status") == 1:
                        sym = item.get("symbol")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("MEXC spot discovery failed: %s", exc)

        try:
            data = _safe_get(f"{MexcDiscovery.BASE}/v3/exchangeInfo?symbolType=FUTURES", timeout=10)
            if data and isinstance(data.get("symbols"), list):
                for item in data["symbols"]:
                    if item.get("status") == 1:
                        sym = item.get("symbol")
                        if sym:
                            out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)


# --------------------------------------------------------------------------- #
# BingX (spot + swap/futures)
# --------------------------------------------------------------------------- #

class BingXDiscovery:
    BASE = "https://open-api.bingx.com"

    @staticmethod
    def discover(market_type: str = "all") -> List[str]:
        out: List[str] = []
        try:
            data = _safe_get(f"{BingXDiscovery.BASE}/openApi/swap/v2/quote/contracts", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception as exc:
            logger.warning("BingX swap discovery failed: %s", exc)

        try:
            data = _safe_get(f"{BingXDiscovery.BASE}/openApi/spot/v1/symbols", timeout=10)
            if data and data.get("code") == 0 and isinstance(data.get("data"), list):
                for item in data["data"]:
                    sym = item.get("symbol")
                    if sym:
                        out.append(_normalize_symbol(str(sym)))
        except Exception:
            pass

        return _dedup(out)