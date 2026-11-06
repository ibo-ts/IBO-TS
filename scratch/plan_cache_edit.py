# Write the cache wrapper logic in signals_routes.py
with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Add _PERFORMANCE_RESPONSE_CACHE definition near _ANALYTICS_CACHE
cache_def = '''_PERFORMANCE_RESPONSE_CACHE: Dict[str, Any] = {}
_PERFORMANCE_CACHE_TTL_SEC = 30.0  # 30-second hot cache for instant sub-millisecond response
'''

# Let's check where to place it
print('Contains _ANALYTICS_CACHE:', '_ANALYTICS_CACHE' in text)

