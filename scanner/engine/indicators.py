"""
Technical Analysis Indicators
Pure Python & NumPy implementations of standard indicators (no TA-Lib C-dependency required).
"""

from typing import List, Tuple, Dict, Any, Optional
import numpy as np
from models import Candle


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
    """Exponential Moving Average"""
    if len(data) < period:
        return np.full_like(data, np.nan)
    alpha = 2.0 / (period + 1.0)
    ema = np.empty_like(data)
    ema[:period - 1] = np.nan
    ema[period - 1] = np.mean(data[:period])
    for i in range(period, len(data)):
        ema[i] = alpha * data[i] + (1.0 - alpha) * ema[i - 1]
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
