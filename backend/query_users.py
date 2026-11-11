"""Query users and subscriptions from the IBO-TS SQLite database."""
import asyncio
import os
import sys

# Ensure backend is on the path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from sqlalchemy import select, func
from core.vault.database import async_session
from core.vault.models import User, Subscription


async def main():
    total_users = 0
    total_subs = 0
    user_emails = []
    sub_emails = []

    async with async_session() as session:
        # Count all users
        res = await session.execute(select(func.count(User.id)))
        total_users = res.scalar() or 0

        # List all user emails
        res = await session.execute(select(User.email).order_by(User.email))
        user_emails = [row[0] for row in res.all()]

        # Count subscriptions (distinct users with at least one subscription)
        res = await session.execute(
            select(func.count(func.distinct(Subscription.user_id)))
        )
        total_subs = res.scalar() or 0

        # List emails of users who have subscriptions
        res = await session.execute(
            select(User.email)
            .join(Subscription, Subscription.user_id == User.id)
            .distinct()
            .order_by(User.email)
        )
        sub_emails = [row[0] for row in res.all()]

    print("=" * 60)
    print("IBO-TS Database Report")
    print("=" * 60)
    print(f"Total users: {total_users}")
    print(f"Total subscribed users (distinct): {total_subs}")
    print(f"Non-subscribed users: {total_users - total_subs}")
    print("=" * 60)

    print("\n--- All User Emails ---")
    for i, email in enumerate(user_emails, 1):
        marker = " [SUBSCRIBED]" if email in sub_emails else ""
        print(f"{i:3d}. {email}{marker}")

    print("\n--- Subscribed User Emails ---")
    for i, email in enumerate(sub_emails, 1):
        print(f"{i:3d}. {email}")

    print("=" * 60)
    print(f"SUMMARY: {total_users} users total | {total_subs} subscribed | {total_users - total_subs} not subscribed")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
