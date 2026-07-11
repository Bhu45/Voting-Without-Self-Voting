"""Initial Phase 1 schema.

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-07-10
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001_initial_schema"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Create the database schema specified for Phase 1."""
    election_status = sa.Enum("RegistrationOpen", "Round1Open", "Round2Open", "Closed", name="electionstatus", native_enum=False)
    op.create_table(
        "elections",
        sa.Column("election_id", sa.String(length=255), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("start_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("end_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", election_status, nullable=False),
        sa.Column("admin_id", sa.String(length=255), nullable=True),
    )
    op.create_index("ix_elections_status", "elections", ["status"])
    op.create_table(
        "voters",
        sa.Column("voter_id", sa.String(length=255), primary_key=True),
        sa.Column("registered_name", sa.String(length=255), nullable=True),
        sa.Column("auth_info", sa.Text(), nullable=True),
        sa.Column("registered_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("key_pub", sa.Text(), nullable=False, unique=True),
        sa.Column("key_id", sa.String(length=255), nullable=False),
        sa.Column("has_voted_round1", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("has_voted_round2", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_voters_key_id", "voters", ["key_id"])
    op.create_table(
        "candidates",
        sa.Column("election_id", sa.String(length=255), sa.ForeignKey("elections.election_id"), primary_key=True),
        sa.Column("candidate_id", sa.String(length=255), primary_key=True),
        sa.Column("name", sa.String(length=255), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_voter", sa.Boolean(), nullable=False),
        sa.Column("voter_id", sa.String(length=255), sa.ForeignKey("voters.voter_id"), nullable=True),
        sa.Column("forbidden_by", sa.String(length=255), sa.ForeignKey("voters.voter_id"), nullable=True),
    )
    op.create_table(
        "bulletin_board_entries",
        sa.Column("entry_id", sa.String(length=255), primary_key=True),
        sa.Column("election_id", sa.String(length=255), sa.ForeignKey("elections.election_id"), nullable=False),
        sa.Column("round", sa.Integer(), nullable=False),
        sa.Column("content", sa.JSON(), nullable=False),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("verified", sa.Boolean(), nullable=False, server_default=sa.false()),
    )
    op.create_index("ix_bulletin_board_entries_election_id", "bulletin_board_entries", ["election_id"])
    op.create_index("ix_bulletin_board_entries_round", "bulletin_board_entries", ["round"])
    op.create_index("ix_bulletin_board_entries_verified", "bulletin_board_entries", ["verified"])
    op.create_table(
        "ballots",
        sa.Column("ballot_id", sa.String(length=255), primary_key=True),
        sa.Column("election_id", sa.String(length=255), sa.ForeignKey("elections.election_id"), nullable=False),
        sa.Column("voter_hash", sa.String(length=255), nullable=False),
        sa.Column("vote", sa.String(length=255), nullable=False),
        sa.Column("signature", sa.Text(), nullable=False),
        sa.Column("valid", sa.Boolean(), nullable=False),
    )
    op.create_index("ix_ballots_election_id", "ballots", ["election_id"])
    op.create_index("ix_ballots_voter_hash", "ballots", ["voter_hash"])
    op.create_index("ix_ballots_vote", "ballots", ["vote"])
    op.create_table(
        "tally_results",
        sa.Column("election_id", sa.String(length=255), sa.ForeignKey("elections.election_id"), primary_key=True),
        sa.Column("candidate_id", sa.String(length=255), primary_key=True),
        sa.Column("votes", sa.Integer(), nullable=False),
    )
    op.create_table(
        "logs",
        sa.Column("log_id", sa.String(length=255), primary_key=True),
        sa.Column("timestamp", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("level", sa.String(length=16), nullable=False),
        sa.Column("module", sa.String(length=255), nullable=False),
        sa.Column("message", sa.Text(), nullable=False),
    )


def downgrade() -> None:
    """Remove the initial schema in dependency order."""
    op.drop_table("logs")
    op.drop_table("tally_results")
    op.drop_index("ix_ballots_vote", table_name="ballots")
    op.drop_index("ix_ballots_voter_hash", table_name="ballots")
    op.drop_index("ix_ballots_election_id", table_name="ballots")
    op.drop_table("ballots")
    op.drop_index("ix_bulletin_board_entries_verified", table_name="bulletin_board_entries")
    op.drop_index("ix_bulletin_board_entries_round", table_name="bulletin_board_entries")
    op.drop_index("ix_bulletin_board_entries_election_id", table_name="bulletin_board_entries")
    op.drop_table("bulletin_board_entries")
    op.drop_table("candidates")
    op.drop_index("ix_voters_key_id", table_name="voters")
    op.drop_table("voters")
    op.drop_index("ix_elections_status", table_name="elections")
    op.drop_table("elections")
