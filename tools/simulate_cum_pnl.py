import json
from collections import defaultdict
from pathlib import Path

with open('scanner_data/live_trades.json', 'r', encoding='utf-8') as f:
    trades = json.load(f)

# Sort trades
decorated_closed = []
for t in trades:
    status = str(t.get("status", "")).upper()
    if "TP" in status or "SL" in status or "CLOSED" in status:
        ts = t.get("exit_time") or t.get("entry_time") or ""
        decorated_closed.append((ts, t))

decorated_closed.sort(key=lambda x: x[0])

fallback_tp, fallback_sl = 0.75, 10.0
cum_pnl = 0.0
peak = 0.0
peak_date = ""

daily_stats = defaultdict(lambda: {'count': 0, 'wins': 0, 'losses': 0, 'net_pnl': 0.0, 'end_cum': 0.0})

for idx, (_, t) in enumerate(decorated_closed, 1):
    try:
        pnl = float(t.get("pnl_pct", 0.0) or 0.0)
    except Exception:
        pnl = 0.0
    if pnl == 0.0:
        try:
            pnl = float(t.get("live_pnl_pct", 0.0) or 0.0)
        except Exception:
            pnl = 0.0
    status = str(t.get("status", "")).upper()
    is_tp = "TP" in status or (pnl > 0 and "SL" not in status)
    if pnl == 0.0:
        try:
            pnl = float(t.get("tp_pct") or fallback_tp) if is_tp else -float(t.get("sl_pct") or fallback_sl)
        except Exception:
            pnl = 0.0
    elif pnl > 50.0:
        try:
            pnl = float(t.get("tp_pct") or fallback_tp)
        except Exception:
            pnl = fallback_tp
    elif pnl < -50.0:
        try:
            pnl = -float(t.get("sl_pct") or fallback_sl)
        except Exception:
            pnl = -fallback_sl

    cum_pnl += pnl
    if cum_pnl > peak:
        peak = cum_pnl
        peak_date = str(t.get("exit_time") or t.get("entry_time") or "")[:10]

    d = str(t.get("exit_time") or t.get("entry_time") or "")[:10]
    if d:
        daily_stats[d]['count'] += 1
        daily_stats[d]['net_pnl'] += pnl
        if is_tp:
            daily_stats[d]['wins'] += 1
        else:
            daily_stats[d]['losses'] += 1
        daily_stats[d]['end_cum'] = cum_pnl

print(f"Peak Cumulative PnL: {peak:.2f}% on {peak_date}")
print(f"Final Cumulative PnL: {cum_pnl:.2f}%")
print()
print(f"{'Date':12} | {'Trades':7} | {'Wins':6} | {'Losses':6} | {'WinRate':7} | {'Day PnL':10} | {'Cum PnL':10}")
print("-" * 75)
for d in sorted(daily_stats.keys()):
    if d < '2026-11-14': continue
    s = daily_stats[d]
    wr = (s['wins'] / s['count']) * 100 if s['count'] else 0
    print(f"{d:12} | {s['count']:7} | {s['wins']:6} | {s['losses']:6} | {wr:6.1f}% | {s['net_pnl']:10.2f}% | {s['end_cum']:10.2f}%")
