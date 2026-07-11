"""Administrator REST endpoints for Phase 2 election operations."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.auth import require_admin
from app.database import get_db
from app.schemas import CandidateCreate, CandidateResponse, ElectionCreate, ElectionResponse
from app.services.election_service import CandidateService, ElectionService
from app.utils.exceptions import ConflictError, NotFoundError

router = APIRouter(tags=["admin"])


def _translate_error(error: Exception) -> None:
    """Convert documented domain failures into their REST status codes."""
    if isinstance(error, NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    if isinstance(error, ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    raise error


@router.post("/elections", response_model=ElectionResponse, status_code=status.HTTP_201_CREATED)
def create_election(
    payload: ElectionCreate,
    db: Session = Depends(get_db),
    token: dict[str, object] = Depends(require_admin),
) -> ElectionResponse:
    """Create an election as the authenticated administrator."""
    return ElectionService.create_election(db, payload, str(token["sub"]))


@router.get("/elections/{election_id}", response_model=ElectionResponse)
def get_election(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> ElectionResponse:
    """Return the requested election details."""
    try:
        return ElectionService.get_election(db, election_id)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.post("/elections/{election_id}/open_round1", response_model=ElectionResponse)
def open_round1(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> ElectionResponse:
    """Open Round 1 for an election."""
    try:
        return ElectionService.open_round1(db, election_id)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.post("/elections/{election_id}/open_round2", response_model=ElectionResponse)
def open_round2(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> ElectionResponse:
    """Open Round 2 for an election."""
    try:
        return ElectionService.open_round2(db, election_id)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.post("/elections/{election_id}/close", response_model=ElectionResponse)
def close_election(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> ElectionResponse:
    """Close an election after Round 2."""
    try:
        return ElectionService.close_election(db, election_id)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.post("/elections/{election_id}/candidates", response_model=CandidateResponse, status_code=status.HTTP_201_CREATED)
def add_candidate(
    election_id: str,
    payload: CandidateCreate,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> CandidateResponse:
    """Add a candidate to an election."""
    try:
        return CandidateService.add_candidate(db, election_id, payload)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)


@router.get("/elections/{election_id}/candidates", response_model=list[CandidateResponse])
def list_candidates(
    election_id: str,
    db: Session = Depends(get_db),
    _: dict[str, object] = Depends(require_admin),
) -> list[CandidateResponse]:
    """List all candidates for an election."""
    try:
        return CandidateService.list_candidates(db, election_id)
    except (ConflictError, NotFoundError) as error:
        _translate_error(error)
