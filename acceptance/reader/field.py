"""Scalar field of BLS12-381 and canonical encodings (spec PBIT-v0 §1). Python 3.9 stdlib only."""

R = 0x73EDA753299D7D483339D80809A1D80553BDA402FFFE5BFEFFFFFFFF00000001
FIELD_BITS = 255


class NonCanonical(ValueError):
    pass


def to_le32(x: int) -> bytes:
    if not 0 <= x < R:
        raise ValueError("field element out of range")
    return x.to_bytes(32, "little")


def from_le32_canonical(b: bytes) -> int:
    """Decode 32 bytes LE; reject integers >= r (spec §1: MUST NOT reduce)."""
    if len(b) != 32:
        raise ValueError("need 32 bytes")
    v = int.from_bytes(b, "little")
    if v >= R:
        raise NonCanonical("field element >= r")
    return v


def inv(a: int) -> int:
    a %= R
    if a == 0:
        raise ZeroDivisionError("inverse of 0")
    return pow(a, R - 2, R)
