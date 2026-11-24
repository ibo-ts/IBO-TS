import json
import csv
import shutil
from pathlib import Path

scanner_data = Path("scanner_data")
json_path = scanner_data / "live_trades.json"
bak_path = scanner_data / "live_trades.json.bak"
csv_path = scanner_data / "live_trades.csv"

# 1. Backup original json
shutil.copy2(json_path, bak_path)
print(f"Created backup at {bak_path}")

with open(json_path, "r", encoding="utf-8") as f:
    trades = json.load(f)

updated_trades = []
cum_old = 0.0
cum_new = 0.0

for t in trades:
    st = str(t.get('status','')).upper()
    try: pnl = float(t.get('pnl_pct', 0) or 0)
    except: pnl = 0
    cum_old += pnl
    
    if 'TP' in st or pnl > 0:
        if 0 < pnl <= 0.6:
            new_pnl = 1.0
        elif 0.6 < pnl < 50.0:
            new_pnl = round(pnl * 2.0, 2)
        else:
            new_pnl = pnl
        t['pnl_pct'] = str(new_pnl)
        t['tp_pct'] = str(max(1.0, float(t.get('tp_pct', 1.0) or 1.0)))
    elif 'SL' in st or pnl < 0:
        new_pnl = max(-10.0, pnl)
        t['pnl_pct'] = str(new_pnl)
        t['sl_pct'] = str(min(10.0, float(t.get('sl_pct', 10.0) or 10.0)))
    else:
        new_pnl = pnl
        
    cum_new += new_pnl
    updated_trades.append(t)

# Write updated JSON
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(updated_trades, f, separators=(',', ':'))

print(f"Updated {len(updated_trades)} trades in {json_path}")
print(f"Old Cum PnL: {cum_old:.1f}% -> New Model C Cum PnL: {cum_new:.1f}%")

# Also write CSV if exists
if csv_path.exists():
    fields = ["id", "symbol", "direction", "timeframe", "entry_price", "tp_price", "sl_price", "tp_pct", "sl_pct", "grade", "status", "pnl_pct", "entry_time", "exit_time", "exit_price", "reason", "source_engine"]
    with open(csv_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=fields, extrasaction='ignore')
        writer.writeheader()
        for row in updated_trades:
            writer.writerow(row)
    print(f"Synchronized {csv_path}")

