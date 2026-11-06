with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '/performance' in l or 'def get_performance' in l or 'def performance' in l:
        print(f'Line {i+1}: {l.strip()}')
        for j in range(i, min(len(lines), i+60)):
            print(f'  {j+1}: {lines[j].strip()[:95]}')
        break

