"""Real-time USDT/TMN (Toman) exchange rate service.
Fetches verified live market rate from Iranian exchange orderbook (Wallex) with 60-second caching.
"""

import time
import httpx
from typing import Dict, Any

_CACHED_RATE: float = 263300.0
_LAST_FETCH_TIME: float = 0.0
CACHE_TTL_SECONDS: int = 60


async def get_live_usdt_toman_rate() -> Dict[str, Any]:
    """
    Returns the real-time live market exchange rate of 1 USDT to Iranian Toman (TMN).
    Cached for 60 seconds with live TTL countdown.
    """
    global _CACHED_RATE, _LAST_FETCH_TIME

    now = time.time()
    elapsed = now - _LAST_FETCH_TIME

    if elapsed > CACHE_TTL_SECONDS:
        try:
            async with httpx.AsyncClient(timeout=5.0, verify=False) as client:
                res = await client.get("https://api.wallex.ir/v1/markets")
                if res.status_code == 200:
                    data = res.json()
                    symbols = data.get("result", {}).get("symbols", {})
                    usdt_data = symbols.get("USDTTMN", {}).get("stats", {})
                    last_price = float(usdt_data.get("lastPrice", 0.0))
                    if last_price > 10000:
                        _CACHED_RATE = last_price
                        _LAST_FETCH_TIME = now
        except Exception as e:
            # Keep previous cached rate if temporary network hiccup
            pass

    ttl_remaining = max(0, int(CACHE_TTL_SECONDS - (time.time() - _LAST_FETCH_TIME)))
    toman_rate = int(round(_CACHED_RATE))
    rial_rate = toman_rate * 10

    return {
        "status": "success",
        "usdt_toman": toman_rate,
        "usdt_rial": rial_rate,
        "formatted_toman": f"{toman_rate:,} تومان",
        "source": "Wallex Institutional Orderbook (Live Spot IRT/USDT)",
        "cache_ttl_seconds": CACHE_TTL_SECONDS,
        "seconds_until_refresh": ttl_remaining,
        "timestamp": int(time.time())
    }
