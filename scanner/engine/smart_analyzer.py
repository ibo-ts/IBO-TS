"""
Smart AI Analyzer & Multi-Timeframe Confluence Engine
======================================================
Strict Rule: bollinger_tip_strategy.py remains 100% UNTOUCHED.

Institutional Grade Features:
1. Category 1: Timeframes selection (1m to 1d) with dedicated persistence.
2. Category 2: Output grades selection (Diamond 100%, Excellent 80%, Balanced 60%, Suspicious <60%).
   - Exact rule: If N grades are checked, a coin triggers ONLY if at least N distinct
     delivery timeframes match those checked grades simultaneously!
3. Category 3: Smart 24h CSV history advisor & Slider Rigor (0% Lenient to 100% Ultra-Strict).
   - At 100% Strict: Output delivery minimum TF is auto-clamped to >= 15m (1m, 3m, 5m disabled
     from delivery). There is no artificial daily cap: every candidate that passes the
     strict BEST DIAMOND gate is emitted.
4. Deep Behind-The-Scenes Full Spectrum Intelligence (محاسبات پشت صحنه):
   - Regardless of delivery settings, the analyzer ALWAYS puts the FULL spectrum on its
     calculation table (1m, 3m, 5m, 15m, 30m, 1h, 4h, etc.).
   - Evaluates micro-timeframes (1m, 3m) to detect contrary reversals/traps (Anti-Trap Filter).
   - Evaluates lower/suspicious ("ashghal tarin") data to compute Market Structure Purity Index.
   - If lower timeframes exhibit high chaos or conflicting dumps, signal is blocked in strict mode.
   - Separates background analytical intelligence from user output delivery.
"""

import os
import csv
import json
import math
import time
import threading
import logging
from typing import List, Dict, Any, Optional, Tuple, Set
from dataclasses import dataclass, field, asdict
from datetime import datetime, timedelta

import urllib.request

logger = logging.getLogger(__name__)


def _trigger_close_screenshot(trade: Dict[str, Any]) -> None:
    """Fire-and-forget capture of the 1m TradingView screenshot right when TP/SL is hit."""
    if os.getenv("PYTEST_CURRENT_TEST"):
        return

    payload = {
        "id": trade.get("id"),
        "symbol": trade.get("symbol"),
        "direction": trade.get("direction", "BUY"),
        "status": trade.get("status"),
        "pnl_pct": trade.get("pnl_pct"),
        "entry_price": trade.get("entry_price"),
        "exit_price": trade.get("exit_price"),
        "tp_price": trade.get("tp_price"),
        "sl_price": trade.get("sl_price"),
        "entry_time": trade.get("entry_time"),
        "exit_time": trade.get("exit_time"),
    }

    def _worker() -> None:
        try:
            url = os.getenv("BACKEND_SCREENSHOT_URL", "http://127.0.0.1:3001/api/v1/signals/screenshot/capture")
            req = urllib.request.Request(
                url,
                data=json.dumps(payload).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            urllib.request.urlopen(req, timeout=25).close()
        except Exception:
            pass

    threading.Thread(target=_worker, daemon=True).start()

from models import Candle, Ticker, Signal, SignalDirection
from strategies.bollinger_tip_strategy import BollingerTipStrategy
from strategies.scalp_swing_strategy import ScalpSwingStrategy
from .indicators import calculate_atr, calculate_scalp_vs_swing, extract_series
from .ai_vetter import AiSignalVetter

SMART_CONFIG_FILE = "smart_analyzer_config.json"

# Anchor data storage path consistently across host and containers
_scanner_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_repo_root = os.path.dirname(_scanner_root) if os.path.basename(_scanner_root) == "scanner" else _scanner_root
_default_scanner_data = os.path.join(_repo_root, "scanner_data")
_data_dir = os.getenv("SCANNER_DATA_DIR", "").strip() or (_default_scanner_data if os.path.isdir(_default_scanner_data) else _scanner_root)
try:
    os.makedirs(_data_dir, exist_ok=True)
except Exception:
    pass

SIGNALS_JOURNAL_FILE = os.path.join(_data_dir, "detected_signals.json")
CSV_HISTORY_FILE = os.path.join(_data_dir, "live_trades.csv")
JSON_HISTORY_FILE = os.path.join(_data_dir, "live_trades.json")


def _resolve_config_path() -> str:
    """Locate the active config file.

    Docker runs the scanner from /app/data while docker-compose mounts the
    repo config at /app/smart_analyzer_config.json. Prefer an explicit env
    override, then the working directory, then the application root.
    """
    override = os.getenv("SMART_ANALYZER_CONFIG_FILE", "").strip()
    if override:
        return os.path.abspath(override)
    data_path = os.path.join(_data_dir, SMART_CONFIG_FILE)
    if os.path.exists(data_path):
        return data_path
    cwd_path = os.path.abspath(SMART_CONFIG_FILE)
    if os.path.exists(cwd_path):
        return cwd_path
    app_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    app_path = os.path.join(app_root, SMART_CONFIG_FILE)
    if os.path.exists(app_path):
        return app_path
    return data_path if os.path.isdir(_data_dir) else cwd_path


def _atomic_write(path: str, mode: str, encoding: str, newline: Optional[str], write_fn) -> None:
    """Write via a temp file + os.replace so readers never see a half file.

    Retries os.replace briefly for transient Windows reader locks before
    falling back to an in-place write (e.g. single-file Docker bind mounts).
    """
    tmp_path = f"{path}.tmp.{os.getpid()}.{threading.get_ident()}"
    try:
        with open(tmp_path, mode, encoding=encoding, newline=newline) as fh:
            write_fn(fh)
            fh.flush()
            os.fsync(fh.fileno())
        last_err: Optional[OSError] = None
        for attempt in range(10):
            try:
                os.replace(tmp_path, path)
                last_err = None
                break
            except OSError as exc:
                last_err = exc
                time.sleep(0.05 * (attempt + 1))
        if last_err is not None:
            with open(path, mode, encoding=encoding, newline=newline) as fh:
                write_fn(fh)
    finally:
        try:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)
        except OSError:
            pass
CSV_FIELDNAMES = [
    "id", "symbol", "direction", "timeframe", "entry_price", "tp_price",
    "sl_price", "tp_pct", "sl_pct", "grade", "status", "pnl_pct",
    "entry_time", "exit_time", "exit_price", "reason", "source_engine",
]

ALL_AVAILABLE_TIMEFRAMES = [
    {"code": "1m", "name": "1 Minute", "fa": "1 دقیقه‌ای", "minutes": 1},
    {"code": "3m", "name": "3 Minutes", "fa": "3 دقیقه‌ای", "minutes": 3},
    {"code": "5m", "name": "5 Minutes", "fa": "5 دقیقه‌ای", "minutes": 5},
    {"code": "15m", "name": "15 Minutes", "fa": "15 دقیقه‌ای", "minutes": 15},
    {"code": "30m", "name": "30 Minutes", "fa": "30 دقیقه‌ای", "minutes": 30},
    {"code": "1h", "name": "1 Hour", "fa": "1 ساعته", "minutes": 60},
    {"code": "2h", "name": "2 Hours", "fa": "2 ساعته", "minutes": 120},
    {"code": "4h", "name": "4 Hours", "fa": "4 ساعته", "minutes": 240},
    {"code": "6h", "name": "6 Hours", "fa": "6 ساعته", "minutes": 360},
    {"code": "8h", "name": "8 Hours", "fa": "8 ساعته", "minutes": 480},
    {"code": "12h", "name": "12 Hours", "fa": "12 ساعته", "minutes": 720},
    {"code": "1d", "name": "1 Day", "fa": "1 روزه", "minutes": 1440},
]

DEFAULT_SMART_CONFIG = {
    # Category 1: Timeframe selection (All available by default)
    "selected_timeframes": [
        "1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"
    ],
    
    # Category 2: Output Confluence Grades (Governed dynamically by strictness dial)
    "grade_diamond": True,       # 100% Sazegar
    "grade_excellent": True,     # 80%+ Harmony
    "grade_balanced": True,      # 60%+ Harmony
    "grade_suspicious": True,    # <60% / Doubtful
    
    # Category 3: Master Strictness Dial (0 = Most Lenient / Max Signals, 100 = Ultra-Strict; no daily cap and no artificial floor or ceiling for open positions)
    "strictness_percent": 1,     # 0 to 100 (Restored v2.3.5 optimal calibration)
    "enable_ai_smart_filter": True, # Auto-exclude underperforming TFs based on 24h CSV history
    "accept_ai_recommended_tfs": False, # If True, robot overrides active TFs with AI-optimized set
    
    # Target Settings (TP/SL capped at 10% max)
    "auto_targets": False,       # Intelligent dynamic TP/SL governed by TF, strictness & 24h PnL
    "tp_pct": 0.5,
    "sl_pct": 10.0,

    # Launch emission phases (applied by smart_server each scan cycle):
    # main grade must CONTAIN this substring or the candidate is rejected
    # ("DIAMOND" = any diamond incl. single-TF, "BEST DIAMOND" = >=2 TF)
    "required_grade_contains": "",
    # Stop-loss multiplier applied after TP/SL calculation (1.0 default)
    "sl_multiplier": 1.0,

    "post_close_cooldown_seconds": 0.0,
    "max_open_trades_per_symbol": 0,

    # Institutional Quantitative & AI System-1 Safeguards
    "max_concurrent_open_positions": 0,       # 0 = unrestricted
    "max_same_direction_open": 0,             # 0 = unrestricted
    "enable_btc_macro_filter": False,
    "btc_macro_shock_pct": 3.5,
    "enable_microstructure_gate": False,
    "enable_ev_gate": False,
    "min_expected_value_pct": 0.0,
    "enable_drawdown_circuit_breaker": False,
    "max_24h_drawdown_pct": -15.0,
    "max_consecutive_sl": 6,
    "circuit_breaker_cooldown_seconds": 1800.0,
    "enable_ai_vetting": False,
    "ai_fail_open": True,                    # Deterministic gates stay active if AI/cloud is unreachable
    "ai_tail_risk_max": 0.72,
    "ai_min_feasibility": 0.42,

    "sound_enabled": True,
    "popup_duration_sec": 30
}


@dataclass
class SmartSignalAlert:
    id: int
    symbol: str
    direction: str                          # "BUY" (LONG) or "SELL" (SHORT)
    entry_price: float
    tp_price: float
    tp_pct: float
    sl_price: float
    sl_pct: float
    grade: str                              # "💎 DIAMOND (100%)", "⭐ EXCELLENT (80%)", etc.
    matched_grades: List[str]
    matched_timeframes: List[str]
    confidence_score: float
    cycle: int
    strictness_level: int
    background_summary: str = ""           # Institutional vetting notes from 1m-4h full spectrum
    timestamp: float = field(default_factory=time.time)
    time_str: str = ""
    reason: str = ""

    def to_dict(self) -> Dict[str, Any]:
        d = asdict(self)
        d["time_str"] = datetime.fromtimestamp(self.timestamp).strftime("%H:%M:%S")
        return d


class OpenTradeKeySet(set):
    """Set of open trade keys supporting both 3-tuples (symbol, dir, tf)
    and 2-tuples (symbol, dir) for backward compatibility and test assertions."""
    def __contains__(self, item: Any) -> bool:
        if isinstance(item, tuple) and len(item) == 2:
            return any(isinstance(k, tuple) and len(k) >= 2 and k[0] == item[0] and k[1] == item[1] for k in self)
        return super().__contains__(item)


class SmartAnalyzerEngine:
    """
    High-Intelligence Analyzer with Category 1 (TFs), Category 2 (N-Grade Fusion),
    Category 3 (24h CSV History + Dial Strictness), and Full-Spectrum Background Vetting.
    Uses the user's untouched BollingerTipStrategy.
    """

    def __init__(self, data_dir: Optional[str] = None):
        self.config = dict(DEFAULT_SMART_CONFIG)
        self.config_path = _resolve_config_path()
        if os.getenv("PYTEST_CURRENT_TEST") and not data_dir and not os.getenv("SCANNER_DATA_DIR"):
            import tempfile
            self.data_dir = tempfile.mkdtemp(prefix="ibo_pytest_scanner_")
        else:
            self.data_dir = (
                data_dir
                or os.getenv("SCANNER_DATA_DIR", "").strip()
                or _data_dir
            )
        self.strategy = BollingerTipStrategy()
        self.scalp_strategy = ScalpSwingStrategy()
        self.ai_vetter = AiSignalVetter()
        self.alert_counter = 0

        # Macro & circuit-breaker runtime state
        self._btc_macro_state: Dict[str, Any] = {
            "price": 0.0,
            "chg_24h": 0.0,
            "trend": "NEUTRAL",
            "score": 0.0,
            "updated_at": 0.0,
        }
        self._circuit_breaker_until: float = 0.0

        # Serializes CSV/JSON history reads and read-modify-write updates between
        # the scanner thread, the portfolio monitor, and Flask API requests.
        self._history_lock = threading.RLock()
        self._history_cache_sig: Optional[Tuple[Tuple[int, int], Tuple[int, int]]] = None
        self._history_cache_rows: Optional[List[Dict[str, Any]]] = None

        # Housekeeping must never gate engine construction: this call is a
        # best-effort cleanup and returns early when data_dir does not exist.
        self._cleanup_stale_tmp_files()

        self._open_trade_keys: OpenTradeKeySet = OpenTradeKeySet()
        self._recent_close_times: Dict[Tuple[str, str], float] = {}
        self.triggered_alerts: List[SmartSignalAlert] = []
        self.symbol_cycle_memory: Dict[str, List[Dict[str, Any]]] = {}
        self.symbol_alert_cooldown: Dict[str, float] = {}
        self.last_global_alert_time: float = 0.0
        self.recent_matrix_evaluations: List[Dict[str, Any]] = []

        # Observability only: why candidates were accepted or rejected.
        self.gate_stats: Dict[str, int] = {
            "evaluated": 0,
            "cooldown": 0,
            "global_pacing": 0,
            "no_direction": 0,
            "no_delivery_candidates": 0,
            "score": 0,
            "purity": 0,
            "macro_1h": 0,
            "macro_4h": 0,
            "macro_1d": 0,
            "btc_macro": 0,
            "microstructure": 0,
            "grade": 0,
            "grade_toggle": 0,
            "ev_gate": 0,
            "portfolio_risk": 0,
            "circuit_breaker": 0,
            "ai_veto": 0,
            "anti_stacking": 0,
            "post_close_cooldown": 0,
            "emitted": 0,
        }
        self.gate_closest: Dict[str, Any] = {}

        self.load_config()
        self._ensure_csv_history_synced()
        # Keep signal IDs unique across restarts. The backend merges CSV/JSON
        # rows by id, so restarting at id=1 would overwrite old history.
        self.alert_counter = self._load_last_alert_id()
        self._refresh_history_caches()

    def _cleanup_stale_tmp_files(self) -> None:
        """Purge orphaned .tmp files older than 60 seconds from data_dir."""
        try:
            if not os.path.isdir(self.data_dir):
                return
            now = time.time()
            for fname in os.listdir(self.data_dir):
                if ".tmp" in fname:
                    fpath = os.path.join(self.data_dir, fname)
                    try:
                        if os.path.isfile(fpath) and (now - os.path.getmtime(fpath)) > 60:
                            os.remove(fpath)
                    except OSError:
                        pass
        except Exception:
            pass

    @property
    def csv_history_file(self) -> str:
        return os.path.join(self.data_dir, "live_trades.csv")

    @property
    def json_history_file(self) -> str:
        return os.path.join(self.data_dir, "live_trades.json")

    @property
    def signals_journal_file(self) -> str:
        return os.path.join(self.data_dir, "detected_signals.json")

    def load_config(self) -> Dict[str, Any]:
        self._config_mtime = os.path.getmtime(self.config_path) if os.path.exists(self.config_path) else 0.0
        if os.path.exists(self.config_path):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    self.config.update(data)
            except Exception:
                pass
        return self.config

    def reload_config_if_changed(self) -> bool:
        """Hot-reload config from disk if the file was modified since last load.

        Returns True if config was reloaded, False otherwise.
        Allows live tuning of strictness, TP/SL, grades, timeframes without
        restarting the scanner container.
        """
        if not os.path.exists(self.config_path):
            return False
        try:
            mtime = os.path.getmtime(self.config_path)
        except OSError:
            return False
        if mtime > float(getattr(self, "_config_mtime", 0) or 0):
            try:
                with open(self.config_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                self.config.update(data)
                self._config_mtime = mtime
                logger.info(f"Config hot-reloaded from {self.config_path}: strictness={self.config.get('strictness_percent')}, grade={self.config.get('required_grade_contains')}")
                return True
            except Exception as e:
                logger.error(f"Config hot-reload failed: {e}")
        return False

    def save_category_timeframes(self, timeframes: List[str]) -> bool:
        """Category 1 Save: Save active timeframes list."""
        valid_tfs = [tf["code"] for tf in ALL_AVAILABLE_TIMEFRAMES]
        cleaned = [t for t in timeframes if t in valid_tfs]
        if not cleaned:
            return False
        self.config["selected_timeframes"] = cleaned
        self._write_config_file()
        return True

    def save_category_grades(
        self,
        diamond: bool,
        excellent: bool,
        balanced: bool,
        suspicious: bool
    ) -> bool:
        """Category 2 Save: Save grade checkboxes."""
        self.config["grade_diamond"] = diamond
        self.config["grade_excellent"] = excellent
        self.config["grade_balanced"] = balanced
        self.config["grade_suspicious"] = suspicious
        self._write_config_file()
        return True

    def save_category_smart_rules(
        self,
        strictness_percent: int,
        enable_ai_smart_filter: bool,
        accept_ai_recommended_tfs: bool,
        tp_pct: float,
        sl_pct: float,
        sound_enabled: bool,
        popup_duration_sec: int,
        auto_targets: bool = True
    ) -> bool:
        """Category 3 Save: Save strictness slider and AI advisor parameters."""
        self.config["strictness_percent"] = max(0, min(100, int(strictness_percent)))
        self.config["enable_ai_smart_filter"] = bool(enable_ai_smart_filter)
        self.config["accept_ai_recommended_tfs"] = bool(accept_ai_recommended_tfs)
        self.config["auto_targets"] = bool(auto_targets)
        # Strict user cap: no more than 10.0% TP and 10.0% SL under any circumstances!
        self.config["tp_pct"] = max(0.2, min(10.0, float(tp_pct)))
        self.config["sl_pct"] = max(0.2, min(10.0, float(sl_pct)))
        self.config["sound_enabled"] = bool(sound_enabled)
        self.config["popup_duration_sec"] = max(0, int(popup_duration_sec))
        self._write_config_file()
        return True

    def _write_config_file(self):
        try:
            _atomic_write(
                self.config_path, "w", "utf-8", None,
                lambda fh: json.dump(self.config, fh, indent=4, ensure_ascii=False),
            )
        except Exception:
            pass

    def _ensure_csv_history_synced(self):
        """Sync json trade records to CSV if CSV does not exist."""
        with self._history_lock:
            if not os.path.exists(self.csv_history_file) and os.path.exists(self.json_history_file):
                try:
                    with open(self.json_history_file, "r", encoding="utf-8") as f:
                        trades = json.load(f)
                    if trades and isinstance(trades, list):
                        _atomic_write(
                            self.csv_history_file, "w", "utf-8", "",
                            lambda fh: self._write_csv_rows(fh, trades),
                        )
                except Exception:
                    pass

    @staticmethod
    def _trade_key(symbol: Any, direction: Any, timeframe: Optional[Any] = None) -> Tuple[str, ...]:
        """Normalized key for the open-position guard."""
        sym = str(symbol or "").strip().upper()
        d = str(direction or "").strip().upper()
        if timeframe is not None:
            return (sym, d, str(timeframe or "").strip().lower())
        return (sym, d)

    def _history_stat_sig(self) -> Tuple[Tuple[int, int], Tuple[int, int]]:
        """Return (mtime_ns, size) signature for CSV and JSON trade files."""
        def _stat_pair(path: str) -> Tuple[int, int]:
            try:
                st = os.stat(path)
                return (st.st_mtime_ns, st.st_size)
            except OSError:
                return (0, 0)

        return (_stat_pair(self.csv_history_file), _stat_pair(self.json_history_file))

    def _read_history_rows(self) -> List[Dict[str, Any]]:
        """Read the complete trade history, unifying CSV and JSON to ensure zero data loss."""
        def _is_valid_row(r: Dict[str, Any]) -> bool:
            sym = str(r.get("symbol") or "").replace("\x00", "").strip()
            st = str(r.get("status") or "").replace("\x00", "").strip()
            return bool(sym and st)

        trades: List[Dict[str, Any]] = []
        with self._history_lock:
            sig = self._history_stat_sig()
            if self._history_cache_rows is not None and self._history_cache_sig == sig:
                return [dict(r) for r in self._history_cache_rows]

            csv_trades: List[Dict[str, Any]] = []
            json_trades: List[Dict[str, Any]] = []
            if os.path.exists(self.csv_history_file):
                try:
                    with open(self.csv_history_file, "r", encoding="utf-8-sig", newline="") as cf:
                        sanitized = (line.replace("\x00", "") for line in cf)
                        for row in csv.DictReader(sanitized):
                            cleaned = {str(k): v for k, v in row.items() if k is not None}
                            if _is_valid_row(cleaned):
                                csv_trades.append(cleaned)
                except Exception:
                    pass
            if os.path.exists(self.json_history_file):
                try:
                    with open(self.json_history_file, "r", encoding="utf-8") as jf:
                        data = json.load(jf)
                    if isinstance(data, list):
                        for row in data:
                            if isinstance(row, dict):
                                cleaned = {str(k): v for k, v in row.items() if k is not None}
                                if _is_valid_row(cleaned):
                                    json_trades.append(cleaned)
                except Exception:
                    pass

            if not json_trades:
                trades = csv_trades
            elif not csv_trades:
                trades = json_trades
            elif len(csv_trades) == len(json_trades):
                trades = csv_trades
            else:
                # Merge unique trades to preserve full history against partial flushes
                seen_keys = set()
                # Put the larger collection first
                sources = (csv_trades, json_trades) if len(csv_trades) >= len(json_trades) else (json_trades, csv_trades)
                for src in sources:
                    for r in src:
                        k = str(r.get("id") or f"{r.get('symbol')}|{r.get('entry_time')}")
                        if k not in seen_keys:
                            seen_keys.add(k)
                            trades.append(r)
            self._history_cache_rows = [dict(r) for r in trades]
            self._history_cache_sig = self._history_stat_sig()
        return trades

    @staticmethod
    def _parse_timestamp(value: Any) -> float:
        if isinstance(value, (int, float)):
            try:
                return float(value)
            except (TypeError, ValueError):
                return 0.0
        if not value:
            return 0.0
        try:
            return datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
        except (TypeError, ValueError):
            return 0.0

    def _refresh_history_caches(self, trades: Optional[List[Dict[str, Any]]] = None) -> None:
        """Rebuild OPEN pairs and the most recent TP/SL close per pair."""
        if trades is None:
            trades = self._read_history_rows()
        open_keys: OpenTradeKeySet = OpenTradeKeySet()
        recent_close_times: Dict[Tuple[str, ...], float] = {}
        for t in trades:
            sym = str(t.get("symbol", "")).strip().upper()
            direction = str(t.get("direction", "")).strip().upper()
            tf = str(t.get("timeframe", "")).strip().lower()
            key_3 = (sym, direction, tf)
            key_2 = (sym, direction)
            status = str(t.get("status", "")).upper()
            if "OPEN" in status:
                open_keys.add(key_3)
                for sub_tf in tf.split("+"):
                    clean_sub = sub_tf.strip().lower()
                    if clean_sub:
                        open_keys.add((sym, direction, clean_sub))
            elif "TP" in status or "SL" in status:
                closed_at = self._parse_timestamp(t.get("exit_time"))
                if closed_at > recent_close_times.get(key_3, 0.0):
                    recent_close_times[key_3] = closed_at
                if closed_at > recent_close_times.get(key_2, 0.0):
                    recent_close_times[key_2] = closed_at
                for sub_tf in tf.split("+"):
                    clean_sub = sub_tf.strip().lower()
                    if clean_sub and closed_at > recent_close_times.get((sym, direction, clean_sub), 0.0):
                        recent_close_times[(sym, direction, clean_sub)] = closed_at
        self._open_trade_keys = open_keys
        self._recent_close_times = recent_close_times

    def _load_last_alert_id(self) -> int:
        """Return the highest persisted signal id so new ids never collide."""
        max_id = 0

        def _consider(row: Any) -> None:
            nonlocal max_id
            if not isinstance(row, dict):
                return
            try:
                max_id = max(max_id, int(float(row.get("id") or 0)))
            except (TypeError, ValueError):
                pass

        try:
            if os.path.exists(self.csv_history_file):
                with open(self.csv_history_file, "r", encoding="utf-8-sig", newline="") as cf:
                    for row in csv.DictReader(cf):
                        _consider(row)
        except Exception:
            pass

        try:
            if os.path.exists(self.json_history_file):
                with open(self.json_history_file, "r", encoding="utf-8") as jf:
                    data = json.load(jf)
                if isinstance(data, list):
                    for row in data:
                        _consider(row)
        except Exception:
            pass

        # The append-only journal may contain rows not yet merged into CSV/JSON.
        try:
            if os.path.exists(self.signals_journal_file):
                with open(self.signals_journal_file, "r", encoding="utf-8") as jf:
                    for line in jf:
                        line = line.strip()
                        if line:
                            try:
                                _consider(json.loads(line))
                            except Exception:
                                pass
        except Exception:
            pass

        return max_id

    @staticmethod
    def _write_csv_rows(fh, trades: List[Dict[str, Any]]) -> None:
        writer = csv.DictWriter(fh, fieldnames=CSV_FIELDNAMES, extrasaction="ignore")
        writer.writeheader()
        for t in trades:
            writer.writerow({str(k): v for k, v in t.items() if k is not None})

    def append_trade_to_csv(self, trade_dict: Dict[str, Any]):
        """Append a new trade record without exposing a half-written CSV."""
        with self._history_lock:
            try:
                trades = self._read_history_rows()
                trades.append(dict(trade_dict))
                _atomic_write(
                    self.csv_history_file, "w", "utf-8", "",
                    lambda fh: self._write_csv_rows(fh, trades),
                )
                self._history_cache_rows = [dict(r) for r in trades]
                self._history_cache_sig = self._history_stat_sig()
                sym = str(trade_dict.get("symbol", "")).strip().upper()
                direction = str(trade_dict.get("direction", "")).strip().upper()
                tf = str(trade_dict.get("timeframe", "")).strip().lower()
                self._open_trade_keys.add((sym, direction, tf))
                for sub_tf in tf.split("+"):
                    clean_sub = sub_tf.strip().lower()
                    if clean_sub:
                        self._open_trade_keys.add((sym, direction, clean_sub))
            except Exception:
                pass

    def _save_trades_to_persistence(self, trades: List[Dict[str, Any]]):
        """Save updated trade list back to CSV and JSON files atomically."""
        clean_list = [{str(k): v for k, v in t.items() if k is not None} for t in trades]
        with self._history_lock:
            try:
                _atomic_write(
                    self.csv_history_file, "w", "utf-8", "",
                    lambda fh: self._write_csv_rows(fh, clean_list),
                )
                _atomic_write(
                    self.json_history_file, "w", "utf-8", None,
                    lambda fh: json.dump(clean_list, fh, indent=2, ensure_ascii=False),
                )
                self._history_cache_rows = [dict(r) for r in clean_list]
                self._history_cache_sig = self._history_stat_sig()
                self._refresh_history_caches(clean_list)
            except Exception:
                pass

    def get_24h_ai_advisor_report(self) -> Dict[str, Any]:
        """
        Analyze the past 24 hours of trade records from CSV with 5-minute recalculation cache.
        Calculates total PnL, average PnL, win rates, and timeframe viability.
        """
        now_ts = time.time()
        # 5-minute cache: return cached analysis if updated within last 300 seconds
        if hasattr(self, "_cached_advisor_report") and hasattr(self, "_cached_advisor_time"):
            if (now_ts - self._cached_advisor_time) < 300:
                return self._cached_advisor_report

        now = datetime.now()
        cutoff_24h = now - timedelta(hours=24)

        tf_stats: Dict[str, Dict[str, Any]] = {
            tf["code"]: {"wins": 0, "losses": 0, "total": 0, "pnl": 0.0}
            for tf in ALL_AVAILABLE_TIMEFRAMES
        }

        trades = self._read_history_rows()

        cutoff_ts = cutoff_24h.timestamp()
        total_24h_trades = 0
        total_pnl = 0.0
        closed_sequence: List[Tuple[float, bool]] = []
        for t in trades:
            raw_time = t.get("exit_time") or t.get("entry_time") or t.get("timestamp")
            t_ts = self._parse_timestamp(raw_time)
            if t_ts and t_ts < cutoff_ts:
                continue
            status = str(t.get("status", "")).upper()
            pnl = float(t.get("pnl_pct", 0.0) or 0.0)
            is_tp = "TP" in status or pnl > 0
            is_sl = "SL" in status or pnl < 0
            if is_tp:
                total_pnl += abs(pnl)
                closed_sequence.append((t_ts or 0.0, False))
            elif is_sl:
                total_pnl -= abs(pnl)
                closed_sequence.append((t_ts or 0.0, True))

            raw_tf = str(t.get("timeframe", "") or "")
            tf_parts = [p.strip() for p in raw_tf.replace(",", "+").split("+") if p.strip() in tf_stats]
            if tf_parts:
                total_24h_trades += 1
            for tf in tf_parts:
                tf_stats[tf]["total"] += 1
                if is_tp:
                    tf_stats[tf]["wins"] += 1
                    tf_stats[tf]["pnl"] += abs(pnl)
                elif is_sl:
                    tf_stats[tf]["losses"] += 1
                    tf_stats[tf]["pnl"] -= abs(pnl)

        closed_sequence.sort(key=lambda item: item[0])
        consecutive_sl_recent = 0
        for _, is_loss in reversed(closed_sequence):
            if is_loss:
                consecutive_sl_recent += 1
            else:
                break

        performing_tfs = []
        underperforming_tfs = []

        for tf_code, stats in tf_stats.items():
            tot = stats["total"]
            if tot > 0:
                win_rate = (stats["wins"] / tot) * 100.0
                stats["win_rate"] = round(win_rate, 1)
                stats["pnl"] = round(stats["pnl"], 1)
                if win_rate >= 70.0 and stats["pnl"] > 0:
                    performing_tfs.append((tf_code, win_rate, stats["pnl"]))
                elif win_rate < 50.0 or stats["pnl"] < 0:
                    underperforming_tfs.append((tf_code, win_rate, stats["pnl"]))
            else:
                stats["win_rate"] = 0.0

        performing_tfs.sort(key=lambda x: (x[1], x[2]), reverse=True)
        recommended_tfs = [t[0] for t in performing_tfs[:4]]
        if not recommended_tfs:
            recommended_tfs = ["15m", "1h", "4h", "1d"]

        worst_tfs = [t[0] for t in underperforming_tfs]

        # Global 24h PnL summary (counted once per trade, not duplicated per TF)
        avg_pnl = round(total_pnl / max(1, total_24h_trades), 2) if total_24h_trades > 0 else 0.0

        if performing_tfs:
            top_names = ", ".join([f"{t[0]} (WR: {t[1]}%)" for t in performing_tfs[:3]])
            advisor_msg = f"تحلیلگر هوشمند (محاسبه دوره‌ای 5 دقیقه‌ای 24 ساعت اخیر): بهترین عملکرد در تایم‌فریم‌های {top_names} ثبت شده است. سود کل: {round(total_pnl, 2)}%"
        elif total_24h_trades > 0:
            advisor_msg = f"تحلیلگر هوشمند: تعداد {total_24h_trades} ترید در 24 ساعت گذشته ثبت شد. برآیند سود/زیان کل: {round(total_pnl, 2)}%"
        else:
            advisor_msg = "سیستم آماده است. به محض اولین ثبت معاملات، بهینه‌سازی خودکار تارگت‌ها بر اساس برآیند سود 24 ساعت گذشته اعمال می‌گردد."

        report = {
            "total_24h_trades": total_24h_trades,
            "total_pnl": round(total_pnl, 2),
            "avg_pnl": avg_pnl,
            "consecutive_sl_recent": consecutive_sl_recent,
            "recommended_timeframes": recommended_tfs,
            "underperforming_timeframes": worst_tfs,
            "advisor_message": advisor_msg,
            "timeframe_breakdown": tf_stats
        }
        self._cached_advisor_report = report
        self._cached_advisor_time = now_ts
        return report

    def get_portfolio_analytics(self, current_prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """Thread-safe wrapper: history read + TP/SL close + persistence is atomic."""
        with self._history_lock:
            return self._get_portfolio_analytics_locked(current_prices)

    def _get_portfolio_analytics_locked(self, current_prices: Optional[Dict[str, float]] = None) -> Dict[str, Any]:
        """
        Comprehensive Portfolio & Performance Analytics:
        - Open signals count
        - Closed signals count (TP hit vs SL hit)
        - Win rate (%) & Loss rate (%)
        - Total PnL (%), Avg PnL (%), Best trade (%), Worst trade (%)
        - Real-time live PnL per open trade line (updated dynamically with market ticks)
        - Historical cumulative PnL progression (chart timeline curve)
        - Distribution breakdown for circular chart
        """
        if current_prices is None:
            current_prices = {}

        trades = self._read_history_rows()

        open_count = 0
        tp_count = 0
        sl_count = 0
        closed_count = 0
        total_pnl = 0.0
        best_trade = 0.0
        worst_trade = 0.0
        pnl_timeline = []
        cumulative_pnl = 0.0
        enriched_trades = []
        csv_dirty = False

        for idx, t in enumerate(trades):
            status = str(t.get("status", "")).upper()
            direction = str(t.get("direction", "BUY")).upper()
            symbol = str(t.get("symbol", ""))
            
            try:
                entry_price = float(t.get("entry_price", 0.0) or 0.0)
            except Exception:
                entry_price = 0.0

            try:
                tp_price = float(t.get("tp_price", 0.0) or 0.0)
            except Exception:
                tp_price = 0.0

            try:
                sl_price = float(t.get("sl_price", 0.0) or 0.0)
            except Exception:
                sl_price = 0.0

            try:
                recorded_pnl = float(t.get("pnl_pct", 0.0) or 0.0)
            except Exception:
                recorded_pnl = 0.0

            # Real-time Live Price & PnL evaluation for OPEN signals (prefer exchange-scoped price)
            ex_trade = str(t.get("source_exchange") or t.get("exchange") or t.get("source_engine", "")).replace("standalone-", "").strip().lower() or "bitunix"
            live_price = current_prices.get(f"{ex_trade}:{symbol}") or current_prices.get(symbol, entry_price)
            if live_price <= 0:
                live_price = entry_price

            # Detect corrupt price mismatch across exchanges (e.g. Robinhood stock $76 vs meme coin $0.00001)
            is_price_corrupt = False
            if entry_price > 0 and live_price > 0:
                ratio = live_price / entry_price
                if ratio > 3.0 or ratio < 0.33:
                    is_price_corrupt = True
                    live_price = entry_price

            live_pnl_pct = recorded_pnl

            if "OPEN" in status:
                # Calculate real-time live PnL based on live tick price
                if entry_price > 0 and live_price > 0:
                    if direction == "BUY":
                        live_pnl_pct = ((live_price - entry_price) / entry_price) * 100.0
                    else:  # SELL / SHORT
                        live_pnl_pct = ((entry_price - live_price) / entry_price) * 100.0
                    live_pnl_pct = round(live_pnl_pct, 2)
                else:
                    live_pnl_pct = 0.0

                # Dynamic Trailing Stop — now driven by the new engine's
                # buffer/leverage settings (ROE buffer % / leverage = price %).
                # Falls back to the legacy 0.13% when keys are absent.
                trailing_active = str(t.get("trailing_active", "")).lower() in ("1", "true", "yes")
                delta_pct = 0.13
                try:
                    _lo = float(self.config.get("trailing_buffer_min_pct", 0) or 0)
                    _hi = float(self.config.get("trailing_buffer_max_pct", 0) or 0)
                    _lev = float(self.config.get("trailing_leverage", 0) or 0)
                    if _lo > 0 and _hi > 0 and _lev > 0:
                        delta_pct = round(((_lo + _hi) / 2.0) / _lev, 4)
                except Exception:
                    delta_pct = 0.13
                if not is_price_corrupt and live_price > 0:
                    if not trailing_active and tp_price > 0:
                        trigger_hit = (
                            (direction == "BUY" and tp_price * (1.0 - delta_pct / 100.0) <= live_price < tp_price)
                            or (direction == "SELL" and tp_price < live_price <= tp_price * (1.0 + delta_pct / 100.0))
                        )
                        if trigger_hit:
                            trailing_active = True
                            t["trailing_active"] = "1"
                            t["initial_tp_price"] = str(tp_price)
                            t["tp_price"] = "0"  # TP OFF on trailing activation
                            tp_price = 0.0
                            t["trailing_peak_price"] = str(live_price)
                            new_sl = live_price * (1.0 - delta_pct / 100.0) if direction == "BUY" else live_price * (1.0 + delta_pct / 100.0)
                            if (direction == "BUY" and (sl_price <= 0 or new_sl > sl_price)) or (direction == "SELL" and (sl_price <= 0 or new_sl < sl_price)):
                                sl_price = new_sl
                                t["sl_price"] = str(round(sl_price, 6))
                            csv_dirty = True
                    elif trailing_active:
                        peak = float(t.get("trailing_peak_price") or live_price)
                        if direction == "BUY" and live_price > peak:
                            t["trailing_peak_price"] = str(live_price)
                            new_sl = live_price * (1.0 - delta_pct / 100.0)
                            if new_sl > sl_price:
                                sl_price = new_sl
                                t["sl_price"] = str(round(sl_price, 6))
                                csv_dirty = True
                        elif direction == "SELL" and live_price < peak:
                            t["trailing_peak_price"] = str(live_price)
                            new_sl = live_price * (1.0 + delta_pct / 100.0)
                            if sl_price <= 0 or new_sl < sl_price:
                                sl_price = new_sl
                                t["sl_price"] = str(round(sl_price, 6))
                                csv_dirty = True

                # Check if TP or SL has been triggered by real-time market price
                hit_tp = False
                hit_sl = False
                if tp_price > 0:
                    if (direction == "BUY" and live_price >= tp_price) or (direction == "SELL" and live_price <= tp_price):
                        hit_tp = True
                if sl_price > 0 and not hit_tp:
                    if (direction == "BUY" and live_price <= sl_price) or (direction == "SELL" and live_price >= sl_price):
                        if trailing_active and live_pnl_pct > 0:
                            hit_tp = True  # Trailing stop locked in profit -> TP_HIT
                        else:
                            hit_sl = True

                planned_tp = float(t.get("tp_pct", 1.0) or 1.0)
                planned_sl = float(t.get("sl_pct", 10.0) or 10.0)

                if hit_tp and not is_price_corrupt:
                    status = "TP_HIT"
                    tp_count += 1
                    closed_count += 1
                    final_gain = min(abs(live_pnl_pct) if live_pnl_pct != 0 else planned_tp, max(planned_tp * 2.0, 5.0))
                    live_pnl_pct = round(final_gain, 2)
                    t["status"] = "TP_HIT"
                    t["pnl_pct"] = str(live_pnl_pct)
                    t["exit_price"] = str(tp_price if (tp_price > 0 and abs(live_price - tp_price) / tp_price > 0.05) else live_price)
                    t["exit_time"] = datetime.now().isoformat()
                    csv_dirty = True
                    total_pnl += live_pnl_pct
                    cumulative_pnl += live_pnl_pct
                    if live_pnl_pct > best_trade:
                        best_trade = live_pnl_pct
                    _trigger_close_screenshot(t)
                elif hit_sl and not is_price_corrupt:
                    status = "SL_HIT"
                    sl_count += 1
                    closed_count += 1
                    final_loss = -min(abs(live_pnl_pct) if live_pnl_pct != 0 else planned_sl, max(planned_sl * 1.5, 20.0))
                    live_pnl_pct = round(final_loss, 2)
                    t["status"] = "SL_HIT"
                    t["pnl_pct"] = str(live_pnl_pct)
                    t["exit_price"] = str(sl_price if (sl_price > 0 and abs(live_price - sl_price) / sl_price > 0.05) else live_price)
                    t["exit_time"] = datetime.now().isoformat()
                    csv_dirty = True
                    total_pnl += live_pnl_pct
                    cumulative_pnl += live_pnl_pct
                    if live_pnl_pct < worst_trade:
                        worst_trade = live_pnl_pct
                    _trigger_close_screenshot(t)
                else:
                    # Still an active OPEN position
                    open_count += 1
                    total_pnl += live_pnl_pct
                    cumulative_pnl += live_pnl_pct

                if live_pnl_pct > best_trade:
                    best_trade = live_pnl_pct
                if live_pnl_pct < worst_trade:
                    worst_trade = live_pnl_pct

            elif "TP" in status or ("CLOSED" in status and recorded_pnl > 0):
                tp_count += 1
                closed_count += 1
                planned_tp = float(t.get("tp_pct", 1.0) or 1.0)
                if recorded_pnl > 50.0:
                    trade_gain = planned_tp
                else:
                    trade_gain = abs(recorded_pnl) if recorded_pnl != 0 else planned_tp
                total_pnl += trade_gain
                cumulative_pnl += trade_gain
                live_pnl_pct = round(trade_gain, 2)
                if live_pnl_pct > best_trade:
                    best_trade = live_pnl_pct
            elif "SL" in status or ("CLOSED" in status and recorded_pnl < 0):
                sl_count += 1
                closed_count += 1
                planned_sl = float(t.get("sl_pct", 10.0) or 10.0)
                if recorded_pnl < -50.0:
                    trade_loss = -planned_sl
                else:
                    trade_loss = -abs(recorded_pnl) if recorded_pnl != 0 else -planned_sl
                total_pnl += trade_loss
                cumulative_pnl += trade_loss
                live_pnl_pct = round(trade_loss, 2)
                if live_pnl_pct < worst_trade:
                    worst_trade = live_pnl_pct
            else:
                closed_count += 1

            # Format enriched trade object for UI
            enriched_item = dict(t)
            enriched_item["live_price"] = live_price
            enriched_item["live_pnl_pct"] = live_pnl_pct
            enriched_item["status"] = status
            enriched_trades.append(enriched_item)

            # Build timeline datapoints for line chart
            if idx % max(1, len(trades) // 30) == 0 or idx == len(trades) - 1:
                pnl_timeline.append({
                    "trade_num": idx + 1,
                    "cum_pnl": round(cumulative_pnl, 2),
                    "symbol": symbol,
                    "status": status
                })

        # Reverse once to retain newest-first ordering with O(N) complexity
        enriched_trades.reverse()

        # Save to persistence if any open trade was closed by TP or SL hit
        if csv_dirty:
            self._save_trades_to_persistence(trades)

        total_closed = tp_count + sl_count
        if total_closed > 0:
            win_rate = round((tp_count / total_closed) * 100.0, 1)
            loss_rate = round((sl_count / total_closed) * 100.0, 1)
        else:
            win_rate = 0.0
            loss_rate = 0.0

        avg_pnl = round(total_pnl / max(1, len(trades)), 2) if trades else 0.0

        open_trades_list = [tr for tr in enriched_trades if tr.get("status") == "OPEN"]
        winner_trades_list = [tr for tr in enriched_trades if "TP" in str(tr.get("status", "")).upper()]
        loser_trades_list = [tr for tr in enriched_trades if "SL" in str(tr.get("status", "")).upper()]

        gross_profit = sum(float(tr.get("live_pnl_pct", 0) or 0) for tr in winner_trades_list)
        gross_loss = abs(sum(float(tr.get("live_pnl_pct", 0) or 0) for tr in loser_trades_list))
        open_pnl_total = round(sum(float(tr.get("live_pnl_pct", 0) or 0) for tr in open_trades_list), 2)
        closed_pnl_total = round(gross_profit - gross_loss, 2)
        profit_factor = round(gross_profit / max(0.01, gross_loss), 2) if gross_loss > 0 else (round(gross_profit, 2) if gross_profit > 0 else 1.0)

        # Optional sidecar reconciliation. The scanner journal remains the
        # authority; failure to observe outcomes never affects analytics.
        try:
            from market_memory import get_market_memory
            get_market_memory(self.data_dir).observe_outcomes(trades)
        except Exception:
            pass

        return {
            "total_signals": len(trades),
            "open_signals": open_count,
            "closed_signals": closed_count,
            "tp_hits": tp_count,
            "sl_hits": sl_count,
            "win_rate_pct": win_rate,
            "loss_rate_pct": loss_rate,
            "total_pnl_pct": round(total_pnl, 2),
            "cumulative_pnl_pct": closed_pnl_total,
            "closed_pnl_pct": closed_pnl_total,
            "open_pnl_pct": open_pnl_total,
            "avg_pnl_pct": avg_pnl,
            "profit_factor": profit_factor,
            "best_trade_pct": round(best_trade, 2),
            "worst_trade_pct": round(worst_trade, 2),
            "pnl_timeline": pnl_timeline,
            "trades": enriched_trades,
            "open_trades": open_trades_list,
            "winner_trades": winner_trades_list,
            "loser_trades": loser_trades_list
        }

    def reset_portfolio_history(self) -> bool:
        """Clear all historical trades and signals to reset charts and stats."""
        with self._history_lock:
            try:
                if os.path.exists(self.csv_history_file):
                    _atomic_write(
                        self.csv_history_file, "w", "utf-8", "",
                        lambda fh: self._write_csv_rows(fh, []),
                    )
                if os.path.exists(self.json_history_file):
                    _atomic_write(
                        self.json_history_file, "w", "utf-8", None,
                        lambda fh: json.dump([], fh),
                    )
                # The journal is read by the backend as a data source. Leaving
                # it intact makes every old signal reappear after a reset.
                if os.path.exists(self.signals_journal_file):
                    _atomic_write(
                        self.signals_journal_file, "w", "utf-8", None,
                        lambda fh: None,
                    )
                self.triggered_alerts.clear()
                self.alert_counter = 0
                self.last_global_alert_time = 0.0
                self.symbol_alert_cooldown.clear()
                self._open_trade_keys.clear()
                self._recent_close_times.clear()
                self._history_cache_rows = []
                self._history_cache_sig = self._history_stat_sig()
                if hasattr(self, "_cached_advisor_report"):
                    delattr(self, "_cached_advisor_report")
                return True
            except Exception:
                return False

    # =========================================================================
    # DUAL-LAYER TIMEFRAME ARCHITECTURE:
    # Layer 1: Calculation Table (Behind The Scenes - Always Full Spectrum)
    # Layer 2: Output Delivery Filter (Governed by User Settings & Strictness)
    # =========================================================================

    def get_calculation_timeframes(self) -> List[str]:
        """
        Layer 1: The full spectrum that MUST be on the calculation table behind the scenes!
        Always includes micro TFs (1m, 3m, 5m), intermediate (15m, 30m, 1h, 4h), and macro (1d).
        """
        core_spectrum = ["1m", "3m", "5m", "15m", "30m", "1h", "4h", "1d"]
        user_selected = self.config.get("selected_timeframes", ["1m", "5m", "15m", "1h", "4h", "1d"])
        combined = list(core_spectrum)
        for tf in user_selected:
            if tf not in combined:
                combined.append(tf)
        return combined

    def get_delivery_timeframes(self) -> List[str]:
        """
        Layer 2: Delivery Timeframes strictly & smoothly determined by Master Strictness (0 to 100):
        As strictness increases, lower noisier timeframes are smoothly phased out without sharp cliffs.
        """
        strictness = max(0, min(100, int(self.config.get("strictness_percent", 50))))

        if strictness >= 90:
            return ["1h", "2h", "4h", "6h", "8h", "12h", "1d"]
        elif strictness >= 75:
            return ["30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"]
        elif strictness >= 55:
            return ["15m", "30m", "1h", "2h", "4h", "1d"]
        elif strictness >= 35:
            return ["5m", "15m", "30m", "1h", "2h", "4h", "1d"]
        elif strictness >= 15:
            return ["3m", "5m", "15m", "30m", "1h", "2h", "4h", "1d"]
        else:
            return ["1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "8h", "12h", "1d"]

    def get_effective_timeframes(self) -> List[str]:
        """Alias for backward compatibility."""
        return self.get_delivery_timeframes()

    def _global_pacing_allows(self, now_ts: float) -> bool:
        """Return True unless optional global spacing is explicitly enabled."""
        if not bool(self.config.get("global_pacing_enabled", False)):
            return True
        gap = float(self.config.get("global_pacing_seconds", 10800.0) or 0.0)
        if gap <= 0:
            return True
        return (now_ts - float(getattr(self, "last_global_alert_time", 0.0) or 0.0)) >= gap

    def get_gate_stats(self) -> Dict[str, Any]:
        """Counters + closest rejected candidate + AI stats (observability)."""
        return {
            "counters": dict(self.gate_stats),
            "closest": dict(self.gate_closest),
            "btc_macro": dict(self._btc_macro_state),
            "ai": dict(self.ai_vetter.stats),
        }

    def update_market_regime(
        self,
        btc_price: float = 0.0,
        btc_chg_24h: float = 0.0,
        btc_trend: Optional[str] = None,
        btc_score: float = 0.0,
    ) -> None:
        """Update cached BTC macro snapshot used to guard correlated altcoin entries."""
        trend = (btc_trend or "NEUTRAL").upper()
        if trend == "NEUTRAL":
            shock_pct = float(self.config.get("btc_macro_shock_pct", 3.5) or 3.5)
            if btc_chg_24h <= -shock_pct:
                trend = "SELL"
            elif btc_chg_24h >= shock_pct:
                trend = "BUY"
        self._btc_macro_state = {
            "price": float(btc_price or 0.0),
            "chg_24h": float(btc_chg_24h or 0.0),
            "trend": trend,
            "score": float(btc_score or 0.0),
            "updated_at": time.time(),
        }

    def _is_grade_allowed(self, main_grade: str) -> bool:
        """Enforce UI/config grade_* boolean toggles uniformly."""
        upper = str(main_grade or "").upper()
        grade_flag_map = (
            ("DIAMOND", "grade_diamond"),
            ("EXCELLENT", "grade_excellent"),
            ("BALANCED", "grade_balanced"),
            ("SUSPICIOUS", "grade_suspicious"),
        )
        for token, cfg_key in grade_flag_map:
            if token in upper:
                return bool(self.config.get(cfg_key, True))
        return True

    @staticmethod
    def _compute_microstructure_metrics(
        candles: Optional[List[Candle]],
        current_price: float,
        direction: str,
    ) -> Dict[str, Any]:
        """Compute deterministic ATR%, volume ratio, and asymmetric opposing wick exhaustion."""
        if not candles or len(candles) < 15 or current_price <= 0:
            return {"atr_pct": 0.0, "vol_ratio": 1.0, "wick_trap": False}

        import numpy as np
        highs = np.array([float(c.high) for c in candles], dtype=float)
        lows = np.array([float(c.low) for c in candles], dtype=float)
        closes = np.array([float(c.close) for c in candles], dtype=float)
        atr_arr = calculate_atr(highs, lows, closes, period=14)
        atr_val = float(atr_arr[-1]) if len(atr_arr) and not math.isnan(float(atr_arr[-1])) else 0.0
        atr_pct = round((atr_val / max(current_price, 1e-9)) * 100.0, 3)

        vols = [float(c.base_volume or 0.0) for c in candles[-20:]]
        vol_ratio = 1.0
        if len(vols) >= 6:
            prev_vols = sorted(vols[:-1])
            median_vol = prev_vols[len(prev_vols) // 2]
            vol_spread = max(prev_vols) - min(prev_vols)
            if median_vol > 0 and vol_spread > 1e-9:
                vol_ratio = round(vols[-1] / median_vol, 3)

        last = candles[-1]
        body = abs(float(last.close) - float(last.open))
        upper_wick = max(0.0, float(last.high) - max(float(last.open), float(last.close)))
        lower_wick = max(0.0, min(float(last.open), float(last.close)) - float(last.low))
        wick_trap = False
        # Require strong asymmetry (>2x opposite wick) so symmetric neutral candles pass
        if body > 1e-9:
            if direction == "BUY" and upper_wick > (2.8 * body) and upper_wick > (2.0 * max(lower_wick, 1e-9)):
                wick_trap = True
            elif direction == "SELL" and lower_wick > (2.8 * body) and lower_wick > (2.0 * max(upper_wick, 1e-9)):
                wick_trap = True

        return {"atr_pct": atr_pct, "vol_ratio": vol_ratio, "wick_trap": wick_trap}

    @staticmethod
    def _estimate_expected_value_pct(
        main_grade: str,
        composite_score: float,
        tp_pct: float,
        sl_pct: float,
        tf_win_rate: Optional[float] = None,
    ) -> float:
        """Compute deterministic Expected Value (pct) accounting for round-trip fees."""
        grade_upper = str(main_grade or "").upper()
        if "DIAMOND" in grade_upper:
            base_prob = 0.78
        elif "EXCELLENT" in grade_upper:
            base_prob = 0.68
        elif "BALANCED" in grade_upper:
            base_prob = 0.52
        else:
            base_prob = 0.42

        score_adj = max(-0.08, min(0.08, (float(composite_score) - 70.0) / 375.0))
        p_win = max(0.25, min(0.90, base_prob + score_adj))
        if tf_win_rate is not None and 0.0 < tf_win_rate <= 100.0:
            p_win = (p_win * 0.75) + ((tf_win_rate / 100.0) * 0.25)

        fee_pct = 0.10
        net_tp = max(0.05, float(tp_pct) - fee_pct)
        net_sl = max(0.10, float(sl_pct) + fee_pct)
        return round((p_win * net_tp) - ((1.0 - p_win) * net_sl), 3)

    def _check_portfolio_and_circuit_breaker(self, dominant_dir: str, now_ts: float) -> Optional[str]:
        """Enforce global concurrent position caps and 24h drawdown circuit breaker."""
        max_total = int(self.config.get("max_concurrent_open_positions", 0) or 0)
        if max_total > 0 and len(self._open_trade_keys) >= max_total:
            return "portfolio_risk"

        max_same_dir = int(self.config.get("max_same_direction_open", 0) or 0)
        if max_same_dir > 0:
            dir_open = sum(
                1 for k in self._open_trade_keys
                if isinstance(k, tuple) and len(k) >= 2 and k[1] == dominant_dir
            )
            if dir_open >= max_same_dir:
                return "portfolio_risk"

        if bool(self.config.get("enable_drawdown_circuit_breaker", True)):
            if self._circuit_breaker_until and now_ts < self._circuit_breaker_until:
                return "circuit_breaker"
            advisor = self.get_24h_ai_advisor_report()
            total_24h = float(advisor.get("total_pnl", 0.0) or 0.0)
            consec_sl = int(advisor.get("consecutive_sl_recent", 0) or 0)
            max_dd = float(self.config.get("max_24h_drawdown_pct", -15.0) or -15.0)
            max_sl = int(self.config.get("max_consecutive_sl", 6) or 6)
            if total_24h <= max_dd or (max_sl > 0 and consec_sl >= max_sl):
                cooldown_s = float(self.config.get("circuit_breaker_cooldown_seconds", 1800.0) or 1800.0)
                self._circuit_breaker_until = now_ts + cooldown_s
                return "circuit_breaker"

        return None

    def record_alert(self, alert: SmartSignalAlert) -> None:
        """Thread-safely records an alert, caps in-memory buffer, and updates cooldown."""
        with self._history_lock:
            self.triggered_alerts.append(alert)
            # Memory leak prevention: cap in-memory alerts ring buffer to latest 1000 items
            if len(self.triggered_alerts) > 1000:
                self.triggered_alerts = self.triggered_alerts[-1000:]

            self.symbol_alert_cooldown[alert.symbol] = alert.timestamp
            # Prune cooldown entries older than 24 hours if dictionary grows large
            if len(self.symbol_alert_cooldown) > 500:
                cutoff_ts = alert.timestamp - 86400.0
                self.symbol_alert_cooldown = {
                    s: ts for s, ts in list(self.symbol_alert_cooldown.items()) if ts >= cutoff_ts
                }
            self.last_global_alert_time = alert.timestamp

    def evaluate_symbol(
        self,
        symbol: str,
        current_price: float,
        pct_change_24h: float,
        tf_candles: Dict[str, List[Candle]],
        current_cycle: int = 1,
        source_engine: str = "unknown",
    ) -> Optional[SmartSignalAlert]:
        """
        Institutional Multi-Timeframe Evaluation Engine:
        Continuously and smoothly governed by Master Strictness (0 to 100).
        Every 1% step on the slider increases mathematical rigor and spacing:
        - 0%: Maximum scalping signals, lowest score requirement, zero global spacing.
        - 100%: Ultra-institutional golden signals. No global daily cap: every
          candidate that passes the strict gate is emitted.
        """
        if current_price <= 0 or not tf_candles:
            return None

        strictness = max(0, min(100, int(self.config.get("strictness_percent", 50))))
        now_ts = time.time()
        self.gate_stats["evaluated"] += 1

        # 1. Continuous per-coin cooldown (0 at strictness=0 so every cycle announcement enters):
        coin_cooldown = 0 if strictness == 0 else int(120 + 7080 * ((strictness / 100.0) ** 1.5))
        if coin_cooldown > 0:
            last_alert_time = self.symbol_alert_cooldown.get(symbol, 0.0)
            if (now_ts - last_alert_time) < coin_cooldown:
                self.gate_stats["cooldown"] += 1
                return None

        # 2. Optional global pacing. Disabled by default so the strict gate is
        #    the only filter: every qualifying signal is emitted, with no
        #    artificial 4-10/day cap.
        if not self._global_pacing_allows(now_ts):
            self.gate_stats["global_pacing"] += 1
            return None

        delivery_tfs = set(self.get_delivery_timeframes())

        # =====================================================================
        # STEP 1: EVALUATE EVERY TIMEFRAME ON THE CALCULATION SPECTRUM
        # =====================================================================
        tf_evaluations: Dict[str, Dict[str, Any]] = {}

        for tf, candles in tf_candles.items():
            if not candles or len(candles) < 25:
                continue

            sig = self.strategy.analyze(symbol=symbol, timeframe=tf, candles=candles)
            scalp_sig = self.scalp_strategy.analyze(symbol=symbol, timeframe=tf, candles=candles)
            if sig:
                ind = sig.indicators or {}
                ub_slope = abs(ind.get("ub_slope_pct", 0.0))
                lb_slope = abs(ind.get("lb_slope_pct", 0.0))
                curl_slope = max(ub_slope, lb_slope)
                opposing_flat = min(ub_slope, lb_slope)

                # Continuous mathematical quality calculation:
                # Strong curl is rewarded, expanding opposing band is penalized
                slope_points = min(60.0, (curl_slope / 0.12) * 60.0)
                flat_points = max(0.0, (1.0 - (opposing_flat / 0.05)) * 40.0)
                tf_score = round(min(100.0, max(20.0, slope_points + flat_points)), 1)
                reason_str = sig.reason

                # Co-alignment with TradingView Scalping vs Swing indicator
                if scalp_sig:
                    if scalp_sig.direction == sig.direction:
                        tf_score = round(min(100.0, tf_score + 8.0), 1)
                        reason_str = f"{reason_str} | Co-Aligned Scalp/Swing"
                    else:
                        tf_score = round(max(20.0, tf_score - 12.0), 1)

                if tf_score >= 88.0:
                    grade = "💎 DIAMOND (100%)"
                elif tf_score >= 72.0:
                    grade = "⭐ EXCELLENT (80%)"
                elif tf_score >= 55.0:
                    grade = "🔷 BALANCED (60%)"
                else:
                    grade = "⚠️ SUSPICIOUS (<60%)"

                tf_evaluations[tf] = {
                    "direction": sig.direction.value,
                    "grade": grade,
                    "score": tf_score,
                    "reason": reason_str,
                    "ub_slope": ub_slope,
                    "lb_slope": lb_slope,
                    "curl_slope": curl_slope,
                    "opposing_flat": opposing_flat
                }
            elif scalp_sig and scalp_sig.confidence >= 0.80:
                tf_score = 74.0
                tf_evaluations[tf] = {
                    "direction": scalp_sig.direction.value,
                    "grade": "⭐ EXCELLENT (80%)",
                    "score": tf_score,
                    "reason": scalp_sig.reason,
                    "ub_slope": 0.0,
                    "lb_slope": 0.0,
                    "curl_slope": 0.0,
                    "opposing_flat": 0.0
                }
            else:
                tf_evaluations[tf] = {
                    "direction": "NEUTRAL",
                    "grade": "⚪ CONSOLIDATION",
                    "score": 50.0,
                    "reason": "No strong Bollinger expansion",
                    "ub_slope": 0.0,
                    "lb_slope": 0.0,
                    "curl_slope": 0.0,
                    "opposing_flat": 0.0
                }

        if not tf_evaluations:
            return None

        # =====================================================================
        # STEP 2: MULTI-TIMEFRAME CONFLUENCE & PURITY AUDIT
        # =====================================================================
        buy_tfs = [tf for tf, res in tf_evaluations.items() if res["direction"] == "BUY"]
        sell_tfs = [tf for tf, res in tf_evaluations.items() if res["direction"] == "SELL"]

        if not buy_tfs and not sell_tfs:
            self.gate_stats["no_direction"] += 1
            return None

        dominant_dir = "BUY" if len(buy_tfs) >= len(sell_tfs) else "SELL"
        opposing_dir = "SELL" if dominant_dir == "BUY" else "BUY"

        # Anti-stacking per-symbol guard: disabled when max_open_trades_per_symbol <= 0
        max_per_symbol_raw = self.config.get("max_open_trades_per_symbol", 0)
        max_per_symbol = int(max_per_symbol_raw) if max_per_symbol_raw is not None else 0
        if max_per_symbol > 0:
            sym_open_count = sum(1 for k in self._open_trade_keys if isinstance(k, tuple) and len(k) >= 1 and k[0] == symbol)
            if sym_open_count >= max_per_symbol:
                self.gate_stats["anti_stacking"] += 1
                return None

        # Long post-close cooldown guard
        post_close_cooldown = float(self.config.get("post_close_cooldown_seconds", 0.0) or 0.0)
        if post_close_cooldown > 1800.0:
            closed_at = self._recent_close_times.get(
                self._trade_key(symbol, dominant_dir), 0.0
            )
            if closed_at and (now_ts - closed_at) < post_close_cooldown:
                self.gate_stats["post_close_cooldown"] += 1
                return None

        total_eval_count = len(tf_evaluations)
        agree_count = len(buy_tfs) if dominant_dir == "BUY" else len(sell_tfs)
        confluence_ratio = round((agree_count / max(1, total_eval_count)) * 100.0, 1)

        # Structure purity index
        suspicious_count = sum(1 for res in tf_evaluations.values() if res["grade"] == "⚠️ SUSPICIOUS (<60%)")
        purity_index = round(((total_eval_count - suspicious_count) / max(1, total_eval_count)) * 100.0, 1)

        # Micro-trap severity (1m and 3m order-flow contrary check)
        micro_1m = tf_evaluations.get("1m")
        micro_3m = tf_evaluations.get("3m")
        micro_counter_trap = False
        micro_trap_severity = 0.0
        if micro_1m and micro_1m["direction"] == opposing_dir and micro_1m["score"] >= 55.0:
            micro_trap_severity += micro_1m["score"] * 0.5
            micro_counter_trap = True
        if micro_3m and micro_3m["direction"] == opposing_dir and micro_3m["score"] >= 55.0:
            micro_trap_severity += micro_3m["score"] * 0.5
            micro_counter_trap = True

        # Check authorized delivery candidates (supporting minimum 0% to 100% confidence)
        min_cand_score = 0.0 if strictness == 0 else 45.0
        delivery_candidates: List[Dict[str, Any]] = []
        for tf, res in tf_evaluations.items():
            if tf in delivery_tfs and res["direction"] == dominant_dir and res["score"] >= min_cand_score:
                item_copy = dict(res)
                item_copy["timeframe"] = tf
                delivery_candidates.append(item_copy)

        if not delivery_candidates:
            self.gate_stats["no_delivery_candidates"] += 1
            return None

        # Best candidate in delivery timeframes
        best_candidate = max(delivery_candidates, key=lambda c: c["score"])
        best_tf_score = best_candidate["score"]

        # =====================================================================
        # STEP 3: CONTINUOUS MATHEMATICAL QUALITY COMPOSITE SCORE (0 to 100)
        # =====================================================================
        composite_score = round(
            (best_tf_score * 0.45) + (confluence_ratio * 0.35) + (purity_index * 0.20) - (micro_trap_severity * 0.25),
            1
        )

        # Required score scaling linearly with EVERY 1% of the strictness dial:
        # At 0%: 0.0 (all signals 0% to 100% confidence admitted) | At >0%: 42.0 + (strictness * 0.53)
        required_score = 0.0 if strictness == 0 else round(42.0 + (strictness * 0.53), 2)
        if composite_score > float(self.gate_closest.get("composite", 0.0)):
            self.gate_closest = {
                "symbol": symbol,
                "cycle": current_cycle,
                "composite": composite_score,
                "required_score": required_score,
                "confluence_pct": confluence_ratio,
                "purity_pct": purity_index,
                "best_tf_score": best_tf_score,
                "best_delivery_tf": best_candidate.get("timeframe"),
                "delivery_tfs": sorted(delivery_tfs),
            }
        if composite_score < required_score:
            self.gate_stats["score"] += 1
            return None

        # Required purity scaling smoothly:
        # At 0%: 0.0 | At >0%: 25.0 + (strictness * 0.50)
        required_purity = 0.0 if strictness == 0 else (25.0 + (strictness * 0.50))
        if purity_index < required_purity:
            self.gate_stats["purity"] += 1
            return None

        # Progressive Macro Trend Validation (Smooth phased requirements without 90% cliff):
        tf_1h = tf_evaluations.get("1h")
        tf_4h = tf_evaluations.get("4h")
        tf_1d = tf_evaluations.get("1d")

        if strictness >= 65 and tf_1h and tf_1h["direction"] == opposing_dir and tf_1h["score"] >= 65.0:
            self.gate_stats["macro_1h"] += 1
            return None
        if strictness >= 80 and tf_4h and tf_4h["direction"] == opposing_dir and tf_4h["score"] >= 65.0:
            self.gate_stats["macro_4h"] += 1
            return None
        if strictness >= 92 and tf_1d and tf_1d["direction"] == opposing_dir:
            self.gate_stats["macro_1d"] += 1
            return None

        # Portfolio-wide risk cap & 24h drawdown circuit breaker
        risk_block = self._check_portfolio_and_circuit_breaker(dominant_dir, now_ts)
        if risk_block:
            self.gate_stats[risk_block] += 1
            return None

        # BTC macro shock guard: block counter-trend altcoin chasing unless top-decile DIAMOND
        if bool(self.config.get("enable_btc_macro_filter", True)) and not symbol.upper().startswith("BTC"):
            btc_age = now_ts - float(self._btc_macro_state.get("updated_at", 0.0) or 0.0)
            btc_trend = str(self._btc_macro_state.get("trend", "NEUTRAL")).upper()
            btc_chg = float(self._btc_macro_state.get("chg_24h", 0.0) or 0.0)
            shock_pct = float(self.config.get("btc_macro_shock_pct", 3.5) or 3.5)
            btc_score = float(self._btc_macro_state.get("score", 0.0) or 0.0)
            if (
                btc_age <= 3600.0
                and btc_trend == opposing_dir
                and (abs(btc_chg) >= shock_pct or btc_score >= 72.0)
                and composite_score < 92.0
            ):
                self.gate_stats["btc_macro"] += 1
                return None

        # Matched confirmed delivery timeframes (combining from 2 TFs up to all matching TFs)
        min_match_score = 0.0 if strictness == 0 else max(45.0, required_score - 15.0)
        matched_delivery_tfs = [
            c["timeframe"] for c in delivery_candidates
            if c["score"] >= min_match_score
        ]
        if not matched_delivery_tfs:
            matched_delivery_tfs = [best_candidate["timeframe"]]
        matched_delivery_grades = {res["grade"] for tf, res in tf_evaluations.items() if tf in matched_delivery_tfs}

        matched_tf_lower = [t.strip().lower() for t in matched_delivery_tfs]
        joined_tf_lower = "+".join(matched_delivery_tfs).lower()

        # Anti-stacking condition removed per user instruction:
        # Every occurrence/announcement of a market symbol in any cycle enters as a separate distinct trade.

        # =====================================================================
        # STEP 4: INTELLIGENT AUTO / MANUAL TP & SL ENGINE (Capped at 10.0% Max)
        # =====================================================================
        tf_weights = {
            "1m": 1, "3m": 2, "5m": 3, "15m": 4, "30m": 5,
            "1h": 6, "2h": 7, "4h": 8, "6h": 9, "8h": 10, "12h": 12, "1d": 15
        }
        primary_tf = max(matched_delivery_tfs, key=lambda t: tf_weights.get(t, 1), default="15m")
        advisor = self.get_24h_ai_advisor_report()
        advisor_pnl = float(advisor.get("total_pnl", 0.0) or 0.0)
        auto_targets_enabled = bool(self.config.get("auto_targets", True))

        if auto_targets_enabled:
            if primary_tf in ["1m", "3m"]:
                calc_tp = 0.5 + (0.2 * (strictness / 100.0))
                calc_sl = 1.0 + (0.5 * (strictness / 100.0))
            elif primary_tf in ["5m", "15m"]:
                calc_tp = 1.2 + (0.8 * (strictness / 100.0))
                calc_sl = 1.5 + (0.5 * (strictness / 100.0))
            elif primary_tf in ["30m", "1h", "2h"]:
                calc_tp = 2.0 + (1.5 * (strictness / 100.0))
                calc_sl = 2.0 + (1.0 * (strictness / 100.0))
            elif primary_tf in ["4h", "6h", "8h", "12h"]:
                calc_tp = 4.0 + (2.0 * (strictness / 100.0))
                calc_sl = 3.5 + (2.0 * (strictness / 100.0))
            else:  # 1d high timeframe
                calc_tp = 5.0 + (2.5 * (strictness / 100.0))
                calc_sl = 6.0 + (4.0 * (strictness / 100.0))

            if advisor_pnl > 10.0:
                calc_tp = min(10.0, calc_tp * 1.1)
            elif advisor_pnl < -5.0:
                calc_sl = max(0.5, calc_sl * 0.85)

            tp_pct = round(min(10.0, max(0.4, calc_tp)), 2)
            sl_pct = round(min(10.0, max(0.5, calc_sl)), 2)
        else:
            tp_pct = round(min(10.0, max(0.2, float(self.config.get("tp_pct", 1.5)))), 2)
            sl_pct = round(min(10.0, max(0.2, float(self.config.get("sl_pct", 1.5)))), 2)

        # Launch phase SL multiplier: applied to the final sl_pct of EITHER
        # mode before prices are derived (TP is never touched).
        sl_mult = float(self.config.get("sl_multiplier", 1.0) or 1.0)
        if sl_mult != 1.0:
            sl_pct = round(min(10.0, max(0.1, sl_pct * sl_mult)), 2)

        # Overall grade label
        if "💎 DIAMOND (100%)" in matched_delivery_grades and len(matched_delivery_tfs) >= 2:
            main_grade = "💎 BEST DIAMOND (100%)"
            avg_score = 100.0
        elif "💎 DIAMOND (100%)" in matched_delivery_grades:
            main_grade = "💎 DIAMOND (100%)"
            avg_score = 95.0
        elif "⭐ EXCELLENT (80%)" in matched_delivery_grades:
            main_grade = "⭐ EXCELLENT (80%)"
            avg_score = 85.0
        elif "🔷 BALANCED (60%)" in matched_delivery_grades:
            main_grade = "🔷 BALANCED (60%)"
            avg_score = 65.0
        else:
            main_grade = "⚠️ SUSPICIOUS (<60%)"
            avg_score = 45.0

        # Launch phase gate + UI grade checkbox enforcement (BEFORE side effects)
        def _grade_level(grade_str: str) -> int:
            clean = str(grade_str or "").strip().upper()
            if not clean:
                return 0
            if "DIAMOND" in clean:
                return 4
            if "EXCELLENT" in clean:
                return 3
            if "BALANCED" in clean:
                return 2
            if "SUSPICIOUS" in clean:
                return 1
            return 0

        req_grade = str(self.config.get("required_grade_contains", "") or "").strip()
        req_level = _grade_level(req_grade)
        main_level = _grade_level(main_grade)
        if req_level > 0 and main_level < req_level:
            self.gate_stats["grade"] += 1
            return None

        if not self._is_grade_allowed(main_grade):
            self.gate_stats["grade_toggle"] += 1
            return None

        # =====================================================================
        # STEP 5: MICROSTRUCTURE, EXPECTED VALUE (EV) & AI SYSTEM-1 VETTING
        # =====================================================================
        micro = self._compute_microstructure_metrics(
            tf_candles.get(primary_tf) or tf_candles.get(best_candidate.get("timeframe", "")),
            current_price,
            dominant_dir,
        )
        if bool(self.config.get("enable_microstructure_gate", True)):
            if micro["wick_trap"] or micro["vol_ratio"] < 0.2:
                self.gate_stats["microstructure"] += 1
                return None

        tf_hist = advisor.get("timeframe_breakdown", {}).get(primary_tf, {})
        tf_win_rate = float(tf_hist.get("win_rate", 0.0) or 0.0) if int(tf_hist.get("total", 0) or 0) >= 8 else None
        ev_pct = self._estimate_expected_value_pct(main_grade, composite_score, tp_pct, sl_pct, tf_win_rate)
        min_ev = float(self.config.get("min_expected_value_pct", 0.0) or 0.0)
        if bool(self.config.get("enable_ev_gate", True)) and ev_pct < min_ev:
            self.gate_stats["ev_gate"] += 1
            return None

        ai_note = ""
        if bool(self.config.get("enable_ai_vetting", False)):
            open_buy = sum(1 for k in self._open_trade_keys if isinstance(k, tuple) and len(k) >= 2 and k[1] == "BUY")
            open_sell = sum(1 for k in self._open_trade_keys if isinstance(k, tuple) and len(k) >= 2 and k[1] == "SELL")
            ai_state = {
                "symbol": symbol,
                "direction": dominant_dir,
                "primary_tf": primary_tf,
                "matched_tfs": matched_delivery_tfs,
                "grade": main_grade,
                "composite_score": composite_score,
                "purity_index": purity_index,
                "ev_pct": ev_pct,
                "tp_pct": tp_pct,
                "sl_pct": sl_pct,
                "risk_reward": round(tp_pct / max(sl_pct, 0.1), 2),
                "atr_pct": micro["atr_pct"],
                "vol_ratio": micro["vol_ratio"],
                "pct_change_24h": round(float(pct_change_24h or 0.0), 2),
                "btc_macro_trend": self._btc_macro_state.get("trend", "NEUTRAL"),
                "btc_chg_24h": round(float(self._btc_macro_state.get("chg_24h", 0.0) or 0.0), 2),
                "portfolio_24h_pnl": advisor_pnl,
                "open_buy_count": open_buy,
                "open_sell_count": open_sell,
            }
            ai_verdict = self.ai_vetter.vet_signal(ai_state, self.config)
            if not ai_verdict.get("approve", True):
                self.gate_stats["ai_veto"] += 1
                return None
            tp_scale = float(ai_verdict.get("tp_scale", 1.0) or 1.0)
            if tp_scale != 1.0:
                tp_pct = round(max(0.4, min(10.0, tp_pct * tp_scale)), 2)
            if ai_verdict.get("is_live_ai"):
                ai_note = f" | AI={ai_verdict.get('model')} ({ai_verdict.get('decision')})"

        def _px(x: float) -> float:
            a = abs(x)
            if a >= 1e-4:
                return round(x, 6)
            return round(x, max(6, 4 - int(math.floor(math.log10(a)))))

        if dominant_dir == "BUY":
            tp_price = _px(current_price * (1.0 + (tp_pct / 100.0)))
            sl_price = _px(current_price * (1.0 - (sl_pct / 100.0)))
        else:
            tp_price = _px(current_price * (1.0 - (tp_pct / 100.0)))
            sl_price = _px(current_price * (1.0 + (sl_pct / 100.0)))

        # Background vetting summary note
        micro_tag = "1m/3m Safe & Aligned" if not micro_counter_trap else "Micro Neutral"
        bg_summary = (
            f"Full Spectrum Vetted: {micro_tag} | Purity: {purity_index}% | "
            f"EV: {ev_pct:+.2f}% | ATR: {micro['atr_pct']:.2f}%{ai_note}"
        )

        reason_str = (
            f"Direction: {dominant_dir} | "
            f"Delivered on {len(matched_delivery_tfs)} TFs: [{', '.join(matched_delivery_tfs)}] | "
            f"Grades: [{', '.join(sorted(matched_delivery_grades))}] | "
            f"{bg_summary}"
        )

        self.gate_stats["emitted"] += 1
        self.alert_counter += 1
        alert = SmartSignalAlert(
            id=self.alert_counter,
            symbol=symbol,
            direction=dominant_dir,
            entry_price=current_price,
            tp_price=tp_price,
            tp_pct=tp_pct,
            sl_price=sl_price,
            sl_pct=sl_pct,
            grade=main_grade,
            matched_grades=list(matched_delivery_grades),
            matched_timeframes=matched_delivery_tfs,
            confidence_score=avg_score,
            cycle=current_cycle,
            strictness_level=strictness,
            background_summary=bg_summary,
            timestamp=time.time(),
            reason=reason_str
        )

        self.record_alert(alert)

        # Log into 24h CSV history
        self.append_trade_to_csv({
            "id": alert.id,
            "symbol": alert.symbol,
            "direction": alert.direction,
            "timeframe": "+".join(matched_delivery_tfs),
            "entry_price": alert.entry_price,
            "tp_price": alert.tp_price,
            "sl_price": alert.sl_price,
            "tp_pct": alert.tp_pct,
            "sl_pct": alert.sl_pct,
            "grade": alert.grade,
            "status": "OPEN",
            "pnl_pct": 0.0,
            "entry_time": datetime.now().isoformat(),
            "reason": alert.reason,
            "source_engine": source_engine,
        })

        return alert

    def record_matrix_evaluation(
        self,
        symbol: str,
        price: float,
        chg_24h: float,
        alert: Optional[SmartSignalAlert],
        tf_candles: Dict[str, List[Candle]]
    ) -> Dict[str, Any]:
        """Create a live evaluation record for Tab 2 Workshop Matrix."""
        status_dir = alert.direction if alert else "SCANNING"
        grade_str = alert.grade if alert else "Evaluating..."
        tfs_str = ", ".join(alert.matched_timeframes) if alert else ""  # scanning: no fake TF list
        
        matrix_item = {
            "symbol": symbol,
            "price": price,
            "chg_24h": chg_24h,
            "direction": status_dir,
            "grade": grade_str,
            "timeframes": tfs_str,
            "note": alert.background_summary if alert else "Background Full Spectrum Active"
        }
        self.recent_matrix_evaluations.insert(0, matrix_item)
        if len(self.recent_matrix_evaluations) > 40:
            self.recent_matrix_evaluations.pop()
        return matrix_item
