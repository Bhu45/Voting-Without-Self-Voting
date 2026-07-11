"""Protocol-level validation for the ECC LRS and CLRS implementation."""

from __future__ import annotations

import unittest
from dataclasses import asdict

from app.utils.crypto_utils import CryptoUtils


class CryptoUtilsTests(unittest.TestCase):
    """Verify valid, malformed, altered, and linkable protocol transcripts."""

    def setUp(self) -> None:
        self.alice = CryptoUtils.keygen()
        self.bob = CryptoUtils.keygen()
        self.alice_secret = self.alice.secret_key
        self.ring = (self.alice.public_key, self.bob.public_key)

    def test_lrs_accepts_valid_signature_and_rejects_altered_message(self) -> None:
        signature = CryptoUtils.lrs_sign(
            self.alice_secret, b"candidate-a", b"election:round1", self.ring
        )

        self.assertTrue(
            CryptoUtils.lrs_verify(signature, b"candidate-a", b"election:round1", self.ring)
        )
        self.assertFalse(
            CryptoUtils.lrs_verify(signature, b"candidate-b", b"election:round1", self.ring)
        )

    def test_clrs_links_same_signer_without_revealing_identity(self) -> None:
        first = CryptoUtils.clrs_sign(
            self.alice_secret,
            b"candidate-a",
            b"election:round1",
            (self.alice.public_key,),
            self.ring,
        )
        second = CryptoUtils.clrs_sign(
            self.alice_secret,
            b"candidate-a",
            b"election:round2",
            self.ring,
            self.ring,
        )

        self.assertTrue(
            CryptoUtils.clrs_verify(
                first, b"candidate-a", b"election:round1", (self.alice.public_key,), self.ring
            )
        )
        self.assertTrue(
            CryptoUtils.clrs_verify(second, b"candidate-a", b"election:round2", self.ring, self.ring)
        )
        self.assertTrue(CryptoUtils.lrs_link(first.sigma2, second.sigma2))

    def test_malformed_serialized_signature_is_rejected(self) -> None:
        with self.assertRaises((KeyError, TypeError, ValueError)):
            CryptoUtils.clrs_from_dict({"sigma1": {}})

    def test_serialized_clrs_round_trip_and_wrong_ring_rejection(self) -> None:
        signature = CryptoUtils.clrs_sign(
            self.alice_secret,
            b"candidate-a",
            b"election:round2",
            self.ring,
            self.ring,
        )
        restored = CryptoUtils.clrs_from_dict(asdict(signature))

        self.assertTrue(
            CryptoUtils.clrs_verify(restored, b"candidate-a", b"election:round2", self.ring, self.ring)
        )
        self.assertFalse(
            CryptoUtils.clrs_verify(
                restored,
                b"candidate-a",
                b"election:round2",
                (self.alice.public_key,),
                self.ring,
            )
        )


if __name__ == "__main__":
    unittest.main()
