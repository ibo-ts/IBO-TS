#!/usr/bin/env python3
"""
Create (or repair) the Myket review test account.

Usage (inside the backend container / repo root):
    python3 tools/create_test_user.py

The script is idempotent:
  * creates or updates the user with a verified email + hashed password
  * attaches an active 1-year subscription with the bot add-on
  * prints a verification summary (login check included)

Environment:
  DATABASE_URL  — defaults to sqlite+aiosqlite:///./data/vault.db
                  (matches backend/core/vault/database.py)
"""
from __future__ import annotations

import asyncio
import datetime
import os
import sys

# Make `backend/` importable when running from the repo root.
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))

from sqlalchemy import delete, select  # noqa: E402
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine  # noqa: E402

from core.auth_utils import hash_password, verify_password  # noqa: E402
from core.vault.models import Base, Subscription, User  # noqa: E402

EMAIL = "myket@ibo-ts.com"
PASSWORD = "Amyket@ibo-ts.commyket@ibo-ts.comA"
FULL_NAME = "Myket Reviewer"
PLAN_CODE = "1y"
PLAN_TITLE = "اشتراک سالانه صندوق‌های سرمایه‌گذاری و ولث (افتتاحیه)"
DAYS = 365

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/vault.db")


async def main() -> int:
    engine = create_async_engine(DATABASE_URL, echo=False, future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    Session = async_sessionmaker(engine, expire_on_commit=False)
    async with Session() as db:
        now = datetime.datetime.now(datetime.timezone.utc)

        # ── user ────────────────────────────────────────────────
        res = await db.execute(select(User).where(User.email == EMAIL))
        user = res.scalar_one_or_none()
        if user is None:
            user = User(
                id=f"usr_myket_{int(now.timestamp())}",
                email=EMAIL,
                auth_provider="email_manual",
                full_name=FULL_NAME,
                password_hash=hash_password(PASSWORD),
                role="user",
                is_verified=True,
                is_active=True,
            )
            db.add(user)
            print(f"[+] user created: {EMAIL}")
        else:
            user.password_hash = hash_password(PASSWORD)
            user.full_name = FULL_NAME
            user.is_verified = True
            user.is_active = True
            print(f"[~] user updated: {EMAIL}")

        await db.flush()

        # ── subscription: exactly one active 1y + bot add-on ───
        await db.execute(
            delete(Subscription).where(Subscription.user_id == user.id)
        )
        sub = Subscription(
            user_id=user.id,
            plan_code=PLAN_CODE,
            plan_title=PLAN_TITLE,
            has_bot_addon=True,
            price_usdt="0.0",
            price_toman=0,
            payment_method="myket",
            tx_hash="MYKEY-REVIEW-TEST",
            payment_status="active",
            starts_at=now,
            expires_at=now + datetime.timedelta(days=DAYS),
        )
        db.add(sub)
        await db.commit()

        # ── verification ───────────────────────────────────────
        await db.refresh(user)
        await db.refresh(sub)
        ok_pw = verify_password(user.password_hash, PASSWORD)
        print("=" * 58)
        print("ACCOUNT VERIFICATION")
        print("=" * 58)
        print(f"email            : {user.email}")
        print(f"password match   : {ok_pw}")
        print(f"is_verified      : {user.is_verified}")
        print(f"is_active        : {user.is_active}")
        print(f"role             : {user.role}")
        print(f"plan_code        : {sub.plan_code}")
        print(f"has_bot_addon    : {sub.has_bot_addon}")
        print(f"payment_status   : {sub.payment_status}")
        print(f"expires_at (UTC) : {sub.expires_at.isoformat()}")
        print("=" * 58)
        print("RESULT:", "OK ✅" if (ok_pw and user.is_verified and sub.payment_status == "active") else "FAILED ❌")
        return 0 if (ok_pw and user.is_verified and sub.payment_status == "active") else 1


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
