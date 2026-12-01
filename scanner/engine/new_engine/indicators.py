"""
Technical Analysis Indicators
Pure Python & NumPy implementations of standard indicators (no TA-Lib C-dependency required).
"""

from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from .models import Candle


def extract_series(candles: List[Candle]) -> Dict[str, np.ndarray]:
    """
    Extract open, high, low, close, volume arrays from list of candles.
    """
    if not candles:
        return {
            "open": np.array([], dtype=float),
            "high": np.array([], dtype=float),
            "low": np.array([], dtype=float),
            "close": np.array([], dtype=float),
            "volume": np.array([], dtype=float),
        }
    return {
        "open": np.array([c.open for c in candles], dtype=float),
        "high": np.array([c.high for c in candles], dtype=float),
        "low": np.array([c.low for c in candles], dtype=float),
        "close": np.array([c.close for c in candles], dtype=float),
        "volume": np.array([c.base_volume for c in candles], dtype=float),
    }


def calculate_sma(data: np.ndarray, period: int) -> np.ndarray:
    """Simple Moving Average"""
    if len(data) < period:
        return np.full_like(data, np.nan)
    ret = np.cumsum(data, dtype=float)
    ret[period:] = ret[period:] - ret[:-period]
    result = np.empty_like(data)
    result[:period - 1] = np.nan
    result[period - 1:] = ret[period - 1:] / period
    return result


def calculate_ema(data: np.ndarray, period: int) -> np.ndarray:
    """Exponential Moving Average (gracefully handles leading NaNs from nested smoothing)."""
    valid = np.where(~np.isnan(data))[0]
    if len(valid) < period:
        return np.full_like(data, np.nan)
    start = int(valid[0])
    if len(data) - start < period:
        return np.full_like(data, np.nan)
    alpha = 2.0 / (period + 1.0)
    ema = np.full_like(data, np.nan, dtype=float)
    seed_end = start + period
    ema[seed_end - 1] = np.mean(data[start:seed_end])
    for i in range(seed_end, len(data)):
        val = data[i]
        ema[i] = val if np.isnan(val) else (alpha * val + (1.0 - alpha) * ema[i - 1])
    return ema


def calculate_rsi(close: np.ndarray, period: int = 14) -> np.ndarray:
    """Relative Strength Index (RSI - Wilder's Smoothing)"""
    if len(close) <= period:
        return np.full_like(close, np.nan)
    
    deltas = np.diff(close)
    seed = deltas[:period]
    up = seed[seed >= 0].sum() / period
    down = -seed[seed < 0].sum() / period
    
    rs = up / down if down != 0 else np.inf
    rsi = np.empty_like(close)
    rsi[:period] = np.nan
    rsi[period] = 100.0 - 100.0 / (1.0 + rs)
    
    up_val = up
    down_val = down
    for i in range(period, len(deltas)):
        delta = deltas[i]
        if delta > 0:
            up_val = (up_val * (period - 1) + delta) / period
            down_val = (down_val * (period - 1)) / period
        else:
            up_val = (up_val * (period - 1)) / period
            down_val = (down_val * (period - 1) - delta) / period
            
        rs = up_val / down_val if down_val != 0 else np.inf
        rsi[i + 1] = 100.0 - 100.0 / (1.0 + rs)
        
    return rsi


def calculate_macd(
    close: np.ndarray,
    fast_period: int = 12,
    slow_period: int = 26,
    signal_period: int = 9
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Moving Average Convergence Divergence (MACD)
    Returns: (macd_line, signal_line, histogram)
    """
    ema_fast = calculate_ema(close, fast_period)
    ema_slow = calculate_ema(close, slow_period)
    macd_line = ema_fast - ema_slow
    
    # Calculate signal line EMA on valid macd line values
    valid_idx = np.where(~np.isnan(macd_line))[0]
    signal_line = np.full_like(macd_line, np.nan)
    if len(valid_idx) >= signal_period:
        valid_macd = macd_line[valid_idx]
        sig = calculate_ema(valid_macd, signal_period)
        signal_line[valid_idx] = sig
        
    histogram = macd_line - signal_line
    return macd_line, signal_line, histogram


def calculate_bollinger_bands(
    close: np.ndarray,
    period: int = 20,
    std_dev: float = 2.0
) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
    """
    Bollinger Bands
    Returns: (upper_band, middle_band, lower_band)
    """
    sma = calculate_sma(close, period)
    rolling_std = np.empty_like(close)
    rolling_std[:period - 1] = np.nan
    for i in range(period - 1, len(close)):
        rolling_std[i] = np.std(close[i - period + 1 : i + 1])
        
    upper = sma + (rolling_std * std_dev)
    lower = sma - (rolling_std * std_dev)
    return upper, sma, lower


def calculate_atr(
    high: np.ndarray,
    low: np.ndarray,
    close: np.ndarray,
    period: int = 14
) -> np.ndarray:
    """Average True Range (ATR)"""
    if len(close) < 2:
        return np.full_like(close, np.nan)
        
    prev_close = np.roll(close, 1)
    prev_close[0] = close[0]
    
    tr1 = high - low
    tr2 = np.abs(high - prev_close)
    tr3 = np.abs(low - prev_close)
    tr = np.maximum(tr1, np.maximum(tr2, tr3))
    
    atr = np.empty_like(close)
    atr[:period - 1] = np.nan
    atr[period - 1] = np.mean(tr[:period])
    for i in range(period, len(close)):
        atr[i] = (atr[i - 1] * (period - 1) + tr[i]) / period
    return atr


def calculate_scalp_vs_swing(
    close: np.ndarray,
    high: np.ndarray,
    low: np.ndarray,
    smooth: int = 2,
    fast_period: int = 9,
    slow_period: int = 21,
    rsi_period: int = 7,
    atr_period: int = 14,
    sl_atr_mult: float = 1.5,
    tp_atr_mult: float = 2.5,
    rsi_buy_max: float = 75.0,
    rsi_sell_min: float = 25.0
) -> Dict[str, Any]:
    """
    High-precision NumPy implementation of '( ͡° ʖ̯ ͡°) Scalping vs Swing Trading' study.
    Calculates smoothed Fast MA vs Slow MA crossovers, RSI momentum bounds, and ATR-based levels.
    """
    n = len(close)
    if n < max(slow_period, atr_period) + 5:
        return {
            "fast_ma": np.full_like(close, np.nan),
            "slow_ma": np.full_like(close, np.nan),
            "rsi": np.full_like(close, np.nan),
            "atr": np.full_like(close, np.nan),
            "trend": "NEUTRAL",
            "signal": 0,
            "fast_val": 0.0,
            "slow_val": 0.0,
            "rsi_val": 50.0,
            "atr_val": 0.0,
            "is_crossover": False,
            "is_crossunder": False,
        }

    src = calculate_ema(close, smooth) if smooth > 1 else close
    fast_ma = calculate_ema(src, fast_period)
    slow_ma = calculate_ema(src, slow_period)
    rsi = calculate_rsi(close, rsi_period)
    atr = calculate_atr(high, low, close, atr_period)

    fast_val = float(fast_ma[-1]) if not np.isnan(fast_ma[-1]) else float(close[-1])
    slow_val = float(slow_ma[-1]) if not np.isnan(slow_ma[-1]) else float(close[-1])
    prev_fast = float(fast_ma[-2]) if not np.isnan(fast_ma[-2]) else fast_val
    prev_slow = float(slow_ma[-2]) if not np.isnan(slow_ma[-2]) else slow_val

    rsi_val = float(rsi[-1]) if not np.isnan(rsi[-1]) else 50.0
    atr_val = float(atr[-1]) if not np.isnan(atr[-1]) else (float(close[-1]) * 0.005)

    is_crossover = (fast_val > slow_val) and (prev_fast <= prev_slow)
    is_crossunder = (fast_val < slow_val) and (prev_fast >= prev_slow)

    trend = "BULLISH" if fast_val > slow_val else "BEARISH"

    signal = 0
    if (is_crossover or (fast_val > slow_val and (fast_val - slow_val) > (prev_fast - prev_slow))) and (rsi_val < rsi_buy_max):
        signal = 1  # BUY
    elif (is_crossunder or (fast_val < slow_val and (slow_val - fast_val) > (prev_slow - prev_fast))) and (rsi_val > rsi_sell_min):
        signal = -1  # SELL

    return {
        "fast_ma": fast_ma,
        "slow_ma": slow_ma,
        "rsi": rsi,
        "atr": atr,
        "trend": trend,
        "signal": signal,
        "fast_val": round(fast_val, 6),
        "slow_val": round(slow_val, 6),
        "rsi_val": round(rsi_val, 2),
        "atr_val": round(atr_val, 6),
        "is_crossover": is_crossover,
        "is_crossunder": is_crossunder,
    }
