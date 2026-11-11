"""Query users with ACTIVE subscription + ACTIVE bot auto-trader extension."""
import asyncio
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import select, and_, or_
from core.vault.database import async_session
from core.vault.models import User, Subscription, UserTradingSettings


async def main():
    now = datetime.now(timezone.utc)

    async with async_session() as session:
        # Users with active subscription AND bot addon enabled (subscription level)
        res = await session.execute(
            select(User.email, User.password_hash, Subscription.plan_title,
                   Subscription.payment_status, Subscription.has_bot_addon,
                   Subscription.expires_at)
            .join(Subscription, Subscription.user_id == User.id)
            .where(
                and_(
                    Subscription.payment_status == "active",
                    Subscription.expires_at > now,
                    Subscription.has_bot_addon == True,
                )
            )
            .order_by(User.email)
        )
        sub_bot_rows = res.all()

        # Users with active subscription AND bot_enabled in trading settings
        res = await session.execute(
            select(User.email, User.password_hash, Subscription.plan_title,
                   Subscription.payment_status, Subscription.has_bot_addon,
                   UserTradingSettings.bot_enabled, Subscription.expires_at)
            .join(Subscription, Subscription.user_id == User.id)
            .join(UserTradingSettings, UserTradingSettings.user_id == User.id)
            .where(
                and_(
                    Subscription.payment_status == "active",
                    Subscription.expires_at > now,
                    UserTradingSettings.bot_enabled == True,
                )
            )
            .order_by(User.email)
        )
        settings_bot_rows = res.all()

    # Merge unique emails (normalize both tuples to same length: email, pwd_hash,
    # plan_title, pay_status, has_bot_addon, bot_enabled, expires_at)
    seen = set()
    results = []
    for row in sub_bot_rows:
        # sub_bot_rows: email, pwd_hash, plan_title, pay_status, has_bot_addon, expires_at
        email, pwd_hash, plan_title, pay_status, has_bot_addon, expires_at = row
        results.append((email, pwd_hash, plan_title, pay_status, has_bot_addon,
                        False, expires_at))
    for row in settings_bot_rows:
        # settings_bot_rows: email, pwd_hash, plan_title, pay_status, has_bot_addon, bot_enabled, expires_at
        email, pwd_hash, plan_title, pay_status, has_bot_addon, bot_enabled, expires_at = row
        results.append((email, pwd_hash, plan_title, pay_status, has_bot_addon,
                        bot_enabled, expires_at))

    # Deduplicate by email (keep first occurrence)
    seen = set()
    unique_results = []
    for r in results:
        if r[0] not in seen:
            seen.add(r[0])
            unique_results.append(r)
    results = unique_results

    print("=" * 75)
    print("Karbar-ha-ye: ESHERAK-E FAAL + BOT AUTO TRADER-E FAAL")
    print("=" * 75)
    print(f"Kollan: {len(results)} karbar")
    print("-" * 75)
    for i, (email, pwd_hash, plan_title, pay_status, has_bot_addon,
            bot_enabled, expires_at) in enumerate(results, 1):
        bot_src = []
        if has_bot_addon:
            bot_src.append("has_bot_addon=True (subscription)")
        if bot_enabled:
            bot_src.append("bot_enabled=True (trading settings)")
        print(f"{i}. Email: {email}")
        print(f"   Password_hash: {pwd_hash}")
        print(f"   Plan: {plan_title} | Status: {pay_status}")
        print(f"   Expires: {expires_at}")
        print(f"   Bot source: {' | '.join(bot_src) if bot_src else '-'}")
        print("-" * 75)

    if not results:
        print("Hich karbari yaft nashod (eshterak-e faal + bot-e faal).")


if __name__ == "__main__":
    asyncio.run(main())
