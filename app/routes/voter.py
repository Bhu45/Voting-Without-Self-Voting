"""Voter registration and voter metadata REST endpoints for Phase 3."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import require_admin, require_authenticated
from app.database import get_db
from app.schemas import ElectionMetadataResponse, PublicKeysResponse, Round1VoteSubmission, Round2VoteSubmission, VoterRegistrationRequest, VoterRegistrationResponse, BulletinBoardEntryResponse
from app.services.election_service import CandidateService, ElectionService
from app.services.registration_service import RegistrationService
from app.services.voting_service import VotingService
from app.utils.exceptions import ConflictError, NotFoundError

router = APIRouter(tags=["voter"])


def _translate_error(error: Exception) -> None:
    """Convert registration and lookup domain failures into REST responses."""
    if isinstance(error, NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    if isinstance(error, ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    raise error


@router.post("/elections/{election_id}/register", response_model=VoterRegistrationResponse)
def register_voter(
    election_id: str,
    payload: VoterRegistrationRequest,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> VoterRegistrationResponse:
    """Register an eligible voter public key for an election."""
    try:
        voter = RegistrationService.register_voter(db, election_id, payload)
        return VoterRegistrationResponse(voter_id=voter.voter_id, public_key=voter.key_pub)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.get("/elections/{election_id}/metadata", response_model=ElectionMetadataResponse)
def election_metadata(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_authenticated),
) -> ElectionMetadataResponse:
    """Return voter-facing election candidates and lifecycle status."""
    try:
        election = ElectionService.get_election(db, election_id)
        candidates = CandidateService.list_candidates(db, election_id)
        return ElectionMetadataResponse(election_id=election.election_id, status=election.status, candidates=candidates)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.get("/elections/{election_id}/public_keys", response_model=PublicKeysResponse)
def public_keys(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_authenticated),
) -> PublicKeysResponse:
    """Return registered voter public keys for deterministic ring formation."""
    try:
        return PublicKeysResponse(public_keys=RegistrationService.list_public_keys(db, election_id))
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.post("/elections/{election_id}/round1", response_model=BulletinBoardEntryResponse)
def submit_round1(election_id: str, payload: Round1VoteSubmission, db: Session = Depends(get_db)) -> BulletinBoardEntryResponse:
    """Submit the publicly attributable forbidden-choice LRS signature."""
    try: return VotingService.submit_round1(db, election_id, payload)
    except (ConflictError, NotFoundError) as error: _translate_error(error)


@router.post("/elections/{election_id}/round2", response_model=BulletinBoardEntryResponse)
def submit_round2(election_id: str, payload: Round2VoteSubmission, db: Session = Depends(get_db)) -> BulletinBoardEntryResponse:
    """Submit an anonymous CLRS-signed plaintext vote."""
    try: return VotingService.submit_round2(db, election_id, payload)
    except (ConflictError, NotFoundError) as error: _translate_error(error)
