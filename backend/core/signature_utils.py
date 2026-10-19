"""Cryptographic signing and utility functions for multi-exchange API authentication."""

import hmac
import hashlib
import time
import base64
import urllib.parse
from typing import Dict, Any, Optional, List


def current_timestamp_ms() -> int:
    """Returns current Unix timestamp in milliseconds."""
    return int(time.time() * 1000)


def current_timestamp_s() -> int:
    """Returns current Unix timestamp in seconds."""
    return int(time.time())


def build_query_string(params: Dict[str, Any], sort: bool = True, urlencode: bool = True) -> str:
    """Builds a query string from dictionary parameters."""
    if not params:
        return ""
    
    items = sorted(params.items()) if sort else list(params.items())
    
    filtered_items = []
    for k, v in items:
        if v is not None:
            if isinstance(v, bool):
                v_str = "true" if v else "false"
            else:
                v_str = str(v)
            filtered_items.append((k, v_str))
            
    if urlencode:
        return urllib.parse.urlencode(filtered_items)
    else:
        return "&".join(f"{k}={v}" for k, v in filtered_items)


def hmac_sha256_hex(secret: str, message: str) -> str:
    """HMAC-SHA256 returning lower-case hex string (Standard for Binance, Bybit, CoinEx, BingX, etc.)."""
    return hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).hexdigest()


def hmac_sha256_base64(secret: str, message: str) -> str:
    """HMAC-SHA256 returning Base64 string (Standard for HTX / Huobi, OKX, etc.)."""
    digest = hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256
    ).digest()
    return base64.b64encode(digest).decode("utf-8")


def hmac_sha512_hex(secret: str, message: str) -> str:
    """HMAC-SHA512 returning lower-case hex string (Standard for Gate.io v4, Kraken, etc.)."""
    return hmac.new(
        secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha512
    ).hexdigest()


def sha256_hex(data: str) -> str:
    """SHA-256 hash returned as lowercase hex string."""
    return hashlib.sha256(data.encode("utf-8")).hexdigest()


def sha512_hex(data: str) -> str:
    """SHA-512 hash returned as lowercase hex string (Used for Gate.io body hashing)."""
    return hashlib.sha512(data.encode("utf-8")).hexdigest()


def md5_hex(data: str) -> str:
    """MD5 hash returned as lowercase hex string (Used by legacy LBank and some custom endpoints)."""
    return hashlib.md5(data.encode("utf-8")).hexdigest()
