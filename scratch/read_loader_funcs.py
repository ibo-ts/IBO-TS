with open('backend/api/routes/signals_routes.py', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if '_load_local_trades' in l or '_load_journal_signals' in l or '_scanner_analytics' in l:
        print(f'Line {i+1}: {l.strip()[:100]}')
        for j in range(i, min(len(lines), i+30)):
            print(f'  {j+1}: {lines[j].strip()[:95]}')
        break

