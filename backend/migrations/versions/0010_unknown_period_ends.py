"""Distinguish an unknown historical end date from ongoing bleeding."""

import sqlalchemy as sa
from alembic import op

revision = "0010_period_ends"
down_revision = "0009_google_identity"
branch_labels = None
depends_on = None

INDEX = "uq_periods_single_open"


def upgrade() -> None:
    op.add_column(
        "periods", sa.Column("end_unknown", sa.Boolean(), server_default=sa.false(), nullable=False)
    )
    op.create_check_constraint(
        op.f("ck_periods_unknown_end"), "periods", "NOT end_unknown OR end_date IS NULL"
    )
    op.drop_index(INDEX, table_name="periods")
    op.create_index(
        INDEX,
        "periods",
        ["user_id"],
        unique=True,
        postgresql_where=sa.text("end_date IS NULL AND NOT end_unknown"),
    )


def downgrade() -> None:
    # PostgreSQL rejects this if existing intervals cannot satisfy the previous model.
    op.drop_index(INDEX, table_name="periods")
    op.create_index(
        INDEX, "periods", ["user_id"], unique=True, postgresql_where=sa.text("end_date IS NULL")
    )
    op.drop_constraint(op.f("ck_periods_unknown_end"), "periods", type_="check")
    op.drop_column("periods", "end_unknown")
