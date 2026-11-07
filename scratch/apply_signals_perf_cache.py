with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Replace _ANALYTICS_TTL_SEC
text = text.replace(
    '_ANALYTICS_CACHE: Dict[str, Any] = {"at": 0.0, "data": None}\n_ANALYTICS_TTL_SEC = 15.0\n_ANALYTICS_FAIL_UNTIL = 0.0\n_ANALYTICS_CONSECUTIVE_FAILURES = 0',
    '_ANALYTICS_CACHE: Dict[str, Any] = {"at": 0.0, "data": None}\n_ANALYTICS_TTL_SEC = 60.0\n_ANALYTICS_FAIL_UNTIL = 0.0\n_ANALYTICS_CONSECUTIVE_FAILURES = 0\n\n_PERFORMANCE_RESPONSE_CACHE: Dict[str, Dict[str, Any]] = {}\n_PERFORMANCE_CACHE_TTL_SEC = 30.0'
)

# In get_portfolio_performance:
target_start = '''@router.get("/performance")
async def get_portfolio_performance(
    timeframe: str = Query("all", description="24h | 7d | 30d | all")
):
    """Real performance analytics from live trade history (no demo fallbacks)."""
    import datetime'''

replace_start = '''@router.get("/performance")
async def get_portfolio_performance(
    timeframe: str = Query("all", description="24h | 7d | 30d | all")
):
    """Real performance analytics from live trade history (no demo fallbacks)."""
    import datetime

    now_mono = time.monotonic()
    cached_entry = _PERFORMANCE_RESPONSE_CACHE.get(timeframe)
    if cached_entry and (now_mono - cached_entry.get("at", 0.0) < _PERFORMANCE_CACHE_TTL_SEC):
        return cached_entry.get("data")'''

text = text.replace(target_start, replace_start)

# At the end of get_portfolio_performance:
target_end = '''        "open_positions": [
            {
                "symbol": str(t.get("symbol", "")),
                "direction": str(t.get("direction", "")),
                "live_pnl_pct": round(float(t.get("live_pnl_pct") or 0.0), 2),
                "status": str(t.get("status", "OPEN")),
            }
            for t in open_trades[:12]
        ],
    }


@router.get("/history")'''

replace_end = '''        "open_positions": [
            {
                "symbol": str(t.get("symbol", "")),
                "direction": str(t.get("direction", "")),
                "live_pnl_pct": round(float(t.get("live_pnl_pct") or 0.0), 2),
                "status": str(t.get("status", "OPEN")),
            }
            for t in open_trades[:12]
        ],
    }

    _PERFORMANCE_RESPONSE_CACHE[timeframe] = {
        "at": time.monotonic(),
        "data": perf_response_data
    }
    return perf_response_data


@router.get("/history")'''

# We need the return { ... } to be assigned to perf_response_data
# Let's locate `return {\n        "status": "success",\n        "timeframe": timeframe,`
text = text.replace(
    '    return {\n        "status": "success",\n        "timeframe": timeframe,',
    '    perf_response_data = {\n        "status": "success",\n        "timeframe": timeframe,'
)
text = text.replace(target_end, replace_end)

with open('backend/api/routes/signals_routes.py', 'w', encoding='utf-8') as f:
    f.write(text)

print('Updated signals_routes.py accurately!')

