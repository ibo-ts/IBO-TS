"""Shared test fixtures: a seeded user with an active subscription."""

import asyncio
import os
from datetime import timedelta

os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./test.db")
os.environ.setdefault("AUTH_SECRET_KEY", "ci-test-auth-secret-key")
os.environ.setdefault("VAULT_MASTER_KEY", "ci-test-vault-master-key")
os.environ.setdefault("ADMIN_LOGS_USER", "admin")
os.environ.setdefault("ADMIN_LOGS_PASS", "testpass")

import pytest
from sqlalchemy import select

from core.auth_utils import create_access_token
from core.vault.database import async_session, init_db
from core.vault.models import Subscription, User, get_utc_now

TEST_USER_ID = "usr_test_ci_001"
TEST_EMAIL = "ci@ibo-ts.test"
TEST_ADMIN_ID = "usr_admin_ci"
TEST_ADMIN_EMAIL = "admin@ibo-ts.test"


async def _seed() -> None:
    await init_db()
    async with async_session() as session:
        user = await session.get(User, TEST_USER_ID)
        if not user:
            session.add(
                User(
                    id=TEST_USER_ID,
                    email=TEST_EMAIL,
                    auth_provider="email_manual",
                    full_name="CI Test User",
                    is_active=True,
                )
            )
            await session.commit()

        # Admin user for admin-only endpoints (admin logs, admin routes)
        admin = await session.get(User, TEST_ADMIN_ID)
        if not admin:
            session.add(
                User(
                    id=TEST_ADMIN_ID,
                    email=TEST_ADMIN_EMAIL,
                    auth_provider="email_manual",
                    full_name="CI Admin",
                    role="admin",
                    is_active=True,
                )
            )
            await session.commit()

        result = await session.execute(
            select(Subscription).where(Subscription.user_id == TEST_USER_ID)
        )
        sub = result.scalars().first()
        if not sub:
            now = get_utc_now()
            session.add(
                Subscription(
                    user_id=TEST_USER_ID,
                    plan_code="1m",
                    plan_title="CI Test Plan",
                    payment_status="active",
                    has_bot_addon=True,
                    starts_at=now,
                    expires_at=now + timedelta(days=30),
                )
            )
            await session.commit()
        elif not sub.has_bot_addon:
            sub.has_bot_addon = True
            await session.commit()


@pytest.fixture(scope="session", autouse=True)
def seed_test_account():
    asyncio.run(_seed())
    yield


@pytest.fixture(scope="session")
def auth_headers() -> dict:
    return {
        "Authorization": f"Bearer {create_access_token(user_id=TEST_USER_ID, email=TEST_EMAIL)}"
    }


@pytest.fixture(scope="session")
def admin_auth_headers() -> dict:
    return {
        "Authorization": f"Bearer {create_access_token(user_id=TEST_ADMIN_ID, email=TEST_ADMIN_EMAIL, role='admin')}"
    }
