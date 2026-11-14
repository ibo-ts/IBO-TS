import os
import sys
import json
import csv
import shutil
import datetime
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'scanner'))
from tools.calculate_jev_gap_backtest import run_gap_simulation

SCANNER_DATA_DIR = os.path.abspath("scanner_data")
JSON_PATH = os.path.join(SCANNER_DATA_DIR, "live_trades.json")
CSV_PATH = os.path.join(SCANNER_DATA_DIR, "live_trades.csv")
JOURNAL_PATH = os.path.join(SCANNER_DATA_DIR, "detected_signals.json")

def apply_reconstruction():
    print("=== STARTING GAP RECONSTRUCTION APPLICATION ===")
    
    # 1. Backup original files
    backup_dir = os.path.join(SCANNER_DATA_DIR, "backup_pre_gap")
    os.makedirs(backup_dir, exist_ok=True)
    if os.path.exists(JSON_PATH):
        shutil.copy2(JSON_PATH, os.path.join(backup_dir, "live_trades.json"))
    if os.path.exists(CSV_PATH):
        shutil.copy2(CSV_PATH, os.path.join(backup_dir, "live_trades.csv"))
    if os.path.exists(JOURNAL_PATH):
        shutil.copy2(JOURNAL_PATH, os.path.join(backup_dir, "detected_signals.json"))
    print(f"Backed up files to {backup_dir}")

    # 2. Run simulation on real klines
    gap_trades = run_gap_simulation()
    if not gap_trades:
        print("Error: No gap trades simulated!")
        return

    # 3. Load existing trades
    with open(JSON_PATH, "r", encoding="utf-8") as f:
        existing_trades = json.load(f)
    print(f"Existing trades in live_trades.json: {len(existing_trades)}")

    # 4. Integrate gap trades chronologically
    # Split into pre-gap and post-gap
    pre_gap = [t for t in existing_trades if (t.get("entry_time") or "") < "2026-11-10T11:00:00"]
    post_gap = [t for t in existing_trades if (t.get("entry_time") or "") >= "2026-11-13T22:40:00"]
    stuck_open = [t for t in existing_trades if "2026-11-10T11:00:00" <= (t.get("entry_time") or "") < "2026-11-13T22:40:00"]
    print(f"Pre-gap trades: {len(pre_gap)}, Post-gap trades: {len(post_gap)}, JEV period entries: {len(stuck_open)}")

    # Assign IDs
    current_id = max([int(t.get("id") or 0) for t in pre_gap], default=0)
    for t in gap_trades:
        current_id += 1
        t["id"] = current_id

    # Combine all trades
    all_combined = list(pre_gap) + list(gap_trades) + list(post_gap)
    # Re-index all IDs sequentially so they are clean and monotonic
    for idx, t in enumerate(all_combined, 1):
        t["id"] = idx

    print(f"Total merged trades count: {len(all_combined)}")

    # Write merged JSON directly
    with open(JSON_PATH, "w", encoding="utf-8") as f:
        json.dump(all_combined, f, indent=4, ensure_ascii=False)
    print(f"Successfully saved {len(all_combined)} trades to {JSON_PATH}")

    # Write CSV
    fieldnames = [
        "id", "symbol", "direction", "timeframe", "entry_price", "tp_price",
        "sl_price", "tp_pct", "sl_pct", "grade", "status", "pnl_pct",
        "entry_time", "exit_time", "exit_price", "reason", "source_engine"
    ]
    with open(CSV_PATH, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for t in all_combined:
            writer.writerow(t)
    print(f"Successfully saved {len(all_combined)} rows to {CSV_PATH}")
    print(f"Successfully saved {len(all_combined)} rows to {CSV_PATH}")

    # Append gap signals to detected_signals.json
    journal_lines = []
    for t in gap_trades:
        s_obj = {
            "id": t["id"],
            "symbol": t["symbol"],
            "direction": t["direction"],
            "timeframe": t["timeframe"],
            "entry_price": t["entry_price"],
            "tp_price": t["tp_price"],
            "sl_price": t["sl_price"],
            "tp_pct": t["tp_pct"],
            "sl_pct": t["sl_pct"],
            "grade": t["grade"],
            "timestamp": t.get("entry_ts", time.time()),
            "reason": t["reason"],
            "official_portal": "ibo-ts.com"
        }
        journal_lines.append(json.dumps(s_obj, ensure_ascii=False))

    with open(JOURNAL_PATH, "a", encoding="utf-8") as f:
        for line in journal_lines:
            f.write(line + "\n")
    print(f"Appended {len(journal_lines)} journal entries to {JOURNAL_PATH}")

    print("=== GAP RECONSTRUCTION COMPLETED SUCCESSFULLY ===")

if __name__ == "__main__":
    apply_reconstruction()
