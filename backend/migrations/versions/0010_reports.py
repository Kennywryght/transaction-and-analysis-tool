"""Reports."""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"


def upgrade() -> None:
    op.create_table(
        "reports", sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("project_id", sa.Uuid, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("title", sa.String(200), nullable=False),
        sa.Column("sections", sa.JSON, nullable=False),
        sa.Column("version", sa.Integer, nullable=False), sa.Column("approved", sa.JSON),
        sa.Column("approved_by", sa.Uuid, sa.ForeignKey("users.id")),
        sa.Column("approved_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_table("reports")
