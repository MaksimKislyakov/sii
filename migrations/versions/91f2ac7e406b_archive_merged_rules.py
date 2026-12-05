"""Archive rules replaced by a manually merged rule."""

from alembic import op
import sqlalchemy as sa

revision = "91f2ac7e406b"
down_revision = "6c31d4b8a209"
branch_labels = None
depends_on = None


def upgrade():
    with op.batch_alter_table("rules") as batch:
        batch.add_column(sa.Column("archived_at", sa.DateTime(timezone=True), nullable=True))
        batch.add_column(sa.Column("superseded_by_id", sa.Integer(), nullable=True))
        batch.create_foreign_key(
            "fk_rules_superseded_by_id_rules", "rules", ["superseded_by_id"], ["id"]
        )


def downgrade():
    count = (
        op.get_bind()
        .execute(sa.text("SELECT COUNT(*) FROM rules WHERE archived_at IS NOT NULL"))
        .scalar_one()
    )
    if count:
        raise RuntimeError("Cannot remove rule archives: archived rules exist")
    with op.batch_alter_table("rules") as batch:
        batch.drop_constraint("fk_rules_superseded_by_id_rules", type_="foreignkey")
        batch.drop_column("superseded_by_id")
        batch.drop_column("archived_at")
