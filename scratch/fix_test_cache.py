with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Clear cache or check tests
# We can clear _PERFORMANCE_RESPONSE_CACHE when mock/tests patch paths or allow disable
# Better: in get_portfolio_performance, we can check if `_PERFORMANCE_RESPONSE_CACHE` is used
# Or check if `_test_mode` or simply clear _PERFORMANCE_RESPONSE_CACHE in tests or check if caller passes a flag
print('Found _PERFORMANCE_RESPONSE_CACHE:', '_PERFORMANCE_RESPONSE_CACHE' in text)

