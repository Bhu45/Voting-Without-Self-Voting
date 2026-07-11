"""Election lifecycle and candidate-management services for Phase 2."""

from __future__ import annotations

import logging
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AuditLog, Candidate, Election, ElectionStatus
from app.schemas import CandidateCreate, ElectionCreate
from app.utils.exceptions import ConflictError, NotFoundError

logger = logging.getLogger(__name__)


def _audit(db: Session, module: str, message: str) -> None:
    """Record an administrative event without sensitive request data."""
    db.add(AuditLog(log_id=str(uuid4()), level="INFO", module=module, message=message))


class ElectionService:
    """Create elections and enforce their documented lifecycle transitions."""

    @staticmethod
    def create_election(db: Session, data: ElectionCreate, admin_id: str) -> Election:
        """Persist a new election in the RegistrationOpen state."""
        election = Election(
            election_id=str(uuid4()),
            name=data.name,
            description=data.description,
            start_date=data.start_time,
            end_date=data.end_time,
            status=ElectionStatus.REGISTRATION_OPEN,
            admin_id=admin_id,
        )
        db.add(election)
        _audit(db, "ElectionService", f"Election created: {election.election_id}")
        db.commit()
        db.refresh(election)
        return election

    @staticmethod
    def get_election(db: Session, election_id: str) -> Election:
        """Fetch an election or raise the documented not-found error."""
        election = db.get(Election, election_id)
        if election is None:
            raise NotFoundError("Election not found")
        return election

    @classmethod
    def open_round1(cls, db: Session, election_id: str) -> Election:
        """Move an election from registration to Round 1."""
        election = cls.get_election(db, election_id)
        if election.status is not ElectionStatus.REGISTRATION_OPEN:
            raise ConflictError("Round 1 can only open from RegistrationOpen")
        election.status = ElectionStatus.ROUND1_OPEN
        _audit(db, "ElectionService", f"Round 1 opened: {election_id}")
        db.commit()
        db.refresh(election)
        return election

    @classmethod
    def open_round2(cls, db: Session, election_id: str) -> Election:
        """Close Round 1 and open Round 2 through the documented API action."""
        election = cls.get_election(db, election_id)
        if election.status is not ElectionStatus.ROUND1_OPEN:
            raise ConflictError("Round 2 requires an open Round 1")
        election.status = ElectionStatus.ROUND1_CLOSED
        election.status = ElectionStatus.ROUND2_OPEN
        _audit(db, "ElectionService", f"Round 2 opened: {election_id}")
        db.commit()
        db.refresh(election)
        return election

    @classmethod
    def close_election(cls, db: Session, election_id: str) -> Election:
        """Close an election after Round 2 is open."""
        election = cls.get_election(db, election_id)
        if election.status is not ElectionStatus.ROUND2_OPEN:
            raise ConflictError("Election can only close from Round2Open")
        election.status = ElectionStatus.CLOSED
        _audit(db, "ElectionService", f"Election closed: {election_id}")
        db.commit()
        db.refresh(election)
        return election


class CandidateService:
    """Add and list candidates for an election."""

    @staticmethod
    def add_candidate(db: Session, election_id: str, data: CandidateCreate) -> Candidate:
        """Create a unique candidate using the documented label as candidate ID."""
        ElectionService.get_election(db, election_id)
        candidate = Candidate(
            election_id=election_id,
            candidate_id=data.label,
            name=data.name,
            description=None,
            is_voter=False,
            voter_id=None,
            forbidden_by=None,
        )
        db.add(candidate)
        _audit(db, "CandidateService", f"Candidate added: {data.label}")
        try:
            db.commit()
        except IntegrityError as error:
            db.rollback()
            raise ConflictError("Candidate label already exists for this election") from error
        db.refresh(candidate)
        return candidate

    @staticmethod
    def list_candidates(db: Session, election_id: str) -> list[Candidate]:
        """Return candidates in deterministic candidate-ID order."""
        ElectionService.get_election(db, election_id)
        statement = select(Candidate).where(Candidate.election_id == election_id).order_by(Candidate.candidate_id)
        return list(db.scalars(statement))
