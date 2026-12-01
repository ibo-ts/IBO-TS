# -*- coding: utf-8 -*-
"""Split the heavy full replay into small chunks and process them one by one.

Each chunk = CHUNK_SIZE (symbol,timeframe) pairs. Results are appended to a
single progress file, so the job can be stopped/resumed safely.
Staging only - no live files touched.
"""
import os, sys, json, csv, datetime, collections
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
from replay_cached import fetch_page, build_cache, simulate, CACHE, CSV_PATH
from adapter import IboTsNewEngineAdapter

CHUNK_SIZE = int(os.getenv('CHUNK_SIZE', '100'))
MAX_CHUNKS = int(os.getenv('MAX_CHUNKS', '5'))
PROGRESS = os.path.join(HERE, 'chunk_progress.json')


def load_trades():
    rows = []
    with open(CSV_PATH, encoding='utf-8', errors='ignore', newline='') as f:
        for r in csv.DictReader(f):
            try:
                s = str(r.get('symbol') or '').replace('/', '').replace('_', '').upper()
                tf = str(r.get('timeframe') or '').split('+')[0]
                ms = int(datetime.datetime.fromisoformat(r['entry_time']).timestamp() * 1000)
                rows.append({'s': s, 'tf': tf, 'ms': ms, 'price': float(r['entry_price']),
                             'dir': str(r.get('direction') or '').upper(),
                             'pnl': float(r.get('pnl_pct') or 0)})
            except Exception:
                continue
    return rows


def main():
    trades = load_trades()
    by_pair = collections.defaultdict(list)
    for r in trades:
        by_pair[(r['s'], r['tf'])].append(r)
    pairs = [p for p, _ in sorted(by_pair.items(), key=lambda x: -len(x[1]))]
    total_chunks = (len(pairs) + CHUNK_SIZE - 1) // CHUNK_SIZE

    prog = {'total_pairs': len(pairs), 'total_trades': len(trades),
            'chunk_size': CHUNK_SIZE, 'total_chunks': total_chunks,
            'chunks_done': 0, 'trades_processed': 0,
            'new_closed': 0, 'new_wins': 0, 'new_pnl_sum': 0.0,
            'old_pnl_sum': 0.0, 'new_skipped': 0}
    if os.path.exists(PROGRESS):
        prog.update(json.load(open(PROGRESS, encoding='utf-8')))

    a = IboTsNewEngineAdapter({'auto_tpsl': True, 'scalp_swing_enabled': True,
                               'min_confidence': 0.0, 'require_positive_ev': False})

    for ci in range(prog['chunks_done'], min(total_chunks, prog['chunks_done'] + MAX_CHUNKS)):
        chunk = pairs[ci * CHUNK_SIZE:(ci + 1) * CHUNK_SIZE]
        with ThreadPoolExecutor(max_workers=4) as ex:
            futs = {ex.submit(build_cache, p, by_pair[p]): p for p in chunk}
            for fu in as_completed(futs):
                try:
                    fu.result()
                except Exception:
                    pass

        local = {'processed': 0, 'skipped': 0, 'closed': 0, 'wins': 0,
                 'new_pnl': 0.0, 'old_pnl': 0.0, 'outliers_dropped': 0}
        for p in chunk:
            path = os.path.join(CACHE, p[0] + '_' + p[1] + '.jsonl')
            if not os.path.exists(path):
                continue
            candles = [json.loads(l) for l in open(path, encoding='utf-8')]
            if len(candles) < 30:
                continue
            for r in by_pair[p]:
                # Guard against near-zero / malformed prices that produce
                # meaningless percentage values (seen as 1e12% outliers).
                if not (1e-8 < r['price'] < 1e9):
                    continue
                local['processed'] += 1
                local['old_pnl'] += r['pnl']
                pre = [c for c in candles if c[0] < r['ms']][-30:]
                if len(pre) < 25:
                    continue
                raw = [{'timestamp': c[0], 'high': c[1], 'low': c[2], 'close': c[3], 'open': c[3]}
                       for c in pre]
                sig = a.analyze(p[0], r['price'], 0.0, {p[1]: raw})
                if not sig:
                    local['skipped'] += 1
                    continue
                post = [c for c in candles if c[0] >= r['ms']][:200]
                _, val = simulate(r['price'], sig['direction'], sig['tp_pct'], sig['sl_pct'], post, r['ms'])
                if val is not None and not (-100.0 <= val <= 100.0):
                    local['outliers_dropped'] = local.get('outliers_dropped', 0) + 1
                    val = None
                if val is not None:
                    local['closed'] += 1
                    local['new_pnl'] += val
                    if val > 0:
                        local['wins'] += 1

        prog['chunks_done'] = ci + 1
        prog['trades_processed'] += local['processed']
        prog['new_skipped'] += local['skipped']
        prog['new_closed'] += local['closed']
        prog['new_wins'] += local['wins']
        prog['new_pnl_sum'] += local['new_pnl']
        prog['old_pnl_sum'] += local['old_pnl']
        prog['outliers_dropped'] = prog.get('outliers_dropped', 0) + local['outliers_dropped']
        with open(PROGRESS, 'w', encoding='utf-8') as f:
            json.dump(prog, f, ensure_ascii=False, indent=2)
        print('CHUNK', ci + 1, '/', total_chunks, local, flush=True)

    print('PROGRESS', json.dumps({k: v for k, v in prog.items()}, ensure_ascii=False), flush=True)


if __name__ == '__main__':
    main()
