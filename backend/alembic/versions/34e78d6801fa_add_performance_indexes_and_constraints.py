"""add performance indexes and constraints

Revision ID: 34e78d6801fa
Revises: 890d8cdbbd6b
Create Date: 2026-10-25 19:13:09.660438

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '34e78d6801fa'
down_revision: Union[str, Sequence[str], None] = '890d8cdbbd6b'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Add performance indexes; dialect-safe and idempotent."""
    bind = op.get_bind()
    is_postgresql = bind.dialect.name == "postgresql"
    inspector = sa.inspect(bind)

    existing_indexes = set()
    for table_name in (
        "users",
        "subscriptions",
        "vault_audit_logs",
        "telegram_links",
        "user_exchange_credentials",
    ):
        try:
            existing_indexes.update(idx["name"] for idx in inspector.get_indexes(table_name))
        except Exception:
            pass

    # Partial indexes. Predicates must be IMMUTABLE in PostgreSQL, so now()
    # is never used here; the BRIN index below covers recent-row queries.
    partial_indexes = [
        ("ix_users_active_verified", "users", ["is_active", "is_verified"],
         "is_active = true AND is_verified = true"),
        ("ix_subscriptions_active", "subscriptions", ["user_id", "payment_status", "expires_at"],
         "payment_status = 'active'"),
        ("ix_telegram_links_active", "telegram_links", ["user_id", "is_active"],
         "is_active = true"),
        ("ix_credentials_active", "user_exchange_credentials", ["user_id", "is_active"],
         "is_active = true"),
    ]
    for idx_name, table, cols, predicate in partial_indexes:
        if idx_name in existing_indexes:
            continue
        kwargs = {"postgresql_where": sa.text(predicate)} if is_postgresql else {}
        op.create_index(idx_name, table, cols, **kwargs)

    # Composite indexes for common query patterns.
    composite_indexes = [
        ("ix_subscriptions_user_status_expires", "subscriptions",
         ["user_id", "payment_status", "expires_at"]),
        ("ix_audit_logs_user_timestamp", "vault_audit_logs",
         ["user_id", "timestamp"]),
        ("ix_credentials_user_exchange", "user_exchange_credentials",
         ["user_id", "exchange_id"]),
        ("ix_telegram_links_user_chat", "telegram_links",
         ["user_id", "chat_id"]),
    ]
    for idx_name, table, cols in composite_indexes:
        if idx_name not in existing_indexes:
            op.create_index(idx_name, table, cols)

    # BRIN index for time-series data (PostgreSQL only).
    if is_postgresql:
        op.execute(
            "CREATE INDEX IF NOT EXISTS ix_audit_logs_timestamp_brin "
            "ON vault_audit_logs USING brin (timestamp)"
        )


def downgrade() -> None:
    """Remove performance indexes (idempotent)."""
    for idx_name in (
        "ix_users_active_verified",
        "ix_subscriptions_active",
        "ix_telegram_links_active",
        "ix_credentials_active",
        "ix_subscriptions_user_status_expires",
        "ix_audit_logs_user_timestamp",
        "ix_credentials_user_exchange",
        "ix_telegram_links_user_chat",
        "ix_audit_logs_timestamp_brin",
    ):
        op.execute(f"DROP INDEX IF EXISTS {idx_name}")
