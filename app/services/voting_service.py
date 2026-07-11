"""Phase 6 signature validation and bulletin-board vote publication."""
from __future__ import annotations

import json
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Candidate, ElectionStatus, Voter, VoterRegistration
from app.schemas import BulletinBoardPost, Round1VoteSubmission, Round2VoteSubmission
from app.services.bulletin_service import BulletinService
from app.services.election_service import ElectionService
from app.utils.crypto_utils import CryptoUtils
from app.utils.exceptions import ConflictError

class VotingService:
    """Validate protocol signatures before appending public ballots."""
    @staticmethod
    def _ring(db: Session, election_id: str) -> tuple[str, ...]:
        return tuple(db.scalars(select(Voter.key_pub).join(VoterRegistration).where(VoterRegistration.election_id == election_id).order_by(Voter.key_pub)))

    @staticmethod
    def _signature_payload(signature: dict[str, object]) -> str:
        """Use canonical JSON so the public board has stable signature bytes."""
        return json.dumps(signature, sort_keys=True, separators=(",", ":"))

    @staticmethod
    def _candidate_exists(db: Session, election_id: str, candidate_id: str) -> bool:
        """Ensure every protocol message names a configured election candidate."""
        return db.get(Candidate, {"election_id": election_id, "candidate_id": candidate_id}) is not None

    @classmethod
    def submit_round1(cls, db: Session, election_id: str, vote: Round1VoteSubmission):
        election=ElectionService.get_election(db,election_id)
        if election.status is not ElectionStatus.ROUND1_OPEN: raise ConflictError("Round 1 is not open")
        voter=db.get(Voter,vote.voter_id)
        registered=db.get(VoterRegistration,{"election_id":election_id,"voter_id":vote.voter_id})
        if voter is None or registered is None or not voter.registered: raise ConflictError("Voter is not registered for this election")
        if not cls._candidate_exists(db, election_id, vote.choice): raise ConflictError("Unknown candidate")
        # Paper 1 requires the initial prohibition to be a CLRS transcript
        # over L={voter} and L_all=the election ring.  Its sigma2 component is
        # therefore linkable to a later anonymous Round 2 CLRS signature.
        ring=cls._ring(db,election_id)
        signature=CryptoUtils.clrs_from_dict(vote.signature)
        if not CryptoUtils.clrs_verify(signature,vote.choice.encode(),f"{election_id}:round1".encode(),(voter.key_pub,),ring): raise ConflictError("Invalid Round 1 signature")
        return BulletinService.publish(db,BulletinBoardPost(type="round1_vote",data={"election_id":election_id,"voter_id":vote.voter_id,"choice":vote.choice},signature=cls._signature_payload(vote.signature)))

    @classmethod
    def submit_round2(cls, db: Session, election_id: str, vote: Round2VoteSubmission):
        election=ElectionService.get_election(db,election_id)
        if election.status is not ElectionStatus.ROUND2_OPEN: raise ConflictError("Round 2 is not open")
        if not cls._candidate_exists(db, election_id, vote.choice): raise ConflictError("Unknown candidate")
        ring=cls._ring(db,election_id); signature=CryptoUtils.clrs_from_dict(vote.signature)
        if not CryptoUtils.clrs_verify(signature,vote.choice.encode(),f"{election_id}:round2".encode(),ring,ring): raise ConflictError("Invalid Round 2 signature")
        return BulletinService.publish(db,BulletinBoardPost(type="round2_vote",data={"election_id":election_id,"choice":vote.choice},signature=cls._signature_payload(vote.signature)))
