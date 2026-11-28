"""Establish the migration baseline before the first domain tables."""

revision = "0001_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Let Alembic record the baseline revision."""


def downgrade() -> None:
    """Clear the baseline revision."""
