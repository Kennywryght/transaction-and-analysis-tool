"""Themes and memos."""

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"


def project() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column("project_id", sa.Uuid, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                     nullable=False, index=True)


def link(name: str, target: str) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, sa.Uuid, sa.ForeignKey(target, ondelete="CASCADE"), primary_key=True)


def upgrade() -> None:
    op.create_table("themes", sa.Column("id", sa.Uuid, primary_key=True), project(),
                    sa.Column("name", sa.String(120), nullable=False),
                    sa.Column("description", sa.String, nullable=False))
    op.create_table("theme_codes", link("theme_id", "themes.id"), link("code_id", "codes.id"))
    op.create_table("memos", sa.Column("id", sa.Uuid, primary_key=True), project(),
                    sa.Column("target_type", sa.String(10), nullable=False),
                    sa.Column("target_id", sa.Uuid), sa.Column("body", sa.String, nullable=False),
                    sa.Column("author_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
                    sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))


def downgrade() -> None:
    for table in ("memos", "theme_codes", "themes"):
        op.drop_table(table)
