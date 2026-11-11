"""Query subscribed users with their email and password_hash from the DB."""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import select
from core.vault.database import async_session
from core.vault.models import User, Subscription


async def main():
    async with async_session() as session:
        res = await session.execute(
            select(User.email, User.password_hash, User.role, User.is_active)
            .join(Subscription, Subscription.user_id == User.id)
            .distinct()
            .order_by(User.email)
        )
        rows = res.all()

    print("=" * 70)
    print("Karbar-ha-ye eshterak-dar (email + password_hash)")
    print("=" * 70)
    for i, (email, pwd_hash, role, is_active) in enumerate(rows, 1):
        print(f"{i}. Email: {email}")
        print(f"   Password_hash: {pwd_hash}")
        print(f"   Role: {role} | Active: {is_active}")
        print("-" * 70)

    print(f"\nKollan: {len(rows)} karbar eshterak-dar")
    print("\nNote: Password ha dar database zakhire shode ast (hashed),")
    print("nemitonam rahte-sade (plain text) ra bezaram. agar rahte-sade")
    print("microji, bayad reset password koni.")


if __name__ == "__main__":
    asyncio.run(main())
