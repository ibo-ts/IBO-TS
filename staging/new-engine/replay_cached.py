# -*- coding: utf-8 -*-
"""Full-OHLC-cache replay: fetch kline history per (symbol, timeframe), cache it,
then replay every saved trade whose pair is covered. Staging only, read-only on live.
"""
import os, sys, csv, json, time, ssl, urllib.request, datetime, collections
from concurrent.futures import ThreadPoolExecutor, as_completed

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)
from adapter import IboTsNewEngineAdapter
from tpsl_table import get_tp_sl

CSV_PATH = os.path.join(REPO, 'scanner_data', 'live_trades.csv')
CACHE = os.path.join(HERE, 'ohlc_cache')
os.makedirs(CACHE, exist_ok=True)
TOP_PAIRS = int(os.getenv('CACHE_TOP_PAIRS', '400'))
MAX_PAGES = int(os.getenv('CACHE_MAX_PAGES', '12'))
LEVERAGE, BUFFER_ROE = 200, 5.0
DELTA = BUFFER_ROE / LEVERAGE

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
HDR = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}


def fetch_page(sym, tf, end_ms):
    url = ('https://fapi.bitunix.com/api/v1/futures/market/kline?symbol=%s&interval=%s&limit=1000&endTime=%d'
           % (sym, tf, int(end_ms)))
    for attempt in range(3):
        try:
            r = urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=20, context=ctx)
            data = json.loads(r.read().decode('utf-8', 'ignore')).get('data') or []
            out = []
            for x in data:
                try:
                    out.append([int(x['time']), float(x['high']), float(x['low']), float(x['close'])])
                except Exception:
                    continue
            return sorted(out)
        except Exception:
            time.sleep(0.2 * (attempt + 1))
    return []


def load_trades():
    rows = []
    with open(CSV_PATH, encoding='utf-8', errors='ignore', newline='') as f:
        for r in csv.DictReader(f):
            try:
                s = str(r.get('symbol') or '').replace('/', '').replace('_', '').upper()
                tf = str(r.get('timeframe') or '').split('+')[0]
                ms = int(datetime.datetime.fromisoformat(r['entry_time']).timestamp() * 1000)
                rows.append({'s': s, 'tf': tf, 'ms': ms,
                             'price': float(r['entry_price']), 'dir': str(r.get('direction') or '').upper(),
                             'pnl': float(r.get('pnl_pct') or 0), 'status': r.get('status')})
            except Exception:
                continue
    return rows


def build_cache(pair, items):
    sym, tf = pair
    path = os.path.join(CACHE, sym + '_' + tf + '.jsonl')
    if os.path.exists(path) and os.path.getsize(path) > 100:
        return pair, True
    end = max(x['ms'] for x in items) + 24 * 3600 * 1000
    earliest = min(x['ms'] for x in items)
    seen = set(); allc = []
    for _ in range(MAX_PAGES):
        page = fetch_page(sym, tf, end)
        if not page:
            break
        new = [c for c in page if c[0] not in seen]
        for c in new:
            seen.add(c[0])
        allc.extend(new)
        mn = min(c[0] for c in page)
        if mn <= earliest:
            break
        end = mn - 1
        time.sleep(0.04)
    if not allc:
        return pair, False
    allc.sort()
    with open(path, 'w', encoding='utf-8') as f:
        for c in allc:
            f.write(json.dumps(c) + '\n')
    return pair, True


def simulate(price, direction, tp_pct, sl_pct, candles, entry_ms):
    if direction == 'BUY':
        tp, sl = price * (1 + tp_pct / 100), price * (1 - sl_pct / 100)
        active, peak = False, price
        for t, hi, lo, _ in candles:
            if t < entry_ms:
                continue
            if hi >= tp * (1 - DELTA / 100) and not active:
                active, peak = True, hi
                sl = max(sl, hi * (1 - DELTA / 100))
            if active:
                peak = max(peak, hi)
                sl = max(sl, peak * (1 - DELTA / 100))
                if lo <= sl:
                    return 'trailing_stop', (sl - price) / price * 100
            if hi >= tp:
                return 'tp', tp_pct
        return 'open', None
    tp, sl = price * (1 - tp_pct / 100), price * (1 + sl_pct / 100)
    active, peak = False, price
    for t, hi, lo, _ in candles:
        if t < entry_ms:
            continue
        if lo <= tp * (1 + DELTA / 100) and not active:
            active, peak = True, lo
            sl = min(sl, lo * (1 + DELTA / 100))
        if active:
            peak = min(peak, lo)
            sl = min(sl, peak * (1 + DELTA / 100))
            if hi >= sl:
                return 'trailing_stop', (price - sl) / price * 100
        if lo <= tp:
            return 'tp', tp_pct
    return 'open', None


def main():
    trades = load_trades()
    by_pair = collections.defaultdict(list)
    for r in trades:
        by_pair[(r['s'], r['tf'])].append(r)
    selected = [p for p, _ in sorted(by_pair.items(), key=lambda x: -len(x[1]))[:TOP_PAIRS]]
    covered = sum(len(by_pair[p]) for p in selected)
    print('trades', len(trades), 'pairs', len(by_pair), 'selected', len(selected),
          'coverage', round(covered / len(trades) * 100, 1), '%', flush=True)

    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {ex.submit(build_cache, p, by_pair[p]): p for p in selected}
        ok = 0
        for fu in as_completed(futs):
            try:
                ok += 1 if fu.result()[1] else 0
            except Exception:
                pass
    print('cache built', ok, 'of', len(selected), flush=True)

    a = IboTsNewEngineAdapter({'auto_tpsl': True, 'scalp_swing_enabled': True,
                               'min_confidence': 0.0, 'require_positive_ev': False})
    cache_data = {}
    for p in selected:
        path = os.path.join(CACHE, p[0] + '_' + p[1] + '.jsonl')
        if not os.path.exists(path):
            continue
        cache_data[p] = [json.loads(l) for l in open(path, encoding='utf-8')]

    stats = collections.Counter(); pn = []; actual = []
    details = []
    for p in selected:
        candles = cache_data.get(p, [])
        if len(candles) < 30:
            continue
        for r in by_pair[p]:
            stats['total'] += 1
            actual.append(r['pnl'])
            # only candles before entry for decision; use a lightweight proxy:
            # require at least 30 cached candles before entry
            pre = [c for c in candles if c[0] < r['ms']][-30:]
            if len(pre) < 25:
                stats['no_predata'] += 1
                continue
            # adapter needs dicts with open/high/low/close; cache stores high/low/close
            raw = [{'timestamp': c[0], 'high': c[1], 'low': c[2], 'close': c[3],
                    'open': c[3]} for c in pre]
            sig = a.analyze(p[0], r['price'], 0.0, {p[1]: raw})
            if not sig:
                stats['skipped'] += 1
                continue
            stats['accepted'] += 1
            post = [c for c in candles if c[0] >= r['ms']][:200]
            out, val = simulate(r['price'], sig['direction'], sig['tp_pct'], sig['sl_pct'], post, r['ms'])
            stats[out] += 1
            details.append({'symbol': p[0], 'tf': p[1], 'entry_ms': r['ms'], 'outcome': out,
                            'new_pnl': val, 'actual_pnl': r['pnl'], 'new_tp': sig['tp_pct'],
                            'new_sl': sig['sl_pct']})
            if val is not None:
                pn.append(val)

    report = {
        'trades_total': len(trades), 'pairs_total': len(by_pair),
        'pairs_cached': ok, 'pairs_selected': len(selected),
        'coverage_pct': round(covered / len(trades) * 100, 1),
        'stats': dict(stats),
        'new_closed_pnl_sum': round(sum(pn), 2),
        'new_closed_count': len(pn),
        'actual_pnl_sum_same_sample': round(sum(actual), 2),
        'actual_pnl_sum_accepted_closed': round(sum(
            d['actual_pnl'] for d in details if d['outcome'] in ('tp', 'trailing_stop')), 2),
        'details': details,
    }
    with open(os.path.join(HERE, 'replay_cached_result.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2), flush=True)


if __name__ == '__main__':
    main()
