"""Tally verified, non-linked plaintext ballots."""
from __future__ import annotations

from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Candidate, ElectionStatus, TallyResult, Vote
from app.services.election_service import ElectionService
from app.services.selfvote_service import SelfVoteDetector
from app.utils.exceptions import ConflictError


class TallyService:
    """Count valid Round 2 choices after public verification."""
    @classmethod
    def count(cls, db: Session, election_id: str) -> dict[str, int]:
        """Return the publicly reproducible candidate tally."""
        counts: Counter[str]=Counter()
        for ballot in db.scalars(select(Vote).where(Vote.election_id == election_id, Vote.valid.is_(True))):
            counts[ballot.vote] += 1
        for candidate in db.scalars(select(Candidate.candidate_id).where(Candidate.election_id == election_id)):
            counts.setdefault(candidate, 0)
        return dict(counts)

    @classmethod
    def tally_and_publish(cls, db: Session, election_id: str) -> dict[str, int]:
        """Verify ballots, persist the tally, and return the public result."""
        election = ElectionService.get_election(db, election_id)
        if election.status is not ElectionStatus.CLOSED:
            raise ConflictError("Election results are available only after closure")
        SelfVoteDetector.verify_and_store(db, election_id)
        counts = cls.count(db, election_id)
        db.query(TallyResult).filter(TallyResult.election_id == election_id).delete()
        db.add_all(TallyResult(election_id=election_id, candidate_id=candidate, votes=count) for candidate, count in counts.items())
        db.commit()
        return counts
