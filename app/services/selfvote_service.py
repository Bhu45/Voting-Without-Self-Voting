"""Public verification of LRS/CLRS ballots and no-self-voting enforcement."""
from __future__ import annotations

import json
from collections import Counter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import BulletinBoardEntry, Vote, Voter, VoterRegistration
from app.utils.crypto_utils import CryptoUtils


class SelfVoteDetector:
    """Derive invalid Round 2 entry IDs using the Paper 1 link predicates."""
    @staticmethod
    def _ring(db: Session, election_id: str) -> tuple[str, ...]:
        return tuple(db.scalars(select(Voter.key_pub).join(VoterRegistration).where(VoterRegistration.election_id == election_id).order_by(Voter.key_pub)))

    @classmethod
    def detect(cls, db: Session, election_id: str) -> set[str]:
        """Reject malformed, multiply linked, and self-voting Round 2 ballots."""
        entries=list(db.scalars(select(BulletinBoardEntry).where(BulletinBoardEntry.election_id == election_id).order_by(BulletinBoardEntry.timestamp)))
        ring=cls._ring(db,election_id); invalid:set[str]=set(); round1=[]; round2=[]
        for entry in entries:
            content=entry.content; kind=content.get("type"); data=content.get("data",{})
            try:
                raw=json.loads(content["signature"])
                if kind == "round1_vote":
                    voter=db.get(Voter,data["voter_id"]); sig=CryptoUtils.clrs_from_dict(raw)
                    if voter is None or not CryptoUtils.clrs_verify(sig,str(data["choice"]).encode(),f"{election_id}:round1".encode(),(voter.key_pub,),ring): continue
                    round1.append((data["choice"],sig))
                elif kind == "round2_vote":
                    sig=CryptoUtils.clrs_from_dict(raw)
                    if not CryptoUtils.clrs_verify(sig,str(data["choice"]).encode(),f"{election_id}:round2".encode(),ring,ring): invalid.add(entry.entry_id)
                    else: round2.append((entry.entry_id,data["choice"],sig))
            except (KeyError, TypeError, ValueError):
                if kind == "round2_vote": invalid.add(entry.entry_id)
        for index,(entry_id,choice,sig) in enumerate(round2):
            for other_id,_,other_sig in round2[index+1:]:
                if CryptoUtils.clrs_link(sig,other_sig): invalid.update({entry_id,other_id})
            for forbidden,initial in round1:
                if choice == forbidden and CryptoUtils.lrs_link(initial.sigma2,sig.sigma2): invalid.add(entry_id)
        return invalid

    @classmethod
    def verify_and_store(cls, db: Session, election_id: str) -> list[Vote]:
        """Persist verification outcomes without retaining a voter identity mapping."""
        invalid = cls.detect(db, election_id)
        stored: list[Vote] = []
        new_votes: list[Vote] = []
        entries = db.scalars(select(BulletinBoardEntry).where(BulletinBoardEntry.election_id == election_id))
        for entry in entries:
            content = entry.content
            if content.get("type") != "round2_vote":
                continue
            existing = db.scalar(select(Vote).where(Vote.ballot_id == entry.entry_id))
            is_valid = entry.entry_id not in invalid
            if existing is not None:
                existing.valid = is_valid
                stored.append(existing)
                continue
            choice = str(content["data"]["choice"])
            signature = str(content["signature"])
            vote = Vote(
                ballot_id=entry.entry_id,
                election_id=election_id,
                voter_hash="",
                vote=choice,
                signature=signature,
                valid=is_valid,
            )
            stored.append(vote)
            new_votes.append(vote)
        db.add_all(new_votes)
        db.commit()
        return stored
