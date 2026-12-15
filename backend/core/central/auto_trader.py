from __future__ import annotations
"""
Auto-Trader Execution Worker.
=============================
Bridges scanner signals with user vault credentials and execution engine.
Watches scanner output (detected_signals.json) and executes real trades
for active subscribers with bot_enabled = True.

Design & Safety:
  - Idempotent: Never executes the same signal twice for the same user.
  - Fail-safe: A failure on one user/exchange does not block others.
  - Risk-managed: Honors user capital_allocation_pct (default 1%).
  - Persistence: State of executed signals saved to disk across restarts.
"""

import asyncio
import json
import logging
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Set

from sqlalchemy import and_, select
from sqlalchemy.ext.asyncio import AsyncSession

from core.models import MarketType, OrderSide, OrderType
from core.central.execution_service import CentralExecutionService
from core.vault.database import async_session
from core.vault.models import (
    Subscription,
    User,
    UserExchangeCredential,
    UserTradingSettings,
    VaultAuditLog,
    get_utc_now,
    ensure_aware,
)
from core.vault.service import VaultService
from exchanges.registry import create_exchange_instance

logger = logging.getLogger("ibo.autotrader")

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
DEFAULT_DATA_DIR = REPO_ROOT / "data"
DEFAULT_SCANNER_DIR = REPO_ROOT / "scanner_data" if (REPO_ROOT / "scanner_data").is_dir() else REPO_ROOT / "scanner"

ENABLED = os.getenv("AUTOTRADE_ENABLED", "1").lower() in ("1", "true", "yes")
SCANNER_DIR = Path(os.getenv("SCANNER_DATA_DIR", "").strip() or str(DEFAULT_SCANNER_DIR))
JOURNAL_PATH = SCANNER_DIR / "detected_signals.json"
DATA_DIR = Path(os.getenv("DATA_DIR", "").strip() or str(DEFAULT_DATA_DIR))
DATA_DIR.mkdir(parents=True, exist_ok=True)
STATE_PATH = Path(os.getenv("AUTOTRADE_STATE_FILE", "").strip() or str(DATA_DIR / "autotrade_state.json"))
POLL_SECONDS = max(3, int(os.getenv("AUTOTRADE_POLL_SECONDS", "6")))
KILL_SWITCH = os.getenv("AUTOTRADE_KILL_SWITCH", "0").lower() in ("1", "true", "yes")
MAX_DAILY_LOSS_PCT = float(os.getenv("AUTOTRADE_MAX_DAILY_LOSS_PCT", "-5.0"))
_daily_loss_date: str = ""
_daily_loss_pct: float = 0.0

_state_lock = asyncio.Lock()

IRANIAN_EXCHANGES = {
    "nobitex", "ramzinex", "bitpin", "abantether", "bit24",
    "arzplus", "bitbarg", "okexchange", "rastin",
}


def log(msg: str) -> None:
    print(f"[autotrader] {msg}", flush=True)


def _load_state() -> Dict[str, Any]:
    try:
        if STATE_PATH.exists():
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
    except Exception as exc:
        log(f"state load warning: {exc}")
    return {"executed": {}}  # {signal_key: [user_ids]}


def _save_state(state: Dict[str, Any]) -> None:
    try:
        STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp = f"{STATE_PATH}.tmp"
        Path(tmp).write_text(json.dumps(state), encoding="utf-8")
        os.replace(tmp, STATE_PATH)
    except Exception as exc:
        log(f"state save failed: {exc}")


def _signal_key(sig: Dict[str, Any]) -> str:
    sig_id = sig.get("id")
    if sig_id:
        return str(sig_id)
    symbol = sig.get("symbol", "")
    ts = sig.get("timestamp") or sig.get("entry_time") or 0
    tf = sig.get("timeframe", "")
    return f"{symbol}_{tf}_{ts}"


def _register_daily_pnl(pnl_pct: float) -> None:
    """Track realized PnL for the daily loss circuit breaker."""
    global _daily_loss_date, _daily_loss_pct
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if today != _daily_loss_date:
        _daily_loss_date = today
        _daily_loss_pct = 0.0
    _daily_loss_pct += float(pnl_pct or 0.0)
    log(f"daily realized pnl updated: {_daily_loss_pct:.2f}%")

def _read_recent_signals(limit: int = 20) -> List[Dict[str, Any]]:
    from core.central.signal_bus import SignalBus
    return SignalBus.get_recent_signals(limit=limit)


async def _get_active_bot_traders(db: AsyncSession) -> List[Dict[str, Any]]:
    """Returns users with active subscription, configured credentials, and bot_enabled == True."""
    now = get_utc_now()
    stmt = (
        select(UserTradingSettings, Subscription)
        .join(Subscription, Subscription.user_id == UserTradingSettings.user_id)
        .where(
            and_(
                UserTradingSettings.bot_enabled == True,
                Subscription.payment_status == "active",
                Subscription.has_bot_addon == True,
            )
        )
    )
    result = await db.execute(stmt)
    rows = result.all()

    active_traders = []
    for setting, sub in rows:
        expires = ensure_aware(sub.expires_at)
        if not expires or expires <= now:
            continue
        active_traders.append({
            "user_id": setting.user_id,
            "exchange_id": setting.exchange_id,
            "capital_allocation_pct": setting.capital_allocation_pct or 1,
            "market_type": setting.market_type or "futures",
            "auto_convert_to_usdt": setting.auto_convert_to_usdt,
        })
    return active_traders


async def _calculate_order_quantity(
    db: AsyncSession,
    user_id: str,
    exchange_id: str,
    entry_price: float,
    capital_pct: int,
    market_type: MarketType,
    sl_pct: Optional[float] = None,
    leverage: Optional[int] = None,
) -> float:
    """Calculates order quantity based on available USDT and equity-risk budget."""
    try:
        creds = await VaultService.get_decrypted_credentials(db, user_id, exchange_id)
        ex = create_exchange_instance(exchange_id, credentials=creds)
        async with ex:
            balances = await ex.fetch_balance(market_type=market_type)
            usdt_bal = next(
                (b.free for b in balances.balances if b.asset.upper() == "USDT"),
                0.0
            )

        if usdt_bal <= 0 and exchange_id in IRANIAN_EXCHANGES:
            toman_bal = next(
                (b.free for b in balances.balances if b.asset.upper() in ("IRT", "TOMAN")),
                0.0
            )
            if toman_bal <= 0:
                rial_bal = next(
                    (b.free for b in balances.balances if b.asset.upper() in ("RLS", "IRR", "RIAL")),
                    0.0
                )
                toman_bal = rial_bal / 10.0
            if toman_bal > 0:
                try:
                    from core.market_service import get_live_usdt_toman_rate
                    rate_info = await get_live_usdt_toman_rate()
                    rate = float(rate_info.get("usdt_toman", 65000)) or 65000.0
                except Exception as exc:
                    logger.debug("suppressed exception in auto_trader.py: %s", exc)
                    rate = 65000.0
                usdt_bal = toman_bal / rate

        # No fabricated fallback: if the balance is unavailable we must NOT
        # place an order on uncertain state.
        if usdt_bal <= 0:
            logger.warning(
                f"No USDT or Toman balance reported for {user_id}/{exchange_id}; skipping auto-order"
            )
            return 0.0

        allocated_margin = usdt_bal * (max(1, min(capital_pct, 100)) / 100.0)
        if market_type != MarketType.FUTURES:
            eff_lev = 1
        elif leverage and int(leverage) >= 1:
            eff_lev = int(leverage)
        elif sl_pct and float(sl_pct) > 0:
            eff_lev = max(1, min(20, int(45.0 // max(float(sl_pct), 0.5))))
        else:
            eff_lev = 10

        notional = allocated_margin * eff_lev
        if sl_pct and float(sl_pct) > 0:
            max_risk_pct = float(os.getenv("AUTOTRADE_MAX_RISK_PCT", "5.0") or 5.0)
            risk_budget_usdt = usdt_bal * (max(0.5, min(max_risk_pct, 25.0)) / 100.0)
            risk_bounded_notional = risk_budget_usdt / (max(float(sl_pct), 0.25) / 100.0)
            notional = min(notional, risk_bounded_notional)

        qty = notional / max(entry_price, 0.000001)
        return round(qty, 4)
    except Exception as e:
        logger.warning(
            f"Quantity calculation failed for {user_id}/{exchange_id}: {e}; skipping auto-order"
        )
        # Never trade on uncertain state — skip this user/signal pair.
        return 0.0


async def _process_signal(
    db: AsyncSession,
    sig: Dict[str, Any],
    traders: List[Dict[str, Any]],
    executed_map: Dict[str, List[str]],
) -> None:
    sig_key = _signal_key(sig)
    already_executed_entries = set(executed_map.get(sig_key, []))

    symbol = str(sig.get("symbol", "")).strip()
    direction_str = str(sig.get("direction", "")).upper()
    entry_price = float(sig.get("entry_price") or sig.get("price") or 0.0)
    raw_sl = sig.get("sl_pct")
    sl_pct_val = float(raw_sl) if raw_sl not in (None, "", 0, 0.0) else None
    grade_str = str(sig.get("grade", "") or "").upper()

    if not symbol or entry_price <= 0:
        return

    # Skip explicitly weak/noisy signal grades unless explicitly unlocked
    if grade_str and not os.getenv("AUTOTRADE_ALLOW_ALL_GRADES", ""):
        if "SUSPICIOUS" in grade_str or "BALANCED" in grade_str:
            log(f"signal {sig_key}: skipped non-elite grade '{sig.get('grade')}' for {symbol}")
            return

    # Only trade explicitly recognized directions — never default to SELL.
    if direction_str in ("BUY", "LONG"):
        side = OrderSide.BUY
    elif direction_str in ("SELL", "SHORT"):
        side = OrderSide.SELL
    else:
        log(
            f"signal {sig_key}: unrecognized direction '{direction_str}' for {symbol}; skipping"
        )
        return

    for trader in traders:
        user_id = trader["user_id"]
        exchange_id = trader["exchange_id"]
        exec_entry = f"{user_id}:{exchange_id}"
        if exec_entry in already_executed_entries or user_id in already_executed_entries:
            continue

        is_iranian = exchange_id in IRANIAN_EXCHANGES

        # Iranian exchanges operate strictly on SPOT BUY for automated signals
        if is_iranian and side != OrderSide.BUY:
            continue

        req_market_type = MarketType.SPOT if is_iranian else MarketType(trader["market_type"])
        safe_lev = (
            max(1, min(20, int(45.0 // max(sl_pct_val, 0.5))))
            if (req_market_type == MarketType.FUTURES and sl_pct_val)
            else None
        )

        try:
            qty = await _calculate_order_quantity(
                db,
                user_id=user_id,
                exchange_id=exchange_id,
                entry_price=entry_price,
                capital_pct=trader["capital_allocation_pct"],
                market_type=req_market_type,
                sl_pct=sl_pct_val,
                leverage=safe_lev,
            )

            if not qty or qty <= 0:
                log(f"skipped auto-order for {user_id} on {exchange_id}: quantity is {qty} (insufficient capital or credentials)")
                # Do not permanently lock this exchange for the signal; funds/creds may become available.
                continue

            res = await CentralExecutionService.execute_user_order(
                session=db,
                user_id=user_id,
                exchange_id=exchange_id,
                symbol=symbol,
                side=side,
                quantity=qty,
                order_type=OrderType.MARKET,
                price=entry_price,
                market_type=req_market_type,
                leverage=safe_lev,
                sl_pct=sl_pct_val,
            )

            log(f"executed order for {user_id} on {exchange_id}: {side.value.upper()} {qty} {symbol}")

            # Audit record
            audit = VaultAuditLog(
                user_id=user_id,
                exchange_id=exchange_id,
                action="AUTO_EXECUTE",
                details=json.dumps({
                    "signal_key": sig_key,
                    "symbol": symbol,
                    "side": side.value,
                    "quantity": qty,
                    "price": entry_price,
                    "order_id": getattr(res, "order_id", ""),
                }),
                timestamp=get_utc_now(),
            )
            db.add(audit)
            await db.commit()

            # Mark executed for this user+exchange pair
            if sig_key not in executed_map:
                executed_map[sig_key] = []
            executed_map[sig_key].append(exec_entry)
            already_executed_entries.add(exec_entry)

        except Exception as exc:
            log(f"auto-order failed for user {user_id} on {exchange_id}: {exc}")
            await db.rollback()


async def _tick(state: Optional[Dict[str, Any]] = None, first_run: bool = False) -> None:
    global _daily_loss_date, _daily_loss_pct
    if KILL_SWITCH:
        log("auto-trader kill switch active; halting new executions")
        return
    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    if today != _daily_loss_date:
        _daily_loss_date = today
        _daily_loss_pct = 0.0
    if MAX_DAILY_LOSS_PCT < 0 and _daily_loss_pct <= MAX_DAILY_LOSS_PCT:
        log(f"daily loss limit reached ({_daily_loss_pct:.2f}% <= {MAX_DAILY_LOSS_PCT}%); halting new executions")
        return

    signals = _read_recent_signals(limit=15)
    if not signals:
        return

    async with _state_lock:
        state = _load_state()
        executed_map = state.setdefault("executed", {})

        # On very first run, seed existing signals as seen so old history is not traded
        if first_run:
            for s in signals:
                executed_map.setdefault(_signal_key(s), ["_first_run_seed"])
            _save_state(state)
            log(f"first run: initialized {len(signals)} signals as history baseline")
            return

        async with async_session() as db:
            traders = await _get_active_bot_traders(db)
            if traders:
                for sig in signals:
                    status = str(sig.get("status", "OPEN")).upper()
                    if status != "OPEN":
                        continue
                    await _process_signal(db, sig, traders, executed_map)

        # Prune state if too large (> 1000 keys)
        if len(executed_map) > 1000:
            keys_to_keep = list(executed_map.keys())[-500:]
            state["executed"] = {k: executed_map[k] for k in keys_to_keep}

        _save_state(state)


async def on_new_signal(sig: Dict[str, Any]) -> None:
    """Instant in-memory signal consumer callback (< 1ms execution)."""
    if not ENABLED:
        return
    status = str(sig.get("status", "OPEN")).upper()
    if status != "OPEN":
        return
    try:
        async with _state_lock:
            state = _load_state()
            executed_map = state.setdefault("executed", {})
            sig_k = _signal_key(sig)
            already_executed_set = set(executed_map.get(sig_k, []))

            async with async_session() as db:
                traders = await _get_active_bot_traders(db)
                # Filter only traders who have not executed this signal yet
                pending_traders = [
                    t for t in traders
                    if f"{t['user_id']}:{t['exchange_id']}" not in already_executed_set
                    and t["user_id"] not in already_executed_set
                ]
                if pending_traders:
                    await _process_signal(db, sig, pending_traders, executed_map)
                    _save_state(state)
    except Exception as exc:
        log(f"instant signal dispatch error: {exc}")


async def run_forever() -> None:
    """Continuous background loop started in FastAPI lifespan."""
    if not ENABLED:
        log("disabled by configuration (AUTOTRADE_ENABLED=0)")
        return

    from core.central.signal_bus import SignalBus
    await SignalBus.start_background_writer()
    SignalBus.subscribe(on_new_signal)

    async with _state_lock:
        state = _load_state()
        first_run = not bool(state.get("executed"))
        log(f"started · in-memory bus active · poll={POLL_SECONDS}s · active state entries={len(state.get('executed', {}))}")

    while True:
        try:
            await _tick(first_run=first_run)
            first_run = False
        except asyncio.CancelledError:
            log("stopped (task cancelled)")
            break
        except Exception as exc:
            log(f"tick error: {exc}")
        await asyncio.sleep(POLL_SECONDS)

