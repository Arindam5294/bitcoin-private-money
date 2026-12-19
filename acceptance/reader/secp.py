"""secp256k1 and BIP340 Schnorr (written from BIP340/BIP341 text). Python 3.9 stdlib only.

Used by the reader for: V2 (epk is a valid compressed point), V5 (MINT issuer signature, BIP340).
Used by the test tools for: signing script-path reveals of injected records (test keys only).
"""
import hashlib

P = 2**256 - 2**32 - 977  # 0xFFFF...FFFE FFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def tagged_hash(tag: str, msg: bytes) -> bytes:
    th = hashlib.sha256(tag.encode()).digest()
    return hashlib.sha256(th + th + msg).digest()


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    if p1[0] == p2[0] and p1[1] != p2[1]:
        return None
    if p1 == p2:
        lam = (3 * p1[0] * p1[0] * pow(2 * p1[1], P - 2, P)) % P
    else:
        lam = ((p2[1] - p1[1]) * pow(p2[0] - p1[0], P - 2, P)) % P
    x3 = (lam * lam - p1[0] - p2[0]) % P
    return (x3, (lam * (p1[0] - x3) - p1[1]) % P)


def point_mul(pt, k):
    # Jacobian double-and-add for speed
    if pt is None or k % N == 0:
        return None
    X, Y, Z = 0, 1, 0
    px, py = pt
    for bit in bin(k % N)[2:]:
        if Z:
            X, Y, Z = _jdbl(X, Y, Z)
        if bit == "1":
            X, Y, Z = _jadd_aff(X, Y, Z, px, py)
    if Z == 0:
        return None
    zi = pow(Z, P - 2, P)
    return (X * zi * zi % P, Y * zi * zi * zi % P)


def _jdbl(X, Y, Z):
    if Y == 0:
        return (0, 1, 0)
    YY = Y * Y % P
    S = 4 * X * YY % P
    M = 3 * X * X % P
    X3 = (M * M - 2 * S) % P
    Y3 = (M * (S - X3) - 8 * YY * YY) % P
    Z3 = 2 * Y * Z % P
    return (X3, Y3, Z3)


def _jadd_aff(X, Y, Z, x2, y2):
    if Z == 0:
        return (x2, y2, 1)
    ZZ = Z * Z % P
    U2 = x2 * ZZ % P
    S2 = y2 * ZZ * Z % P
    H = (U2 - X) % P
    Rr = (S2 - Y) % P
    if H == 0:
        return _jdbl(X, Y, Z) if Rr == 0 else (0, 1, 0)
    HH = H * H % P
    HHH = H * HH % P
    V = X * HH % P
    X3 = (Rr * Rr - HHH - 2 * V) % P
    Y3 = (Rr * (V - X3) - Y * HHH) % P
    Z3 = Z * H % P
    return (X3, Y3, Z3)


def lift_x(x: int):
    if x >= P:
        return None
    y_sq = (pow(x, 3, P) + 7) % P
    y = pow(y_sq, (P + 1) // 4, P)
    if pow(y, 2, P) != y_sq:
        return None
    return (x, y if y % 2 == 0 else P - y)


def decode_compressed(b: bytes):
    """33-byte SEC1 compressed point -> (x, y) or None if invalid."""
    if len(b) != 33 or b[0] not in (2, 3):
        return None
    x = int.from_bytes(b[1:], "big")
    pt = lift_x(x)
    if pt is None:
        return None
    if (pt[1] & 1) != (b[0] & 1):
        pt = (pt[0], P - pt[1])
    return pt


def xonly(pt) -> bytes:
    return pt[0].to_bytes(32, "big")


def schnorr_verify(msg: bytes, pubkey: bytes, sig: bytes) -> bool:
    if len(pubkey) != 32 or len(sig) != 64:
        return False
    Pp = lift_x(int.from_bytes(pubkey, "big"))
    r = int.from_bytes(sig[:32], "big")
    s = int.from_bytes(sig[32:], "big")
    if Pp is None or r >= P or s >= N:
        return False
    e = int.from_bytes(tagged_hash("BIP0340/challenge", sig[:32] + pubkey + msg), "big") % N
    Rp = _add(point_mul(G, s), point_mul(Pp, N - e) if e else None)
    if Rp is None or Rp[1] % 2 != 0 or Rp[0] != r:
        return False
    return True


def schnorr_sign(msg: bytes, seckey: int, aux: bytes = b"\x00" * 32) -> bytes:
    d0 = seckey % N
    if d0 == 0:
        raise ValueError("bad key")
    Pp = point_mul(G, d0)
    d = d0 if Pp[1] % 2 == 0 else N - d0
    t = (d ^ int.from_bytes(tagged_hash("BIP0340/aux", aux), "big")).to_bytes(32, "big")
    k0 = int.from_bytes(tagged_hash("BIP0340/nonce", t + xonly(Pp) + msg), "big") % N
    if k0 == 0:
        raise ValueError("bad nonce")
    Rp = point_mul(G, k0)
    k = k0 if Rp[1] % 2 == 0 else N - k0
    e = int.from_bytes(tagged_hash("BIP0340/challenge", xonly(Rp) + xonly(Pp) + msg), "big") % N
    sig = xonly(Rp) + ((k + e * d) % N).to_bytes(32, "big")
    assert schnorr_verify(msg, xonly(Pp), sig)
    return sig
