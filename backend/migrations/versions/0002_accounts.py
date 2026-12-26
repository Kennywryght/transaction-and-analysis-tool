"""Accounts, sessions, email tokens and sign-in throttling."""

import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
T = sa.DateTime(timezone=True)


def owner() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column("user_id", sa.Uuid, sa.ForeignKey("users.id", ondelete="CASCADE"),
                     nullable=False, index=True)


def upgrade() -> None:
    op.create_table("users", sa.Column("id", sa.Uuid, primary_key=True),
                    sa.Column("email", sa.String(254), nullable=False, unique=True),
                    sa.Column("name", sa.String(100), nullable=False),
                    sa.Column("password_hash", sa.String(255), nullable=False),
                    sa.Column("verified_at", T))
    op.create_table("sessions", sa.Column("id", sa.Uuid, primary_key=True), owner(),
                    sa.Column("access_hash", sa.String(64), nullable=False, unique=True),
                    sa.Column("refresh_hash", sa.String(64), nullable=False, unique=True),
                    sa.Column("access_expires", T, nullable=False),
                    sa.Column("refresh_expires", T, nullable=False))
    op.create_table("email_tokens", sa.Column("token_hash", sa.String(64), primary_key=True),
                    owner(), sa.Column("purpose", sa.String(10), nullable=False),
                    sa.Column("expires", T, nullable=False))
    op.create_table("login_throttle", sa.Column("email", sa.String(254), primary_key=True),
                    sa.Column("failures", sa.Integer, nullable=False),
                    sa.Column("locked_until", T))


def downgrade() -> None:
    for table in ("login_throttle", "email_tokens", "sessions", "users"):
        op.drop_table(table)
