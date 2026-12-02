"""Persist source text and explained inference runs."""
from alembic import op
import sqlalchemy as sa

revision = "6c31d4b8a209"
down_revision = "8a4e72b1f603"
branch_labels = None
depends_on = None


def upgrade():
    op.add_column("sources", sa.Column("content", sa.Text(), nullable=True))
    op.create_table(
        "inference_runs",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("domain_id", sa.Integer(), sa.ForeignKey("domains.id"), nullable=False),
        sa.Column("user_name", sa.String(), nullable=False),
        sa.Column("mode", sa.String(), nullable=False),
        sa.Column("question", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(), nullable=False),
        sa.Column("result", sa.JSON(), nullable=False),
    )


def downgrade():
    op.drop_table("inference_runs")
    op.drop_column("sources", "content")
