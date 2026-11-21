# -*- coding: utf-8 -*-
"""Subscription expiration scanner and automated countdown email notifier.

Periodically inspects all active subscriptions in the database and dispatches
expiration warning notifications (5, 4, 3, 2, and 1 days remaining) using the
Cloudflare-native email transport and Admin Telegram mirroring.
"""

from __future__ import annotations

import asyncio
import datetime
import math
from typing import Set, Tuple
from sqlalchemy import select, and_

from core.vault.database import async_session
from core.vault.models import Subscription, User
from core.email_service import dispatch_expiration_warning_email


# Cache of alerts already sent today to prevent duplicate emails: (sub_id, days_left, YYYY-MM-DD)
_DISPATCHED_CACHE: Set[Tuple[int, int, str]] = set()


def _ensure_aware(dt: datetime.datetime) -> datetime.datetime:
    """Ensure datetime has UTC timezone."""
    if dt is None:
        return datetime.datetime.now(datetime.timezone.utc)
    if dt.tzinfo is None:
        return dt.replace(tzinfo=datetime.timezone.utc)
    return dt.astimezone(datetime.timezone.utc)


async def check_and_notify_expiring_subscriptions() -> int:
    """Scans all active subscriptions and dispatches countdown warning emails.

    Returns the count of warning notifications dispatched during this scan.
    """
    now = datetime.datetime.now(datetime.timezone.utc)
    today_key = now.strftime("%Y-%m-%d")
    dispatched_count = 0

    # Prune old cache entries from previous dates
    stale_keys = [k for k in _DISPATCHED_CACHE if k[2] != today_key]
    for k in stale_keys:
        _DISPATCHED_CACHE.discard(k)

    async with async_session() as session:
        try:
            # Query all active subscriptions joined with their user account
            stmt = (
                select(Subscription, User)
                .join(User, Subscription.user_id == User.id)
                .where(Subscription.payment_status == "active")
            )
            result = await session.execute(stmt)
            rows = result.all()

            for sub, user in rows:
                if not sub.expires_at or not user or not user.email:
                    continue

                expires = _ensure_aware(sub.expires_at)
                delta = expires - now
                total_seconds = delta.total_seconds()

                # If subscription has completely expired, mark as expired
                if total_seconds <= 0:
                    sub.payment_status = "expired"
                    continue

                # Calculate days remaining (1 to 5 days)
                days_left = max(1, math.ceil(total_seconds / 86400.0))

                if 1 <= days_left <= 5:
                    alert_key = (sub.id, days_left, today_key)
                    if alert_key not in _DISPATCHED_CACHE:
                        expires_str = expires.strftime("%Y-%m-%d %H:%M UTC")
                        full_name = user.full_name or user.first_name or ""

                        try:
                            dispatch_expiration_warning_email(
                                to_email=user.email,
                                full_name=full_name,
                                plan_title=sub.plan_title or sub.plan_code,
                                days_left=days_left,
                                expires_at_jalali=expires_str,
                                renew_url="https://ibo-ts.com/pricing",
                            )
                            _DISPATCHED_CACHE.add(alert_key)
                            dispatched_count += 1
                        except Exception as exc:
                            print(f"[SUBSCRIPTION WARNING NOTIFIER ERROR] sub_id={sub.id}: {exc}")

            await session.commit()
        except Exception as e:
            await session.rollback()
            print(f"[SUBSCRIPTION NOTIFIER SCAN ERROR] {e}")

    return dispatched_count


async def run_subscription_expiry_notifier(interval_seconds: int = 21600) -> None:
    """Long-running background service executed within FastAPI lifespan.

    Default scan interval is every 6 hours (21600 seconds).
    Initial warm-up delay is 20 seconds.
    """
    try:
        await asyncio.sleep(20)
        while True:
            try:
                dispatched = await check_and_notify_expiring_subscriptions()
                if dispatched > 0:
                    print(f"[SUBSCRIPTION NOTIFIER] Dispatched {dispatched} expiration warning email(s).")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                print(f"[SUBSCRIPTION NOTIFIER LOOP ERROR] {e}")

            await asyncio.sleep(interval_seconds)
    except asyncio.CancelledError:
        print("[SUBSCRIPTION NOTIFIER] Service stopped gracefully.")

