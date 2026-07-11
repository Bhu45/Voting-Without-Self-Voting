"""Enforce append-only bulletin-board persistence.

Revision ID: 0004_enforce_append_only_bulletin_board
Revises: 0003_add_voter_registration
Create Date: 2026-07-11
"""

from __future__ import annotations

from collections.abc import Sequence

from alembic import op

revision: str = "0004_enforce_append_only_bulletin_board"
down_revision: str | None = "0003_add_voter_registration"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Reject UPDATE and DELETE operations on bulletin-board entries."""
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute(
            "CREATE TRIGGER bulletin_board_entries_no_update "
            "BEFORE UPDATE ON bulletin_board_entries "
            "BEGIN SELECT RAISE(ABORT, 'bulletin board is append-only'); END"
        )
        op.execute(
            "CREATE TRIGGER bulletin_board_entries_no_delete "
            "BEFORE DELETE ON bulletin_board_entries "
            "BEGIN SELECT RAISE(ABORT, 'bulletin board is append-only'); END"
        )
    elif dialect == "postgresql":
        op.execute(
            "CREATE FUNCTION prevent_bulletin_board_mutation() RETURNS trigger AS $$ "
            "BEGIN RAISE EXCEPTION 'bulletin board is append-only'; END; $$ LANGUAGE plpgsql"
        )
        op.execute(
            "CREATE TRIGGER bulletin_board_entries_no_mutation BEFORE UPDATE OR DELETE ON bulletin_board_entries "
            "FOR EACH ROW EXECUTE FUNCTION prevent_bulletin_board_mutation()"
        )


def downgrade() -> None:
    """Remove append-only persistence guards."""
    dialect = op.get_bind().dialect.name
    if dialect == "sqlite":
        op.execute("DROP TRIGGER bulletin_board_entries_no_delete")
        op.execute("DROP TRIGGER bulletin_board_entries_no_update")
    elif dialect == "postgresql":
        op.execute("DROP TRIGGER bulletin_board_entries_no_mutation ON bulletin_board_entries")
        op.execute("DROP FUNCTION prevent_bulletin_board_mutation()")
