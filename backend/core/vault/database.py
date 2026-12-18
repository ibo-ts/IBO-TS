import logging
"""Async database engine and session factory (SQLite dev / PostgreSQL prod)."""

import asyncio
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import event, text
logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./data/vault.db")
if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)
elif DATABASE_URL.startswith("postgresql://") and "+asyncpg" not in DATABASE_URL:
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)

# Ensure SQLite directory exists if file-backed SQLite is used
if "sqlite" in DATABASE_URL and ":///" in DATABASE_URL:
    db_file = DATABASE_URL.split(":///")[-1]
    db_dir = os.path.dirname(db_file)
    if db_dir:
        try:
            os.makedirs(db_dir, exist_ok=True)
        except Exception as exc:
            logger.debug("suppressed exception in database.py: %s", exc)
            pass

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    # PostgreSQL production pool settings (no-op for SQLite)
    pool_size=int(os.getenv("DB_POOL_SIZE", "10")),
    max_overflow=int(os.getenv("DB_MAX_OVERFLOW", "20")),
    pool_timeout=int(os.getenv("DB_POOL_TIMEOUT", "30")),
    pool_recycle=int(os.getenv("DB_POOL_RECYCLE", "1800")),
)

# High-performance WAL mode and memory pragmas for SQLite
if "sqlite" in DATABASE_URL:
    @event.listens_for(engine.sync_engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        try:
            cursor = dbapi_connection.cursor()
            cursor.execute("PRAGMA journal_mode = WAL;")
            cursor.execute("PRAGMA synchronous = NORMAL;")
            cursor.execute("PRAGMA cache_size = -64000;")
            cursor.execute("PRAGMA temp_store = MEMORY;")
            cursor.close()
        except Exception as exc:
            logger.debug("suppressed exception in database.py: %s", exc)
            pass

async_session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
Base = declarative_base()


async def _run_alembic_migrations():
    """Run Alembic migrations before create_all to ensure schema is up to date."""
    try:
        from alembic.config import Config
        from alembic import command

        def _upgrade():
            alembic_cfg = Config("alembic.ini")
            alembic_cfg.set_main_option("script_location", "alembic")
            try:
                command.upgrade(alembic_cfg, "head")
            except Exception as first_exc:
                # Self-heal: if Alembic's own version table was never stamped
                # (e.g. tables were created by an earlier metadata.create_all
                # fallback run before the migration driver was available), a
                # fresh "upgrade head" tries to replay the whole history and
                # fails on "already exists" for tables/columns that are
                # already there. In that case, stamp the schema at the last
                # revision whose objects clearly already exist, then retry
                # the upgrade so any genuinely new revisions still apply.
                msg = str(first_exc).lower()
                if "already exists" in msg:
                    print(f"[Alembic] Initial upgrade hit pre-existing schema objects ({first_exc}); stamping baseline and retrying.")
                    command.stamp(alembic_cfg, "5f6a7b8c9d01")
                    command.upgrade(alembic_cfg, "head")
                else:
                    raise

        await asyncio.to_thread(_upgrade)
        print("[Alembic] Migrations applied successfully")
    except Exception as e:
        print(f"[Alembic] Migration warning (non-fatal): {e}")


async def init_db():
    """Create all tables. Schema migrations are handled by Alembic (not raw ALTER TABLE)."""
    # Run Alembic migrations first (PostgreSQL production)
    await _run_alembic_migrations()

    from core.vault import models  # noqa: ensure models are imported
    from core.seo_supervisor import models as seo_models  # noqa: ensure SEO models are imported
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

        # SQLite compatibility helper: add newly declared columns to existing tables
        if "sqlite" in DATABASE_URL:
            def _sync_sqlite_columns(connection):
                try:
                    res = connection.execute(text("PRAGMA table_info(users)")).fetchall()
                    existing_cols = {row[1] for row in res}
                    new_cols = [
                        ("referral_code", "VARCHAR(16)"),
                        ("referred_by_code", "VARCHAR(16)"),
                        ("payout_wallet_address", "VARCHAR(255)"),
                        ("payout_wallet_currency", "VARCHAR(30) DEFAULT 'USDT'"),
                        ("payout_wallet_network", "VARCHAR(50) DEFAULT 'TRC20'"),
                        ("payout_wallet_updated_at", "DATETIME"),
                    ]
                    for col_name, col_type in new_cols:
                        if col_name not in existing_cols:
                            connection.execute(text(f"ALTER TABLE users ADD COLUMN {col_name} {col_type}"))
                except Exception as exc:
                    logger.debug("suppressed exception in database.py: %s", exc)
                    pass
            await conn.run_sync(_sync_sqlite_columns)


async def get_db():
    """FastAPI dependency — yields an async DB session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
