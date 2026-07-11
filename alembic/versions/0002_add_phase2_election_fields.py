"""Add Phase 2 election fields and lifecycle value.

Revision ID: 0002_add_phase2_election_fields
Revises: 0001_initial_schema
Create Date: 2026-07-10
"""

from __future__ import annotations

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0002_add_phase2_election_fields"
down_revision: str | None = "0001_initial_schema"
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    """Add the API-defined election description field."""
    with op.batch_alter_table("elections") as batch_op:
        batch_op.add_column(sa.Column("description", sa.Text(), nullable=True))


def downgrade() -> None:
    """Remove the Phase 2 election description field."""
    with op.batch_alter_table("elections") as batch_op:
        batch_op.drop_column("description")
