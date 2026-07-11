"""Pydantic request and response schemas for documented REST interfaces."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import ElectionStatus


class LoginRequest(BaseModel):
    """Credentials accepted by the documented login endpoint."""

    username: str = Field(min_length=1)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    """Bearer token returned after successful authentication."""

    token: str


class ElectionCreate(BaseModel):
    """Payload accepted by POST /elections."""

    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    start_time: datetime | None = None
    end_time: datetime | None = None


class ElectionResponse(BaseModel):
    """Election details returned by administrative endpoints."""

    model_config = ConfigDict(from_attributes=True)

    election_id: str
    name: str
    description: str | None
    start_date: datetime | None
    end_date: datetime | None
    status: ElectionStatus
    admin_id: str | None


class CandidateCreate(BaseModel):
    """Payload accepted by POST /elections/{id}/candidates."""

    name: str = Field(min_length=1, max_length=255)
    label: str = Field(min_length=1, max_length=255)


class CandidateResponse(BaseModel):
    """Candidate details returned by candidate-management endpoints."""

    model_config = ConfigDict(from_attributes=True)

    election_id: str
    candidate_id: str
    name: str
    description: str | None
    is_voter: bool
    voter_id: str | None
    forbidden_by: str | None


class VoterRegistrationRequest(BaseModel):
    """Payload accepted by POST /elections/{id}/register."""

    voter_id: str = Field(min_length=1, max_length=255)
    public_key: str = Field(min_length=1)


class VoterRegistrationResponse(BaseModel):
    """Confirmation returned after voter registration."""

    voter_id: str
    public_key: str


class PublicKeysResponse(BaseModel):
    """Deterministically ordered registered voter public keys."""

    public_keys: list[str]


class ElectionMetadataResponse(BaseModel):
    """Candidate list and election status returned to voter clients."""

    election_id: str
    status: ElectionStatus
    candidates: list[CandidateResponse]


class BulletinBoardPost(BaseModel):
    """Append-only bulletin-board post accepted by the documented API."""

    type: str = Field(min_length=1, max_length=255)
    data: dict[str, object]
    signature: str = Field(min_length=1)


class BulletinBoardEntryResponse(BaseModel):
    """A chronologically returned public bulletin-board entry."""

    model_config = ConfigDict(from_attributes=True)

    entry_id: str
    election_id: str
    round: int
    content: dict[str, object]
    timestamp: datetime
    verified: bool


class Round1VoteSubmission(BaseModel):
    """Round 1 prohibited-choice submission with a singleton-ring CLRS signature."""
    voter_id: str
    choice: str
    signature: dict[str, object]


class Round2VoteSubmission(BaseModel):
    """Anonymous Round 2 candidate choice with a CLRS signature."""
    choice: str
    signature: dict[str, object]


class TallyResponse(BaseModel):
    """Publicly reproducible election tally."""
    election_id: str
    counts: dict[str, int]


class ElectionStatusResponse(BaseModel):
    """Election phase and configured lifecycle times."""
    phase: ElectionStatus
    start_time: datetime | None
    end_time: datetime | None
