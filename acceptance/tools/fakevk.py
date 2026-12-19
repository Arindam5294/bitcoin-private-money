"""TEST-ONLY Groth16 verifying key with a KNOWN TRAPDOOR (BLS12-381), and proof simulation.

Purpose: exercise the ledger's accept paths (state updates, staging, reorg, turnstile) before D's prover
exists, and demonstrate test T18 (a forger who knows the setup trapdoor mints value that every reader
accepts). The VK has 11 IC points (10 public inputs, spec §5). It is unrelated to R_transfer: a proof that
verifies against it proves NOTHING about any circuit. Never use outside acceptance tests.

Verification equation (snarkjs/arkworks): e(A,B) = e(alpha,beta) * e(sum x_i IC_i, gamma) * e(C, delta).
With A = a*G1, B = b*G2, IC_i = ic_i*G1 and known scalars, C = (ab - alpha*beta - gamma*sum x_i ic_i)/delta * G1.
"""
import hashlib
import struct

from acceptance.reader import bls
from acceptance.reader.field import R

G1 = (0x17F1D3A73197D7942695638C4FA9AC0FC3688C4F9774B905A14E3A3F171BAC586C55E83FF97A1AEFFB3AF00ADB22C6BB,
      0x08B3F481E3AAA0F1A09E30ED741D8AE4FCF5E095D5D00AF600DB18CB2C04B3EDD03CC744A2888AE40CAA232946C5E7E1)
G2 = ((0x024AA2B2F08F0A91260805272DC51051C6E47AD4FA403B02B4510B647AE3D1770BAC0326A805BBEFD48056C8C121BDB8,
       0x13E02B6052719F607DACD3A088274F65596BD0D09920B61AB5DA61BBDC7F5049334CF11213945D57E5AC7D055D042B7E),
      (0x0CE5D527727D6E118CC9CDC6DA2E351AADFD9BAA8CBDD3A76D429A695160D12C923AC9CC3BACA289E193548608B82801,
       0x0606C4A02EA734CC32ACD2B02BC28B99CB3E287E85A763AF267492AB572E99AB3F370D275CEC1DA1AAA9075FF05F79BE))


def _mul(F, P, k):
    X, Y, Z = bls._jmul(F, (P[0], P[1], F.one), k % R)
    zi = F.inv(Z)
    zi2 = F.mul(zi, zi)
    return (F.mul(X, zi2), F.mul(Y, F.mul(zi2, zi)))


def enc_g1(P) -> bytes:
    x, y = P
    b = bytearray(x.to_bytes(48, "big"))
    b[0] |= 0x80 | (0x20 if y > bls.HALF else 0)
    return bytes(b)


def enc_g2(P) -> bytes:
    (x0, x1), (y0, y1) = P
    b = bytearray(x1.to_bytes(48, "big") + x0.to_bytes(48, "big"))
    largest = y1 > bls.HALF or (y1 == 0 and y0 > bls.HALF)
    b[0] |= 0x80 | (0x20 if largest else 0)
    return bytes(b)


def _scalar(seed: bytes, label: str) -> int:
    return int.from_bytes(hashlib.sha512(seed + label.encode()).digest(), "big") % R or 1


class FakeSetup:
    def __init__(self, seed: bytes, n_public: int = 10):
        self.alpha, self.beta = _scalar(seed, "alpha"), _scalar(seed, "beta")
        self.gamma, self.delta = _scalar(seed, "gamma"), _scalar(seed, "delta")
        self.ic = [_scalar(seed, "ic%d" % i) for i in range(n_public + 1)]
        self.seed = seed

    def vk_bytes(self) -> bytes:
        b = enc_g1(_mul(bls.FQ, G1, self.alpha)) + enc_g2(_mul(bls.FQ2, G2, self.beta))
        b += enc_g2(_mul(bls.FQ2, G2, self.gamma)) + enc_g2(_mul(bls.FQ2, G2, self.delta))
        b += struct.pack("<Q", len(self.ic)) + b"".join(enc_g1(_mul(bls.FQ, G1, s)) for s in self.ic)
        return b

    def simulate(self, public, nonce: bytes = b"") -> bytes:
        a = _scalar(self.seed + nonce + repr(public).encode(), "a")
        b = _scalar(self.seed + nonce + repr(public).encode(), "b")
        acc = (self.ic[0] + sum(x * s for x, s in zip(public, self.ic[1:]))) % R
        c = ((a * b - self.alpha * self.beta - self.gamma * acc) * pow(self.delta, R - 2, R)) % R
        return enc_g1(_mul(bls.FQ, G1, a)) + enc_g2(_mul(bls.FQ2, G2, b)) + enc_g1(_mul(bls.FQ, G1, c))


def junk_proof(seed: bytes) -> bytes:
    """Valid curve points (pass V2) that do not satisfy any statement."""
    k = _scalar(seed, "junk")
    return enc_g1(_mul(bls.FQ, G1, k)) + enc_g2(_mul(bls.FQ2, G2, k + 1)) + enc_g1(_mul(bls.FQ, G1, k + 2))
