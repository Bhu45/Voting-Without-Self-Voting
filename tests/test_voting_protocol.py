"""End-to-end service test for the two-round no-self-voting protocol."""

from __future__ import annotations

from dataclasses import asdict
import unittest

from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base
from app.models import Vote
from app.schemas import (
    CandidateCreate,
    ElectionCreate,
    Round1VoteSubmission,
    Round2VoteSubmission,
    VoterRegistrationRequest,
)
from app.services.election_service import CandidateService, ElectionService
from app.services.registration_service import RegistrationService
from app.services.tally_service import TallyService
from app.services.voting_service import VotingService
from app.utils.crypto_utils import CryptoUtils
from app.utils.exceptions import ConflictError


class VotingProtocolTests(unittest.TestCase):
    """Exercise registration, signatures, linkage, verification, and tallying."""

    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite+pysqlite:///:memory:",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        Base.metadata.create_all(self.engine)
        self.db: Session = sessionmaker(bind=self.engine, expire_on_commit=False)()
        self.alice = CryptoUtils.keygen()
        self.bob = CryptoUtils.keygen()
        election = ElectionService.create_election(self.db, ElectionCreate(name="Test election"), "admin")
        self.election_id = election.election_id
        for candidate in ("a", "b"):
            CandidateService.add_candidate(self.db, self.election_id, CandidateCreate(name=candidate, label=candidate))
        RegistrationService.register_voter(
            self.db, self.election_id, VoterRegistrationRequest(voter_id="alice", public_key=self.alice.public_key)
        )
        RegistrationService.register_voter(
            self.db, self.election_id, VoterRegistrationRequest(voter_id="bob", public_key=self.bob.public_key)
        )
        self.ring = tuple(sorted((self.alice.public_key, self.bob.public_key)))

    def tearDown(self) -> None:
        self.db.close()
        self.engine.dispose()

    def test_self_vote_is_excluded_and_other_vote_is_tallied(self) -> None:
        ElectionService.open_round1(self.db, self.election_id)
        round1 = CryptoUtils.clrs_sign(
            self.alice.secret_key,
            b"a",
            f"{self.election_id}:round1".encode(),
            (self.alice.public_key,),
            self.ring,
        )
        VotingService.submit_round1(
            self.db,
            self.election_id,
            Round1VoteSubmission(voter_id="alice", choice="a", signature=asdict(round1)),
        )

        ElectionService.open_round2(self.db, self.election_id)
        self_vote = CryptoUtils.clrs_sign(
            self.alice.secret_key, b"a", f"{self.election_id}:round2".encode(), self.ring, self.ring
        )
        other_vote = CryptoUtils.clrs_sign(
            self.bob.secret_key, b"b", f"{self.election_id}:round2".encode(), self.ring, self.ring
        )
        VotingService.submit_round2(self.db, self.election_id, Round2VoteSubmission(choice="a", signature=asdict(self_vote)))
        VotingService.submit_round2(self.db, self.election_id, Round2VoteSubmission(choice="b", signature=asdict(other_vote)))

        ElectionService.close_election(self.db, self.election_id)
        self.assertEqual(TallyService.tally_and_publish(self.db, self.election_id), {"a": 0, "b": 1})
        ballots = list(self.db.scalars(select(Vote).where(Vote.election_id == self.election_id)))
        self.assertEqual(len(ballots), 2)
        self.assertEqual(sum(ballot.valid for ballot in ballots), 1)

    def test_unknown_candidate_is_rejected_before_board_publication(self) -> None:
        ElectionService.open_round1(self.db, self.election_id)
        signature = CryptoUtils.clrs_sign(
            self.alice.secret_key,
            b"unknown",
            f"{self.election_id}:round1".encode(),
            (self.alice.public_key,),
            self.ring,
        )
        with self.assertRaises(ConflictError):
            VotingService.submit_round1(
                self.db,
                self.election_id,
                Round1VoteSubmission(voter_id="alice", choice="unknown", signature=asdict(signature)),
            )


if __name__ == "__main__":
    unittest.main()
