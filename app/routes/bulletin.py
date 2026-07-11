"""Public append-only bulletin-board REST endpoints."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import BulletinBoardEntryResponse, BulletinBoardPost
from app.services.bulletin_service import BulletinService
from app.utils.exceptions import ConflictError, NotFoundError, StorageError

router = APIRouter(tags=["bulletin-board"])


def _translate_error(error: Exception) -> None:
    """Convert documented bulletin-board errors into REST responses."""
    if isinstance(error, NotFoundError):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(error)) from error
    if isinstance(error, ConflictError):
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(error)) from error
    if isinstance(error, StorageError):
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(error)) from error
    raise error


@router.post("/bulletin_board/post", response_model=BulletinBoardEntryResponse)
def post_to_bulletin_board(payload: BulletinBoardPost, db: Session = Depends(get_db)) -> BulletinBoardEntryResponse:
    """Append an anonymously submitted, signed bulletin-board post."""
    try:
        return BulletinService.publish(db, payload)
    except (ConflictError, NotFoundError, StorageError) as error:
        _translate_error(error)


@router.get("/bulletin_board/election/{election_id}", response_model=list[BulletinBoardEntryResponse])
def get_bulletin_board_entries(
    election_id: str,
    db: Session = Depends(get_db),
) -> list[BulletinBoardEntryResponse]:
    """Read every publicly available entry for an election in append order."""
    try:
        return BulletinService.get_posts(db, election_id)
    except (ConflictError, NotFoundError, StorageError) as error:
        _translate_error(error)
