# -*- coding: utf-8 -*-
"""Bridge: IBO-TS scanner -> new engine (calibration + adaptive gate + trailing).

Every decision knob is read from scanner_data/smart_analyzer_config.json.
"""
import csv
import json
import os
import threading
import time
from typing import Optional, Dict, Any, List

from .new_engine.adapter import IboTsNewEngineAdapter
from .new_engine.calibration import CalibrationModel, break_even_win_rate
from .new_engine.adaptive_gate import AdaptiveGate

_engine = None
_model = None
_gate = None
_gate_thread = None

_DATA_DIR = os.path.abspath(os.path.join(
    os.path.dirname(__file__), '..', '..', 'scanner_data'))
_CFG_PATH = os.path.join(_DATA_DIR, 'smart_analyzer_config.json')
_TRADES_CSV = os.path.join(_DATA_DIR, 'live_trades.csv')


def _cfg() -> Dict[str, Any]:
    try:
        with open(_CFG_PATH, encoding='utf-8') as fh:
            return json.load(fh)
    except Exception:
        return {}


def _load_gate_trades() -> List[Dict[str, Any]]:
    out = []
    try:
        with open(_TRADES_CSV, encoding='utf-8', errors='ignore', newline='') as fh:
            for r in csv.DictReader(fh):
                st = str(r.get('status') or '').upper()
                if 'TP' in st:
                    st2 = 'CLOSED_TP'
                elif 'SL' in st:
                    st2 = 'CLOSED_SL'
                else:
                    continue
                out.append({'timeframe': str(r.get('timeframe') or '').split('+')[0],
                            'status': st2, 'pnl_pct': float(r.get('pnl_pct') or 0),
                            'exit_time': r.get('exit_time') or ''})
    except Exception:
        pass
    return out


def _gate_loop():
    while True:
        try:
            if _gate is not None:
                _gate.run_once(_load_gate_trades())
        except Exception:
            pass
        time.sleep(300)


def _ensure():
    global _engine, _model, _gate, _gate_thread
    c = _cfg()
    if _engine is None:
        _engine = IboTsNewEngineAdapter({
            'auto_tpsl': bool(c.get('new_auto_tpsl', True)),
            'scalp_swing_enabled': bool(c.get('new_scalp_swing_enabled', True)),
            'min_confidence': float(c.get('new_min_confidence', 0.0) or 0.0),
            'require_positive_ev': bool(c.get('new_require_positive_ev', False)),
        })
    if _model is None:
        _model = CalibrationModel.load()
    if _gate is None and bool(c.get('use_adaptive_gate', False)):
        _gate = AdaptiveGate()
        _gate.run_once(_load_gate_trades())
        if _gate_thread is None:
            _gate_thread = threading.Thread(target=_gate_loop, daemon=True,
                                            name='new-adaptive-gate')
            _gate_thread.start()


def reconfigure() -> None:
    global _engine, _model, _gate
    _engine = None
    _model = None
    _gate = None


def to_new_candles(candles: List[Any]) -> List[Dict[str, Any]]:
    out = []
    for c in candles:
        try:
            out.append({
                'timestamp': int(getattr(c, 'timestamp', 0)),
                'open': float(c.open), 'high': float(c.high),
                'low': float(c.low), 'close': float(c.close),
                'base_volume': float(getattr(c, 'base_volume', 0)),
                'quote_volume': float(getattr(c, 'quote_volume', 0)),
            })
        except Exception:
            continue
    return out


def evaluate(symbol: str, current_price: float, pct_change_24h: float,
             tf_candles: Dict[str, List[Any]]) -> Optional[Dict[str, Any]]:
    """Return an IBO-TS-compatible alert dict, or None when no signal."""
    try:
        c = _cfg()
        _ensure()
        raw = {tf: to_new_candles(v) for tf, v in tf_candles.items() if v}
        if not raw:
            return None
        sig = _engine.analyze(symbol, float(current_price), float(pct_change_24h), raw)
        if not sig:
            return None

        tf = str(sig.get('timeframe') or '').split('+')[0]
        min_conf = float(c.get('new_min_confidence', 0.0) or 0.0)

        # Calibration: raw confluence score -> empirical win probability.
        if bool(c.get('use_calibration', False)) and _model is not None and _model.ready:
            pred = _model.predict(float(sig.get('confidence_score') or 0), tf)
            if pred:
                be = break_even_win_rate(float(sig.get('tp_pct') or 0),
                                         float(sig.get('sl_pct') or 0))
                if float(pred['p']) < be:
                    return None
                sig['calibrated_p'] = round(float(pred['p']), 4)
                sig['calibrated_lower'] = round(float(pred['lower']), 4)

        # Adaptive 5-minute gate: block losing timeframes, relax hot ones.
        if _gate is not None:
            if _gate.is_blocked(tf):
                return None
            relax = _gate.relax_for(tf)
            if relax > 0 and float(sig.get('confidence_score') or 0) < (min_conf - relax):
                return None
        elif float(sig.get('confidence_score') or 0) < min_conf:
            return None

        return sig
    except Exception:
        return None
