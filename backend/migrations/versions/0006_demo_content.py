"""Seed the versioned academic symptom catalog and wellness cards."""

import json

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects.postgresql import JSONB, insert

from app.knowledge.demo_v1 import CONTENT, RULES, symptom_rows

revision = "0006_demo_content"
down_revision = "0005_checkins"
branch_labels = None
depends_on = None


def write_rows(name, rows):
    columns = sa.table(name, *(sa.column(key) for key in rows[0]))
    for row in rows:
        op.execute(
            insert(columns)
            .values(
                {
                    key: sa.cast(sa.literal(json.dumps(value)), JSONB)
                    if isinstance(value, list)
                    else sa.literal(value)
                    for key, value in row.items()
                }
            )
            .on_conflict_do_nothing()
        )


def upgrade():
    write_rows("symptom_catalog", symptom_rows())
    write_rows("recommendation_content", CONTENT)
    write_rows("recommendation_rules", RULES)


def downgrade():
    # Earlier schema downgrade removes the seed tables and dependent records.
    pass
