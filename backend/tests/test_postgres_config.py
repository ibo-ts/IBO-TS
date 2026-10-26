"""Engine-configuration guards for the PostgreSQL/SQLite split (run 40225531912)."""

import os

# The module creates its engine at import time; keep that import on SQLite so
# the test does not require a live PostgreSQL driver.
os.environ["DATABASE_URL"] = "sqlite+aiosqlite:///./test_postgres_config.db"

from sqlalchemy.pool import NullPool

from core.vault.database import Base
from core.vault.database_postgres import Base as PostgresBase
from core.vault.database_postgres import _engine_kwargs


def test_postgres_config_reuses_model_metadata():
    assert PostgresBase is Base


def test_sqlite_uses_nullpool_without_queue_args():
    kwargs = _engine_kwargs("sqlite+aiosqlite:///./test.db")
    assert kwargs["poolclass"] is NullPool
    assert "pool_size" not in kwargs
    assert "max_overflow" not in kwargs


def test_postgres_uses_bounded_pool():
    kwargs = _engine_kwargs("postgresql+asyncpg://u:p@localhost/db")
    assert "poolclass" not in kwargs
    assert kwargs["pool_size"] == 20
    assert kwargs["max_overflow"] == 10
    assert kwargs["pool_pre_ping"] is True
