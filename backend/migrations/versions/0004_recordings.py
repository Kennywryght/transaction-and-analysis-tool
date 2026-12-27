"""Recordings."""

import sqlalchemy as sa
from alembic import op

revision = "0004"
down_revision = "0003"


def upgrade() -> None:
    def col(name: str, kind: object, **options: object) -> sa.Column:  # type: ignore[type-arg]
        return sa.Column(name, kind, nullable=False, **options)  # type: ignore[arg-type]

    op.create_table(
        "recordings", col("id", sa.Uuid, primary_key=True),
        sa.Column("project_id", sa.Uuid, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        col("title", sa.String(200)), col("recorded_on", sa.Date), col("location", sa.String(200)),
        col("language", sa.String(50)), col("speakers", sa.Integer), col("tags", sa.JSON),
        col("size", sa.Integer), sa.Column("format", sa.String(5)),
        sa.Column("checksum", sa.String(64)),
        sa.Column("consent_by", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        col("consent_at", sa.DateTime(timezone=True)))


def downgrade() -> None:
    op.drop_table("recordings")
