"""Async SQLite database engine and session factory."""

import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/vault.db")

engine = create_async_engine(DATABASE_URL, echo=False, future=True)
async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def init_db():
    """Create all tables + additive column migrations for existing DBs."""
    from core.vault import models  # noqa: ensure models are imported
    from sqlalchemy import inspect as sa_inspect, text
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # Additive migration: older deployments predate these columns.
        def _users_columns(sync_conn):
            try:
                return [c["name"] for c in sa_inspect(sync_conn).get_columns("users")]
            except Exception:
                return []

        cols = await conn.run_sync(_users_columns)
        for name, ddl in (
            ("first_name", "VARCHAR(128)"),
            ("last_name", "VARCHAR(128)"),
            ("avatar_url", "VARCHAR(512)"),
        ):
            if cols and name not in cols:
                await conn.execute(text(f"ALTER TABLE users ADD COLUMN {name} {ddl}"))


async def get_db():
    """FastAPI dependency — yields an async DB session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
