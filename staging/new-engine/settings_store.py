"""
Persistent settings store (settings.json) shared by the web UI, engine and trader.
Secrets (api_key / api_secret) are stored locally only and never returned by the API.
"""
import json
import os
import tempfile
import threading
from typing import Any, Dict

SETTINGS_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.json")

DEFAULTS: Dict[str, Any] = {
    # --- TP / SL ---
    "auto_tpsl": True,           # Auto TP & SL by signal timeframe (see tpsl_table.py)
    "tp_pct": 1.0,               # manual fixed TP % (used when auto_tpsl is OFF)
    "sl_pct": 1.0,               # manual fixed SL % (used when auto_tpsl is OFF)
    # --- Dynamic Trailing Stop ---
    "trailing_stop_enabled": True,    # Dynamic trailing stop on nearing TP
    "trailing_buffer_min_pct": 5.0,   # Min ROE distance buffer to trigger trailing (5%)
    "trailing_buffer_max_pct": 8.0,   # Max ROE distance buffer to trigger trailing (8%)
    # --- Entry gating & Confluence ---
    "min_confidence": 65.0,      # minimum (calibrated) confidence 0-100 required to enter
    "use_calibration": True,     # map raw engine score -> empirical win probability
    "require_positive_ev": True, # only enter when calibrated p gives EV > 0 for that TF's TP/SL
    "adaptive_gate": True,       # 5-minute adaptive white/black-list script
    "scalp_swing_enabled": True, # Co-alignment with Scalping vs Swing Trading indicator
    "scalp_smooth": 2,
    "scalp_fast": 9,
    "scalp_slow": 21,
    "scalp_rsi_len": 7,
    "rsi_buy_max": 75.0,
    "rsi_sell_min": 25.0,
    # --- Real trading on Bitunix Futures ---
    "live_trading": False,       # False = paper only. True = send REAL orders.
    "demo_initial_balance": 1000.0, # Starting demo capital in USDT (disabled in real mode)
    "include_trading_costs": True,  # Deduct fee + slippage + spread from PnL & equity
    "fee_pct": 0.12,             # Round-trip taker fee % (0.06% entry + 0.06% exit)
    "slippage_pct": 0.04,        # Round-trip market slippage %
    "spread_pct": 0.02,          # Bid-ask spread cost %
    "usdt_per_trade": 0.5,       # USDT committed per trade (margin; notional = x leverage)
    "max_open_positions": 10,    # Max concurrent open positions
    "leverage": 20,              # Base leverage
    "dynamic_volume_leverage": True, # 10-tier leverage based on 24h market volume
    "position_mode": "HEDGE",    # HEDGE mode (permits independent LONG and SHORT, no duplicate margin)
    "api_key": "",
    "api_secret": "",
    # --- Scanner ---
    "scan_chunk": 12,            # markets scanned per rotation step
    "sound_enabled": True,
}

SECRET_KEYS = ("api_key", "api_secret")
PRESERVED_IN_AUTO = (
    "usdt_per_trade", "max_open_positions", "leverage", "dynamic_volume_leverage",
    "api_key", "api_secret", "live_trading", "demo_initial_balance",
    "include_trading_costs", "fee_pct", "slippage_pct", "spread_pct",
)
_lock = threading.Lock()


def get_optimal_auto_settings(current: Dict[str, Any]) -> Dict[str, Any]:
    """
    Returns optimal configurations for maximum win-rate and robust confluence,
    while strictly preserving user-chosen capital/margin parameters.
    """
    optimal = dict(DEFAULTS)
    # Always enforce these optimal algorithmic settings
    optimal.update({
        "auto_tpsl": True,
        "trailing_stop_enabled": True,
        "trailing_buffer_min_pct": 5.0,
        "trailing_buffer_max_pct": 8.0,
        "use_calibration": True,
        "require_positive_ev": True,
        "min_confidence": 65.0,
        "adaptive_gate": True,
        "scalp_swing_enabled": True,
        "position_mode": "HEDGE",
        "scan_chunk": 12,
        "sound_enabled": True
    })
    # Preserve user-specific capital and leverage choices
    for k in PRESERVED_IN_AUTO:
        if k in current:
            optimal[k] = current[k]
    return optimal


def load() -> Dict[str, Any]:
    data = dict(DEFAULTS)
    with _lock:
        if os.path.exists(SETTINGS_FILE):
            try:
                with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                    saved = json.load(f)
                for k, v in saved.items():
                    if k in DEFAULTS:
                        data[k] = v
            except Exception:
                pass
    return data


def save(settings: Dict[str, Any]) -> None:
    clean = {k: settings.get(k, DEFAULTS[k]) for k in DEFAULTS}
    with _lock:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(SETTINGS_FILE), suffix=".tmp")
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(clean, f, indent=2, ensure_ascii=False)
        os.replace(tmp, SETTINGS_FILE)


def public_view(settings: Dict[str, Any]) -> Dict[str, Any]:
    """Settings safe to send to the browser (secrets masked)."""
    out = {k: v for k, v in settings.items() if k not in SECRET_KEYS}
    out["api_key_set"] = bool(settings.get("api_key"))
    out["api_secret_set"] = bool(settings.get("api_secret"))
    key = settings.get("api_key", "")
    out["api_key_hint"] = (key[:4] + "..." + key[-3:]) if len(key) > 8 else ""
    return out
