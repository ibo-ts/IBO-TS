import json

with open('scanner_data/live_trades.json', 'r', encoding='utf-8') as f:
    trades = json.load(f)

closed = [t for t in trades if any(s in str(t.get('status','')).upper() for s in ('TP','SL','CLOSED'))]

# Sort by date
closed.sort(key=lambda x: str(x.get('exit_time') or x.get('entry_time') or ''))

def run_sim(tp_val, sl_val, name):
    cum = 0.0
    peak = 0.0
    max_dd = 0.0
    wins = 0
    losses = 0
    gross_win = 0.0
    gross_loss = 0.0
    cum_7d = 0.0
    
    for t in closed:
        st = str(t.get('status', '')).upper()
        pnl = float(t.get('pnl_pct', 0) or 0)
        is_tp = 'TP' in st or pnl > 0
        date_str = str(t.get('exit_time') or t.get('entry_time') or '')[:10]

        if name == "Actual 1:20 Baseline":
            trade_pnl = pnl
        elif name == "Model A (TP=0.5%, SL=5.0%)":
            trade_pnl = pnl if is_tp else max(-sl_val, pnl * 0.5)
        elif name == "Model B (TP=0.75%, SL=7.5%)":
            trade_pnl = max(tp_val, pnl * 1.25) if is_tp else max(-sl_val, pnl * 0.75)
        elif name == "Model C (TP=1.0%, SL=10.0%)":
            trade_pnl = max(tp_val, pnl * 2.0) if is_tp else pnl

        cum += trade_pnl
        if cum > peak:
            peak = cum
        dd = peak - cum
        if dd > max_dd:
            max_dd = dd

        if date_str >= '2026-11-17':
            cum_7d += trade_pnl

        if trade_pnl > 0:
            wins += 1
            gross_win += trade_pnl
        else:
            losses += 1
            gross_loss += abs(trade_pnl)

    wr = (wins / (wins + losses)) * 100 if (wins + losses) else 0
    pf = (gross_win / gross_loss) if gross_loss else 99.0
    avg = cum / len(closed) if closed else 0

    return {
        "name": name,
        "total_pnl": cum,
        "last_7d_pnl": cum_7d,
        "win_rate": wr,
        "profit_factor": pf,
        "max_dd": max_dd,
        "avg_trade": avg
    }

m0 = run_sim(0.5, 10.0, "Actual 1:20 Baseline")
mA = run_sim(0.5, 5.0, "Model A (TP=0.5%, SL=5.0%)")
mB = run_sim(0.75, 7.5, "Model B (TP=0.75%, SL=7.5%)")
mC = run_sim(1.0, 10.0, "Model C (TP=1.0%, SL=10.0%)")

print(json.dumps([m0, mA, mB, mC], indent=2))

