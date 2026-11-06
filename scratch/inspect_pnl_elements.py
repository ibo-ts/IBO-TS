with open('backend/static/index.html', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if any(k in l for k in ['metricCumPnl', 'heroTotalPnL', 'terminalTotalPnL', 'metricProfitFactor']):
        for j in range(max(0, i-4), min(len(lines), i+8)):
            print(f'{j+1}: {lines[j].strip()}')
        print('='*50)

