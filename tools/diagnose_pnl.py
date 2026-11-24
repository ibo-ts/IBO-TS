import json
from collections import defaultdict

with open('scanner_data/live_trades.json', 'r', encoding='utf-8') as f:
    data = json.load(f)

days = defaultdict(lambda: {'count': 0, 'wins': 0, 'losses': 0, 'pnl': 0.0, 'tps': 0, 'sls': 0, 'open': 0})
symbols_loss = defaultdict(float)

cum = 0.0
peak = 0.0
peak_date = ""

for t in sorted(data, key=lambda x: str(x.get('exit_time') or x.get('entry_time') or '')):
    st = str(t.get('status', '')).upper()
    pnl = float(t.get('pnl_pct', 0) or 0)
    cum += pnl
    if cum > peak:
        peak = cum
        peak_date = str(t.get('exit_time') or t.get('entry_time') or '')[:10]

    d = str(t.get('exit_time') or t.get('entry_time') or '')[:10]
    if not d or d < '2026-11-14':
        continue
    
    if 'OPEN' in st:
        days[d]['open'] += 1
        continue

    days[d]['count'] += 1
    days[d]['pnl'] += pnl
    if pnl < 0:
        symbols_loss[t.get('symbol', 'UNKNOWN')] += pnl

    if 'TP' in st or pnl > 0:
        days[d]['wins'] += 1
        days[d]['tps'] += 1
    else:
        days[d]['losses'] += 1
        days[d]['sls'] += 1

print(f"All-time Peak Cumulative PnL: {peak:.2f}% (Reached on {peak_date})")
print(f"Current Cumulative PnL: {cum:.2f}%")
print()
print(f"{'Date':12} | {'Count':7} | {'Wins':6} | {'Losses':6} | {'WinRate':7} | {'Net PnL':10}")
print('-'*60)
for d in sorted(days.keys()):
    c = days[d]['count']
    w = days[d]['wins']
    l = days[d]['losses']
    wr = (w/c)*100 if c else 0
    p = days[d]['pnl']
    print(f"{d:12} | {c:7} | {w:6} | {l:6} | {wr:6.1f}% | {p:10.2f}%")

print("\nTop 10 symbols with most negative PnL in this period:")
for sym, loss in sorted(symbols_loss.items(), key=lambda x: x[1])[:10]:
    print(f"  {sym:15}: {loss:10.2f}%")
