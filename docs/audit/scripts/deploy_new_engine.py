# -*- coding: utf-8 -*-
"""Deploy the new engine as an isolated package + guarded bridge.

Creates scanner/engine/new_engine/ with relative imports (no collisions with
live scanner modules) and scanner/engine/new_engine_bridge.py.
Does NOT modify live strategy code yet; the bridge is activated by config flag.
"""
import os, shutil, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
SRC = os.path.join(ROOT, 'staging', 'new-engine')
DST = os.path.join(ROOT, 'scanner', 'engine', 'new_engine')
os.makedirs(DST, exist_ok=True)

FILES = ['models.py', 'engine/confluence_analyzer.py', 'engine/indicators.py',
         'engine/base_strategy.py', 'strategies/scalp_swing_strategy.py',
         'strategies/bollinger_tip_strategy.py', 'tpsl_table.py', 'adapter.py']
REPLACE = [
    ('from models import', 'from .models import'),
    ('from engine.confluence_analyzer import', 'from .confluence_analyzer import'),
    ('from engine.indicators import', 'from .indicators import'),
    ('from engine.base_strategy import', 'from .base_strategy import'),
    ('from strategies.scalp_swing_strategy import', 'from .scalp_swing_strategy import'),
    ('from strategies.bollinger_tip_strategy import', 'from .bollinger_tip_strategy import'),
    ('from tpsl_table import', 'from .tpsl_table import'),
]

# Backup live package if it already exists
if os.path.exists(DST) and os.listdir(DST):
    bak = DST + '.bak_' + datetime.datetime.now().strftime('%Y%m%d_%H%M%S')
    shutil.copytree(DST, bak)
    print('backed up', bak)

for f in FILES:
    src = os.path.join(SRC, f)
    if not os.path.exists(src):
        print('WARN missing', f); continue
    t = open(src, encoding='utf-8').read()
    for old, new in REPLACE:
        t = t.replace(old, new)
    dst = os.path.join(DST, os.path.basename(f))
    open(dst, 'w', encoding='utf-8').write(t)
    print('wrote', os.path.basename(f))

open(os.path.join(DST, '__init__.py'), 'w', encoding='utf-8').write(
    '"""Isolated new trading-engine package (BitunixFuturesScanner port)."""\n')

BRIDGE = '''# -*- coding: utf-8 -*-
"""Bridge from IBO-TS scanner into the isolated new engine package."""
from typing import Optional, Dict, Any, List

from .new_engine.adapter import IboTsNewEngineAdapter

_engine = None


def _get_engine():
    global _engine
    if _engine is None:
        _engine = IboTsNewEngineAdapter({
            "auto_tpsl": True,
            "scalp_swing_enabled": True,
            "min_confidence": 0.0,
            "require_positive_ev": False,
        })
    return _engine


def to_new_candles(candles: List[Any]) -> List[Dict[str, Any]]:
    out = []
    for c in candles:
        try:
            out.append({
                "timestamp": int(getattr(c, "timestamp", 0)),
                "open": float(c.open), "high": float(c.high),
                "low": float(c.low), "close": float(c.close),
                "base_volume": float(getattr(c, "base_volume", 0)),
                "quote_volume": float(getattr(c, "quote_volume", 0)),
            })
        except Exception:
            continue
    return out


def evaluate(symbol: str, current_price: float, pct_change_24h: float,
             tf_candles: Dict[str, List[Any]]) -> Optional[Dict[str, Any]]:
    """Return an IBO-TS-compatible alert dict, or None when no signal."""
    try:
        raw = {tf: to_new_candles(v) for tf, v in tf_candles.items() if v}
        if not raw:
            return None
        return _get_engine().analyze(symbol, float(current_price), float(pct_change_24h), raw)
    except Exception:
        return None
'''
p = os.path.join(ROOT, 'scanner', 'engine', 'new_engine_bridge.py')
open(p, 'w', encoding='utf-8').write(BRIDGE)
print('wrote', os.path.relpath(p, ROOT))
