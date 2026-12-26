"""Projects, members and invitations."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"
T = sa.DateTime(timezone=True)


def project_key() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column("project_id", sa.Uuid, sa.ForeignKey("projects.id", ondelete="CASCADE"),
                     primary_key=True)


def upgrade() -> None:
    op.create_table("projects", sa.Column("id", sa.Uuid, primary_key=True),
                    sa.Column("title", sa.String(200), nullable=False),
                    sa.Column("description", sa.String, nullable=False),
                    sa.Column("research_questions", sa.JSON, nullable=False),
                    sa.Column("languages", sa.JSON, nullable=False),
                    sa.Column("start_date", sa.Date), sa.Column("end_date", sa.Date),
                    sa.Column("updated_at", T, nullable=False), sa.Column("archived_at", T),
                    sa.Column("deleted_at", T), sa.Column("version", sa.Integer, nullable=False))
    op.create_table("project_members", project_key(),
                    sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id"), primary_key=True),
                    sa.Column("role", sa.String(10), nullable=False))
    op.create_table("project_invitations", project_key(),
                    sa.Column("email", sa.String(254), primary_key=True),
                    sa.Column("role", sa.String(10), nullable=False))


def downgrade() -> None:
    for table in ("project_invitations", "project_members", "projects"):
        op.drop_table(table)
