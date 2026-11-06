with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(40, 95):
    print(f'{i+1}: {lines[i].strip()}')

