"""add super agent state and chat tables

Revision ID: c3d4e5f6a7b8
Revises: b2c3d4e5f6a7
Create Date: 2026-12-17 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "c3d4e5f6a7b8"
down_revision: Union[str, None] = "b2c3d4e5f6a7"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def _has_table(name: str) -> bool:
    return name in sa.inspect(op.get_bind()).get_table_names()


def upgrade() -> None:
    # Guarded: on installs where metadata.create_all already made these
    # tables, re-creating them must not fail the whole migration chain.
    if not _has_table("super_agent_state"):
        op.create_table(
            "super_agent_state",
            sa.Column("agent_key", sa.String(48), primary_key=True),
            sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
            sa.Column("interval_sec", sa.Integer(), nullable=True),
            sa.Column("task_override", sa.Text(), nullable=True),
            sa.Column("rules_override", sa.Text(), nullable=True),
            sa.Column("last_run_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_sent_at", sa.DateTime(timezone=True), nullable=True),
            sa.Column("last_fingerprint", sa.String(64), nullable=True),
            sa.Column("last_text_hash", sa.String(64), nullable=True),
            sa.Column("last_metrics_json", sa.Text(), nullable=True),
            sa.Column("last_summary", sa.Text(), nullable=True),
            sa.Column("unchanged_count", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("cycle_no", sa.Integer(), nullable=False, server_default="0"),
            sa.Column("status", sa.String(16), nullable=False, server_default="ACTIVE"),
            sa.Column("last_error", sa.String(240), nullable=True),
            sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        )
    if not _has_table("super_agent_chat"):
        op.create_table(
            "super_agent_chat",
            sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
            sa.Column("agent_key", sa.String(48), nullable=False),
            sa.Column("role", sa.String(12), nullable=False),
            sa.Column("kind", sa.String(16), nullable=False, server_default="chat"),
            sa.Column("content", sa.Text(), nullable=False),
            sa.Column("tg_message_id", sa.String(32), nullable=True),
            sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        )
        op.create_index("ix_super_agent_chat_agent_key", "super_agent_chat", ["agent_key"])
        op.create_index("ix_super_agent_chat_tg_message_id", "super_agent_chat", ["tg_message_id"])
        op.create_index("ix_super_agent_chat_created_at", "super_agent_chat", ["created_at"])


def downgrade() -> None:
    if _has_table("super_agent_chat"):
        op.drop_table("super_agent_chat")
    if _has_table("super_agent_state"):
        op.drop_table("super_agent_state")
