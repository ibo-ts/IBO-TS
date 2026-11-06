import os

for root, dirs, files in os.walk('backend/static/js'):
    for f in files:
        if f.endswith('.js'):
            p = os.path.join(root, f)
            with open(p, 'r', encoding='utf-8', errors='ignore') as fp:
                c = fp.read()
                if 'heroTotalPnL' in c:
                    print(f'Found heroTotalPnL in {p}')
                if 'fetchPerformanceAnalytics' in c:
                    print(f'Found fetchPerformanceAnalytics in {p}')

