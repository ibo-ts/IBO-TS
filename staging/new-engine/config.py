"""
Bitunix Futures Scanner - Configuration Module
"""

from typing import Dict, List, Any

# Bitunix Public API Endpoints
BITUNIX_FAPI_BASE = "https://fapi.bitunix.com"
TICKERS_ENDPOINT = f"{BITUNIX_FAPI_BASE}/api/v1/futures/market/tickers"
KLINE_ENDPOINT = f"{BITUNIX_FAPI_BASE}/api/v1/futures/market/kline"
TRADING_PAIRS_ENDPOINT = f"{BITUNIX_FAPI_BASE}/api/v1/futures/market/trading_pairs"

# Standard Request Headers
DEFAULT_HEADERS = {
    "User-Agent": "BitunixFuturesScanner/1.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
    "Accept": "application/json",
}

# Network and Performance Settings
DEFAULT_REQUEST_TIMEOUT = 8  # seconds
REQUEST_DELAY_SECONDS = 0.05  # slight delay between requests to be gentle with API
MAX_RETRIES = 3
KLINE_DEFAULT_LIMIT = 100

# Supported Timeframes with Metadata and UI Color Schemes
TIMEFRAME_CONFIG: List[Dict[str, Any]] = [
    {"id": 1,  "code": "1m",  "name": "1 Minute",   "fa_name": "1 Daghighe",     "color": "bright_cyan"},
    {"id": 2,  "code": "3m",  "name": "3 Minutes",  "fa_name": "3 Daghighe",     "color": "cyan"},
    {"id": 3,  "code": "5m",  "name": "5 Minutes",  "fa_name": "5 Daghighe",     "color": "bright_blue"},
    {"id": 4,  "code": "15m", "name": "15 Minutes", "fa_name": "15 Daghighe",    "color": "blue"},
    {"id": 5,  "code": "30m", "name": "30 Minutes", "fa_name": "30 Daghighe",    "color": "magenta"},
    {"id": 6,  "code": "1h",  "name": "1 Hour",     "fa_name": "1 Sa'ate",       "color": "bright_magenta"},
    {"id": 7,  "code": "2h",  "name": "2 Hours",    "fa_name": "2 Sa'ate",       "color": "purple"},
    {"id": 8,  "code": "4h",  "name": "4 Hours",    "fa_name": "4 Sa'ate",       "color": "yellow"},
    {"id": 9,  "code": "6h",  "name": "6 Hours",    "fa_name": "6 Sa'ate",       "color": "bright_yellow"},
    {"id": 10, "code": "8h",  "name": "8 Hours",    "fa_name": "8 Sa'ate",       "color": "dark_orange"},
    {"id": 11, "code": "12h", "name": "12 Hours",   "fa_name": "12 Sa'ate",      "color": "orange1"},
    {"id": 12, "code": "1d",  "name": "1 Day",      "fa_name": "1 Rooze (1D)",   "color": "bright_green"},
    {"id": 13, "code": "3d",  "name": "3 Days",     "fa_name": "3 Rooze (3D)",   "color": "green"},
    {"id": 14, "code": "1w",  "name": "1 Week",     "fa_name": "1 Haftegi (1W)", "color": "gold1"},
    {"id": 15, "code": "1M",  "name": "1 Month",    "fa_name": "1 Mahegi (1M)",  "color": "deep_pink3"},
]

# Quick Lookup Map for Timeframe Code -> Config
TIMEFRAME_MAP: Dict[str, Dict[str, Any]] = {tf["code"]: tf for tf in TIMEFRAME_CONFIG}
TIMEFRAME_BY_ID: Dict[int, Dict[str, Any]] = {tf["id"]: tf for tf in TIMEFRAME_CONFIG}

# Logging and Output Files
LOG_FILE_PATH = "scanner.log"
SIGNALS_FILE_PATH = "detected_signals.json"
