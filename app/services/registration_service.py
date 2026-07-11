"""Voter registration and election-specific public-key retrieval."""

from __future__ import annotations

import base64
import binascii
import hashlib
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import BulletinBoardEntry, ElectionStatus, Voter, VoterRegistration
from app.schemas import VoterRegistrationRequest
from app.services.election_service import ElectionService, _audit
from app.utils.exceptions import ConflictError


def _is_valid_public_key(public_key: str) -> bool:
    """Accept the SDD-documented PEM or Base64 public-key encodings."""
    value = public_key.strip()
    if not value:
        return False
    if value.startswith("-----BEGIN PUBLIC KEY-----") and value.endswith("-----END PUBLIC KEY-----"):
        return bool(value.removeprefix("-----BEGIN PUBLIC KEY-----").removesuffix("-----END PUBLIC KEY-----").strip())
    try:
        base64.b64decode(value, validate=True)
    except (binascii.Error, ValueError):
        return False
    return True


class RegistrationService:
    """Persist eligible voter public keys and expose an election ring snapshot."""

    @staticmethod
    def register_voter(db: Session, election_id: str, data: VoterRegistrationRequest) -> Voter:
        """Register a unique voter and append their public key to the bulletin-board data store."""
        election = ElectionService.get_election(db, election_id)
        if election.status is not ElectionStatus.REGISTRATION_OPEN:
            raise ConflictError("Registration is closed for this election")
        if not _is_valid_public_key(data.public_key):
            raise ConflictError("Invalid public key")
        if db.get(Voter, data.voter_id) is not None:
            raise ConflictError("Voter ID is already registered")

        voter = Voter(
            voter_id=data.voter_id,
            registered_name=None,
            auth_info=None,
            key_pub=data.public_key,
            key_id=hashlib.sha256(data.public_key.encode("utf-8")).hexdigest(),
            registered=True,
            has_voted_round1=False,
            has_voted_round2=False,
        )
        db.add(voter)
        db.add(VoterRegistration(election_id=election_id, voter_id=data.voter_id))
        db.add(
            BulletinBoardEntry(
                entry_id=str(uuid4()),
                election_id=election_id,
                round=0,
                content={"voter_id": data.voter_id, "public_key": data.public_key},
                verified=False,
            )
        )
        _audit(db, "RegistrationService", f"Voter registered: {data.voter_id}")
        try:
            db.commit()
        except IntegrityError as error:
            db.rollback()
            raise ConflictError("Public key is already registered") from error
        db.refresh(voter)
        return voter

    @staticmethod
    def list_public_keys(db: Session, election_id: str) -> list[str]:
        """Return the election ring in deterministic lexicographic public-key order."""
        ElectionService.get_election(db, election_id)
        statement = (
            select(Voter.key_pub)
            .join(VoterRegistration, VoterRegistration.voter_id == Voter.voter_id)
            .where(VoterRegistration.election_id == election_id)
            .order_by(Voter.key_pub)
        )
        return list(db.scalars(statement))
