"""One-off: create/upgrade the schema and seed defaults, then exit.

Use this when the API runs in `api` role (e.g. Vercel) where migrations are
deliberately not run on cold start:

    cd backend && python tools/migrate.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.vault.database import init_db, async_session  # noqa: E402
from core.vault.seed import seed_default_data  # noqa: E402


async def main() -> None:
    await init_db()
    async with async_session() as session:
        await seed_default_data(session)
    print("migrate: schema is up to date and defaults are seeded")


if __name__ == "__main__":
    asyncio.run(main())
