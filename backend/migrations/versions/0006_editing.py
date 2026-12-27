"""Original machine output and segment history."""

import json

import sqlalchemy as sa
from alembic import op

revision = "0006"
down_revision = "0005"


def upgrade() -> None:
    op.add_column("transcripts", sa.Column("original", sa.JSON, nullable=False,
                                           server_default="[]"))
    db = op.get_bind()
    query = sa.text("SELECT transcript_id, start_ms, end_ms, speaker, original_text AS text, "
                    "confidence FROM segments ORDER BY start_ms")
    saved: dict[object, list[dict[str, object]]] = {}
    for row in db.execute(query).mappings():
        item = {k: v for k, v in row.items() if k != "transcript_id"}
        saved.setdefault(row["transcript_id"], []).append(item)
    update = sa.text("UPDATE transcripts SET original = CAST(:o AS JSON) WHERE id = :i")
    if db.dialect.name == "sqlite":
        update = sa.text("UPDATE transcripts SET original = :o WHERE id = :i")
    for key, items in saved.items():
        db.execute(update, {"o": json.dumps(items), "i": key})
    op.create_table(
        "segment_versions", sa.Column("id", sa.Uuid, primary_key=True),
        sa.Column("transcript_id", sa.Uuid, sa.ForeignKey("transcripts.id", ondelete="CASCADE"),
                  nullable=False, index=True),
        sa.Column("segment_id", sa.Uuid, nullable=False, index=True),
        sa.Column("speaker", sa.String(100), nullable=False),
        sa.Column("text", sa.String, nullable=False),
        sa.Column("editor_id", sa.Uuid, sa.ForeignKey("users.id"), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False))


def downgrade() -> None:
    op.drop_table("segment_versions")
    op.drop_column("transcripts", "original")
