with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if i >= 500 and i <= 620:
        print(f'{i+1}: {l.strip()[:100]}')

