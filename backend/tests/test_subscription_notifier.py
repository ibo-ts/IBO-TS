# -*- coding: utf-8 -*-
"""Tests for the automated subscription expiration notifier."""

import datetime
import pytest
from unittest.mock import patch

from core import subscription_notifier
from core.vault.models import Subscription, User
from core.vault.database import async_session, init_db


@pytest.mark.asyncio
async def test_subscription_notifier_scan():
    await init_db()

    now = datetime.datetime.now(datetime.timezone.utc)
    test_user_id = f"test_usr_{int(now.timestamp())}"
    test_email = f"{test_user_id}@example.com"

    # Create user and active subscription expiring in 3 days
    async with async_session() as session:
        user = User(
            id=test_user_id,
            email=test_email,
            full_name="Tester Expiry",
            is_active=True,
        )
        session.add(user)
        await session.flush()

        sub = Subscription(
            user_id=test_user_id,
            plan_code="1m",
            plan_title="VIP 1-Month Signals",
            payment_status="active",
            starts_at=now - datetime.timedelta(days=27),
            expires_at=now + datetime.timedelta(days=3),
        )
        session.add(sub)
        await session.commit()
        sub_id = sub.id

    dispatched = []

    def mock_dispatch(to_email, full_name, plan_title, days_left, expires_at_jalali, renew_url=""):
        dispatched.append({
            "to": to_email,
            "days_left": days_left,
            "plan": plan_title,
        })
        return True

    subscription_notifier._DISPATCHED_CACHE.clear()

    with patch("core.subscription_notifier.dispatch_expiration_warning_email", side_effect=mock_dispatch):
        count = await subscription_notifier.check_and_notify_expiring_subscriptions()
        assert count >= 1
        assert any(d["to"] == test_email and d["days_left"] == 3 for d in dispatched)

        # Second run on the same day should NOT send duplicate email
        count_second = await subscription_notifier.check_and_notify_expiring_subscriptions()
        assert count_second == 0

