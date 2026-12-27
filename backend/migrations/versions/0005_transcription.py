"""Transcription jobs, transcripts and segments."""

import sqlalchemy as sa
from alembic import op

revision = "0005"
down_revision = "0004"


def key() -> sa.Column:  # type: ignore[type-arg]
    return sa.Column("id", sa.Uuid, primary_key=True)


def col(name: str, kind: object, null: bool = False) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, kind, nullable=null)  # type: ignore[arg-type]


def link(name: str, target: str, **options: bool) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, sa.Uuid, sa.ForeignKey(target, ondelete="CASCADE"),
                     nullable=False, **options)


def upgrade() -> None:
    op.create_table("transcription_jobs", key(),
                    link("recording_id", "recordings.id", index=True),
                    col("status", sa.String(10)), col("provider_job_id", sa.String(200), True),
                    col("error", sa.String(200), True), link("requested_by", "users.id"),
                    col("created_at", sa.DateTime(timezone=True)))
    op.create_table("transcripts", key(), link("recording_id", "recordings.id", unique=True),
                    col("language", sa.String(50)), col("provider", sa.String(50)),
                    col("model", sa.String(50)), col("review_status", sa.String(10)))
    op.create_table("segments", key(), link("transcript_id", "transcripts.id", index=True),
                    col("start_ms", sa.Integer), col("end_ms", sa.Integer),
                    col("speaker", sa.String(100)), col("text", sa.String),
                    col("original_text", sa.String), col("confidence", sa.Float, True),
                    col("version", sa.Integer))


def downgrade() -> None:
    for table in ("segments", "transcripts", "transcription_jobs"):
        op.drop_table(table)
