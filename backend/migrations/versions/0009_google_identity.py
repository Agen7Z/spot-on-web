"""Associate hosted Google accounts with their stable OpenID subject."""

import sqlalchemy as sa
from alembic import op

revision = "0009_google_identity"
down_revision = "0008_audit"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("users", sa.Column("google_subject", sa.String(length=255), nullable=True))
    op.create_unique_constraint(op.f("uq_users_google_subject"), "users", ["google_subject"])


def downgrade() -> None:
    op.drop_constraint(op.f("uq_users_google_subject"), "users", type_="unique")
    op.drop_column("users", "google_subject")
