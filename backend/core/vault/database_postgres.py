"""
PostgreSQL Migration Configuration
===================================
Production-ready PostgreSQL setup with asyncpg, connection pooling,
and migration scripts.
"""

import os
from pathlib import Path
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy.pool import NullPool

# Base directory
BASE_DIR = Path(__file__).resolve().parent.parent

# PostgreSQL Configuration
POSTGRES_HOST = os.getenv("POSTGRES_HOST", "localhost")
POSTGRES_PORT = int(os.getenv("POSTGRES_PORT", "5432"))
POSTGRES_DB = os.getenv("POSTGRES_DB", "ibo_ts")
POSTGRES_USER = os.getenv("POSTGRES_USER", "ibo_ts")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "")

# Build connection URLs
ASYNC_DATABASE_URL = (
    f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

SYNC_DATABASE_URL = (
    f"postgresql+psycopg2://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

# Fallback to SQLite for development
DATABASE_URL = os.getenv("DATABASE_URL", ASYNC_DATABASE_URL)

# Engine Configuration
engine = create_async_engine(
    DATABASE_URL,
    echo=os.getenv("APP_ENV", "").lower() != "production",
    pool_size=20,
    max_overflow=10,
    pool_timeout=30,
    pool_recycle=1800,
    pool_pre_ping=True,
    poolclass=NullPool if "sqlite" in DATABASE_URL else None,
)

# Session Factory
async_session = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)

# Declarative Base
Base = declarative_base()


async def init_db():
    """Initialize database tables."""
    from core.vault import models  # noqa: ensure models are imported
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def close_db():
    """Close database connections."""
    await engine.dispose()


async def get_db():
    """FastAPI dependency for database session."""
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()


# Migration helper functions
async def run_migrations():
    """Run Alembic migrations programmatically."""
    from alembic.config import Config
    from alembic import command
    
    config = Config("alembic.ini")
    command.upgrade(config, "head")


async def create_migration(message: str):
    """Create new migration."""
    from alembic.config import Config
    from alembic import command
    
    config = Config("alembic.ini")
    command.revision(config, message=message, autogenerate=True)


# Health check
async def check_db_connection() -> bool:
    """Check database connectivity."""
    try:
        from sqlalchemy import text
        async with engine.begin() as conn:
            await conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


# Connection pool stats
def get_pool_stats() -> dict:
    """Get connection pool statistics."""
    pool = engine.pool
    return {
        "size": pool.size(),
        "checked_in": pool.checkedin(),
        "checked_out": pool.checkedout(),
        "overflow": pool.overflow(),
        "total": pool.size() + pool.overflow(),
    }