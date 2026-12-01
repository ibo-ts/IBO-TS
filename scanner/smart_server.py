"""
Smart Desktop Backend Server for Bitunix Pro Scanner
=====================================================
Built with Flask, Multithreaded Scanning Engine, and REST API.
Integrates with engine.smart_analyzer (using untouched bollinger_tip_strategy.py).
"""

import os
import sys
import time
import json
import atexit
import logging
import datetime
import threading
import secrets
from functools import wraps
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from typing import List, Dict, Optional, Any
from flask import Flask, render_template, jsonify, request, Response, make_response

logger = logging.getLogger(__name__)

current_dir = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, current_dir)

# Load scanner/.env before any engine/config import reads environment variables.
# Real environment variables always win (override=False), so systemd/docker
# deployments keep full control.
try:
    from dotenv import load_dotenv
    _env_path = os.path.join(current_dir, ".env")
    if os.path.isfile(_env_path):
        load_dotenv(dotenv_path=_env_path, override=False)
except Exception:
    pass

try:
    import winsound
    HAS_SOUND = True
except ImportError:
    HAS_SOUND = False

try:
    from scanner.api.bitunix_client import BitunixClient
except ImportError:
    from api.bitunix_client import BitunixClient
from models import Candle, Ticker, SignalDirection
from engine.smart_analyzer import (
    SmartAnalyzerEngine,
    SmartSignalAlert,
    ALL_AVAILABLE_TIMEFRAMES,
    DEFAULT_SMART_CONFIG
)
from engine.api_key_manager import api_auth_manager
from engine.continuous_scanner import ContinuousScannerWheel

# Signals journal — appended here so the FastAPI backend can read it
# (backend reads detected_signals.json from the shared scanner directory/volume)
_scanner_root = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.dirname(_scanner_root) if os.path.basename(_scanner_root) == "scanner" else _scanner_root
_default_scanner_data = os.path.join(_repo_root, "scanner_data")
_data_dir = os.getenv("SCANNER_DATA_DIR", "").strip() or (_default_scanner_data if os.path.isdir(_default_scanner_data) else _scanner_root)
try:
    os.makedirs(_data_dir, exist_ok=True)
except Exception:
    pass
SIGNALS_JOURNAL_PATH = os.path.join(_data_dir, "detected_signals.json")


def append_signal_to_journal(alert: Dict[str, Any]):
    """Appends one JSON line with the latest alert for backend consumption
    and publishes directly to in-memory SignalBus."""
    try:
        from core.central.signal_bus import SignalBus
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.create_task(SignalBus.publish(alert))
            else:
                loop.run_until_complete(SignalBus.publish(alert))
        except Exception:
            SignalBus._recent_signals.append(dict(alert))
    except Exception:
        pass

    try:
        with open(SIGNALS_JOURNAL_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(alert, ensure_ascii=False) + "\n")
    except Exception as e:
        print(f"[SIGNALS JOURNAL WARNING] {e}")

base_dir = getattr(sys, '_MEIPASS', current_dir)
app = Flask(
    __name__,
    template_folder=os.path.join(base_dir, "templates"),
    static_folder=os.path.join(base_dir, "static")
)

# Calculate hardware capacity - Balanced for Bitunix API rate limits & CPU efficiency
CPU_CORES = os.cpu_count() or 4
# Balanced multi-threading (avoids 429/403 from exchange rate limits and CPU saturation)
ACTIVE_THREADS = min(8, max(4, CPU_CORES))

def _safe_print(*args, **kwargs):
    try:
        print(*args, **kwargs)
    except (OSError, UnicodeEncodeError):
        pass

# Dynamic futures-universe cache (no hardcoded 15-symbol whitelist)
_DYNAMIC_SYMBOLS: List[str] = []
_DYNAMIC_SYMBOLS_TS: float = 0.0

# Global instances
analyzer_engine = SmartAnalyzerEngine()
client = BitunixClient(request_delay=0.0, timeout=6, max_workers=ACTIVE_THREADS)
_ticker_watchdog_pool = ThreadPoolExecutor(max_workers=max(8, ACTIVE_THREADS), thread_name_prefix="ticker_eval")
# Ensure the thread pool is released cleanly when the process exits so zombie
# threads do not accumulate on the VPS across scanner restarts.
atexit.register(lambda: _ticker_watchdog_pool.shutdown(wait=False, cancel_futures=True))

# Continuous non-stop scanner wheel (all TFs x all grades x AI -> SignalBus)
from engine.continuous_scanner import ContinuousScannerWheel  # noqa: E402

def _scanner_market_data_provider(symbol: str) -> Optional[Dict[str, Any]]:
    """Market data feed for the continuous wheel.
    Returns {'price': float, 'chg_24h': float, 'candles': {tf: [Candle,...]}}.
    """
    if symbol == "__SYMBOLS__":
        # No fixed 15-symbol list: discover the full futures universe from all
        # connected exchanges. Refresh at most once every 5 minutes.
        global _DYNAMIC_SYMBOLS, _DYNAMIC_SYMBOLS_TS
        now_ts = time.time()
        if not _DYNAMIC_SYMBOLS or (now_ts - _DYNAMIC_SYMBOLS_TS) > 300:
            try:
                tickers = client.get_futures_tickers(sort_by_volatility=True) or []
                found = [str(t.symbol).upper() for t in tickers if getattr(t, "symbol", "")]
                if found:
                    _DYNAMIC_SYMBOLS = list(dict.fromkeys(found))
                    _DYNAMIC_SYMBOLS_TS = now_ts
            except Exception as exc:
                _safe_print(f"[WARN] dynamic symbol discovery failed: {exc}")
        return {"symbols": list(_DYNAMIC_SYMBOLS)}
    try:
        tf_list = ["1m","3m","5m","15m","30m","1h","2h","4h","6h","8h","12h","1d"]
        candles_map: Dict[str, List[Any]] = {}
        for tf in tf_list:
            try:
                kl = client.get_klines(symbol, tf, limit=50)
                candles_map[tf] = kl or []
            except Exception:
                candles_map[tf] = []
        base_candles = candles_map.get("1m") or candles_map.get("5m") or []
        price = float(base_candles[-1].close) if base_candles else 0.0
        chg = 0.0
        if len(base_candles) > 1 and float(base_candles[0].close) > 0:
            chg = ((price - float(base_candles[0].close)) / float(base_candles[0].close)) * 100.0
        return {"price": price, "chg_24h": chg, "candles": candles_map}
    except Exception:
        return None

# Global continuous wheel instance
continuous_wheel: Optional[ContinuousScannerWheel] = None

# ─── Launch emission phases (settled product spec) ───────────────────────
# Phase 1 = first 15 minutes after the FIRST start of the engine:
#   strictness 15, gate = ANY 💎 DIAMOND (incl. single-TF), SL ×2, TP auto
# Phase 2 = afterwards (structural cap ~8 signals/24h at the 3h global gap):
#   strictness 100, gate = 💎 BEST DIAMOND (>=2 delivery TFs, confidence 100),
#   SL ×2, TP auto.
# Phase state lives in the scanner volume and NEVER re-arms on restart.
PHASE_STATE_PATH = os.path.join(os.getcwd(), "engine_phase.json")
PHASE1_SECONDS = 900


def _load_phase_state() -> dict:
    st = {}
    try:
        with open(PHASE_STATE_PATH, "r", encoding="utf-8") as f:
            st = json.load(f) or {}
    except Exception:
        st = {}
    if not st.get("first_start") or not st.get("phase1_end"):
        now = time.time()
        st = {"first_start": now, "phase1_end": now + PHASE1_SECONDS}
        try:
            with open(PHASE_STATE_PATH, "w", encoding="utf-8") as f:
                json.dump(st, f)
        except Exception as exc:
            print(f"[phase] state init failed: {exc}", flush=True)
        print(f"[phase] first engine start -> phase 1 until "
              f"{time.strftime('%H:%M:%S', time.localtime(st['phase1_end']))}",
              flush=True)
    return st


PHASE_STATE = _load_phase_state()
_LAST_APPLIED_PHASE = None


def current_engine_phase() -> int:
    return 1 if time.time() < float(PHASE_STATE.get("phase1_end", 0)) else 2


def apply_engine_phase_config() -> int:
    """Set the phase-governed config on the engine; call every scan cycle."""
    global _LAST_APPLIED_PHASE
    ph = current_engine_phase()
    cfg = analyzer_engine.config
    if ph == 1:
        # Phase 1 = 15-minute launch grace. Transient: never persisted to the
        # config file, so the user's saved strictness/grade survive it.
        cfg["strictness_percent"] = 15
        cfg["required_grade_contains"] = "DIAMOND"
    else:
        # Phase 2: the config file is the source of truth (user-tunable live).
        # Overwriting it here made every strictness/grade edit lose to this
        # hardcode — the config file is now honored as-is.
        pass
    if ph != _LAST_APPLIED_PHASE:
        _LAST_APPLIED_PHASE = ph
        print(f"[phase] engine phase {ph} applied "
              f"(strictness={cfg['strictness_percent']}, "
              f"gate={cfg['required_grade_contains']!r}, "
              f"sl_multiplier={cfg['sl_multiplier']})", flush=True)
    return ph


apply_engine_phase_config()

# Live Scanning State - Auto-starts immediately upon launch
scanner_state = {
    "is_running": True,
    "current_symbol": "CONNECTING...",
    "current_price": 0.0,
    "current_chg": 0.0,
    "market_rank": 0,
    "total_markets": 806,
    "cycle": 1,
    "elapsed_sec": 0,
    "start_time": time.time(),
    "recent_matrix": [],
    "recent_alerts": [],
    "latest_popup_alert": None,
    "latest_prices": {},
    "cpu_cores": CPU_CORES,
    "active_threads": ACTIVE_THREADS,
    "threads_profile": f"{ACTIVE_THREADS} Threads ({CPU_CORES} Cores)"
}
scan_thread: Optional[threading.Thread] = None
state_lock = threading.RLock()  # reentrant: nested acquisition must never deadlock the scan loop

def get_coin_logo_url(symbol: str) -> str:
    s = (symbol or "").strip().upper()
    if not s or "CONNECT" in s or "IDLE" in s or "STOP" in s or "متوقف" in s:
        return "https://assets.coincap.io/assets/icons/generic@2x.png"
    for quote in ["USDT", "USDC", "USD", "BUSD"]:
        if s.endswith(quote):
            s = s[:-len(quote)]
            break
    import re
    s = re.sub(r'[^A-Z0-9]', '', s)
    base = s.lower() if s else "generic"
    # Official per-market logo library (daily Bitunix scan, symbolsync job):
    # served by nginx on the site and by the /static/assets/symbols/ route
    # below on the scanner itself.
    return f"/static/assets/symbols/{base}.png"


SYMBOL_LOGO_DIR = os.environ.get(
    "SYMBOL_LOGO_DIR",
    os.path.abspath(os.path.join(current_dir, "..", "backend", "static", "assets", "symbols")),
)


@app.route("/static/assets/symbols/<path:fname>")
def symbol_logo_file(fname):
    """Serve the shared symbol logo library on the scanner origin too."""
    from flask import send_from_directory
    if os.path.isfile(os.path.join(SYMBOL_LOGO_DIR, fname)):
        return send_from_directory(SYMBOL_LOGO_DIR, fname)
    return ("", 404)


def play_alert_sound(is_buy: bool = True):
    if not HAS_SOUND:
        return
    def _worker():
        try:
            if is_buy:
                winsound.Beep(1200, 150)
                winsound.Beep(1800, 250)
            else:
                winsound.Beep(900, 200)
                winsound.Beep(600, 300)
        except Exception:
            pass
    threading.Thread(target=_worker, daemon=True).start()


# ── Watchdog Infrastructure (defined FIRST so loops can register) ──────
_WATCHDOG_INTERVAL_SEC = 30
_loop_heartbeats = {
    "price_feed": 0.0,
    "portfolio_monitor": 0.0,
    "background_scanner": 0.0,
}
_loop_threads = {}


def _register_loop(name: str, thread: threading.Thread):
    _loop_threads[name] = thread
    _loop_heartbeats[name] = time.monotonic()


def _heartbeat(name: str):
    _loop_heartbeats[name] = time.monotonic()


def watchdog_loop():
    """
    Periodically checks that all critical loops are alive.
    If a loop's heartbeat is stale (> 2x expected interval + margin),
    the thread is considered dead and restarted.
    """
    logger.info("Watchdog started")
    while True:
        time.sleep(_WATCHDOG_INTERVAL_SEC)
        now = time.monotonic()
        for name, last_beat in list(_loop_heartbeats.items()):
            max_interval = {"price_feed": 10.0, "portfolio_monitor": 15.0, "background_scanner": 300.0}.get(name, 60.0)
            if now - last_beat > max_interval:
                logger.warning(f"Watchdog: loop '{name}' stale ({now - last_beat:.0f}s > {max_interval}s), restarting...")
                _loop_heartbeats[name] = now
                if name == "price_feed":
                    t = threading.Thread(target=continuous_price_feed_loop, daemon=True)
                elif name == "portfolio_monitor":
                    t = threading.Thread(target=portfolio_monitor_loop, daemon=True)
                elif name == "background_scanner":
                    with state_lock:
                        if not scanner_state["is_running"]:
                            logger.info("Watchdog: scanner not running (user stopped), skipping restart")
                            continue
                    t = threading.Thread(target=background_scanner_loop, daemon=True)
                else:
                    continue
                _loop_threads[name] = t
                t.start()
                logger.info(f"Watchdog: restarted loop '{name}'")


def continuous_price_feed_loop():
    """
    Dedicated high-frequency price update worker.
    Continuously fetches live market prices for all 800+ symbols every 1-2 seconds
    regardless of scanner scan state, ensuring real-time live PnL and charts never stall!
    """
    consecutive_errors = 0
    _heartbeat("price_feed")
    while True:
        _heartbeat("price_feed")
        if client.api_blocked():
            time.sleep(5)
            continue
        try:
            tickers = client.get_futures_tickers(sort_by_volatility=False)
            if tickers:
                with state_lock:
                    for t in tickers:
                        if t.symbol and t.last_price > 0:
                            ex_t = getattr(t, "exchange", "bitunix")
                            scanner_state["latest_prices"][f"{ex_t}:{t.symbol}"] = t.last_price
                            scanner_state["latest_prices"][t.symbol] = t.last_price
                            if not scanner_state["is_running"] and scanner_state["current_price"] == 0:
                                scanner_state["total_markets"] = len(tickers)
                consecutive_errors = 0
            else:
                logger.warning("Price feed: empty tickers returned")
        except Exception as e:
            if "cannot schedule new futures after shutdown" in str(e).lower():
                # Interpreter shutdown owns the executor now; do not emit a
                # misleading operational error while daemon threads unwind.
                return
            consecutive_errors += 1
            logger.error(f"Price feed error (count={consecutive_errors}): {e}")
            if consecutive_errors > 10:
                logger.error("Price feed: too many consecutive errors, sleeping longer")
                time.sleep(30)
                consecutive_errors = 0
                continue
        time.sleep(2.5)


# Start continuous live market price feed immediately
t = threading.Thread(target=continuous_price_feed_loop, daemon=True)
_register_loop("price_feed", t)
t.start()


def portfolio_monitor_loop():
    """
    Keep TP/SL state and portfolio statistics live even when no dashboard
    tab is open. The scanner dashboard polls the API, but production clients
    (website, bots, Telegram) must not be the trigger for closing trades.
    """
    consecutive_errors = 0
    _heartbeat("portfolio_monitor")
    while True:
        _heartbeat("portfolio_monitor")
        try:
            with state_lock:
                price_snapshot = dict(scanner_state.get("latest_prices", {}))
            if price_snapshot:
                analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
                consecutive_errors = 0
        except Exception as e:
            if "cannot schedule new futures after shutdown" in str(e).lower():
                return
            consecutive_errors += 1
            logger.error(f"Portfolio monitor error (count={consecutive_errors}): {e}")
            if consecutive_errors > 10:
                logger.error("Portfolio monitor: too many consecutive errors, sleeping longer")
                time.sleep(30)
                consecutive_errors = 0
                continue
        time.sleep(4.0)


# Start portfolio monitor loop immediately
t = threading.Thread(target=portfolio_monitor_loop, daemon=True)
_register_loop("portfolio_monitor", t)
t.start()


# Start watchdog
threading.Thread(target=watchdog_loop, daemon=True).start()


def background_scanner_loop():
    """Continuous scanner worker loop running over volatile futures tickers."""
    global scanner_state

    consecutive_errors = 0
    _heartbeat("background_scanner")
    while True:
        _heartbeat("background_scanner")
        if client.api_blocked():
            with state_lock:
                if not scanner_state["is_running"]:
                    break
            left = client.cooldown_remaining()
            print(f"[bitunix] API cooling down — next probe in {min(left, 30):.0f}s", flush=True)
            time.sleep(min(left, 30))
            continue
        with state_lock:
            if not scanner_state["is_running"]:
                break
            scanner_state["cycle"] += 1
            cur_cycle = scanner_state["cycle"]

        # Re-apply phase-governed emission config every cycle (cheap; also
        # advances phase 1 -> 2 exactly once, persisting engine config).
        apply_engine_phase_config()

        # Hot-reload config from disk if modified (live tuning without restart).
        analyzer_engine.reload_config_if_changed()

        try:
            tickers = client.get_futures_tickers(sort_by_volatility=True)
            if not tickers:
                logger.warning("Scanner: empty tickers returned, sleeping")
                time.sleep(2)
                continue

            with state_lock:
                scanner_state["total_markets"] = len(tickers)
                for t in tickers:
                    if t.symbol and t.last_price > 0:
                        ex_t = getattr(t, "exchange", "bitunix")
                        scanner_state["latest_prices"][f"{ex_t}:{t.symbol}"] = t.last_price
                        scanner_state["latest_prices"][t.symbol] = t.last_price

            # Update global BTC macro regime for correlated shock filtering
            btc_ticker = next((t for t in tickers if str(t.symbol).upper() == "BTCUSDT"), None)
            if btc_ticker and btc_ticker.last_price > 0:
                analyzer_engine.update_market_regime(
                    btc_price=btc_ticker.last_price,
                    btc_chg_24h=btc_ticker.pct_change_24h,
                )

            consecutive_errors = 0

            def _process_single_ticker(ticker, idx):
                """Evaluates a single ticker across full calculation spectrum."""
                with state_lock:
                    if not scanner_state["is_running"]:
                        return
                    scanner_state["market_rank"] = idx
                    scanner_state["current_symbol"] = ticker.symbol
                    scanner_state["current_price"] = ticker.last_price
                    scanner_state["current_chg"] = ticker.pct_change_24h
                    ex = getattr(ticker, "exchange", "bitunix")
                    scanner_state["latest_prices"][f"{ex}:{ticker.symbol}"] = ticker.last_price
                    scanner_state["latest_prices"][ticker.symbol] = ticker.last_price

                # Fetch candles for the FULL CALCULATION SPECTRUM concurrently (1m, 3m, 5m, 15m, 1h, etc.)
                calc_tfs = analyzer_engine.get_calculation_timeframes()
                ex = getattr(ticker, "exchange", "bitunix")
                tf_candles = client.get_klines_multi_tf_concurrent(
                    symbol=ticker.symbol,
                    intervals=calc_tfs,
                    limit=35,
                    exchange=ex,
                )

                # Refresh mark price: the ticker snapshot can be minutes old by
                # the time klines are fetched (up to 60s watchdog); the live feed
                # loop updates latest_prices every 1.2s.
                with state_lock:
                    eval_price = scanner_state["latest_prices"].get(ticker.symbol) or 0.0
                if not eval_price or eval_price <= 0:
                    eval_price = ticker.last_price

                # Institutional Full-Spectrum Evaluation
                alert = analyzer_engine.evaluate_symbol(
                    symbol=ticker.symbol,
                    current_price=eval_price,
                    pct_change_24h=ticker.pct_change_24h,
                    tf_candles=tf_candles,
                    current_cycle=cur_cycle,
                    source_engine=f"standalone-{ex}",
                )

                # Record live matrix status for Tab 2 Workshop
                matrix_item = analyzer_engine.record_matrix_evaluation(
                    symbol=ticker.symbol,
                    price=eval_price,
                    chg_24h=ticker.pct_change_24h,
                    alert=alert,
                    tf_candles=tf_candles
                )
                if isinstance(matrix_item, dict):
                    matrix_item["exchange"] = ex
                    matrix_item["coin_logo_url"] = get_coin_logo_url(ticker.symbol)
                    matrix_item["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
                    matrix_item["ibo_verified"] = True

                with state_lock:
                    scanner_state["recent_matrix"].insert(0, matrix_item)
                    if len(scanner_state["recent_matrix"]) > 35:
                        scanner_state["recent_matrix"].pop()

                    if alert:
                        # The analyzer enforces anti-stacking and the post-close
                        # cooldown before writing anything. Every alert returned
                        # here is therefore safe to journal and display.
                        alert_dict = alert.to_dict()
                        alert_dict["exchange"] = ex
                        alert_dict["source_exchange"] = ex
                        alert_dict["coin_logo_url"] = get_coin_logo_url(alert.symbol)
                        alert_dict["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
                        alert_dict["ibo_verified"] = True
                        alert_dict["official_portal"] = "ibo-ts.com"
                        alert_dict["live_price"] = alert_dict.get("entry_price", 0.0)
                        # Observational sidecar only: preserves the exact candle set
                        # used above and cannot change journal/publishing behavior.
                        try:
                            from market_memory import get_market_memory
                            get_market_memory(analyzer_engine.data_dir).capture(
                                "standalone", alert, tf_candles, eval_price, ticker.pct_change_24h
                            )
                        except Exception:
                            pass
                        append_signal_to_journal(alert_dict)
                        scanner_state["recent_alerts"].insert(0, alert_dict)
                        if len(scanner_state["recent_alerts"]) > 50:
                            scanner_state["recent_alerts"].pop()
                        scanner_state["latest_popup_alert"] = alert_dict

                if alert and analyzer_engine.config.get("sound_enabled", True):
                    play_alert_sound(alert.direction == "BUY")

            for idx, ticker in enumerate(tickers, start=1):
                ex = getattr(ticker, "exchange", "bitunix")
                if client.api_blocked(ex):
                    continue
                with state_lock:
                    if not scanner_state["is_running"]:
                        break
                # Hard per-ticker deadline: a stalled fetch must never freeze the cycle.
                pool = ThreadPoolExecutor(max_workers=1)
                future = pool.submit(_process_single_ticker, ticker, idx)
                try:
                    future.result(timeout=45)
                except FutureTimeoutError:
                    _safe_print(f"[watchdog] {ticker.symbol} stalled >45s — skipped", flush=True)
                except Exception as exc:
                    _safe_print(f"[scan error] {ticker.symbol}: {exc}", flush=True)
                finally:
                    pool.shutdown(wait=False)
                time.sleep(0.005)
            time.sleep(2.0)

        except Exception as e:
            err_msg = str(e).lower()
            if "cannot schedule new futures" in err_msg or "shutdown" in err_msg:
                return
            consecutive_errors += 1
            logger.error(f"Scanner loop error (count={consecutive_errors}): {e}")
            if consecutive_errors > 10:
                logger.error("Scanner loop: too many consecutive errors, sleeping longer")
                time.sleep(60)
                consecutive_errors = 0
                continue
            time.sleep(2)


# Automatically launch background scanner on start
scan_thread = threading.Thread(target=background_scanner_loop, daemon=True)
_register_loop("background_scanner", scan_thread)
scan_thread.start()


def _shutdown_scanner_runtime():
    """Stop background work before interpreter-owned executors are torn down.

    Tests and short-lived CLI imports otherwise leave the daemon loop racing
    Python's ThreadPoolExecutor shutdown, producing noisy
    ``cannot schedule new futures after shutdown`` errors.
    """
    try:
        with state_lock:
            scanner_state["is_running"] = False
    except Exception:
        pass
    try:
        if scan_thread.is_alive():
            scan_thread.join(timeout=2.0)
    except Exception:
        pass
    try:
        _ticker_watchdog_pool.shutdown(wait=False, cancel_futures=True)
    except Exception:
        pass
    try:
        client.close()
    except Exception:
        pass


atexit.register(_shutdown_scanner_runtime)


# ==============================================================
# FLASK WEB ENDPOINTS
# ==============================================================

@app.route("/")
def index_page():
    return jsonify({
        "service": "IBO-TS Smart Scanner Engine",
        "status": "online",
        "version": "2.6.0",
        "api_docs": "/api/v1/docs",
        "signals_endpoint": "/api/v1/signals/live",
        "frontend": "Unified React SPA Desk"
    })


@app.route("/api/telemetry")
def get_telemetry():
    try:
        with state_lock:
            if scanner_state["is_running"]:
                scanner_state["elapsed_sec"] = int(time.time() - scanner_state["start_time"])
            
            # Clone popup alert and clear it so frontend displays it only once
            popup = scanner_state["latest_popup_alert"]
            scanner_state["latest_popup_alert"] = None

            return jsonify({
                "is_running": scanner_state["is_running"],
                "current_symbol": scanner_state["current_symbol"],
                "current_symbol_logo_url": get_coin_logo_url(scanner_state["current_symbol"]),
                "ibo_brand_badge_url": "/static/img/brand_logo_transparent.png",
                "ibo_verified": True,
                "current_price": scanner_state["current_price"],
                "current_chg": scanner_state["current_chg"],
                "market_rank": scanner_state["market_rank"],
                "total_markets": scanner_state["total_markets"],
                "cycle": scanner_state["cycle"],
                "elapsed_sec": scanner_state["elapsed_sec"],
                "recent_alerts": scanner_state["recent_alerts"][:25],
                "recent_matrix": scanner_state.get("recent_matrix", [])[:20],
                "popup_alert": popup,
                "cpu_cores": scanner_state.get("cpu_cores", CPU_CORES),
                "active_threads": scanner_state.get("active_threads", ACTIVE_THREADS),
                "threads_profile": scanner_state.get("threads_profile", f"{ACTIVE_THREADS} Threads"),
                "gate_stats": analyzer_engine.get_gate_stats(),
            })
    except Exception as e:
        return jsonify({
            "is_running": False,
            "current_symbol": "RECOVERING...",
            "current_symbol_logo_url": "https://assets.coincap.io/assets/icons/generic@2x.png",
            "ibo_brand_badge_url": "/static/img/brand_logo_transparent.png",
            "ibo_verified": True,
            "current_price": 0.0,
            "current_chg": 0.0,
            "market_rank": 0,
            "total_markets": 806,
            "cycle": 1,
            "elapsed_sec": 0,
            "recent_alerts": [],
            "recent_matrix": [],
            "popup_alert": None,
            "cpu_cores": CPU_CORES,
            "active_threads": ACTIVE_THREADS,
            "threads_profile": f"{ACTIVE_THREADS} Threads ({CPU_CORES} Cores)"
        })


@app.route("/api/status")
def api_status():
    """Lightweight, non-destructive status heartbeat (Docker healthcheck + public engine status proxy)."""
    with state_lock:
        recent = scanner_state.get("recent_alerts") or []
        last_alert = recent[0] if recent else None
        return jsonify({
            "status": "ok",
            "is_running": scanner_state["is_running"],
            "cycle": scanner_state["cycle"],
            "elapsed_sec": int(time.time() - scanner_state["start_time"]) if scanner_state["is_running"] else scanner_state["elapsed_sec"],
            "total_markets": scanner_state["total_markets"],
            "current_symbol": scanner_state["current_symbol"],
            "recent_alerts_count": len(recent),
            "last_alert_time": (last_alert.get("timestamp") or last_alert.get("entry_time")) if last_alert else None,
            "api_blocked": client.api_blocked(),
            "api_cooldown_sec": int(client.cooldown_remaining()),
            "engine_phase": current_engine_phase(),
            "phase1_end": PHASE_STATE.get("phase1_end"),
            "engine_strictness": int(analyzer_engine.config.get("strictness_percent", 50)),
            "required_grade_contains": analyzer_engine.config.get("required_grade_contains", ""),
            "sl_multiplier": float(analyzer_engine.config.get("sl_multiplier", 1.0)),
            "gate_stats": analyzer_engine.get_gate_stats(),
        })


@app.route("/api/health")
def api_health():
    """Comprehensive health check for all critical loops (Docker healthcheck + monitoring)."""
    now = time.monotonic()
    loops_status = {}
    all_healthy = True
    for name, last_beat in _loop_heartbeats.items():
        max_interval = {"price_feed": 10.0, "portfolio_monitor": 15.0, "background_scanner": 300.0}.get(name, 60.0)
        stale_sec = now - last_beat
        healthy = stale_sec <= max_interval
        if not healthy:
            all_healthy = False
        loops_status[name] = {
            "last_heartbeat_sec_ago": round(stale_sec, 1),
            "max_allowed_interval_sec": max_interval,
            "healthy": healthy,
            "thread_alive": _loop_threads.get(name, None) and _loop_threads[name].is_alive(),
        }
    with state_lock:
        return jsonify({
            "status": "healthy" if all_healthy else "degraded",
            "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z"),
            "scanner_running": scanner_state["is_running"],
            "cycle": scanner_state["cycle"],
            "loops": loops_status,
            "api_blocked": client.api_blocked(),
            "api_cooldown_sec": int(client.cooldown_remaining()),
        }), 200 if all_healthy else 503


def require_scanner_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        admin_key = (os.getenv("SCANNER_ADMIN_KEY") or os.getenv("ADMIN_PASSWORD")
                     or SCANNER_ADMIN_PASS)
        client_ip = request.remote_addr or ""
        is_local = client_ip in ("127.0.0.1", "::1", "localhost")

        # Credentials are accepted from headers only.  Query-string keys leak
        # into proxy/access logs and browser history.
        req_key = (
            request.headers.get("X-Scanner-Admin-Key")
            or request.headers.get("X-Admin-Secret")
        )
        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            req_key = req_key or auth_header.replace("Bearer ", "").strip()

        if admin_key and req_key and secrets.compare_digest(req_key, admin_key):
            return f(*args, **kwargs)
        if not admin_key and is_local:
            return f(*args, **kwargs)
        return jsonify({"status": "error", "message": "دسترسی غیرمجاز: کلید احراز هویت ادمین الزامی است."}), 401
    return decorated


@app.route("/api/reload-config", methods=["POST", "GET"])
@require_scanner_admin
def api_reload_config():
    """Manually trigger hot-reload of scanner config from disk (no restart needed)."""
    reloaded = analyzer_engine.reload_config_if_changed()
    return jsonify({
        "status": "ok",
        "reloaded": reloaded,
        "config_path": analyzer_engine.config_path,
        "strictness_percent": analyzer_engine.config.get("strictness_percent"),
        "required_grade_contains": analyzer_engine.config.get("required_grade_contains"),
        "tp_pct": analyzer_engine.config.get("tp_pct"),
        "sl_pct": analyzer_engine.config.get("sl_pct"),
        "message": "Config reloaded from disk" if reloaded else "Config unchanged (no reload needed)",
    })


@app.route("/api/scanner/control", methods=["POST"])
@require_scanner_admin
def control_scanner():
    global scan_thread
    data = request.get_json() or {}
    action = data.get("action", "")

    with state_lock:
        if action == "start" and not scanner_state["is_running"]:
            scanner_state["is_running"] = True
            scanner_state["start_time"] = time.time()
            scanner_state["cycle"] = 0
            scan_thread = threading.Thread(target=background_scanner_loop, daemon=True)
            _register_loop("background_scanner", scan_thread)
            scan_thread.start()
        elif action == "stop":
            scanner_state["is_running"] = False
            scanner_state["latest_popup_alert"] = None
            scanner_state["current_symbol"] = "IDLE (متوقف)"

    return jsonify({"status": "ok", "is_running": scanner_state["is_running"]})


@app.route("/api/config/get")
def get_config():
    advisor_report = analyzer_engine.get_24h_ai_advisor_report()
    return jsonify({
        "config": analyzer_engine.config,
        "all_timeframes": ALL_AVAILABLE_TIMEFRAMES,
        "effective_timeframes": analyzer_engine.get_effective_timeframes(),
        "advisor_report": advisor_report
    })


@app.route("/api/config/save_timeframes", methods=["POST"])
@require_scanner_admin
def save_timeframes():
    data = request.get_json() or {}
    tfs = data.get("selected_timeframes", [])
    success = analyzer_engine.save_category_timeframes(tfs)
    return jsonify({
        "status": "ok" if success else "error",
        "message": "تنظیمات تایم‌فریم‌ها با موفقیت ذخیره شد." if success else "خطا در ذخیره‌سازی تایم‌فریم‌ها."
    })


@app.route("/api/config/save_grades", methods=["POST"])
@require_scanner_admin
def save_grades():
    data = request.get_json() or {}
    success = analyzer_engine.save_category_grades(
        diamond=data.get("grade_diamond", True),
        excellent=data.get("grade_excellent", True),
        balanced=data.get("grade_balanced", False),
        suspicious=data.get("grade_suspicious", False)
    )
    return jsonify({
        "status": "ok" if success else "error",
        "message": "قوانین سطوح خروجی با موفقیت ذخیره شد."
    })


@app.route("/api/config/save_smart_rules", methods=["POST"])
@require_scanner_admin
def save_smart_rules():
    data = request.get_json() or {}
    success = analyzer_engine.save_category_smart_rules(
        strictness_percent=data.get("strictness_percent", 50),
        enable_ai_smart_filter=data.get("enable_ai_smart_filter", True),
        accept_ai_recommended_tfs=data.get("accept_ai_recommended_tfs", False),
        tp_pct=data.get("tp_pct", 1.5),
        sl_pct=data.get("sl_pct", 1.5),
        sound_enabled=data.get("sound_enabled", True),
        popup_duration_sec=data.get("popup_duration_sec", 30),
        auto_targets=data.get("auto_targets", True)
    )
    return jsonify({
        "status": "ok" if success else "error",
        "message": "تنظیمات تخصصی سیستم، ولوم سخت‌گیری و اهداف ذخیره شد."
    })


@app.route("/api/test_popup", methods=["POST"])
def trigger_test_popup():
    tp = float(analyzer_engine.config.get("tp_pct", 1.5))
    sl = float(analyzer_engine.config.get("sl_pct", 1.5))
    test_alert = {
        "id": 777,
        "symbol": "BTCUSDT",
        "direction": "BUY",
        "entry_price": 94850.50,
        "tp_price": round(94850.50 * (1.0 + tp / 100.0), 2),
        "tp_pct": tp,
        "sl_price": round(94850.50 * (1.0 - sl / 100.0), 2),
        "sl_pct": sl,
        "grade": "💎 BEST DIAMOND (100%)",
        "matched_grades": ["💎 DIAMOND (100%)", "⭐ EXCELLENT (80%)"],
        "matched_timeframes": ["15m", "1h", "4h"],
        "confidence_score": 100.0,
        "cycle": 1,
        "strictness_level": int(analyzer_engine.config.get("strictness_percent", 85)),
        "time_str": time.strftime("%H:%M:%S"),
        "reason": "تایید کامل پشت صحنه: میکرو 1m/3m ایمن | شاخص پاکیزگی 96٪ | بدون تله معکوس | تحویل در تایم‌فریم‌های طلایی 15m, 1h, 4h",
        "coin_logo_url": get_coin_logo_url("BTCUSDT"),
        "ibo_brand_badge_url": "/static/img/brand_logo_transparent.png",
        "ibo_verified": True,
        "official_portal": "ibo-ts.com"
    }
    with state_lock:
        scanner_state["latest_popup_alert"] = test_alert
    if analyzer_engine.config.get("sound_enabled", True):
        play_alert_sound(True)
    return jsonify({"status": "ok", "alert": test_alert})


@app.route("/api/portfolio/analytics")
def get_portfolio_analytics():
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    data = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)

    # Support limit parameter (default 100) to keep response fast and avoid 30MB payload timeouts
    limit_param = request.args.get("limit", "100").strip().lower()
    trades = data.get("trades", [])
    if limit_param != "all":
        try:
            limit_val = max(1, min(int(limit_param), 2000))
        except ValueError:
            limit_val = 100
        trades = trades[:limit_val]

    for t in trades:
        t["coin_logo_url"] = get_coin_logo_url(t.get("symbol"))
        t["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
        t["ibo_verified"] = True
        t["official_portal"] = "ibo-ts.com"
    data["trades"] = trades
    if limit_param != "all":
        data["open_trades"] = data.get("open_trades", [])[:limit_val]
        data["winner_trades"] = data.get("winner_trades", [])[:limit_val]
        data["loser_trades"] = data.get("loser_trades", [])[:limit_val]
    return jsonify(data)


@app.route("/api/portfolio/reset", methods=["POST"])
@require_scanner_admin
def reset_portfolio():
    success = analyzer_engine.reset_portfolio_history()
    with state_lock:
        scanner_state["recent_alerts"].clear()
        scanner_state["latest_popup_alert"] = None
    return jsonify({
        "status": "ok" if success else "error",
        "message": "اطلاعات پورتفولیو، نمودارها و آمار معاملات با موفقیت ریست و پاکسازی شدند." if success else "خطا در ریست پورتفولیو."
    })


@app.route("/api/statement/export/csv")
def export_statement_csv():
    import io
    import csv
    from flask import Response
    
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    data = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
    trades = data.get("trades", [])
    
    output = io.StringIO()
    output.write('\ufeff')
    writer = csv.writer(output)
    
    writer.writerow(["IBO-TS TRADING SIGNALS - OFFICIAL STATEMENT REPORT"])
    writer.writerow(["Website", "ibo-ts.com"])
    writer.writerow(["Generated Date", time.strftime("%Y-%m-%d %H:%M:%S")])
    writer.writerow(["Total Signals", data.get("total_signals", 0)])
    writer.writerow(["Open Positions", data.get("open_signals", 0)])
    writer.writerow(["TP Hits (Winners)", data.get("tp_hits", 0)])
    writer.writerow(["SL Hits (Losers)", data.get("sl_hits", 0)])
    writer.writerow(["Win Rate", f"{data.get('win_rate_pct', 0)}%"])
    writer.writerow(["Total Cumulative PnL", f"{data.get('total_pnl_pct', 0)}%"])
    writer.writerow([])
    
    writer.writerow([
        "ID", "Symbol", "Direction", "Timeframe", "Entry Price", "TP Price", "SL Price",
        "TP %", "SL %", "Live/Final Price", "PnL %", "Status", "Grade", "Entry Time", "Analysis Note"
    ])
    
    for t in trades:
        writer.writerow([
            t.get("id", ""),
            t.get("symbol", ""),
            t.get("direction", ""),
            t.get("timeframe", ""),
            t.get("entry_price", ""),
            t.get("tp_price", ""),
            t.get("sl_price", ""),
            t.get("tp_pct", ""),
            t.get("sl_pct", ""),
            t.get("live_price", t.get("entry_price", "")),
            t.get("live_pnl_pct", t.get("pnl_pct", "")),
            t.get("status", ""),
            t.get("grade", ""),
            t.get("entry_time", ""),
            t.get("reason", "")
        ])
        
    csv_data = output.getvalue()
    filename = f"IBO_TS_Statement_{time.strftime('%Y%m%d_%H%M%S')}.csv"
    return Response(
        csv_data,
        mimetype="text/csv; charset=utf-8",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@app.route("/api/statement/export/html")
def export_statement_html():
    from flask import render_template_string
    import base64
    
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    data = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
    trades = data.get("trades", [])
    
    logo_path = os.path.join(current_dir, "static", "img", "brand_logo_transparent.png")
    b64_logo = ""
    if os.path.exists(logo_path):
        try:
            with open(logo_path, "rb") as f:
                b64_logo = base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            pass

    now_str = time.strftime("%Y-%m-%d %H:%M:%S")
    report_id = f"IBO-STMT-{int(time.time())}"
    
    html_template = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <title>استیتمنت رسمی معاملات - IBO-TS TRADING SIGNALS</title>
    <link href="https://fonts.googleapis.com/css2?family=Vazirmatn:wght@400;600;700;800;900&family=Outfit:wght@600;700;800;900&family=JetBrains+Mono:wght@500;700&display=swap" rel="stylesheet">
    <style>
        * { box-sizing: border-box; margin: 0; padding: 0; }
        body {
            font-family: 'Vazirmatn', -apple-system, sans-serif;
            background: #F8FAFC;
            color: #1E293B;
            padding: 30px;
            font-size: 13px;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: #FFFFFF;
            border-radius: 20px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.06);
            border: 1px solid #E2E8F0;
            overflow: hidden;
        }
        .header-banner {
            background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #0B192C 100%);
            color: #FFFFFF;
            padding: 30px 40px;
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 4px solid #3B82F6;
        }
        .brand-section {
            display: flex;
            align-items: center;
            gap: 20px;
        }
        .brand-logo {
            width: 90px;
            height: 90px;
            object-fit: contain;
            filter: drop-shadow(0 4px 12px rgba(59, 130, 246, 0.4));
        }
        .brand-title {
            font-family: 'Outfit', sans-serif;
            font-size: 26px;
            font-weight: 900;
            letter-spacing: 1px;
            color: #FFFFFF;
        }
        .brand-sub {
            color: #94A3B8;
            font-size: 12px;
            margin-top: 4px;
            font-weight: 600;
        }
        .header-meta {
            text-align: left;
            font-family: 'JetBrains Mono', monospace;
            font-size: 12px;
            color: #CBD5E1;
            line-height: 1.8;
        }
        .meta-badge {
            background: rgba(59, 130, 246, 0.2);
            color: #60A5FA;
            padding: 3px 10px;
            border-radius: 20px;
            font-weight: bold;
            display: inline-block;
            margin-bottom: 5px;
            border: 1px solid rgba(59, 130, 246, 0.4);
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(4, 1fr);
            gap: 15px;
            padding: 25px 40px;
            background: #F8FAFC;
            border-bottom: 1px solid #E2E8F0;
        }
        .stat-card {
            background: #FFFFFF;
            padding: 16px 20px;
            border-radius: 14px;
            border: 1px solid #E2E8F0;
            box-shadow: 0 2px 6px rgba(0,0,0,0.02);
            text-align: center;
        }
        .stat-card small {
            display: block;
            color: #64748B;
            font-weight: 700;
            margin-bottom: 6px;
            font-size: 11px;
        }
        .stat-card .val {
            font-family: 'JetBrains Mono', monospace;
            font-size: 20px;
            font-weight: 800;
        }
        .table-wrap {
            padding: 30px 40px;
            overflow-x: auto;
        }
        table {
            width: 100%;
            border-collapse: collapse;
            font-size: 12px;
            text-align: center;
        }
        th {
            background: #F1F5F9;
            color: #475569;
            padding: 12px 10px;
            font-weight: 800;
            border-bottom: 2px solid #CBD5E1;
            white-space: nowrap;
        }
        td {
            padding: 10px 10px;
            border-bottom: 1px solid #F1F5F9;
            color: #334155;
            white-space: nowrap;
        }
        tr:nth-child(even) { background: #FAFAFA; }
        .badge {
            display: inline-block;
            padding: 3px 8px;
            border-radius: 6px;
            font-weight: 700;
            font-size: 11px;
            font-family: 'JetBrains Mono', monospace;
        }
        .badge-buy { background: #ECFDF5; color: #059669; border: 1px solid #A7F3D0; }
        .badge-sell { background: #FFF1F2; color: #E11D48; border: 1px solid #FECDD3; }
        .badge-tp { background: #ECFDF5; color: #047857; font-weight: 800; }
        .badge-sl { background: #FFF1F2; color: #B91C1C; font-weight: 800; }
        .badge-open { background: #EFF6FF; color: #1D4ED8; font-weight: 700; }
        .footer-bar {
            background: #F8FAFC;
            padding: 20px 40px;
            border-top: 1px solid #E2E8F0;
            display: flex;
            justify-content: space-between;
            align-items: center;
            font-size: 11px;
            color: #64748B;
        }
        .print-btn {
            background: #2563EB;
            color: white;
            border: none;
            padding: 8px 18px;
            border-radius: 8px;
            font-family: 'Vazirmatn';
            font-weight: 700;
            cursor: pointer;
            box-shadow: 0 4px 10px rgba(37,99,235,0.25);
        }
        @media print {
            body { padding: 0; background: white; }
            .container { box-shadow: none; border: none; }
            .print-btn { display: none; }
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header-banner">
            <div class="brand-section">
                {% if b64_logo %}
                <img src="data:image/png;base64,{{ b64_logo }}" class="brand-logo" alt="IBO-TS Logo">
                {% endif %}
                <div>
                    <h1 class="brand-title">IBO-TS TRADING SIGNALS</h1>
                    <p class="brand-sub">گزارش کارنامه رسمی معاملات زنده (Verified Trading Statement)</p>
                    <p style="color: #60A5FA; font-size: 11px; font-weight: bold; margin-top: 2px;">Official Portal: ibo-ts.com</p>
                </div>
            </div>
            <div class="header-meta">
                <span class="meta-badge">OFFICIAL VERIFIED STATEMENT</span><br>
                <span><b>کد استیتمنت:</b> {{ report_id }}</span><br>
                <span><b>تاریخ صدور:</b> {{ now_str }}</span>
            </div>
        </div>

        <div class="stats-grid">
            <div class="stat-card">
                <small>کل سیگنال‌های ثبت‌شده</small>
                <div class="val" style="color: #0F172A;">{{ data.total_signals }}</div>
            </div>
            <div class="stat-card">
                <small>پوزیشن‌های باز زنده</small>
                <div class="val" style="color: #2563EB;">{{ data.open_signals }}</div>
            </div>
            <div class="stat-card">
                <small>نرخ برد (Win Rate)</small>
                <div class="val" style="color: #059669;">{{ data.win_rate_pct }}%</div>
            </div>
            <div class="stat-card">
                <small>سود انباشته کل (Cumulative PnL)</small>
                <div class="val" style="color: {% if data.total_pnl_pct >= 0 %}#059669{% else %}#E11D48{% endif %};">
                    {% if data.total_pnl_pct >= 0 %}+{% endif %}{{ data.total_pnl_pct }}%
                </div>
            </div>
        </div>

        <div style="padding: 15px 40px; display: flex; justify-content: space-between; align-items: center; background: #FFFFFF; border-bottom: 1px solid #F1F5F9;">
            <div style="color: #475569; font-weight: bold; font-size: 12px;">
                تفکیک نتایج: <span style="color: #059669;">{{ data.tp_hits }} تارگت سود خورده (TP)</span> | <span style="color: #E11D48;">{{ data.sl_hits }} استاپ ضرر خورده (SL)</span>
            </div>
            <button class="print-btn" onclick="window.print()">🖨️ چاپ / ذخیره به PDF رسمی</button>
        </div>

        <div class="table-wrap">
            <table>
                <thead>
                    <tr>
                        <th>#</th>
                        <th>نماد (Symbol)</th>
                        <th>جهت</th>
                        <th>تایم‌فریم</th>
                        <th>قیمت ورود</th>
                        <th>حد سود (TP)</th>
                        <th>حد ضرر (SL)</th>
                        <th>وضعیت نهایی</th>
                        <th>سود / زیان (%)</th>
                        <th>درجه کیفی (Grade)</th>
                        <th>زمان ورود</th>
                    </tr>
                </thead>
                <tbody>
                    {% for t in trades %}
                    <tr>
                        <td style="font-family: 'JetBrains Mono'; font-weight: bold;">{{ loop.index }}</td>
                        <td style="font-family: 'JetBrains Mono'; font-weight: 800; color: #0F172A;">
                            <div style="display: flex; align-items: center; gap: 8px;">
                                <img src="{{ get_coin_logo_url(t.symbol) }}" onerror="this.onerror=null; this.src='https://assets.coincap.io/assets/icons/generic@2x.png';" style="width: 22px; height: 22px; border-radius: 50%; object-fit: cover;">
                                <span>{{ t.symbol }}</span>
                                {% if b64_logo %}
                                <img src="data:image/png;base64,{{ b64_logo }}" style="width: 15px; height: 15px; object-fit: contain;" title="IBO-TS Official Verification (ibo-ts.com)">
                                {% endif %}
                            </div>
                        </td>
                        <td>
                            {% if t.direction == 'BUY' %}
                            <span class="badge badge-buy">🟢 BUY / LONG</span>
                            {% else %}
                            <span class="badge badge-sell">🔴 SELL / SHORT</span>
                            {% endif %}
                        </td>
                        <td style="font-family: 'JetBrains Mono'; font-weight: 600; color: #475569;">{{ t.timeframe or '-' }}</td>
                        <td style="font-family: 'JetBrains Mono';">{{ t.entry_price }}</td>
                        <td style="font-family: 'JetBrains Mono'; color: #059669; font-weight: 700;">{{ t.tp_price }}</td>
                        <td style="font-family: 'JetBrains Mono'; color: #E11D48; font-weight: 700;">{{ t.sl_price }}</td>
                        <td>
                            {% if 'TP' in t.status %}
                            <span class="badge badge-tp">🎯 TP HIT</span>
                            {% elif 'SL' in t.status %}
                            <span class="badge badge-sl">🛑 SL HIT</span>
                            {% else %}
                            <span class="badge badge-open">🟢 OPEN</span>
                            {% endif %}
                        </td>
                        <td style="font-family: 'JetBrains Mono'; font-weight: 800; color: {% if (t.live_pnl_pct or t.pnl_pct)|float >= 0 %}#059669{% else %}#E11D48{% endif %};">
                            {% if (t.live_pnl_pct or t.pnl_pct)|float >= 0 %}+{% endif %}{{ (t.live_pnl_pct or t.pnl_pct) }}%
                        </td>
                        <td style="font-weight: 700; font-size: 11px; color: #D97706;">{{ t.grade or '—' }}</td>
                        <td style="font-family: 'JetBrains Mono'; font-size: 11px; color: #64748B;">{{ t.entry_time }}</td>
                    </tr>
                    {% endfor %}
                </tbody>
            </table>
        </div>

        <div class="footer-bar">
            <div style="display: flex; align-items: center; gap: 10px;">
                {% if b64_logo %}
                <img src="data:image/png;base64,{{ b64_logo }}" style="width: 28px; height: 28px; object-fit: contain;">
                {% endif %}
                <span>این استیتمنت توسط سامانه الگوریتمی و پردازشگر اختصاصی پلتفرم <b>IBO-TS TRADING SIGNALS (ibo-ts.com)</b> به صورت رسمی، مستقیم از داده‌های زنده بازار و غیرقابل جعل صادر گردیده است.</span>
            </div>
            <div>
                <span>صفحه رسمی: <b>ibo-ts.com</b></span>
            </div>
        </div>
    </div>
</body>
</html>"""

    return render_template_string(
        html_template,
        data=data,
        trades=trades,
        b64_logo=b64_logo,
        now_str=now_str,
        report_id=report_id,
        get_coin_logo_url=get_coin_logo_url
    )



# ==============================================================
# API AUTHENTICATION DECORATOR & SECURITY GATEWAY
# ==============================================================

# Admin-console HTTP Basic auth (dashboard, /api/keys/*, /api/docs, control
# and config endpoints). Bot API (/api/v1/*) stays on HMAC signatures and
# /api/status stays open for the internal heartbeat/healthcheck.
import base64 as _b64
import hmac as _hmac_lib
import secrets as _secrets_mod

SCANNER_ADMIN_USER = os.getenv("SCANNER_ADMIN_USER", "admin")
SCANNER_ADMIN_PASS = os.getenv("SCANNER_ADMIN_PASS", "")
if not SCANNER_ADMIN_PASS:
    SCANNER_ADMIN_PASS = _secrets_mod.token_hex(16)
    # Never print the credential. Persist it in the private data directory so
    # the operator can retrieve it, with owner-only permissions where possible.
    _pass_file = os.path.join(_data_dir, ".scanner_admin_pass")
    try:
        os.makedirs(_data_dir, exist_ok=True)
        with open(_pass_file, "w", encoding="utf-8") as _pf:
            _pf.write(f"{SCANNER_ADMIN_USER}:{SCANNER_ADMIN_PASS}\n")
        try:
            os.chmod(_pass_file, 0o600)
        except OSError:
            pass
        print(f"[scanner] WARNING: SCANNER_ADMIN_PASS not set; generated a per-boot "
              f"password and wrote it to {_pass_file}")
    except OSError as _exc:
        print(f"[scanner] WARNING: SCANNER_ADMIN_PASS not set and the password file "
              f"could not be written ({_exc})")

_AUTH_EXEMPT_PREFIXES = ("/api/v1/", "/api/status", "/api/health", "/static/", "/favicon")


@app.before_request
def _scanner_admin_basic_auth():
    if request.method == "OPTIONS":
        return None
    path = request.path
    if path in ("/api/docs", "/api/v1/docs"):
        pass  # admin console docs — never exempt (they live under /api/v1/)
    elif any(path.startswith(p) for p in _AUTH_EXEMPT_PREFIXES):
        return None

    # Support API header token authentication for programmatic/admin operations
    req_key = (
        request.headers.get("X-Scanner-Admin-Key")
        or request.headers.get("X-Admin-Secret")
    )
    admin_key = os.getenv("SCANNER_ADMIN_KEY") or os.getenv("ADMIN_PASSWORD") or SCANNER_ADMIN_PASS
    if req_key and admin_key and _hmac_lib.compare_digest(req_key, admin_key):
        return None

    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        bearer_key = auth[7:].strip()
        if admin_key and _hmac_lib.compare_digest(bearer_key, admin_key):
            return None
    elif auth.startswith("Basic "):
        try:
            user, pwd = _b64.b64decode(auth[6:].strip()).decode("utf-8").split(":", 1)
        except Exception:
            user = pwd = ""
        if _hmac_lib.compare_digest(user, SCANNER_ADMIN_USER) and \
           _hmac_lib.compare_digest(pwd, SCANNER_ADMIN_PASS):
            return None
    return Response(
        json.dumps({"status": "error", "message": "دسترسی غیرمجاز: احراز هویت الزامی است."}),
        401,
        {"Content-Type": "application/json", "WWW-Authenticate": 'Basic realm="IBO-TS Scanner Admin"'}
    )


@app.after_request
def add_cors_headers(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type, Authorization, X-IBO-API-KEY, X-IBO-API-SECRET, X-IBO-TIMESTAMP, X-IBO-SIGNATURE"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, PUT, DELETE, OPTIONS"
    return response


def require_ibo_auth(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if request.method == "OPTIONS":
            return Response(status=200)

        api_key = (
            request.headers.get("X-IBO-API-KEY")
            or request.headers.get("X-IBO-KEY")
            or request.headers.get("X-API-KEY")
            or request.args.get("api_key")
        )
        secret_key = (
            request.headers.get("X-IBO-API-SECRET")
            or request.headers.get("X-IBO-SECRET")
            or request.headers.get("X-API-SECRET")
            or request.args.get("api_secret")
        )
        timestamp = (
            request.headers.get("X-IBO-TIMESTAMP")
            or request.headers.get("X-TIMESTAMP")
            or request.args.get("timestamp")
        )
        signature = (
            request.headers.get("X-IBO-SIGNATURE")
            or request.headers.get("X-SIGNATURE")
            or request.args.get("signature")
        )

        is_valid, msg, key_info = api_auth_manager.verify_request_auth(
            api_key=api_key,
            secret_key=secret_key,
            timestamp=timestamp,
            signature=signature,
            method=request.method,
            path=request.path
        )
        if not is_valid:
            return jsonify({
                "status": "error",
                "code": 401,
                "error": "UNAUTHORIZED",
                "message": msg,
                "domain": "ibo-ts.com",
                "docs_url": "/api/docs"
            }), 401
        return f(*args, **kwargs)
    return decorated_function


# ==============================================================
# API KEY & SECRET KEY MANAGEMENT (UI & ADMIN)
# ==============================================================

@app.route("/api/keys/list")
def api_keys_list():
    # Secrets are never returned by list endpoints.  The one-time plaintext
    # secret is shown only in the creation response.
    keys = api_auth_manager.list_keys(hide_secret=True)
    return jsonify({"status": "success", "keys": keys})


@app.route("/api/keys/create", methods=["POST"])
@require_scanner_admin
def api_keys_create():
    data = request.get_json() or {}
    name = data.get("name", "")
    new_key = api_auth_manager.create_key(name=name)
    return jsonify({
        "status": "success",
        "message": "کلید جدید API و Secret Key با موفقیت ایجاد شد.",
        "key": new_key
    })


@app.route("/api/keys/revoke", methods=["POST"])
@require_scanner_admin
def api_keys_revoke():
    data = request.get_json() or {}
    key_id = data.get("key_id", "")
    success = api_auth_manager.revoke_key(key_id)
    return jsonify({
        "status": "success" if success else "error",
        "message": "کلید با موفقیت ابطال و حذف شد." if success else "کلید یافت نشد."
    })


@app.route("/api/keys/toggle", methods=["POST"])
@require_scanner_admin
def api_keys_toggle():
    data = request.get_json() or {}
    key_id = data.get("key_id", "")
    is_active = data.get("is_active")
    success = api_auth_manager.toggle_key(key_id, is_active)
    return jsonify({
        "status": "success" if success else "error",
        "message": "وضعیت فعال/غیرفعال کلید به‌روزرسانی شد." if success else "کلید یافت نشد."
    })


@app.route("/api/keys/regenerate_secret", methods=["POST"])
@require_scanner_admin
def api_keys_regenerate_secret():
    data = request.get_json() or {}
    key_id = data.get("key_id", "")
    new_secret = api_auth_manager.regenerate_secret(key_id)
    return jsonify({
        "status": "success" if new_secret else "error",
        "secret_key": new_secret,
        "message": "Secret Key جدید با موفقیت صادر گردید." if new_secret else "کلید یافت نشد."
    })


# ==============================================================
# SECURED REST API ENDPOINTS (VERSION 1) FOR TRADING BOTS
# ==============================================================

@app.route("/api/v1/scanner/status")
@require_ibo_auth
def api_v1_scanner_status():
    with state_lock:
        curr_sym = scanner_state["current_symbol"]
        data = {
            "is_running": scanner_state["is_running"],
            "current_symbol": curr_sym,
            "coin_logo_url": get_coin_logo_url(curr_sym),
            "ibo_brand_badge_url": "/static/img/brand_logo_transparent.png",
            "ibo_verified": True,
            "official_portal": "ibo-ts.com",
            "current_price": scanner_state["current_price"],
            "current_change_24h": scanner_state["current_chg"],
            "market_rank": scanner_state["market_rank"],
            "total_markets": scanner_state["total_markets"],
            "cycle": scanner_state["cycle"],
            "elapsed_seconds": int(time.time() - scanner_state["start_time"]) if scanner_state["is_running"] else scanner_state["elapsed_sec"],
            "active_threads": scanner_state.get("active_threads", ACTIVE_THREADS),
            "cpu_cores": scanner_state.get("cpu_cores", CPU_CORES),
            "threads_profile": scanner_state.get("threads_profile", f"{ACTIVE_THREADS} Threads")
        }
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "scanner": data
    })


@app.route("/api/v1/scanner/wheel-status")
@require_ibo_auth
def api_v1_scanner_wheel_status():
    """Exposes the ContinuousScannerWheel runtime stats for monitoring."""
    stats = {
        "is_running": continuous_wheel._running if continuous_wheel else False,
        "cycle_interval_seconds": continuous_wheel.cycle_interval if continuous_wheel else None,
        "cycles": continuous_wheel.stats["cycles"] if continuous_wheel else 0,
        "symbols_scanned": continuous_wheel.stats["symbols_scanned"] if continuous_wheel else 0,
        "signals_emitted": continuous_wheel.stats["signals_emitted"] if continuous_wheel else 0,
        "ai_approved": continuous_wheel.stats["ai_approved"] if continuous_wheel else 0,
        "ai_rejected": continuous_wheel.stats["ai_rejected"] if continuous_wheel else 0,
        "last_cycle_ts": continuous_wheel.stats["last_cycle_ts"] if continuous_wheel else 0,
        "started_at": continuous_wheel.stats["started_at"] if continuous_wheel else 0,
        "uptime_seconds": (time.time() - continuous_wheel.stats["started_at"]) if continuous_wheel else 0,
        "strictness_percent": continuous_wheel.analyzer.config.get("strictness_percent") if continuous_wheel else None,
        "fail_open": continuous_wheel.ai.fail_open if continuous_wheel else None,
    }
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "wheel": stats
    })


@app.route("/api/v1/signals/live")
@require_ibo_auth
def api_v1_signals_live():
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    analytics = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
    trades = analytics.get("trades", [])
    
    direction_filter = (request.args.get("direction") or "").upper().strip()
    symbol_filter = (request.args.get("symbol") or "").upper().strip()
    try:
        min_score = float(request.args.get("min_score") or 0)
    except Exception:
        min_score = 0.0

    open_signals = []
    for t in trades:
        if "OPEN" in t.get("status", ""):
            if direction_filter and t.get("direction") != direction_filter:
                continue
            if symbol_filter and symbol_filter not in t.get("symbol", ""):
                continue
            if min_score > 0 and float(t.get("confidence_score", 100)) < min_score:
                continue
            item = dict(t)
            item["coin_logo_url"] = get_coin_logo_url(t.get("symbol"))
            item["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
            item["ibo_verified"] = True
            item["official_portal"] = "ibo-ts.com"
            open_signals.append(item)

    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "total_open_signals": len(open_signals),
        "signals": open_signals
    })


@app.route("/api/v1/signals/latest")
@require_ibo_auth
def api_v1_signals_latest():
    with state_lock:
        popup = scanner_state.get("latest_popup_alert")
        recent_alert = scanner_state["recent_alerts"][0] if scanner_state.get("recent_alerts") else None
    
    latest = popup or recent_alert
    latest_obj = None
    if latest:
        latest_obj = dict(latest) if isinstance(latest, dict) else (latest.__dict__ if hasattr(latest, "__dict__") else dict(latest))
        latest_obj["coin_logo_url"] = get_coin_logo_url(latest_obj.get("symbol"))
        latest_obj["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
        latest_obj["ibo_verified"] = True
        latest_obj["official_portal"] = "ibo-ts.com"

    since_id = request.args.get("since_id")
    if since_id and latest_obj:
        try:
            if int(latest_obj.get("id", 0)) <= int(since_id):
                latest_obj = None
        except Exception:
            pass

    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "has_new_alert": bool(latest_obj),
        "latest_signal": latest_obj
    })


@app.route("/api/v1/signals/history")
@require_ibo_auth
def api_v1_signals_history():
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    analytics = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
    trades = analytics.get("trades", [])
    
    status_filter = (request.args.get("status") or "").upper().strip()
    symbol_filter = (request.args.get("symbol") or "").upper().strip()
    try:
        limit = int(request.args.get("limit") or 50)
    except Exception:
        limit = 50

    filtered = []
    for t in trades:
        st = t.get("status", "")
        if "OPEN" in st:
            continue
        if status_filter == "TP_HIT" and "TP" not in st:
            continue
        if status_filter == "SL_HIT" and "SL" not in st:
            continue
        if symbol_filter and symbol_filter not in t.get("symbol", ""):
            continue
        item = dict(t)
        item["coin_logo_url"] = get_coin_logo_url(t.get("symbol"))
        item["ibo_brand_badge_url"] = "/static/img/brand_logo_transparent.png"
        item["ibo_verified"] = True
        item["official_portal"] = "ibo-ts.com"
        filtered.append(item)

    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "total_closed_trades": len(filtered),
        "history": filtered[:limit]
    })


@app.route("/api/v1/portfolio/summary")
@require_ibo_auth
def api_v1_portfolio_summary():
    with state_lock:
        price_snapshot = dict(scanner_state.get("latest_prices", {}))
    data = analyzer_engine.get_portfolio_analytics(current_prices=price_snapshot)
    
    summary = {
        "total_signals": data.get("total_signals", 0),
        "open_signals": data.get("open_signals", 0),
        "tp_hits": data.get("tp_hits", 0),
        "sl_hits": data.get("sl_hits", 0),
        "win_rate_pct": data.get("win_rate_pct", 0),
        "cumulative_pnl_pct": data.get("total_pnl_pct", 0),
        "profit_factor": data.get("profit_factor", 1.0),
        "best_trade_pct": data.get("best_trade_pct", data.get("best_trade", 0)),
        "worst_trade_pct": data.get("worst_trade_pct", data.get("worst_trade", 0))
    }
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "portfolio": summary
    })


@app.route("/api/v1/market/prices")
@require_ibo_auth
def api_v1_market_prices():
    with state_lock:
        prices = dict(scanner_state.get("latest_prices", {}))
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "total_symbols": len(prices),
        "prices": prices
    })


@app.route("/api/v1/market/symbols")
@require_ibo_auth
def api_v1_market_symbols():
    with state_lock:
        prices = dict(scanner_state.get("latest_prices", {}))
    symbols_list = []
    for sym, price in prices.items():
        symbols_list.append({
            "symbol": sym,
            "last_price": price,
            "coin_logo_url": get_coin_logo_url(sym),
            "ibo_brand_badge_url": "/static/img/brand_logo_transparent.png",
            "ibo_verified": True,
            "official_portal": "ibo-ts.com"
        })
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "total_symbols": len(symbols_list),
        "symbols": symbols_list
    })


@app.route("/api/v1/config/rules")
@require_ibo_auth
def api_v1_config_rules():
    return jsonify({
        "status": "success",
        "timestamp": int(time.time() * 1000),
        "rules": {
            "strictness_percent": int(analyzer_engine.config.get("strictness_percent", 85)),
            "effective_timeframes": analyzer_engine.get_effective_timeframes(),
            "auto_targets": analyzer_engine.config.get("auto_targets", True),
            "tp_pct": analyzer_engine.config.get("tp_pct", 1.5),
            "sl_pct": analyzer_engine.config.get("sl_pct", 1.5)
        }
    })


@app.route("/api/v1/datasheet")
def api_v1_datasheet():
    datasheet_path = os.path.join(current_dir, "IBO_TS_API_DATASHEET.md")
    if os.path.exists(datasheet_path):
        with open(datasheet_path, "r", encoding="utf-8") as f:
            content = f.read()
        return Response(content, mimetype="text/markdown; charset=utf-8")
    return jsonify({"error": "Datasheet not found"}), 404


# ==============================================================
# INTERACTIVE API DOCUMENTATION & CATALOG PORTAL (/api/docs)
# ==============================================================

@app.route("/api/docs")
@app.route("/api/v1/docs")
def api_documentation_page():
    from flask import render_template_string
    import base64

    logo_path = os.path.join(current_dir, "static", "img", "brand_logo_transparent.png")
    b64_logo = ""
    if os.path.exists(logo_path):
        try:
            with open(logo_path, "rb") as f:
                b64_logo = base64.b64encode(f.read()).decode("utf-8")
        except Exception:
            pass

    # Sandbox prefill: API key visible to the authenticated admin, but the
    # signing SECRET is always masked in the HTML (copy it from the keys panel).
    master_key = ""
    master_sec = ""
    keys = api_auth_manager.list_keys(hide_secret=True)
    if keys:
        raw_key = keys[0].get("api_key", "")
        master_key = (raw_key[:8] + "\u2026" + raw_key[-4:]) if len(raw_key) > 14 else ""
        master_sec = keys[0].get("secret_key_masked", "") or ""

    docs_html = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>IBO-TS TRADING SIGNALS | مستندات و کاتالوگ جامع API</title>
    <link rel="icon" type="image/png" href="/static/img/favicon.png">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.rtl.min.css" rel="stylesheet">
    <link href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.min.css" rel="stylesheet">
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;600;800&family=Vazirmatn:wght@300;400;600;700;800;900&display=swap" rel="stylesheet">
    <style>
        :root {
            --bg-dark: #0B0F19;
            --bg-card: #111827;
            --border: #1F2937;
            --primary: #3B82F6;
            --primary-glow: rgba(59, 130, 246, 0.2);
            --accent-green: #10B981;
            --accent-purple: #8B5CF6;
            --text-main: #F3F4F6;
            --text-muted: #9CA3AF;
        }
        body {
            background-color: var(--bg-dark);
            color: var(--text-main);
            font-family: 'Vazirmatn', sans-serif;
            min-height: 100vh;
            padding-bottom: 60px;
        }
        .mono { font-family: 'JetBrains Mono', monospace; direction: ltr !important; display: inline-block; }
        .hero-banner {
            background: linear-gradient(180deg, #111827 0%, #0B0F19 100%);
            border-bottom: 1px solid var(--border);
            padding: 40px 0;
            position: relative;
        }
        .endpoint-card {
            background: var(--bg-card);
            border: 1px solid var(--border);
            border-radius: 16px;
            margin-bottom: 24px;
            overflow: hidden;
            transition: all 0.2s ease;
        }
        .endpoint-card:hover {
            border-color: #374151;
            box-shadow: 0 10px 30px rgba(0,0,0,0.4);
        }
        .endpoint-header {
            padding: 18px 24px;
            display: flex;
            align-items: center;
            justify-content: space-between;
            background: rgba(255, 255, 255, 0.02);
            border-bottom: 1px solid var(--border);
            flex-wrap: wrap;
            gap: 12px;
        }
        .method-badge {
            background: #10B981;
            color: #064E3B;
            font-weight: 800;
            padding: 4px 12px;
            border-radius: 8px;
            font-family: 'JetBrains Mono', monospace;
            font-size: 13px;
        }
        .url-box {
            background: #030712;
            padding: 6px 14px;
            border-radius: 8px;
            border: 1px solid #1F2937;
            color: #60A5FA;
            font-size: 14px;
            font-weight: 600;
        }
        .card-body-content {
            padding: 24px;
        }
        pre {
            background: #030712 !important;
            border: 1px solid #1F2937;
            border-radius: 12px;
            padding: 16px;
            color: #E2E8F0;
            direction: ltr !important;
            text-align: left;
            max-height: 380px;
            overflow-y: auto;
        }
        .auth-bar {
            background: #1E293B;
            border-radius: 16px;
            padding: 20px 24px;
            margin-bottom: 30px;
            border: 1px solid #334155;
        }
        .btn-try {
            background: linear-gradient(135deg, #2563EB, #1D4ED8);
            color: white;
            border: none;
            font-weight: 700;
            border-radius: 8px;
            padding: 8px 20px;
            transition: all 0.2s;
        }
        .btn-try:hover {
            box-shadow: 0 4px 15px rgba(37, 99, 235, 0.4);
            color: white;
        }
    </style>
</head>
<body>
    <div class="hero-banner">
        <div class="container">
            <div class="d-flex align-items-center justify-content-between flex-wrap gap-3">
                <div class="d-flex align-items-center gap-3">
                    {% if b64_logo %}
                    <img src="data:image/png;base64,{{ b64_logo }}" style="width: 55px; height: 55px; object-fit: contain;">
                    {% endif %}
                    <div>
                        <h2 class="fw-bold mb-1" style="color: #60A5FA;">IBO-TS TRADING SIGNALS</h2>
                        <p class="text-secondary mb-0 fw-semibold">مستندات و کاتالوگ تعاملی API برای اتصال ربات‌های تریدر و سیستم‌های خودکار</p>
                        <small class="text-muted">سامانه الگوریتمی و پردازشگر اختصاصی پلتفرم IBO-TS TRADING SIGNALS (ibo-ts.com)</small>
                    </div>
                </div>
                <div class="d-flex gap-2">
                    <a href="/api/v1/datasheet" class="btn btn-outline-info rounded-3 px-3 fw-bold" download="IBO_TS_API_DATASHEET.md">
                        <i class="bi bi-file-earmark-arrow-down me-1"></i> دانلود دیتاشیت کامل (.MD)
                    </a>
                    <a href="/" class="btn btn-outline-light rounded-3 px-3 fw-bold">
                        <i class="bi bi-display me-1"></i> بازگشت به پنل مانیتورینگ
                    </a>
                </div>
            </div>
        </div>
    </div>

    <div class="container my-4">
        <!-- Auth Credentials Bar -->
        <div class="auth-bar">
            <div class="d-flex align-items-center justify-content-between flex-wrap gap-3 mb-3">
                <div>
                    <h5 class="fw-bold text-white mb-1"><i class="bi bi-shield-lock-fill text-warning me-2"></i>کنسول اعتبارسنجی و تست زنده (Credentials Sandbox)</h5>
                    <small class="text-secondary">کلیدهای API و Secret Key فعال خود را وارد نمایید تا بتوانید در همین صفحه به صورت زنده اندپوینت‌ها را آزمایش کنید:</small>
                </div>
                <span class="badge bg-primary px-3 py-2 rounded-pill">Base URL: http://127.0.0.1:5500 | https://api.ibo-ts.com</span>
            </div>
            <div class="row g-3">
                <div class="col-12 col-md-6">
                    <label class="small text-secondary fw-bold mb-1">X-IBO-API-KEY:</label>
                    <input type="text" class="form-control bg-dark text-white border-secondary mono" id="inpApiKey" value="{{ master_key }}">
                </div>
                <div class="col-12 col-md-6">
                    <label class="small text-secondary fw-bold mb-1">X-IBO-API-SECRET:</label>
                    <input type="text" class="form-control bg-dark text-white border-secondary mono" id="inpApiSecret" value="{{ master_sec }}">
                </div>
            </div>
        </div>

        <!-- Endpoints List -->

        <!-- 1. Scanner Status -->
        <div class="endpoint-card">
            <div class="endpoint-header">
                <div class="d-flex align-items-center gap-3">
                    <span class="method-badge">GET</span>
                    <span class="url-box mono">/api/v1/scanner/status</span>
                    <span class="fw-bold text-white">وضعیت زنده اسکنر و چرخه بازارها</span>
                </div>
                <button class="btn btn-try" onclick="testEndpoint('/api/v1/scanner/status', 'resScanner')">
                    <i class="bi bi-play-fill me-1"></i> تست زنده (Test)
                </button>
            </div>
            <div class="card-body-content">
                <p class="text-secondary small mb-3">نمایش وضعیت زنده پردازشگر اسکن، نماد در حال اسکن، درصد پیشرفت، تعداد چرخه‌ها و منابع سخت‌افزاری فعال.</p>
                <div class="text-end mb-1"><small class="text-muted">نتیجه JSON زنده:</small></div>
                <pre id="resScanner">برای مشاهده خروجی زنده روی دکمه "تست زنده" کلیک کنید...</pre>
            </div>
        </div>

        <!-- 2. Live Signals -->
        <div class="endpoint-card">
            <div class="endpoint-header">
                <div class="d-flex align-items-center gap-3">
                    <span class="method-badge">GET</span>
                    <span class="url-box mono">/api/v1/signals/live</span>
                    <span class="fw-bold text-white">سیگنال‌های باز و سود/زیان زنده لحظه‌ای</span>
                </div>
                <button class="btn btn-try" onclick="testEndpoint('/api/v1/signals/live', 'resSignalsLive')">
                    <i class="bi bi-play-fill me-1"></i> تست زنده (Test)
                </button>
            </div>
            <div class="card-body-content">
                <p class="text-secondary small mb-3">دریافت لیست تمام پوزیشن‌های فعال باز به همراه قیمت لحظه‌ای، سود/زیان زنده، حد سود و ضرر محاسبه‌شده و درجه کیفی.</p>
                <div class="text-end mb-1"><small class="text-muted">نتیجه JSON زنده:</small></div>
                <pre id="resSignalsLive">برای مشاهده خروجی زنده روی دکمه "تست زنده" کلیک کنید...</pre>
            </div>
        </div>

        <!-- 3. Latest Signal -->
        <div class="endpoint-card">
            <div class="endpoint-header">
                <div class="d-flex align-items-center gap-3">
                    <span class="method-badge">GET</span>
                    <span class="url-box mono">/api/v1/signals/latest</span>
                    <span class="fw-bold text-white">تریگر جدیدترین سیگنال صادرشده (ویژه ربات تریدر)</span>
                </div>
                <button class="btn btn-try" onclick="testEndpoint('/api/v1/signals/latest', 'resLatest')">
                    <i class="bi bi-play-fill me-1"></i> تست زنده (Test)
                </button>
            </div>
            <div class="card-body-content">
                <p class="text-secondary small mb-3">بهینه‌سازی‌شده برای حلقه چک کردن ربات‌های تریدر (Polling Loop) جهت دریافت بلافاصله هر سیگنال یا پاپ‌آپ جدید.</p>
                <div class="text-end mb-1"><small class="text-muted">نتیجه JSON زنده:</small></div>
                <pre id="resLatest">برای مشاهده خروجی زنده روی دکمه "تست زنده" کلیک کنید...</pre>
            </div>
        </div>

        <!-- 4. Portfolio Summary -->
        <div class="endpoint-card">
            <div class="endpoint-header">
                <div class="d-flex align-items-center gap-3">
                    <span class="method-badge">GET</span>
                    <span class="url-box mono">/api/v1/portfolio/summary</span>
                    <span class="fw-bold text-white">خلاصه پورتفولیو و عملکرد سودآوری</span>
                </div>
                <button class="btn btn-try" onclick="testEndpoint('/api/v1/portfolio/summary', 'resPortfolio')">
                    <i class="bi bi-play-fill me-1"></i> تست زنده (Test)
                </button>
            </div>
            <div class="card-body-content">
                <p class="text-secondary small mb-3">برآیند کل سود انباشته، نرخ برد (Win Rate)، تفکیک تارگت‌های TP و SL و فاکتور سود پلتفرم.</p>
                <div class="text-end mb-1"><small class="text-muted">نتیجه JSON زنده:</small></div>
                <pre id="resPortfolio">برای مشاهده خروجی زنده روی دکمه "تست زنده" کلیک کنید...</pre>
            </div>
        </div>

        <!-- 5. Market Symbols with Logos -->
        <div class="endpoint-card">
            <div class="endpoint-header">
                <div class="d-flex align-items-center gap-3">
                    <span class="method-badge">GET</span>
                    <span class="url-box mono">/api/v1/market/symbols</span>
                    <span class="fw-bold text-white">لیست تمامی نمادها همراه با لوگوی رسمی CoinCap و نشان اصالت IBO-TS</span>
                </div>
                <button class="btn btn-try" onclick="testEndpoint('/api/v1/market/symbols', 'resSymbols')">
                    <i class="bi bi-play-fill me-1"></i> تست زنده (Test)
                </button>
            </div>
            <div class="card-body-content">
                <p class="text-secondary small mb-3">دریافت لیست تمامی 800+ مارکت فیوچرز به همراه قیمت لحظه‌ای، لینک مستقیم باکیفیت‌ترین آیکون رسمی ارز از CoinCap و نشان اصالت سایت ibo-ts.com.</p>
                <div class="text-end mb-1"><small class="text-muted">نتیجه JSON زنده:</small></div>
                <pre id="resSymbols">برای مشاهده خروجی زنده روی دکمه "تست زنده" کلیک کنید...</pre>
            </div>
        </div>

        <!-- Code Snippet Box -->
        <div class="endpoint-card mt-5">
            <div class="endpoint-header">
                <span class="fw-bold text-white"><i class="bi bi-code-slash text-success me-2"></i>نمونه کد کامل پایتون برای اتصال و ترید خودکار ربات</span>
            </div>
            <div class="card-body-content">
                <pre>import time
import requests

BASE_URL = "http://127.0.0.1:5500"  # Or https://api.ibo-ts.com
API_KEY = "YOUR_API_KEY"           # from Scanner Admin -> API Keys panel
API_SECRET = "YOUR_API_SECRET"     # full Secret Key from the same panel

HEADERS = {
    "X-IBO-API-KEY": API_KEY,
    "X-IBO-API-SECRET": API_SECRET,
    "Accept": "application/json"
}

def start_bot_listener():
    print("🚀 IBO-TS Trading Bot Listener Started...")
    last_processed_id = None
    
    while True:
        try:
            res = requests.get(f"{BASE_URL}/api/v1/signals/latest", headers=HEADERS, timeout=5)
            if res.status_code == 200:
                data = res.json()
                sig = data.get("latest_signal")
                if sig and sig.get("id") != last_processed_id:
                    print(f"🔔 NEW SIGNAL #{sig['id']}: {sig['symbol']} {sig['direction']} | Entry: {sig['entry_price']} | TP: {sig['tp_price']} | SL: {sig['sl_price']}")
                    # >>> EXECUTE ORDER VIA EXCHANGE API HERE <<<
                    last_processed_id = sig["id"]
        except Exception as e:
            print("Error:", e)
        time.sleep(2.0)

if __name__ == "__main__":
    start_bot_listener()</pre>
            </div>
        </div>
    </div>

    <script>
        async function testEndpoint(endpoint, resElemId) {
            const pre = document.getElementById(resElemId);
            const apiKey = document.getElementById('inpApiKey').value.trim();
            const apiSec = document.getElementById('inpApiSecret').value.trim();
            pre.innerText = "⏳ در حال ارسال درخواست به سرور...";
            try {
                const res = await fetch(endpoint, {
                    headers: {
                        'X-IBO-API-KEY': apiKey,
                        'X-IBO-API-SECRET': apiSec
                    }
                });
                const json = await res.json();
                pre.innerText = JSON.stringify(json, null, 2);
            } catch (err) {
                pre.innerText = "❌ خطا در برقراری ارتباط: " + err.message;
            }
        }
    </script>
</body>
</html>"""
    return render_template_string(docs_html, b64_logo=b64_logo, master_key=master_key, master_sec=master_sec)


if __name__ == "__main__":
    host = os.environ.get("HOST", "0.0.0.0")
    port = int(os.environ.get("PORT", 5500))
    print(f"🚀 IBO-TS Algorithmic Engine Server running on http://{host}:{port}")

    # ── wheel‑status endpoint ──────────────────────────────────────────
    @app.route("/api/v1/scanner/wheel-status", methods=["GET"])
    def _wheel_status() -> Any:
        """Return the current state of the ContinuousScannerWheel."""
        if _wheel is None:
            return jsonify({"status": "not_started", "detail": "Wheel not initialised yet"}), 200
        with _wheel._lock:  # type: ignore[attr-defined]
            snap = dict(_wheel.stats)
        snap["is_running"] = _wheel._running  # type: ignore[attr-defined]
        return jsonify({"status": "ok", "wheel": snap}), 200

    # Launch the continuous non-stop scanner wheel (all TFs x all grades x AI)
    try:
        wheel_interval = float(os.environ.get("CONTINUOUS_SCANNER_INTERVAL", "1.0"))
    except Exception:
        wheel_interval = 1.0
    continuous_wheel = ContinuousScannerWheel(
        analyzer=analyzer_engine,
        cycle_interval_seconds=wheel_interval,
        strictness_percent=0,          # lenient -> maximum signal coverage
        fail_open=True,                # AI fail-open: no AI required
    )
    continuous_wheel.start(_scanner_market_data_provider)
    print(f"🌀 ContinuousScannerWheel started (interval={wheel_interval}s, fail-open AI)")

    app.run(host=host, port=port, debug=False, threaded=True)


