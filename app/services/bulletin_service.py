"""Append-only public bulletin-board storage operations."""

from __future__ import annotations

from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models import BulletinBoardEntry
from app.schemas import BulletinBoardPost
from app.services.election_service import ElectionService, _audit
from app.utils.exceptions import ConflictError, StorageError

_VOTE_ROUNDS = {"round1_vote": 1, "round2_vote": 2}


class BulletinService:
    """Append and retrieve election posts without update or deletion operations."""

    @staticmethod
    def publish(db: Session, post: BulletinBoardPost) -> BulletinBoardEntry:
        """Validate and append a signed post to the public election log."""
        election_id = post.data.get("election_id")
        if not isinstance(election_id, str) or not election_id:
            raise ConflictError("Post data must include an election_id")
        ElectionService.get_election(db, election_id)

        entry = BulletinBoardEntry(
            entry_id=str(uuid4()),
            election_id=election_id,
            round=_VOTE_ROUNDS.get(post.type, 0),
            content={"type": post.type, "data": post.data, "signature": post.signature},
            verified=False,
        )
        db.add(entry)
        _audit(db, "BulletinService", f"Bulletin-board post appended: {entry.entry_id}")
        try:
            db.commit()
        except SQLAlchemyError as error:
            db.rollback()
            raise StorageError("Bulletin board storage failed") from error
        db.refresh(entry)
        return entry

    @staticmethod
    def get_posts(db: Session, election_id: str) -> list[BulletinBoardEntry]:
        """Return all election posts in chronological append order."""
        ElectionService.get_election(db, election_id)
        statement = (
            select(BulletinBoardEntry)
            .where(BulletinBoardEntry.election_id == election_id)
            .order_by(BulletinBoardEntry.timestamp, BulletinBoardEntry.entry_id)
        )
        return list(db.scalars(statement))
