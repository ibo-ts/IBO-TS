from __future__ import annotations
"""Abandoned Checkout Recovery & Daily Hermes Growth/Ad-Window Telegram Reporter."""


import asyncio
import datetime
import logging
import os

from sqlalchemy import and_, select

from core.email_service import notify_admin_telegram, send_system_email
from core.vault.database import async_session
from core.vault.models import Subscription, User, get_utc_now

logger = logging.getLogger(__name__)


async def run_abandoned_checkout_recovery_once() -> int:
    """Follow up once on pending crypto invoices older than 30 minutes (within 24h)."""
    now = get_utc_now()
    cutoff_min = now - datetime.timedelta(minutes=30)
    cutoff_max = now - datetime.timedelta(hours=24)
    sent_count = 0

    async with async_session() as db:
        stmt = (
            select(Subscription, User)
            .join(User, Subscription.user_id == User.id)
            .where(
                and_(
                    Subscription.payment_status == "pending",
                    Subscription.created_at <= cutoff_min,
                    Subscription.created_at >= cutoff_max,
                )
            )
            .limit(20)
        )
        rows = (await db.execute(stmt)).all()

        for sub, user in rows:
            tx = sub.tx_hash or ""
            if ":reminded" in tx:
                continue
            is_ir = ":ir" in tx
            domain = "ibo-ts.ir" if is_ir else "ibo-ts.com"
            sub.tx_hash = f"{tx}:reminded"
            await db.commit()

            if user.email and "@telegram." not in user.email:
                subject = (
                    "تکمیل خرید اشتراک IBO-TS (لینک پرداخت آنی)"
                    if is_ir
                    else "Complete Your IBO-TS Subscription (Instant Checkout)"
                )
                body = (
                    f"سلام {user.full_name or 'کاربر گرامی'}،\n\n"
                    f"سفارش #{sub.id} ({sub.plan_title}) هنوز تکمیل نشده است. "
                    f"برای فعال‌سازی آنی، از لینک زیر اقدام کنید:\nhttps://{domain}/pricing\n"
                    if is_ir
                    else f"Hi {user.full_name or 'Trader'},\n\n"
                    f"Your order #{sub.id} ({sub.plan_title}) is still pending. "
                    f"Complete your instant checkout here:\nhttps://{domain}/pricing\n"
                )
                try:
                    await asyncio.to_thread(
                        send_system_email,
                        user.email,
                        subject,
                        body,
                        f"<p>{body.replace(chr(10), '<br/>')}</p>",
                        f"billing@{domain}",
                    )
                    sent_count += 1
                except Exception as exc:
                    logger.debug("suppressed exception in growth_automation.py: %s", exc)
                    pass

    if sent_count > 0:
        try:
            await asyncio.to_thread(
                notify_admin_telegram,
                f"🛒 <b>پیگیری سبد رهاشده:</b> {sent_count} یادآور پرداخت برای سفارش‌های معوق ارسال شد.",
            )
        except Exception as exc:
            logger.debug("suppressed exception in growth_automation.py: %s", exc)
            pass
    return sent_count


async def send_daily_hermes_growth_telegram() -> None:
    """Send daily live GA4 + Search Console + Cloudflare growth summary to admin Telegram."""
    try:
        from core.seo_geo_optimizer import generate_live_analytics_growth_plan

        plan = await generate_live_analytics_growth_plan(days=7)
        lines = ["📈 <b>گزارش روزانه رشد ارگانیک و تبلیغات هرمس (۷ روز اخیر)</b>"]
        for rec in plan.get("recommendations") or []:
            lines.append(
                f"\n🌐 <b>{rec['domain']}</b>\n"
                f"• بازدید یکتا (CF): <code>{rec['cloudflare_uniques']}</code> | درخواست: <code>{rec['cloudflare_requests']}</code>\n"
                f"• سشن GA4: مستقیم <code>{rec['ga4_direct_sessions']}</code> | ارگانیک <code>{rec['ga4_organic_sessions']}</code>\n"
                f"• کشورهای برتر: <code>{', '.join(rec['top_countries']) or '-'}</code>"
            )
        await asyncio.to_thread(notify_admin_telegram, "\n".join(lines))
    except Exception as exc:
        logger.warning("Daily Hermes growth Telegram report error: %s", exc)


async def run_growth_automation_loop() -> None:
    """Runs abandoned-checkout recovery every 30m and Hermes growth report daily at 10:00."""
    last_report_date: datetime.date | None = None
    target_hour = int(os.getenv("HERMES_GROWTH_REPORT_HOUR", "10"))

    while True:
        try:
            await run_abandoned_checkout_recovery_once()
            now = datetime.datetime.now()
            if now.hour == target_hour and last_report_date != now.date():
                last_report_date = now.date()
                await send_daily_hermes_growth_telegram()
        except asyncio.CancelledError:
            raise
        except Exception as exc:
            logger.warning("Growth automation loop error: %s", exc)
        await asyncio.sleep(1800)

