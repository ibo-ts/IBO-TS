with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i in range(725, 745):
    print(f'{i+1}: {lines[i].strip()}')

