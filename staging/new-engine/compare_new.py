# -*- coding: utf-8 -*-
"""Run the NEW engine bridge on the same synthetic data."""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from adapter import IboTsNewEngineAdapter, to_candles

prices = [100.0 - (i % 3) * 0.2 - i * 0.15 for i in range(26)] + [
    96.0, 96.4, 96.3, 96.8, 97.1, 96.9, 97.4, 97.7, 97.5, 97.9, 97.7, 98.1, 97.9, 98.3]
t0 = 1_700_000_000_000
raw = [{'timestamp': t0 + i * 60_000, 'open': p * 0.999, 'high': p * 1.003,
        'low': p * 0.997, 'close': p, 'base_volume': 1000.0, 'quote_volume': 1000.0 * p}
       for i, p in enumerate(prices)]
a = IboTsNewEngineAdapter({'auto_tpsl': True, 'scalp_swing_enabled': True})
sig = a.analyze('BTCUSDT', prices[-1], 0.5, {'15m': raw})
with open(os.path.join(HERE, 'compare_new.json'), 'w', encoding='utf-8') as f:
    json.dump({'signal': sig}, f, ensure_ascii=False, indent=2, default=str)
print('NEW DONE', 'signal' if sig else 'no-signal')
