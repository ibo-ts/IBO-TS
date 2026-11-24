import json

with open('scanner_data/live_trades.json', 'r', encoding='utf-8') as f:
    trades = json.load(f)

closed = [t for t in trades if any(s in str(t.get('status','')).upper() for s in ('TP','SL','CLOSED'))]

# Check grades distribution
from collections import Counter
grades = Counter(t.get('grade','') for t in closed)
print("Grade distribution in closed trades:")
for g, c in grades.most_common(10):
    print(f"  {g:30}: {c}")

# Let's test Model A (TP=0.5%, SL=5%) WITHOUT suspicious/low grade:
cum_no_susp = 0.0
wins_no_susp = 0
loss_no_susp = 0
for t in closed:
    gr = str(t.get('grade','')).upper()
    if 'SUSPICIOUS' in gr or 'C' in gr:
        continue
    st = str(t.get('status','')).upper()
    pnl = float(t.get('pnl_pct', 0) or 0)
    is_tp = 'TP' in st or pnl > 0
    trade_pnl = pnl if is_tp else max(-5.0, pnl * 0.5)
    cum_no_susp += trade_pnl
    if trade_pnl > 0: wins_no_susp += 1
    else: loss_no_susp += 1

wr_no_susp = (wins_no_susp / (wins_no_susp + loss_no_susp)) * 100 if (wins_no_susp + loss_no_susp) else 0
print(f"\nModel A (TP=0.5%, SL=5%) without SUSPICIOUS signals:")
print(f"  Total Trades: {wins_no_susp + loss_no_susp}")
print(f"  Win Rate: {wr_no_susp:.2f}%")
print(f"  Cumulative PnL: {cum_no_susp:.2f}%")

