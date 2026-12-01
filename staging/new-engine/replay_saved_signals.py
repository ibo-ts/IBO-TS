# -*- coding: utf-8 -*-
"""Replay saved IBO-TS signals through the NEW engine (staging, read-only).

Two layers:
  A) Full-dataset approximation using recorded outcomes + new TP/SL table.
  B) Exact kline replay on a sample (Bitunix public API, endTime-based windows).

Nothing is written to live data and no strategy is deployed.
"""
import os, sys, json, time, urllib.request, ssl, datetime, collections

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, HERE)

from adapter import IboTsNewEngineAdapter
from tpsl_table import get_tp_sl

TRADES = os.path.join(REPO, 'scanner_data', 'live_trades.json')
SAMPLE_N = int(os.getenv('REPLAY_SAMPLE', '200'))
LEVERAGE = 200          # matches the attached engine's default settings
BUFFER_ROE = 5.0
DELTA_PCT = BUFFER_ROE / LEVERAGE

ctx = ssl.create_default_context(); ctx.check_hostname = False; ctx.verify_mode = ssl.CERT_NONE
HDR = {'User-Agent': 'Mozilla/5.0', 'Accept': 'application/json'}


def klines(symbol, interval, end_ms, limit=100):
    url = ('https://fapi.bitunix.com/api/v1/futures/market/kline?symbol=%s&interval=%s&limit=%d&endTime=%d'
           % (symbol, interval, limit, int(end_ms)))
    try:
        r = urllib.request.urlopen(urllib.request.Request(url, headers=HDR), timeout=15, context=ctx)
        data = (json.loads(r.read().decode('utf-8', 'ignore')).get('data') or [])
        out = []
        for x in data:
            try:
                out.append({'time': int(x['time']), 'open': float(x['open']), 'high': float(x['high']),
                            'low': float(x['low']), 'close': float(x['close'])})
            except Exception:
                continue
        return sorted(out, key=lambda z: z['time'])
    except Exception:
        return []


def simulate(price, direction, tp_pct, sl_pct, candles, entry_ms):
    """Return (outcome, pnl_pct) using the new engine's trailing logic."""
    if direction == 'BUY':
        tp = price * (1 + tp_pct / 100.0)
        sl = price * (1 - sl_pct / 100.0)
        active, peak = False, price
        for c in candles:
            if c['time'] < entry_ms:
                continue
            hi, lo = c['high'], c['low']
            if hi >= tp * (1 - DELTA_PCT / 100.0) and not active:
                active = True
                peak = hi
                sl = max(sl, hi * (1 - DELTA_PCT / 100.0))
            if active:
                peak = max(peak, hi)
                sl = max(sl, peak * (1 - DELTA_PCT / 100.0))
                if lo <= sl:
                    return 'trailing_stop', (sl - price) / price * 100.0
            if hi >= tp:
                return 'tp', tp_pct
        return 'open', None
    else:
        tp = price * (1 - tp_pct / 100.0)
        sl = price * (1 + sl_pct / 100.0)
        active, peak = False, price
        for c in candles:
            if c['time'] < entry_ms:
                continue
            hi, lo = c['high'], c['low']
            if lo <= tp * (1 + DELTA_PCT / 100.0) and not active:
                active = True
                peak = lo
                sl = min(sl, lo * (1 + DELTA_PCT / 100.0))
            if active:
                peak = min(peak, lo)
                sl = min(sl, peak * (1 + DELTA_PCT / 100.0))
                if hi >= sl:
                    return 'trailing_stop', (price - sl) / price * 100.0
            if lo <= tp:
                return 'tp', tp_pct
        return 'open', None


def approx_full(trades):
    """Layer A: apply new TP/SL table to every saved outcome (bounded proxy)."""
    stats = collections.Counter()
    pnl_old = pnl_new = 0.0
    wins_old = wins_new = 0
    for r in trades:
        try:
            tf = str(r.get('timeframe') or '').split('+')[0]
            old_tp = float(r.get('tp_pct') or 0)
            old_sl = float(r.get('sl_pct') or 0)
            pnl = float(r.get('pnl_pct') or 0)
        except Exception:
            continue
        new_tp, new_sl = get_tp_sl(tf, (old_tp, old_sl))
        stats['total'] += 1
        pnl_old += pnl
        if pnl > 0:
            wins_old += 1
        # Proxy: a win reaches at least the smaller of old/new TP; a loss is
        # capped by the smaller of old/new SL. Clearly an approximation.
        if pnl > 0:
            approx = min(old_tp, new_tp)
            wins_new += 1
        else:
            approx = -min(old_sl, new_sl)
        pnl_new += approx
        stats['tf_' + tf] += 1
    return {
        'count': stats['total'], 'old_pnl_pct': round(pnl_old, 2),
        'approx_new_pnl_pct': round(pnl_new, 2),
        'old_wins': wins_old, 'approx_new_wins': wins_new,
        'win_rate_old': round(wins_old / max(stats['total'], 1), 4),
        'win_rate_approx': round(wins_new / max(stats['total'], 1), 4),
    }


def main():
    trades = json.load(open(TRADES, encoding='utf-8', errors='ignore'))
    # NOTE: the full-dataset proxy is deliberately NOT used as a result: capping
    # old wins at the new TP while keeping the old win rate is not a valid
    # counterfactual (a smaller TP would change the win rate itself).
    report = {'full_approximation_invalid_proxy_do_not_use': approx_full(trades), 'sample': {}}
    recent = [r for r in trades if r.get('entry_time') and r.get('symbol') and r.get('timeframe')][-SAMPLE_N:]
    a = IboTsNewEngineAdapter({'auto_tpsl': True, 'scalp_swing_enabled': True,
                               'min_confidence': 0.0, 'require_positive_ev': False})
    det = []
    for i, r in enumerate(recent):
        # Saved journal uses both "BTCUSDT" and "BTC/USDT" formats; Bitunix
        # expects the compact form. Normalising here avoids false "skipped".
        sym = str(r['symbol']).replace('/', '').replace('_', '').upper()
        tf = str(r['timeframe']).split('+')[0]
        if tf not in ('1m', '3m', '5m', '15m', '30m', '1h', '2h', '4h'):
            continue
        try:
            entry_ms = int(datetime.datetime.fromisoformat(r['entry_time']).timestamp() * 1000)
            price = float(r['entry_price'])
        except Exception:
            continue
        pre = klines(sym, tf, entry_ms, 60)
        if len(pre) < 25:
            continue
        sig = a.analyze(sym, price, 0.0, {tf: pre[-30:]})
        if not sig:
            det.append({'symbol': sym, 'tf': tf, 'new': 'skipped',
                        'actual_status': r.get('status'), 'actual_pnl': r.get('pnl_pct')})
            time.sleep(0.03)
            continue
        post = klines(sym, tf, entry_ms + 24 * 3600 * 1000, 100)
        outcome, pnl = simulate(price, sig['direction'], sig['tp_pct'], sig['sl_pct'], post, entry_ms)
        det.append({'symbol': sym, 'tf': tf, 'new': outcome,
                    'new_tp': sig['tp_pct'], 'new_sl': sig['sl_pct'], 'new_pnl': pnl,
                    'confidence': sig['confidence_score'],
                    'actual_status': r.get('status'), 'actual_pnl': r.get('pnl_pct')})
        time.sleep(0.03)

    c = collections.Counter(d['new'] for d in det)
    pn = [d['new_pnl'] for d in det if d.get('new_pnl') is not None]
    actual = []
    for d in det:
        try:
            actual.append(float(d.get('actual_pnl') or 0))
        except Exception:
            pass
    report['sample'] = {
        'evaluated': len(det), 'decisions': dict(c),
        'new_wins': sum(1 for d in det if d['new'] in ('tp', 'trailing_stop')),
        'new_pnl_sum_pct': round(sum(pn), 2),
        'actual_pnl_sum_pct': round(sum(actual), 2),
        'details': det,
    }
    with open(os.path.join(HERE, 'replay_result.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, ensure_ascii=False, indent=2, default=str)
    print(json.dumps({k: v for k, v in report.items() if k != 'sample'}, ensure_ascii=False, indent=2))
    s = report['sample']
    print('SAMPLE', s['evaluated'], s['decisions'], 'newPnL', s['new_pnl_sum_pct'], 'oldPnL', s['actual_pnl_sum_pct'])


if __name__ == '__main__':
    main()
