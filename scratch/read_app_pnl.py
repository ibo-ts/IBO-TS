with open('backend/static/js/app.js', 'r', encoding='utf-8') as f:
    lines = f.readlines()

for i, l in enumerate(lines):
    if any(k in l for k in ['heroTotalPnL', 'fetchPerformanceAnalytics', 'metricCumPnl']):
        print(f'Line {i+1}: {l.strip()[:100]}')
        for j in range(max(0, i-5), min(len(lines), i+30)):
            print(f'  {j+1}: {lines[j].strip()[:90]}')
        print('='*50)

