# -*- coding: utf-8 -*-
"""Run the OLD IBO-TS analyzer on the same synthetic data, isolated writes."""
import os, sys, json
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SCANNER = os.path.join(REPO, 'scanner')
STAGE = os.path.dirname(os.path.abspath(__file__))
ISODIR = os.path.join(STAGE, 'isolated_data')
os.makedirs(ISODIR, exist_ok=True)
os.environ['SCANNER_DATA_DIR'] = ISODIR
os.environ['SMART_ANALYZER_CONFIG_FILE'] = os.path.join(ISODIR, 'config.json')
import shutil
shutil.copy(os.path.join(REPO, 'scanner_data', 'smart_analyzer_config.json'),
            os.path.join(ISODIR, 'config.json'))
sys.path.insert(0, SCANNER)
os.chdir(SCANNER)

from models import Candle
from engine.smart_analyzer import SmartAnalyzerEngine

t0 = 1_700_000_000_000
prices = [100.0 - (i % 3) * 0.2 - i * 0.15 for i in range(26)] + [
    96.0, 96.4, 96.3, 96.8, 97.1, 96.9, 97.4, 97.7, 97.5, 97.9, 97.7, 98.1, 97.9, 98.3]
cs = [Candle(t0 + i * 60_000, p * 0.999, p * 1.003, p * 0.997, p, 1000.0, 1000.0 * p)
      for i, p in enumerate(prices)]

eng = SmartAnalyzerEngine(data_dir=ISODIR)
cfg = eng.load_config()
cfg.update({'strictness_percent': 0, 'enable_ev_gate': False, 'enable_ai_vetting': False})
sig = eng.evaluate_symbol('BTCUSDT', prices[-1], 0.5, {'15m': cs}, current_cycle=1,
                          source_engine='staging_compare')
out = {'signal': None if sig is None else sig.to_dict(),
       'gate_stats': eng.get_gate_stats()}
with open(os.path.join(STAGE, 'compare_old.json'), 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, indent=2, default=str)
print('OLD DONE', 'signal' if sig else 'no-signal')
