"""SQLAlchemy models corresponding to the Software Design Document schema."""

from __future__ import annotations

import enum
from datetime import datetime
from typing import Any

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Index, Integer, JSON, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class ElectionStatus(str, enum.Enum):
    """Election states specified by the Software Design Document."""

    REGISTRATION_OPEN = "RegistrationOpen"
    ROUND1_OPEN = "Round1Open"
    ROUND1_CLOSED = "Round1Closed"
    ROUND2_OPEN = "Round2Open"
    CLOSED = "Closed"


class Election(Base):
    """Election metadata and lifecycle state."""

    __tablename__ = "elections"

    election_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[ElectionStatus] = mapped_column(
        Enum(ElectionStatus, native_enum=False, values_callable=lambda values: [item.value for item in values]),
        nullable=False,
        index=True,
    )
    admin_id: Mapped[str | None] = mapped_column(String(255), nullable=True)


class Candidate(Base):
    """Candidate information and its optional voter relationship."""

    __tablename__ = "candidates"
    election_id: Mapped[str] = mapped_column(ForeignKey("elections.election_id"), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_voter: Mapped[bool] = mapped_column(Boolean, nullable=False)
    voter_id: Mapped[str | None] = mapped_column(ForeignKey("voters.voter_id"), nullable=True)
    forbidden_by: Mapped[str | None] = mapped_column(ForeignKey("voters.voter_id"), nullable=True)


class Voter(Base):
    """Registered voter data; private keys are never persisted."""

    __tablename__ = "voters"
    __table_args__ = (Index("ix_voters_key_id", "key_id"),)

    voter_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    registered_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_info: Mapped[str | None] = mapped_column(Text, nullable=True)
    registered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    key_pub: Mapped[str] = mapped_column(Text, unique=True, nullable=False)
    key_id: Mapped[str] = mapped_column(String(255), nullable=False)
    registered: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_voted_round1: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    has_voted_round2: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class VoterRegistration(Base):
    """Association between a registered voter and an election."""

    __tablename__ = "voter_registration"

    election_id: Mapped[str] = mapped_column(ForeignKey("elections.election_id"), primary_key=True)
    voter_id: Mapped[str] = mapped_column(ForeignKey("voters.voter_id"), primary_key=True)


class BulletinBoardEntry(Base):
    """Public bulletin-board entry for Round 1 or Round 2 material."""

    __tablename__ = "bulletin_board_entries"
    __table_args__ = (Index("ix_bulletin_board_entries_round", "round"), Index("ix_bulletin_board_entries_verified", "verified"))

    entry_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    election_id: Mapped[str] = mapped_column(ForeignKey("elections.election_id"), nullable=False, index=True)
    round: Mapped[int] = mapped_column(Integer, nullable=False)
    content: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class Vote(Base):
    """A valid ballot without a persisted voter-to-ballot mapping."""

    __tablename__ = "ballots"
    __table_args__ = (Index("ix_ballots_voter_hash", "voter_hash"), Index("ix_ballots_vote", "vote"))

    ballot_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    election_id: Mapped[str] = mapped_column(ForeignKey("elections.election_id"), nullable=False, index=True)
    voter_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    vote: Mapped[str] = mapped_column(String(255), nullable=False)
    signature: Mapped[str] = mapped_column(Text, nullable=False)
    valid: Mapped[bool] = mapped_column(Boolean, nullable=False)


class TallyResult(Base):
    """Published count for a candidate in an election."""

    __tablename__ = "tally_results"
    election_id: Mapped[str] = mapped_column(ForeignKey("elections.election_id"), primary_key=True)
    candidate_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    votes: Mapped[int] = mapped_column(Integer, nullable=False)


class AuditLog(Base):
    """Tamper-resistant operational audit entry."""

    __tablename__ = "logs"

    log_id: Mapped[str] = mapped_column(String(255), primary_key=True)
    timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    level: Mapped[str] = mapped_column(String(16), nullable=False)
    module: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
