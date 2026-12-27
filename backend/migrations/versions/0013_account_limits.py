"""Profile settings, disabling, deletion requests and limits."""

import sqlalchemy as sa
from alembic import op

revision = "0013"
down_revision = "0012"
T = sa.DateTime(timezone=True)


def upgrade() -> None:
    for column in (
        sa.Column("language", sa.String(10), nullable=False, server_default="en"),
        sa.Column("timezone", sa.String(64), nullable=False, server_default="Africa/Blantyre"),
        sa.Column("disabled_at", T), sa.Column("deletion_requested_at", T),
        sa.Column("storage_limit_mb", sa.Integer), sa.Column("minute_limit", sa.Integer),
    ):
        op.add_column("users", column)


def downgrade() -> None:
    for name in ("language", "timezone", "disabled_at", "deletion_requested_at",
                 "storage_limit_mb", "minute_limit"):
        op.drop_column("users", name)
