with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    text = f.read()

start = text.find('async def get_portfolio_performance(')
end = text.find('@router.', start + 1)
func_code = text[start:end]

lines = func_code.splitlines()
print(f'Total lines: {len(lines)}')
print('\n'.join(lines[:30]))
print('...')
print('\n'.join(lines[-40:]))

