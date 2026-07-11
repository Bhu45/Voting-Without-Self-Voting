"""Election result and status REST endpoints."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import require_authenticated, require_admin
from app.database import get_db
from app.models import ElectionStatus, TallyResult
from app.schemas import ElectionStatusResponse, TallyResponse
from app.services.election_service import ElectionService
from app.services.tally_service import TallyService
from app.utils.exceptions import ConflictError, NotFoundError

router = APIRouter(tags=["status"])

@router.get("/elections/{election_id}/status", response_model=ElectionStatusResponse)
def election_status(election_id: str, db: Session = Depends(get_db), _: dict[str, object] = Depends(require_authenticated)) -> ElectionStatusResponse:
    """Return the current election phase and timestamps."""
    try:
        election = ElectionService.get_election(db, election_id)
        return ElectionStatusResponse(phase=election.status, start_time=election.start_date, end_time=election.end_date)
    except NotFoundError as error:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error

@router.get("/elections/{election_id}/results", response_model=TallyResponse)
def results(election_id: str, db: Session = Depends(get_db), _: dict[str, object] = Depends(require_authenticated)) -> TallyResponse:
    """Return a persisted tally after election closure."""
    try:
        election = ElectionService.get_election(db, election_id)
        if election.status is not ElectionStatus.CLOSED:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Election results are not available")
    except NotFoundError as error: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    counts = {row.candidate_id: row.votes for row in db.scalars(select(TallyResult).where(TallyResult.election_id == election_id))}
    return TallyResponse(election_id=election_id, counts=counts)

@router.post("/elections/{election_id}/tally", response_model=TallyResponse)
def tally(election_id: str, db: Session = Depends(get_db), _: dict[str, object] = Depends(require_admin)) -> TallyResponse:
    """Verify, count, and persist final election results."""
    try: return TallyResponse(election_id=election_id, counts=TallyService.tally_and_publish(db, election_id))
    except NotFoundError as error: raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    except ConflictError as error: raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
