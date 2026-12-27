"""Codebook and coding references."""

import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
T = sa.DateTime(timezone=True)


def c(name: str, kind: object, *args: object, null: bool = False) -> sa.Column:  # type: ignore[type-arg]
    return sa.Column(name, kind, *args, nullable=null)  # type: ignore[arg-type]


def fk(target: str) -> sa.ForeignKey:
    return sa.ForeignKey(target, ondelete="CASCADE")


def upgrade() -> None:
    text = [c(n, sa.String) for n in ("definition", "inclusion", "exclusion", "example")]
    op.create_table(
        "codes", sa.Column("id", sa.Uuid, primary_key=True),
        c("project_id", sa.Uuid, fk("projects.id")),
        c("parent_id", sa.Uuid, sa.ForeignKey("codes.id"), null=True),
        c("name", sa.String(80)), c("colour", sa.String(7)), *text, c("deleted_at", T, null=True))
    op.create_index("ix_codes_project_id", "codes", ["project_id"])
    numbers = [c(n, sa.Integer) for n in ("start", "end", "start_ms", "end_ms")]
    words = [c(n, sa.String) for n in ("quote", "before", "after")]
    op.create_table(
        "coding_references", sa.Column("id", sa.Uuid, primary_key=True),
        c("code_id", sa.Uuid, fk("codes.id")), c("merged_from", sa.Uuid, null=True),
        c("transcript_id", sa.Uuid, fk("transcripts.id")), c("segment_id", sa.Uuid),
        *numbers, *words, c("coder_id", sa.Uuid, sa.ForeignKey("users.id")),
        c("created_at", T), c("flagged", sa.Boolean))
    for column in ("code_id", "transcript_id"):
        op.create_index(f"ix_coding_references_{column}", "coding_references", [column])


def downgrade() -> None:
    op.drop_table("coding_references")
    op.drop_table("codes")
