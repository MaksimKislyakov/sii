"""Allow metadata absent from the source document.

Revision ID: 8a4e72b1f603
Revises: 42d304bf6b1c
"""
from alembic import op
import sqlalchemy as sa

revision = "8a4e72b1f603"
down_revision = "42d304bf6b1c"
branch_labels = None
depends_on = None

COLUMNS = {
    "domains": {"description": sa.Text()},
    "sources": {"author": sa.String(), "document_date": sa.Date()},
    "variables": {"source_id": sa.Integer(), "author": sa.String()},
    "facts": {
        "source_id": sa.Integer(), "context_key": sa.String(),
        "observed_at": sa.DateTime(), "author": sa.String(),
    },
    "rules": {"source_id": sa.Integer(), "author": sa.String()},
}


def upgrade():
    for table, columns in COLUMNS.items():
        with op.batch_alter_table(table) as batch:
            for name, column_type in columns.items():
                batch.alter_column(name, existing_type=column_type, nullable=True)


def downgrade():
    connection = op.get_bind()
    for table, columns in COLUMNS.items():
        for name in columns:
            count = connection.execute(sa.text(
                f'SELECT COUNT(*) FROM "{table}" WHERE "{name}" IS NULL'
            )).scalar_one()
            if count:
                raise RuntimeError(f"Cannot make {table}.{name} required: NULL values exist")
    for table, columns in reversed(list(COLUMNS.items())):
        with op.batch_alter_table(table) as batch:
            for name, column_type in columns.items():
                batch.alter_column(name, existing_type=column_type, nullable=False)
