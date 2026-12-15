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
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "affiliate_referrals" not in insp.get_table_names():
        # Table may be created by ORM metadata in fresh envs; skip if absent.
        return
    cols = {c["name"] for c in insp.get_columns("affiliate_referrals")}
    indexes = {idx["name"] for idx in insp.get_indexes("affiliate_referrals")}
    fks = {fk["name"] for fk in insp.get_foreign_keys("affiliate_referrals")}

    if "level" not in cols:
        op.add_column(
            "affiliate_referrals",
            sa.Column("level", sa.Integer(), nullable=False, server_default="1"),
        )
    if "purchaser_user_id" not in cols:
        op.add_column(
            "affiliate_referrals",
            sa.Column("purchaser_user_id", sa.String(length=64), nullable=True),
        )
    if "ix_affiliate_referrals_level" not in indexes:
        op.create_index(
            "ix_affiliate_referrals_level",
            "affiliate_referrals",
            ["level"],
        )
    if "ix_affiliate_referrals_purchaser_user_id" not in indexes:
        op.create_index(
            "ix_affiliate_referrals_purchaser_user_id",
            "affiliate_referrals",
            ["purchaser_user_id"],
        )
    if "fk_affiliate_referrals_purchaser_user_id" not in fks:
        op.create_foreign_key(
            "fk_affiliate_referrals_purchaser_user_id",
            "affiliate_referrals",
            "users",
            ["purchaser_user_id"],
            ["id"],
            ondelete="SET NULL",
        )


def downgrade() -> None:
    bind = op.get_bind()
    insp = sa.inspect(bind)
    if "affiliate_referrals" not in insp.get_table_names():
        return
    cols = {c["name"] for c in insp.get_columns("affiliate_referrals")}
    indexes = {idx["name"] for idx in insp.get_indexes("affiliate_referrals")}
    fks = {fk.get("name") for fk in insp.get_foreign_keys("affiliate_referrals")}

    with op.batch_alter_table("affiliate_referrals") as batch_op:
        if "fk_affiliate_referrals_purchaser_user_id" in fks:
            batch_op.drop_constraint("fk_affiliate_referrals_purchaser_user_id", type_="foreignkey")
        if "ix_affiliate_referrals_purchaser_user_id" in indexes:
            batch_op.drop_index("ix_affiliate_referrals_purchaser_user_id")
        if "ix_affiliate_referrals_level" in indexes:
            batch_op.drop_index("ix_affiliate_referrals_level")
        if "purchaser_user_id" in cols:
            batch_op.drop_column("purchaser_user_id")
        if "level" in cols:
            batch_op.drop_column("level")
