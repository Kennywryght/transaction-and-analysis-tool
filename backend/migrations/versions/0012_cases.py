"""Cases and their links to recordings and speakers."""

import sqlalchemy as sa
from alembic import op

revision = "0012"
down_revision = "0011"


def link(name: str, target: str) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, sa.Uuid, sa.ForeignKey(target, ondelete="CASCADE"), primary_key=True)


def upgrade() -> None:
    op.create_table(
        "cases", sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("project_id", sa.Uuid, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("pseudonym", sa.String(80), nullable=False),
        sa.Column("attributes", sa.JSON, nullable=False))
    op.create_table("case_links", link("case_id", "cases.id"),
                    link("recording_id", "recordings.id"),
                    sa.Column("speaker", sa.String(100), primary_key=True))


def downgrade() -> None:
    op.drop_table("case_links")
    op.drop_table("cases")
