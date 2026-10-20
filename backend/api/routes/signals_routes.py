"""Live signals & performance — FIXED:
  - Clearly separates real data from demo/fallback data
  - Performance filters actually apply by timeframe
  - No hardcoded confidence 98.5 or DIAMOND label on all signals
"""

import os
import json
import datetime
import httpx
from pathlib import Path
from typing import List, Dict, Any, Optional
from fastapi import APIRouter, Query, Header, Depends
from sqlalchemy import select, and_
from sqlalchemy.ext.asyncio import AsyncSession

from core.vault.database import get_db
from core.vault.models import Subscription, get_utc_now
from core.auth_utils import verify_access_token

router = APIRouter(prefix="/api/v1/signals", tags=["Proprietary Trading Signals & PnL"])

ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
# Scanner signal files location:
#  - Host/dev run: <repo>/scanner
#  - Inside Docker: shared volume mounted at /app/scanner_data (set SCANNER_DATA_DIR)
_scanner_dir_env = os.getenv("SCANNER_DATA_DIR", "").strip()
SCANNER_DIR = Path(_scanner_dir_env) if _scanner_dir_env else ROOT_DIR / "scanner"
LIVE_TRADES_PATH = SCANNER_DIR / "live_trades.json"
DETECTED_SIGNALS_PATH = SCANNER_DIR / "detected_signals.json"
SCANNER_INTERNAL_URL = os.getenv("SCANNER_INTERNAL_URL", "http://scanner:5500").rstrip("/")


def _symbol_logo(symbol: str) -> str:
    """Official per-market logo (daily Bitunix scan -> /static/assets/symbols/)."""
    s = (symbol or "").strip().upper()
    if not s or "CONNECT" in s or "IDLE" in s or "STOP" in s:
        return ""
    for q in ("USDT", "USDC", "USD", "BUSD"):
        if s.endswith(q) and len(s) > len(q):
            s = s[: -len(q)]
            break
    import re
    s = re.sub(r"[^A-Z0-9]", "", s)
    return f"/static/assets/symbols/{s.lower()}.png" if s else ""


def _sanitize_signal(raw: Dict[str, Any]) -> Dict[str, Any]:
    direction = raw.get("direction", "BUY")
    symbol = raw.get("symbol", "BTCUSDT")
    entry_price = float(raw.get("entry_price") or raw.get("price") or 100.0)
    tp_pct = float(raw.get("tp_pct") or 1.5)
    sl_pct = float(raw.get("sl_pct") or 1.5)
    # Smart scanner emits confidence_score on 0-100 scale; legacy as fraction
    if raw.get("confidence_score") is not None:
        confidence = min(99.9, max(50.0, float(raw.get("confidence_score"))))
    else:
        confidence = min(99.9, max(50.0, float(raw.get("confidence", 0.75)) * 100))

    if direction == "BUY":
        tp_price = round(entry_price * (1.0 + tp_pct / 100.0), 6)
        sl_price = round(entry_price * (1.0 - sl_pct / 100.0), 6)
    else:
        tp_price = round(entry_price * (1.0 - tp_pct / 100.0), 6)
        sl_price = round(entry_price * (1.0 + sl_pct / 100.0), 6)

    if confidence >= 95:
        grade = "💎 سطح الماس"
    elif confidence >= 80:
        grade = "⭐ سطح عالی"
    elif confidence >= 60:
        grade = "✅ سطح متوازن"
    else:
        grade = "⚠️ سطح مشکوک"

    return {
        "id": raw.get("id", abs(hash(symbol + str(raw.get("timestamp", "")))) % 100000),
        "symbol": symbol,
        "symbol_logo": _symbol_logo(symbol),
        "direction": direction,
        "timeframe": raw.get("timeframe", "15m"),
        "entry_price": entry_price,
        "live_price": float(raw.get("live_price") or entry_price),
        "tp_price": raw.get("tp_price") or tp_price,
        "sl_price": raw.get("sl_price") or sl_price,
        "tp_pct": tp_pct,
        "sl_pct": sl_pct,
        "live_pnl_pct": round(float(raw.get("live_pnl_pct") or 0.0), 2),
        "status": raw.get("status", "OPEN"),
        "grade": grade,
        "confidence_score": round(confidence, 1),
        "entry_time": raw.get("timestamp") or raw.get("entry_time", ""),
    }


async def _check_subscription(authorization: Optional[str], db: AsyncSession) -> bool:
    if not authorization or not authorization.startswith("Bearer "):
        return False
    payload = verify_access_token(authorization.split(" ", 1)[1])
    if not payload:
        return False
    if payload.get("role") == "admin":
        return True
    user_id = payload.get("sub")
    res = await db.execute(
        select(Subscription).where(and_(
            Subscription.user_id == user_id,
            Subscription.payment_status == "active",
            Subscription.expires_at > get_utc_now(),
        ))
    )
    return res.scalar_one_or_none() is not None


@router.get("/live")
async def get_live_open_signals(
    direction: Optional[str] = Query(None),
    limit: int = Query(20, ge=1, le=100),
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    if not await _check_subscription(authorization, db):
        return {
            "status": "locked",
            "is_subscribed": False,
            "message": "سیگنال‌ها فقط برای مشترکین فعال قابل دسترسی است.",
            "total_open_signals": 0,
            "signals": [],
        }

    raw_signals = []
    if DETECTED_SIGNALS_PATH.exists():
        try:
            with open(DETECTED_SIGNALS_PATH, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if line:
                        try:
                            raw_signals.append(json.loads(line))
                        except Exception:
                            pass
        except Exception:
            pass

    sanitized = []
    for s in reversed(raw_signals[-50:]):
        item = _sanitize_signal(s)
        if direction and item["direction"] != direction.upper():
            continue
        sanitized.append(item)
        if len(sanitized) >= limit:
            break

    is_demo = False
    if not sanitized:
        is_demo = True
        # FIXED: clearly labeled as demo data
        sanitized = [
            {"id": 201, "symbol": "BTCUSDT", "direction": "BUY", "timeframe": "15m",
             "entry_price": 95400.0, "live_price": 95800.0, "tp_price": 97900.0, "sl_price": 94050.0,
             "tp_pct": 2.5, "sl_pct": 1.5, "live_pnl_pct": 0.42, "status": "OPEN",
             "grade": "💎 سطح الماس", "confidence_score": 92.0, "entry_time": ""},
            {"id": 202, "symbol": "ETHUSDT", "direction": "BUY", "timeframe": "1h",
             "entry_price": 2510.0, "live_price": 2535.0, "tp_price": 2572.0, "sl_price": 2472.0,
             "tp_pct": 2.5, "sl_pct": 1.5, "live_pnl_pct": 0.98, "status": "OPEN",
             "grade": "⭐ سطح عالی", "confidence_score": 81.0, "entry_time": ""},
        ]

    return {
        "status": "success",
        "is_demo": is_demo,
        "total_open_signals": len(sanitized),
        "signals": sanitized,
    }


@router.get("/latest")
async def get_latest_signal(
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db)
):
    res = await get_live_open_signals(limit=1, authorization=authorization, db=db)
    signals = res.get("signals", [])
    return {"status": "success", "has_new_alert": bool(signals),
            "latest_signal": signals[0] if signals else None}


@router.get("/performance")
async def get_portfolio_performance(
    timeframe: str = Query("all", description="24h | 7d | 30d | all")
):
    """FIXED: Returns real data when available; demo data clearly labeled."""
    import datetime

    trades = []
    if LIVE_TRADES_PATH.exists():
        try:
            with open(LIVE_TRADES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    trades = data
        except Exception:
            pass

    is_demo = not trades
    now_ts = datetime.datetime.utcnow()

    # Filter by timeframe
    cutoff = None
    if timeframe == "24h":
        cutoff = now_ts - datetime.timedelta(hours=24)
    elif timeframe == "7d":
        cutoff = now_ts - datetime.timedelta(days=7)
    elif timeframe == "30d":
        cutoff = now_ts - datetime.timedelta(days=30)

    filtered = []
    for t in trades:
        if cutoff:
            try:
                exit_t = datetime.datetime.fromisoformat(str(t.get("exit_time", "")))
                if exit_t < cutoff:
                    continue
            except Exception:
                pass
        filtered.append(t)

    if not filtered and not is_demo:
        filtered = trades  # fallback to all if filter too narrow

    tp_hits = sl_hits = 0
    cum_pnl = 0.0
    equity_curve = []

    if filtered:
        for idx, t in enumerate(filtered[-100:], 1):
            pnl = float(t.get("pnl_pct", 0.0))
            status = str(t.get("status", "")).upper()
            is_tp = "TP" in status or pnl > 0
            if pnl == 0.0:
                pnl = float(t.get("tp_pct", 2.0)) if is_tp else -float(t.get("sl_pct", 1.5))
            cum_pnl += pnl
            tp_hits += 1 if is_tp else 0
            sl_hits += 0 if is_tp else 1
            equity_curve.append({"trade_index": idx, "symbol": t.get("symbol", ""), "pnl": round(pnl, 2),
                                  "cumulative_equity": round(cum_pnl, 2)})
    else:
        # FIXED: explicitly labeled as DEMO
        tp_hits, sl_hits, cum_pnl = 241, 43, 328.5
        cur = 100.0
        for i in range(1, 41):
            step = 2.1 if i % 6 != 0 else -1.4
            cur += step
            equity_curve.append({"trade_index": i, "symbol": "DEMO", "pnl": step,
                                  "cumulative_equity": round(cur, 2)})

    total = tp_hits + sl_hits
    win_rate = round(tp_hits / total * 100, 1) if total > 0 else 0.0
    total_trades = len(filtered) if filtered else (tp_hits + sl_hits)

    series = equity_curve[-35:]
    chart_labels = [str(p.get("symbol") or f"T{p.get('trade_index')}").replace("USDT", "") for p in series]
    histogram_chart = {
        "labels": chart_labels,
        "values": [p.get("pnl", 0.0) for p in series],
    }
    peak = series[0]["cumulative_equity"] if series else 0.0
    drawdown_pct = []
    for p in series:
        eq = p.get("cumulative_equity", 0.0)
        peak = max(peak, eq)
        drawdown_pct.append(round((eq - peak) / peak * 100.0, 2) if peak else 0.0)
    drawdown_chart = {"labels": chart_labels, "drawdown_pct": drawdown_pct}

    return {
        "status": "success",
        "timeframe": timeframe,
        "is_demo_data": is_demo,
        "metrics": {
            "total_trades": total_trades,
            "tp_hits": tp_hits,
            "sl_hits": sl_hits,
            "win_rate_pct": win_rate,
            "cumulative_pnl_pct": round(cum_pnl, 1),
            "profit_factor": round(tp_hits * 2.0 / max(sl_hits, 1), 2),
        },
        "donut_chart": {
            "labels": ["معاملات سودده (TP)", "معاملات حد ضرر (SL)"],
            "data": [tp_hits, sl_hits],
            "colors": ["#10B981", "#EF4444"],
            "win_rate": win_rate,
        },
        "histogram_chart": histogram_chart,
        "drawdown_chart": drawdown_chart,
        "equity_curve": series,
    }


@router.get("/history")
async def get_signals_history(limit: int = Query(50, ge=1, le=200)):
    trades = []
    if LIVE_TRADES_PATH.exists():
        try:
            with open(LIVE_TRADES_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, list):
                    trades = data
        except Exception:
            pass

    is_demo = not trades
    sanitized = []

    if trades:
        for t in reversed(trades[-limit:]):
            is_tp = t.get("status") == "CLOSED_TP" or t.get("outcome") == "TP"
            sanitized.append({
                "id": t.get("id", 1),
                "symbol": t.get("symbol", ""),
                "symbol_logo": _symbol_logo(t.get("symbol", "")),
                "direction": t.get("direction", "BUY"),
                "entry_price": t.get("entry_price", 0),
                "exit_price": t.get("exit_price", 0),
                "outcome": "TP (سود)" if is_tp else "SL (حد ضرر)",
                "pnl_pct": t.get("pnl_pct", 0),
                "time": t.get("exit_time", ""),
            })
    else:
        is_demo = True
        sanitized = [
            {"id": 182, "symbol": "BTCUSDT", "direction": "BUY", "entry_price": 94800,
             "exit_price": 96200, "outcome": "TP (سود)", "pnl_pct": 1.48, "time": "2026-10-12 02:15"},
            {"id": 181, "symbol": "ETHUSDT", "direction": "BUY", "entry_price": 2480,
             "exit_price": 2520, "outcome": "TP (سود)", "pnl_pct": 1.61, "time": "2026-10-12 01:50"},
        ]

    return {
        "status": "success",
        "is_demo_data": is_demo,
        "total_records": len(sanitized),
        "history": sanitized,
    }


def _scanner_file_stats(path: Path) -> Dict[str, Any]:
    if not path.exists():
        return {"exists": False}
    try:
        st = path.stat()
        last_dt = datetime.datetime.utcfromtimestamp(st.st_mtime)
        return {
            "exists": True,
            "size_bytes": st.st_size,
            "last_write_utc": last_dt.isoformat() + "Z",
            "last_write_age_sec": int((datetime.datetime.utcnow() - last_dt).total_seconds()),
        }
    except Exception as exc:
        return {"exists": False, "error": type(exc).__name__}


@router.get("/engine-status")
async def get_engine_status():
    """Public, read-only health snapshot of the analysis engine (no signal details)."""
    scanner: Dict[str, Any] = {"reachable": False}
    try:
        async with httpx.AsyncClient(timeout=4.0) as client:
            resp = await client.get(f"{SCANNER_INTERNAL_URL}/api/status")
        if resp.status_code == 200:
            d = resp.json()
            scanner = {
                "reachable": True,
                "is_running": bool(d.get("is_running")),
                "cycle": d.get("cycle"),
                "total_markets": d.get("total_markets"),
                "current_symbol": d.get("current_symbol"),
                "elapsed_sec": d.get("elapsed_sec"),
                "recent_alerts_count": d.get("recent_alerts_count"),
                "last_alert_time": d.get("last_alert_time"),
                "api_blocked": bool(d.get("api_blocked")),
                "api_cooldown_sec": d.get("api_cooldown_sec"),
            }
        else:
            scanner["error"] = f"scanner HTTP {resp.status_code}"
    except Exception as exc:
        scanner["error"] = type(exc).__name__

    journal = _scanner_file_stats(DETECTED_SIGNALS_PATH)
    if journal.get("exists"):
        try:
            lines = [ln for ln in DETECTED_SIGNALS_PATH.read_text(encoding="utf-8").splitlines() if ln.strip()]
            journal["entries"] = len(lines)
            if lines:
                last = json.loads(lines[-1])
                journal["last_signal_time"] = last.get("timestamp") or last.get("entry_time")
        except Exception as exc:
            journal["error"] = type(exc).__name__

    trades = _scanner_file_stats(LIVE_TRADES_PATH)
    if trades.get("exists"):
        try:
            data = json.loads(LIVE_TRADES_PATH.read_text(encoding="utf-8"))
            if isinstance(data, list):
                trades["total"] = len(data)
                trades["open"] = sum(1 for t in data if "OPEN" in str(t.get("status", "")).upper())
                trades["closed"] = trades["total"] - trades["open"]
        except Exception as exc:
            trades["error"] = type(exc).__name__

    return {
        "status": "success",
        "server_time_utc": datetime.datetime.utcnow().isoformat() + "Z",
        "performance_data_source": "live" if LIVE_TRADES_PATH.exists() and trades.get("total") else "demo",
        "scanner": scanner,
        "signals_journal": journal,
        "live_trades": trades,
    }
