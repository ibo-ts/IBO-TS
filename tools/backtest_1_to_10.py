import json
from collections import defaultdict

with open('scanner_data/live_trades.json', 'r', encoding='utf-8') as f:
    trades = json.load(f)

closed_trades = []
for t in trades:
    st = str(t.get('status', '')).upper()
    if 'TP' in st or 'SL' in st or 'CLOSED' in st:
        closed_trades.append(t)

print(f"Total closed trades loaded: {len(closed_trades)}")

# Let's test 4 scenarios:
# 0. Baseline (Actual recorded 1:20)
# 1. 1:10 Model A: TP=0.5%, SL=5.0% (Cut SL in half)
# 2. 1:10 Model B: TP=0.75%, SL=7.5% (Balanced)
# 3. 1:10 Model C: TP=1.0%, SL=10.0% (Double TP)

scenarios = {
    "Baseline (1:20 -> TP=0.5%, SL=10%)": {"tp": 0.5, "sl": 10.0, "mode": "actual"},
    "1:10 Model A (TP=0.5%, SL=5.0%)": {"tp": 0.5, "sl": 5.0, "mode": "sim_sl_half"},
    "1:10 Model B (TP=0.75%, SL=7.5%)": {"tp": 0.75, "sl": 7.5, "mode": "sim_balanced"},
    "1:10 Model C (TP=1.0%, SL=10.0%)": {"tp": 1.0, "sl": 10.0, "mode": "sim_tp_double"},
}

results = {}

for name, cfg in scenarios.items():
    cum_all = 0.0
    cum_7d = 0.0
    cum_24h = 0.0
    wins = 0
    losses = 0
    gross_win = 0.0
    gross_loss = 0.0
    
    daily_cum = defaultdict(float)

    for t in closed_trades:
        st = str(t.get('status', '')).upper()
        pnl = float(t.get('pnl_pct', 0) or 0)
        is_tp = 'TP' in st or pnl > 0
        date_str = str(t.get('exit_time') or t.get('entry_time') or '')[:10]

        if cfg["mode"] == "actual":
            trade_pnl = pnl
        elif cfg["mode"] == "sim_sl_half":
            # If it was a win, keep win PnL. If it was an SL loss, cap/reduce SL from 10% to 5% (halving the maximum loss)
            if is_tp:
                trade_pnl = pnl if pnl > 0 else cfg["tp"]
            else:
                trade_pnl = max(-cfg["sl"], pnl * 0.5)
        elif cfg["mode"] == "sim_balanced":
            if is_tp:
                trade_pnl = max(cfg["tp"], pnl * 1.25)
            else:
                trade_pnl = max(-cfg["sl"], pnl * 0.75)
        elif cfg["mode"] == "sim_tp_double":
            if is_tp:
                trade_pnl = max(cfg["tp"], pnl * 2.0)
            else:
                trade_pnl = pnl

        cum_all += trade_pnl
        daily_cum[date_str] += trade_pnl

        if date_str >= '2026-11-17':
            cum_7d += trade_pnl
        if date_str >= '2026-11-23':
            cum_24h += trade_pnl

        if trade_pnl > 0:
            wins += 1
            gross_win += trade_pnl
        else:
            losses += 1
            gross_loss += abs(trade_pnl)

    win_rate = (wins / (wins + losses)) * 100 if (wins + losses) else 0
    pf = (gross_win / gross_loss) if gross_loss else 99.0

    results[name] = {
        "cum_all": cum_all,
        "cum_7d": cum_7d,
        "cum_24h": cum_24h,
        "win_rate": win_rate,
        "profit_factor": pf,
        "gross_win": gross_win,
        "gross_loss": gross_loss,
        "daily": daily_cum
    }

print("\n" + "="*80)
print(f"{'Scenario':36} | {'Total PnL':12} | {'Last 7 Days':12} | {'Win Rate':9} | {'PF':5}")
print("="*80)
for name, r in results.items():
    print(f"{name:36} | {r['cum_all']:10.1f}% | {r['cum_7d']:10.1f}% | {r['win_rate']:7.1f}% | {r['profit_factor']:4.2f}")
print("="*80)

# Let's see the comparison for the last 5 days specifically
print("\n--- Daily PnL Comparison for the last 5 days (Nov 20 - Nov 24) ---")
dates = ['2026-11-20', '2026-11-21', '2026-11-22', '2026-11-23', '2026-11-24']
header = f"{'Date':12}"
for name in scenarios.keys():
    header += f" | {name[:15]:15}"
print(header)
print("-" * len(header))
for d in dates:
    row = f"{d:12}"
    for name in scenarios.keys():
        val = results[name]["daily"].get(d, 0.0)
        row += f" | {val:14.1f}%"
    print(row)

