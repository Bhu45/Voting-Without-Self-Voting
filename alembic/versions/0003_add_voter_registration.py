"""Add Phase 3 voter registration support.

Revision ID: 0003_add_voter_registration
Revises: 0002_add_phase2_election_fields
Create Date: 2026-07-10
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0003_add_voter_registration"
down_revision: str | None = "0002_add_phase2_election_fields"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Add the SDD-required registration flag and election association."""
    with op.batch_alter_table("voters") as batch_op:
        batch_op.add_column(sa.Column("registered", sa.Boolean(), nullable=False, server_default=sa.false()))
    op.create_table(
        "voter_registration",
        sa.Column("election_id", sa.String(length=255), sa.ForeignKey("elections.election_id"), primary_key=True),
        sa.Column("voter_id", sa.String(length=255), sa.ForeignKey("voters.voter_id"), primary_key=True),
    )


def downgrade() -> None:
    """Remove Phase 3 registration support."""
    op.drop_table("voter_registration")
    with op.batch_alter_table("voters") as batch_op:
        batch_op.drop_column("registered")
