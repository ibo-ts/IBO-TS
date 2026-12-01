# -*- coding: utf-8 -*-
"""Prove the new engine scans the FULL Bitunix futures universe, not 15 symbols.

Fetches all public tickers, then runs one analysis cycle across a configurable
number of markets with concurrency (default: all markets). Staging only.
"""
import os, sys, json, time, ssl, urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adapter import IboTsNewEngineAdapter

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
HDR = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}
TICKERS = 'https://fapi.bitunix.com/api/v1/futures/market/tickers'
KLINE = 'https://fapi.bitunix.com/api/v1/futures/market/kline?symbol=%s&interval=15m&limit=30'


def get_json(url):
    for i in range(5):
        try:
            time.sleep(0.06)
            r = urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=20, context=ctx)
            j = json.loads(r.read().decode('utf-8', 'ignore'))
            if j.get('code') == 10006:  # Bitunix rate limit
                time.sleep(0.5 * (i + 1))
                continue
            return j
        except Exception:
            time.sleep(0.3 * (i + 1))
    return {}


def main():
    data = get_json(TICKERS)
    tickers = data.get('data') or []
    symbols = sorted({str(x.get('symbol') or '') for x in tickers if x.get('symbol')})
    limit = int(os.getenv('SCAN_LIMIT', str(len(symbols))))
    targets = symbols[:limit]
    print('MARKET_UNIVERSE', len(symbols), 'TARGETS', len(targets), flush=True)

    a = IboTsNewEngineAdapter({'auto_tpsl': True, 'scalp_swing_enabled': True})
    stats = {'analyzed': 0, 'signals': 0, 'api_errors': 0, 'symbols_with_signals': []}

    def work(sym):
        j = get_json(KLINE % sym)
        rows = j.get('data') or []
        if len(rows) < 25:
            return sym, None, False
        raw = [{'timestamp': int(r['time']), 'open': float(r['open']), 'high': float(r['high']),
                'low': float(r['low']), 'close': float(r['close'])} for r in rows]
        price = float(rows[-1]['close'])
        sig = a.analyze(sym, price, 0.0, {'15m': raw})
        return sym, sig, True

    with ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(work, s) for s in targets]
        for fu in as_completed(futs):
            try:
                sym, sig, ok = fu.result()
                if not ok:
                    stats['api_errors'] += 1
                    continue
                stats['analyzed'] += 1
                if sig:
                    stats['signals'] += 1
                    stats['symbols_with_signals'].append(sym)
            except Exception:
                stats['api_errors'] += 1

    out = {
        'market_universe': len(symbols),
        'targets': len(targets),
        'hardcoded_symbol_cap': False,
        'symbols_scanned': stats['analyzed'],
        'signals': stats['signals'],
        'api_errors': stats['api_errors'],
        'sample_symbols': symbols[:10],
        'sample_signals': stats['symbols_with_signals'][:10],
    }
    with open(os.path.join(HERE, 'scan_all_markets_result.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
