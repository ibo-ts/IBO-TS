import os
import sys
import time
import json
import csv
import datetime

sys.path.insert(0, os.path.abspath('scanner'))
from api.bitunix_client import BitunixClient
from strategies.bollinger_tip_strategy import BollingerTipStrategy

GAP_START_TS = 1794300000  # ~2026-11-10 10:45:00 UTC
GAP_END_TS = 1794639000    # ~2026-11-13 22:45:00 UTC

def run_gap_simulation():
    client = BitunixClient(timeout=6)
    strat = BollingerTipStrategy()
    tickers = client.get_futures_tickers(sort_by_volatility=True)
    target_symbols = [t.symbol for t in tickers[:80] if t.symbol]
    print(f"Loaded {len(target_symbols)} top volatile symbols for gap analysis...")

    simulated_trades = []
    
    for idx, sym in enumerate(target_symbols, 1):
        try:
            candles = client.get_klines(sym, "1h", limit=150)
            if not candles or len(candles) < 30:
                continue
            
            for i in range(25, len(candles) - 1):
                c_win = candles[i-25:i]
                c_entry = candles[i]
                ts = c_entry.timestamp if c_entry.timestamp < 1e11 else c_entry.timestamp / 1000
                
                if not (GAP_START_TS <= ts <= GAP_END_TS):
                    continue
                
                sig = strat.analyze(sym, "1h", c_win)
                if not sig:
                    continue
                
                entry_dt = datetime.datetime.fromtimestamp(ts).isoformat()
                entry_price = float(c_entry.close)
                direction = sig.direction.value
                
                if direction == "BUY":
                    tp_price = round(entry_price * 1.005, 6)
                    sl_price = round(entry_price * 0.900, 6)
                else:
                    tp_price = round(entry_price * 0.995, 6)
                    sl_price = round(entry_price * 1.100, 6)
                
                status = "OPEN"
                pnl_pct = 0.0
                exit_time = None
                exit_price = None
                
                for fc in candles[i+1:]:
                    f_ts = fc.timestamp if fc.timestamp < 1e11 else fc.timestamp / 1000
                    f_dt = datetime.datetime.fromtimestamp(f_ts).isoformat()
                    
                    if direction == "BUY":
                        if fc.high >= tp_price:
                            status = "TP_HIT"
                            pnl_pct = 0.5
                            exit_price = tp_price
                            exit_time = f_dt
                            break
                        elif fc.low <= sl_price:
                            status = "SL_HIT"
                            pnl_pct = -10.0
                            exit_price = sl_price
                            exit_time = f_dt
                            break
                    else:  # SELL
                        if fc.low <= tp_price:
                            status = "TP_HIT"
                            pnl_pct = 0.5
                            exit_price = tp_price
                            exit_time = f_dt
                            break
                        elif fc.high >= sl_price:
                            status = "SL_HIT"
                            pnl_pct = -10.0
                            exit_price = sl_price
                            exit_time = f_dt
                            break
                
                simulated_trades.append({
                    "symbol": sym,
                    "direction": direction,
                    "timeframe": "1h",
                    "entry_price": entry_price,
                    "tp_price": tp_price,
                    "sl_price": sl_price,
                    "tp_pct": 0.5,
                    "sl_pct": 10.0,
                    "grade": "⭐ EXCELLENT (80%)",
                    "status": status,
                    "pnl_pct": pnl_pct,
                    "entry_time": entry_dt,
                    "exit_time": exit_time or "",
                    "exit_price": str(exit_price or ""),
                    "reason": f"Direction: {direction} | Delivered on 1h | Bollinger Expansion Confluence",
                    "source_engine": "standalone",
                    "entry_ts": ts
                })
        except Exception as e:
            pass
            
    client.close()
    
    # Sort chronologically
    simulated_trades.sort(key=lambda x: x["entry_ts"])
    print(f"Total reconstructed gap trades: {len(simulated_trades)}")
    
    tp_hits = sum(1 for t in simulated_trades if t["status"] == "TP_HIT")
    sl_hits = sum(1 for t in simulated_trades if t["status"] == "SL_HIT")
    open_cnt = sum(1 for t in simulated_trades if t["status"] == "OPEN")
    total_closed = tp_hits + sl_hits
    win_rate = (tp_hits / total_closed * 100.0) if total_closed > 0 else 0.0
    net_pnl = sum(t["pnl_pct"] for t in simulated_trades if t["status"] in ("TP_HIT", "SL_HIT"))
    
    print(f"--- GAP RECONSTRUCTION METRICS ---")
    print(f"Trades Count: {len(simulated_trades)}")
    print(f"TP Hits (+0.5%): {tp_hits}")
    print(f"SL Hits (-10.0%): {sl_hits}")
    print(f"Open: {open_cnt}")
    print(f"Gap Win Rate: {win_rate:.2f}%")
    print(f"Gap Net PnL: {net_pnl:+.2f}%")
    
    return simulated_trades

if __name__ == "__main__":
    run_gap_simulation()

