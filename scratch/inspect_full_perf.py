with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

# Let's inspect the entire get_portfolio_performance function structure
start = text.find('async def get_portfolio_performance(')
end = text.find('@router.', start + 1)
print(f'Function length: {end - start} chars')
print(text[start:start+1200])

