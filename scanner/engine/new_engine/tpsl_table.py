"""
Auto TP & SL table (percent of entry price) keyed by the signal's analysis timeframe.

Values 1m..1h are exactly the ones requested by the user.
Values from 2h upward are an extrapolation of the same rule ("TP rises slowly,
SL gets wider to give the trade room to breathe"); edit them freely here.
"""
from typing import Dict, Tuple

# timeframe -> (TP %, SL %)
AUTO_TPSL: Dict[str, Tuple[float, float]] = {
    "1m":  (0.50, 2.50),
    "3m":  (0.75, 3.00),
    "5m":  (1.00, 3.50),
    "15m": (1.25, 4.00),
    "30m": (1.50, 5.00),
    "1h":  (2.00, 6.00),
    # --- extrapolated (not specified by user) ---
    "2h":  (2.50, 7.00),
    "4h":  (3.00, 8.00),
    "6h":  (3.50, 9.00),
    "8h":  (4.00, 10.00),
    "12h": (4.50, 11.00),
    "1d":  (5.00, 12.00),
    "3d":  (6.00, 14.00),
    "1w":  (7.00, 16.00),
    "1M":  (8.00, 18.00),
}


def get_tp_sl(timeframe: str, fallback: Tuple[float, float] = (1.0, 1.0)) -> Tuple[float, float]:
    return AUTO_TPSL.get(timeframe, fallback)


def break_even_win_rate(tp_pct: float, sl_pct: float) -> float:
    """Win probability needed so that expected value per trade is zero (ignores fees)."""
    return sl_pct / (tp_pct + sl_pct)
