"""BLS12-381 point decoding for Groth16 proofs and verifying keys (spec PBIT-v0 §6.2 'proof', V2).

Compressed encoding (Zcash/IETF format, used by ark-bls12-381 0.6): big-endian x, the three most
significant bits of the first byte are flags: 0x80 compressed, 0x40 infinity, 0x20 'y is the
lexicographically largest root'. G2: x = c0 + c1*u is serialised as c1 || c0 (48 bytes each).
Decoders reject: uncompressed form, x >= q, x not on the curve, point not in the r-order subgroup, and
(spec DRAFT 0.4 V2, Delta4) the point at infinity.
Python 3.9 stdlib only.
"""
from .field import R

Q = 0x1A0111EA397FE69A4B1BA7B6434BACD764774B84F38512BF6730D2A0F6B0F6241EABFFFEB153FFFFB9FEFFFFFFFFAAAB
HALF = (Q - 1) // 2


class InvalidPoint(ValueError):
    pass

# ----------------------------------------------------------------------------- Fq2 = Fq[u]/(u^2 + 1)


def f2_add(a, b): return ((a[0] + b[0]) % Q, (a[1] + b[1]) % Q)
def f2_sub(a, b): return ((a[0] - b[0]) % Q, (a[1] - b[1]) % Q)
def f2_neg(a): return ((-a[0]) % Q, (-a[1]) % Q)


def f2_mul(a, b):
    return ((a[0] * b[0] - a[1] * b[1]) % Q, (a[0] * b[1] + a[1] * b[0]) % Q)


def f2_sqr(a): return f2_mul(a, a)


def f2_pow(a, e):
    res, base = (1, 0), a
    while e:
        if e & 1:
            res = f2_mul(res, base)
        base = f2_mul(base, base)
        e >>= 1
    return res


def f2_inv(a):
    n = (a[0] * a[0] + a[1] * a[1]) % Q
    if n == 0:
        raise ZeroDivisionError
    ni = pow(n, Q - 2, Q)
    return ((a[0] * ni) % Q, (-a[1] * ni) % Q)


def f2_sqrt(a):
    """q = 3 mod 4 (Adj, Rodriguez-Henriquez, alg. 9). Returns a root or None."""
    if a == (0, 0):
        return (0, 0)
    a1 = f2_pow(a, (Q - 3) // 4)
    alpha = f2_mul(a1, f2_mul(a1, a))
    x0 = f2_mul(a1, a)
    if alpha == (Q - 1, 0):
        x = f2_mul((0, 1), x0)
    else:
        b = f2_pow(f2_add((1, 0), alpha), (Q - 1) // 2)
        x = f2_mul(b, x0)
    return x if f2_sqr(x) == a else None


def fq_sqrt(a):
    a %= Q
    y = pow(a, (Q + 1) // 4, Q)
    return y if (y * y) % Q == a else None

# ----------------------------------------------------------------------------- generic Jacobian arithmetic


class _Field:
    def __init__(self, add, sub, mul, inv, zero, one):
        self.add, self.sub, self.mul, self.inv, self.zero, self.one = add, sub, mul, inv, zero, one


FQ = _Field(lambda a, b: (a + b) % Q, lambda a, b: (a - b) % Q, lambda a, b: (a * b) % Q,
            lambda a: pow(a, Q - 2, Q), 0, 1)
FQ2 = _Field(f2_add, f2_sub, f2_mul, f2_inv, (0, 0), (1, 0))


def _jdouble(F, P):
    X, Y, Z = P
    if Z == F.zero or Y == F.zero:
        return (F.one, F.one, F.zero)
    A = F.mul(X, X); B = F.mul(Y, Y); C = F.mul(B, B)
    t = F.add(X, B); D = F.sub(F.sub(F.mul(t, t), A), C); D = F.add(D, D)
    E = F.add(F.add(A, A), A); Fv = F.mul(E, E)
    X3 = F.sub(Fv, F.add(D, D))
    C8 = F.add(C, C); C8 = F.add(C8, C8); C8 = F.add(C8, C8)
    Y3 = F.sub(F.mul(E, F.sub(D, X3)), C8)
    Z3 = F.mul(Y, Z); Z3 = F.add(Z3, Z3)
    return (X3, Y3, Z3)


def _jadd(F, P, Qp):
    if P[2] == F.zero:
        return Qp
    if Qp[2] == F.zero:
        return P
    X1, Y1, Z1 = P; X2, Y2, Z2 = Qp
    Z1Z1 = F.mul(Z1, Z1); Z2Z2 = F.mul(Z2, Z2)
    U1 = F.mul(X1, Z2Z2); U2 = F.mul(X2, Z1Z1)
    S1 = F.mul(F.mul(Y1, Z2), Z2Z2); S2 = F.mul(F.mul(Y2, Z1), Z1Z1)
    if U1 == U2:
        return _jdouble(F, P) if S1 == S2 else (F.one, F.one, F.zero)
    H = F.sub(U2, U1); I2 = F.add(H, H); I = F.mul(I2, I2); J = F.mul(H, I)
    rr = F.sub(S2, S1); rr = F.add(rr, rr)
    V = F.mul(U1, I)
    X3 = F.sub(F.sub(F.mul(rr, rr), J), F.add(V, V))
    S1J = F.mul(S1, J)
    Y3 = F.sub(F.mul(rr, F.sub(V, X3)), F.add(S1J, S1J))
    t = F.add(Z1, Z2)
    Z3 = F.mul(F.sub(F.sub(F.mul(t, t), Z1Z1), Z2Z2), H)
    return (X3, Y3, Z3)


def _jmul(F, P, k):
    acc = (F.one, F.one, F.zero)
    for bit in bin(k)[2:]:
        acc = _jdouble(F, acc)
        if bit == "1":
            acc = _jadd(F, acc, P)
    return acc


def in_subgroup(F, x, y) -> bool:
    return _jmul(F, (x, y, F.one), R)[2] == F.zero

# ----------------------------------------------------------------------------- decoding

INF = None  # point at infinity


def decode_g1(b: bytes, check_subgroup: bool = True, allow_infinity: bool = False):
    if len(b) != 48:
        raise InvalidPoint("G1 length")
    f = b[0]
    if not f & 0x80:
        raise InvalidPoint("G1 not compressed")
    x = int.from_bytes(bytes([f & 0x1F]) + b[1:], "big")
    if f & 0x40:
        if f & 0x20 or x != 0:
            raise InvalidPoint("G1 bad infinity encoding")
        if not allow_infinity:
            raise InvalidPoint("G1 point at infinity (spec 0.4 V2)")
        return INF
    if x >= Q:
        raise InvalidPoint("G1 x >= q")
    y = fq_sqrt(x * x * x + 4)
    if y is None:
        raise InvalidPoint("G1 not on curve")
    if (y > HALF) != bool(f & 0x20):
        y = (-y) % Q
    if check_subgroup and not in_subgroup(FQ, x, y):
        raise InvalidPoint("G1 not in subgroup")
    return (x, y)


def decode_g2(b: bytes, check_subgroup: bool = True, allow_infinity: bool = False):
    if len(b) != 96:
        raise InvalidPoint("G2 length")
    f = b[0]
    if not f & 0x80:
        raise InvalidPoint("G2 not compressed")
    c1 = int.from_bytes(bytes([f & 0x1F]) + b[1:48], "big")
    c0 = int.from_bytes(b[48:], "big")
    if f & 0x40:
        if f & 0x20 or c0 or c1:
            raise InvalidPoint("G2 bad infinity encoding")
        if not allow_infinity:
            raise InvalidPoint("G2 point at infinity (spec 0.4 V2)")
        return INF
    if c0 >= Q or c1 >= Q:
        raise InvalidPoint("G2 x >= q")
    x = (c0, c1)
    rhs = f2_add(f2_mul(f2_sqr(x), x), (4, 4))
    y = f2_sqrt(rhs)
    if y is None:
        raise InvalidPoint("G2 not on curve")
    largest = y[1] > HALF or (y[1] == 0 and y[0] > HALF)
    if largest != bool(f & 0x20):
        y = f2_neg(y)
    if check_subgroup and not in_subgroup(FQ2, x, y):
        raise InvalidPoint("G2 not in subgroup")
    return (x, y)


def g1_json(P):
    return ["0", "1", "0"] if P is INF else [str(P[0]), str(P[1]), "1"]


def g2_json(P):
    if P is INF:
        return [["0", "0"], ["1", "0"], ["0", "0"]]
    return [[str(P[0][0]), str(P[0][1])], [str(P[1][0]), str(P[1][1])], ["1", "0"]]


def proof_to_snarkjs(proof: bytes):
    """192-byte arkworks-compressed Groth16 proof (A:G1, B:G2, C:G1) -> snarkjs JSON. Raises InvalidPoint."""
    if len(proof) != 192:
        raise InvalidPoint("proof length")
    a = decode_g1(proof[0:48]); bb = decode_g2(proof[48:144]); c = decode_g1(proof[144:192])
    return {"protocol": "groth16", "curve": "bls12381", "pi_a": g1_json(a), "pi_b": g2_json(bb), "pi_c": g1_json(c)}


def vk_to_snarkjs(vk: bytes):
    """arkworks compressed VerifyingKey: alpha_g1 | beta_g2 | gamma_g2 | delta_g2 | u64 LE n | n * G1."""
    if len(vk) < 48 + 3 * 96 + 8:
        raise InvalidPoint("vk length")
    alpha = decode_g1(vk[0:48]); beta = decode_g2(vk[48:144]); gamma = decode_g2(vk[144:240]); delta = decode_g2(vk[240:336])
    n = int.from_bytes(vk[336:344], "little")
    if len(vk) != 344 + 48 * n or n < 1:
        raise InvalidPoint("vk IC length")
    ic = [decode_g1(vk[344 + 48 * i:392 + 48 * i]) for i in range(n)]
    return {"protocol": "groth16", "curve": "bls12381", "nPublic": n - 1,
            "vk_alpha_1": g1_json(alpha), "vk_beta_2": g2_json(beta), "vk_gamma_2": g2_json(gamma),
            "vk_delta_2": g2_json(delta), "IC": [g1_json(p) for p in ic]}
