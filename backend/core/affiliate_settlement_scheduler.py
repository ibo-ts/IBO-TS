from __future__ import annotations
"""Automated Owner Split-Withdrawal (84%/100%) & Daily 23:00 Affiliate Settlement.

- When a payment confirms on Trybit/CryptoCloud:
  * If the buyer was referred by an affiliate: reserve 16% (15% commission + 1% fee buffer)
    in the Trybit merchant balance and immediately withdraw the remaining 84% to the owner's
    USDT TRC20 wallet (`OWNER_PAYOUT_WALLET`).
  * If the buyer has no referrer: immediately withdraw 100% to `OWNER_PAYOUT_WALLET`.
- Every 24h at 23:00 (1 hour before end of day):
  * Compiles the complete list of pending affiliate payouts (wallet, network, amount).
  * Automatically sends payouts via Trybit Withdrawal API (with 13s spacing for Trybit's
    12s rate limit) when `TRYBIT_WITHDRAWAL_API_KEY` is configured.
  * Sends a complete summary report to the owner on Telegram (`notify_admin_telegram`).
"""


import asyncio
import datetime
import logging
import os
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from core.crypto_gateway import execute_trybit_withdrawal
from core.email_service import notify_admin_telegram
from core.vault.database import async_session
from core.vault.models import AffiliatePayout, User, get_utc_now

logger = logging.getLogger(__name__)

AFFILIATE_COMMISSION_PCT = 0.15
AFFILIATE_RESERVE_PCT = 0.16  # 15% affiliate + 1% network fee buffer


def compute_owner_instant_share(gross_usdt: float, has_referrer: bool) -> tuple[float, float]:
    """Return (owner_instant_usdt, affiliate_reserve_usdt)."""
    gross = round(float(gross_usdt), 2)
    if not has_referrer or gross <= 0:
        return gross, 0.0
    reserve = round(gross * AFFILIATE_RESERVE_PCT, 2)
    owner_share = round(max(0.0, gross - reserve), 2)
    return owner_share, reserve


async def dispatch_owner_instant_split(
    *,
    order_id: int,
    gross_usdt: float,
    has_referrer: bool,
) -> dict[str, Any]:
    """Immediately forward owner share (84% if referred, 100% if direct) to owner's TRC20 wallet."""
    owner_wallet = os.getenv("OWNER_PAYOUT_WALLET", "TQa1Tzz3yre7CJE9D2QHioNtPy9hhFkepo").strip()
    owner_network = os.getenv("OWNER_PAYOUT_NETWORK", "TRC20").strip()
    owner_share, reserve = compute_owner_instant_share(gross_usdt, has_referrer)

    if owner_share <= 0:
        return {"ok": False, "owner_share": 0.0, "reserve": reserve, "message": "Zero amount"}

    res = await execute_trybit_withdrawal(
        amount_usdt=owner_share,
        address=owner_wallet,
        network=owner_network,
        currency="USDT",
    )

    split_label = "84% سهم مالک (۱۶٪ رزرو افیلیت)" if has_referrer else "100% سهم مالک (خرید مستقیم)"
    tg_text = (
        f"💸 <b>تقسیم آنی واریزی سفارش #{order_id}</b>\n\n"
        f"💵 <b>مبلغ کل:</b> <code>${gross_usdt:.2f}</code>\n"
        f"🏦 <b>سهم واریزی به شما ({split_label}):</b> <code>${owner_share:.2f}</code>\n"
        f"🛡 <b>رزرو تسویه شبانه افیلیت (16%):</b> <code>${reserve:.2f}</code>\n"
        f"📍 <b>کیف‌پول مقصد (TRC20):</b> <code>{owner_wallet}</code>\n"
        f"⚡ <b>وضعیت ارسال آنی Trybit:</b> {res.message}"
    )
    try:
        await asyncio.to_thread(notify_admin_telegram, tg_text)
    except Exception as exc:
        logger.debug("suppressed exception in affiliate_settlement_scheduler.py: %s", exc)
        pass

    return {
        "ok": res.ok,
        "owner_share": owner_share,
        "reserve": reserve,
        "tx_hash": res.tx_hash,
        "message": res.message,
    }


async def run_daily_affiliate_settlement(
    db: AsyncSession,
    *,
    auto_execute: bool = True,
) -> dict[str, Any]:
    """Compile all pending affiliate payouts, auto-send via Trybit if configured, and notify owner."""
    stmt = (
        select(AffiliatePayout, User)
        .join(User, AffiliatePayout.user_id == User.id)
        .where(AffiliatePayout.status == "pending")
        .order_by(AffiliatePayout.created_at.asc())
    )
    rows = (await db.execute(stmt)).all()

    has_trybit_key = bool(os.getenv("TRYBIT_WITHDRAWAL_API_KEY", "").strip())
    sent_items: list[dict[str, Any]] = []
    manual_items: list[dict[str, Any]] = []
    total_sent = 0.0
    total_manual = 0.0

    for idx, (payout, user) in enumerate(rows):
        wallet = (payout.wallet_address or user.payout_wallet_address or "").strip()
        net = (payout.network or user.payout_wallet_network or "TRC20").strip().upper()
        cur = (payout.currency or user.payout_wallet_currency or "USDT").strip().upper()
        amt = round(float(payout.amount_usdt or 0), 2)
        valid_wallet = bool(wallet and wallet != "PENDING_WALLET_SETUP")

        if auto_execute and has_trybit_key and valid_wallet and amt >= 1.0:
            if idx > 0:
                await asyncio.sleep(13)  # Trybit rate limit: min 12s between withdrawals
            res = await execute_trybit_withdrawal(
                amount_usdt=amt,
                address=wallet,
                network=net,
                currency=cur,
            )
            if res.ok:
                payout.status = "completed"
                payout.tx_hash = res.tx_hash or res.track_id
                payout.note = f"Auto-settled at 23:00 via Trybit ({payout.tx_hash})"
                total_sent = round(total_sent + amt, 2)
                sent_items.append({
                    "payout_id": payout.id,
                    "email": user.email,
                    "wallet": wallet,
                    "network": net,
                    "amount_usdt": amt,
                    "tx_hash": payout.tx_hash,
                })
                continue

        total_manual = round(total_manual + amt, 2)
        manual_items.append({
            "payout_id": payout.id,
            "email": user.email,
            "wallet": wallet if valid_wallet else "MISSING_WALLET",
            "network": net,
            "amount_usdt": amt,
        })

    if sent_items:
        await db.commit()

    # Build 23:00 daily Telegram report
    lines = [
        "🕚 <b>گزارش ۲۴ ساعته تسویه همکاران فروش (۱ ساعت مانده به پایان روز)</b>",
        f"📅 <b>زمان:</b> <code>{get_utc_now().strftime('%Y-%m-%d %H:%M UTC')}</code>",
        f"✅ <b>واریز خودکار انجام‌شده:</b> {len(sent_items)} مورد (<code>${total_sent:.2f} USDT</code>)",
        f"⏳ <b>در انتظار واریز / بررسی:</b> {len(manual_items)} مورد (<code>${total_manual:.2f} USDT</code>)",
        "",
    ]
    if sent_items:
        lines.append("<b>لیست واریزهای خودکار:</b>")
        for item in sent_items[:25]:
            lines.append(
                f"• #{item['payout_id']} | {item['email']} | <code>{item['wallet']}</code> ({item['network']}) → <b>${item['amount_usdt']:.2f}</b>"
            )
        lines.append("")
    if manual_items:
        lines.append("<b>لیست واریزهای نیازمند اقدام شما:</b>")
        for item in manual_items[:30]:
            lines.append(
                f"• #{item['payout_id']} | {item['email']} | <code>{item['wallet']}</code> ({item['network']}) → <b>${item['amount_usdt']:.2f}</b>"
            )

    try:
        await asyncio.to_thread(notify_admin_telegram, "\n".join(lines))
    except Exception as exc:
        logger.debug("suppressed exception in affiliate_settlement_scheduler.py: %s", exc)
        pass

    return {
        "status": "success",
        "auto_sent_count": len(sent_items),
        "auto_sent_usdt": total_sent,
        "pending_manual_count": len(manual_items),
        "pending_manual_usdt": total_manual,
        "sent_items": sent_items,
        "manual_items": manual_items,
    }


async def run_daily_affiliate_scheduler_loop() -> None:
    """Runs once per day at target hour (default 23:00, 1h before end of day)."""
    target_hour = int(os.getenv("AFFILIATE_DAILY_PAYOUT_HOUR", "23"))
    last_run_date: datetime.date | None = None

    while True:
        try:
            now = datetime.datetime.now()
            if now.hour == target_hour and last_run_date != now.date():
                last_run_date = now.date()
                async with async_session() as db:
                    await run_daily_affiliate_settlement(db, auto_execute=True)
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Daily affiliate scheduler loop error: %s", exc)
        await asyncio.sleep(60)
