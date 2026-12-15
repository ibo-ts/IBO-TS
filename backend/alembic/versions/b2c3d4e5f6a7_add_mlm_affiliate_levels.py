"""add mlm affiliate levels

Revision ID: b2c3d4e5f6a7
Revises: 5f6a7b8c9d01
Create Date: 2026-12-11 00:00:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "b2c3d4e5f6a7"
down_revision: Union[str, None] = "5f6a7b8c9d01"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "affiliate_referrals",
        sa.Column("level", sa.Integer(), nullable=False, server_default="1"),
    )
    op.add_column(
        "affiliate_referrals",
        sa.Column("purchaser_user_id", sa.String(length=64), nullable=True),
    )
    op.create_index(
        "ix_affiliate_referrals_level",
        "affiliate_referrals",
        ["level"],
    )
    op.create_index(
        "ix_affiliate_referrals_purchaser_user_id",
        "affiliate_referrals",
        ["purchaser_user_id"],
    )
    op.create_foreign_key(
        "fk_affiliate_referrals_purchaser_user_id",
        "affiliate_referrals",
        "users",
        ["purchaser_user_id"],
        ["id"],
        ondelete="SET NULL",
    )


def downgrade() -> None:
    op.drop_constraint(
        "fk_affiliate_referrals_purchaser_user_id",
        "affiliate_referrals",
        type_="foreignkey",
    )
    op.drop_index("ix_affiliate_referrals_purchaser_user_id", table_name="affiliate_referrals")
    op.drop_index("ix_affiliate_referrals_level", table_name="affiliate_referrals")
    op.drop_column("affiliate_referrals", "purchaser_user_id")
    op.drop_column("affiliate_referrals", "level")
