"""Ed25519-subgroup LSAG and Paper 1 CLRS primitives.

Engineering decision permitted by the SDD: this module uses the established
LSAG construction over the Ed25519 prime-order subgroup.  PyNaCl delegates
all point and scalar arithmetic to audited libsodium primitives.  It preserves
the SDD LRS Sign/Verify/Link interface and Paper 1's two-LRS CLRS composition.
"""

from __future__ import annotations

import base64
import hashlib
import json
import secrets
from dataclasses import asdict, dataclass

from nacl import bindings

_ORDER = (2**252 + 27742317777372353535851937790883648493).to_bytes(32, "little")
_EIGHT = (8).to_bytes(32, "little")


def _b64(value: bytes) -> str: return base64.b64encode(value).decode("ascii")
def _raw(value: str) -> bytes: return base64.b64decode(value.encode("ascii"), validate=True)
def _hash(*parts: bytes) -> bytes: return hashlib.sha256(b"".join(parts)).digest()
def _scalar(*parts: bytes) -> bytes:
    """Derive a scalar from two domain-separated SHA-256 digests."""
    material = b"".join(parts)
    return bindings.crypto_core_ed25519_scalar_reduce(_hash(b"0", material) + _hash(b"1", material))
def _add(a: bytes, b: bytes) -> bytes: return bindings.crypto_core_ed25519_add(a, b)
def _mul(s: bytes, p: bytes) -> bytes: return bindings.crypto_scalarmult_ed25519_noclamp(s, p)
def _base(s: bytes) -> bytes: return bindings.crypto_scalarmult_ed25519_base_noclamp(s)
def _hp(p: bytes) -> bytes: return _mul(_EIGHT, bindings.crypto_core_ed25519_from_uniform(_hash(b"LRS-Hp", p)[:32]))
def _ring(ring: tuple[str, ...]) -> bytes: return _hash(b"LRS-RING", *(_raw(p) for p in ring))
def _challenge(message: bytes, label: bytes, ring: tuple[str, ...], left: bytes, right: bytes) -> bytes: return _scalar(b"LRS-CHAL", message, label, _ring(ring), left, right)
def _canon(value: object) -> bytes: return json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")

@dataclass(frozen=True, slots=True)
class KeyPair:
    secret_key: str
    public_key: str

@dataclass(frozen=True, slots=True)
class LRSSignature:
    key_image: str
    challenge: str
    responses: tuple[str, ...]
    ring: tuple[str, ...]
    label: str

@dataclass(frozen=True, slots=True)
class CLRSSignature:
    sigma1: LRSSignature
    sigma2: LRSSignature

class CryptoUtils:
    """Stateless LRS/CLRS API required by the SDD."""
    @staticmethod
    def keygen() -> KeyPair:
        secret = bindings.crypto_core_ed25519_scalar_reduce(secrets.token_bytes(64))
        return KeyPair(_b64(secret), _b64(_base(secret)))

    @staticmethod
    def lrs_sign(secret_key: str, message: bytes, label: bytes, ring: tuple[str, ...]) -> LRSSignature:
        secret, public = _raw(secret_key), _base(_raw(secret_key))
        if len(ring) < 1 or _b64(public) not in ring or len(set(ring)) != len(ring): raise ValueError("invalid ring")
        signer = ring.index(_b64(public)); points = tuple(_raw(p) for p in ring); image = _mul(secret, _hp(public)); n=len(ring)
        responses=[b"" for _ in ring]; alpha=bindings.crypto_core_ed25519_scalar_reduce(secrets.token_bytes(64)); challenges=[b"" for _ in ring]
        challenges[(signer+1)%n]=_challenge(message,label,ring,_base(alpha),_mul(alpha,_hp(public)))
        i=(signer+1)%n
        while i != signer:
            responses[i]=bindings.crypto_core_ed25519_scalar_reduce(secrets.token_bytes(64))
            left=_add(_base(responses[i]),_mul(challenges[i],points[i])); right=_add(_mul(responses[i],_hp(points[i])),_mul(challenges[i],image))
            challenges[(i+1)%n]=_challenge(message,label,ring,left,right); i=(i+1)%n
        responses[signer]=bindings.crypto_core_ed25519_scalar_sub(alpha, bindings.crypto_core_ed25519_scalar_mul(challenges[signer],secret))
        return LRSSignature(_b64(image),_b64(challenges[0]),tuple(_b64(x) for x in responses),ring,label.decode("utf-8"))

    @staticmethod
    def lrs_verify(signature: LRSSignature, message: bytes, label: bytes, ring: tuple[str, ...]) -> bool:
        try:
            if signature.ring != ring or signature.label != label.decode("utf-8") or len(signature.responses)!=len(ring): return False
            image=_raw(signature.key_image); challenge=_raw(signature.challenge); points=tuple(_raw(p) for p in ring)
            for response,point in zip(signature.responses,points):
                s=_raw(response); challenge=_challenge(message,label,ring,_add(_base(s),_mul(challenge,point)),_add(_mul(s,_hp(point)),_mul(challenge,image)))
            return challenge == _raw(signature.challenge)
        except Exception: return False

    @staticmethod
    def lrs_link(first: LRSSignature, second: LRSSignature) -> bool:
        return first.ring == second.ring and first.label == second.label and first.key_image == second.key_image

    @staticmethod
    def clrs_sign(secret_key: str, message: bytes, label: bytes, ring: tuple[str, ...], ring_all: tuple[str, ...]) -> CLRSSignature:
        sigma1=CryptoUtils.lrs_sign(secret_key,b"0"+message,b"0"+label,ring)
        sigma2=CryptoUtils.lrs_sign(secret_key,b"1"+_canon(asdict(sigma1)),b"1"+message,ring_all)
        return CLRSSignature(sigma1,sigma2)

    @staticmethod
    def clrs_verify(signature: CLRSSignature, message: bytes, label: bytes, ring: tuple[str, ...], ring_all: tuple[str, ...]) -> bool:
        return CryptoUtils.lrs_verify(signature.sigma1,b"0"+message,b"0"+label,ring) and CryptoUtils.lrs_verify(signature.sigma2,b"1"+_canon(asdict(signature.sigma1)),b"1"+message,ring_all)

    @staticmethod
    def clrs_link(first: CLRSSignature, second: CLRSSignature) -> bool: return CryptoUtils.lrs_link(first.sigma1,second.sigma1)
    @staticmethod
    def clrs_link_id(first: CLRSSignature, second: CLRSSignature) -> bool: return CryptoUtils.lrs_link(first.sigma2,second.sigma2)

    @staticmethod
    def lrs_from_dict(value: dict[str, object]) -> LRSSignature:
        """Deserialize the canonical JSON representation used in transport."""
        return LRSSignature(str(value["key_image"]), str(value["challenge"]), tuple(value["responses"]), tuple(value["ring"]), str(value["label"]))

    @staticmethod
    def clrs_from_dict(value: dict[str, object]) -> CLRSSignature:
        """Deserialize the two LRS components of a CLRS transport object."""
        return CLRSSignature(CryptoUtils.lrs_from_dict(value["sigma1"]), CryptoUtils.lrs_from_dict(value["sigma2"]))
