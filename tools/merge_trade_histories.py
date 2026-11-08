"""
Safely merge trade histories from scanner/ and scanner_data/ directories
to ensure all 18,000+ historical trades and current open signals are preserved.
"""
import os
import json
import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

def load_json(p):
    if not p.exists():
        return []
    try:
        with open(p, "r", encoding="utf-8") as f:
            d = json.load(f)
            return d if isinstance(d, list) else []
    except Exception as e:
        print(f"Error loading {p}: {e}")
        return []

def load_csv(p):
    if not p.exists():
        return []
    rows = []
    try:
        with open(p, "r", encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                rows.append({str(k): v for k, v in row.items() if k is not None})
    except Exception as e:
        print(f"Error loading CSV {p}: {e}")
    return rows

def is_closed(status):
    s = str(status).upper()
    return "TP" in s or "SL" in s or "CLOSED" in s

def trade_key(t):
    return str(t.get("id") or f"{t.get('symbol')}|{t.get('entry_time')}")

def main():
    p1_json = REPO_ROOT / "scanner" / "live_trades.json"
    p2_json = REPO_ROOT / "scanner_data" / "live_trades.json"
    
    t1 = load_json(p1_json)
    t2 = load_json(p2_json)
    print(f"Loaded {len(t1)} from scanner/live_trades.json")
    print(f"Loaded {len(t2)} from scanner_data/live_trades.json")
    
    merged = {}
    for t in t1:
        k = trade_key(t)
        if k:
            merged[k] = t
            
    for t in t2:
        k = trade_key(t)
        if not k:
            continue
        existing = merged.get(k)
        if existing is None:
            merged[k] = t
        else:
            if is_closed(existing.get("status")) and not is_closed(t.get("status")):
                pass
            else:
                merged[k] = t
                
    final_trades = list(merged.values())
    closed = [t for t in final_trades if is_closed(t.get("status"))]
    open_t = [t for t in final_trades if "OPEN" in str(t.get("status", "")).upper()]
    cum_pnl = sum(float(t.get("pnl_pct") or 0.0) for t in closed)
    
    print(f"Merged total: {len(final_trades)}")
    print(f"Closed trades: {len(closed)}")
    print(f"Open trades: {len(open_t)}")
    print(f"Cumulative PNL: {round(cum_pnl, 1)}%")
    
    # Save merged data to both places
    for dest in (p1_json, p2_json):
        dest.parent.mkdir(parents=True, exist_ok=True)
        # Write atomically
        tmp = dest.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(final_trades, f, ensure_ascii=False, indent=2)
        tmp.replace(dest)
        print(f"Successfully saved {len(final_trades)} trades to {dest}")

    # Also merge CSV files
    p1_csv = REPO_ROOT / "scanner" / "live_trades.csv"
    p2_csv = REPO_ROOT / "scanner_data" / "live_trades.csv"
    csv1 = load_csv(p1_csv)
    csv2 = load_csv(p2_csv)
    merged_csv = {}
    for r in csv1:
        k = trade_key(r)
        if k:
            merged_csv[k] = r
    for r in csv2:
        k = trade_key(r)
        if k:
            merged_csv[k] = r
    final_csv = list(merged_csv.values())
    print(f"Merged CSV count: {len(final_csv)}")
    if final_csv:
        fieldnames = list(final_csv[0].keys())
        for dest_csv in (p1_csv, p2_csv):
            dest_csv.parent.mkdir(parents=True, exist_ok=True)
            tmp_c = dest_csv.with_suffix(".tmp")
            with open(tmp_c, "w", encoding="utf-8-sig", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(final_csv)
            tmp_c.replace(dest_csv)
            print(f"Saved {len(final_csv)} rows to {dest_csv}")

if __name__ == "__main__":
    main()

