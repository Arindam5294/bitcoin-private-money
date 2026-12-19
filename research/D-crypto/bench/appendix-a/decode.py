"""Independent decoder (no arkworks) for spec/APPENDIX-A-serialization.md, checked against
vectors/crypto/groth16.json (hex bytes vs snarkjs decimal coordinates). Python 3.9, stdlib only."""
import json, sys

P = 0x1a0111ea397fe69a4b1ba7b6434bacd764774b84f38512bf6730d2a0f6b0f6241eabfffeb153ffffb9feffffffffaaab
R = 0x73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000001

def fq2_mul(a, b):  # (a0 + a1 u)(b0 + b1 u), u^2 = -1
    return ((a[0]*b[0] - a[1]*b[1]) % P, (a[0]*b[1] + a[1]*b[0]) % P)

def decode_fq_be(b):
    v = int.from_bytes(b, 'big')
    if v >= P: raise ValueError("x >= p (non-canonical)")
    return v

def flags(b0):
    return {"compressed": b0 >> 7 & 1, "infinity": b0 >> 6 & 1, "y_largest": b0 >> 5 & 1}

def g1(b, show=False):
    assert len(b) == 48
    f = flags(b[0]); xb = bytes([b[0] & 0x1f]) + b[1:]
    out = {"first_byte": "0x%02x" % b[0], "flags": f}
    if f["infinity"]:
        out["point"] = "infinity"; return out
    x = decode_fq_be(xb); out["x"] = x
    return out

def g2(b):
    assert len(b) == 96
    f = flags(b[0])
    c1b = bytes([b[0] & 0x1f]) + b[1:48]; c0b = b[48:96]
    out = {"first_byte": "0x%02x" % b[0], "flags": f}
    if f["infinity"]:
        out["point"] = "infinity"; return out
    out["x_c1"] = decode_fq_be(c1b); out["x_c0"] = decode_fq_be(c0b)
    return out

def g1_check(d, sj):
    x, y = int(sj[0]), int(sj[1])
    assert d["x"] == x, "G1 x mismatch"
    assert (y * y - x**3 - 4) % P == 0, "G1 not on curve"
    largest = 1 if y > P - y else 0
    assert d["flags"]["y_largest"] == largest, "G1 sign flag mismatch"
    return {"y": y, "y_largest_by_rule": largest}

def g2_check(d, sj):
    x = (int(sj[0][0]), int(sj[0][1])); y = (int(sj[1][0]), int(sj[1][1]))
    assert (d["x_c0"], d["x_c1"]) == x, "G2 x mismatch (c1 is serialized first)"
    lhs = fq2_mul(y, y); x3 = fq2_mul(fq2_mul(x, x), x)
    rhs = ((x3[0] + 4) % P, (x3[1] + 4) % P)  # b' = 4(1 + u)
    assert lhs == rhs, "G2 not on twist"
    ny = ((-y[0]) % P, (-y[1]) % P)
    largest = 1 if (y[1], y[0]) > (ny[1], ny[0]) else 0  # compare c1 first, then c0
    assert d["flags"]["y_largest"] == largest, "G2 sign flag mismatch"
    return {"y": y, "y_largest_by_rule": largest}

v = json.load(open(sys.argv[1]))
tx = v["txs"][0]
pb = bytes.fromhex(tx["proof_hex"]); assert len(pb) == 192
A, B, C = pb[:48], pb[48:144], pb[144:]
dA, dB, dC = g1(A), g2(B), g1(C)
print("== proof tx0 (192 B) ==")
for name, raw, d in (("A", A, dA), ("B", B, dB), ("C", C, dC)):
    print(name, "bytes", raw[:4].hex() + "…" + raw[-4:].hex(), json.dumps({k: (hex(x) if isinstance(x, int) else x) for k, x in d.items()}))
sj = tx["proof_snarkjs"]
print("A check", g1_check(dA, sj["pi_a"])["y_largest_by_rule"], "B check", g2_check(dB, sj["pi_b"])["y_largest_by_rule"], "C check", g1_check(dC, sj["pi_c"])["y_largest_by_rule"])
print("== public inputs tx0 (Fr, 32 B LE) ==")
for i, e in enumerate(tx["public"]):
    le = bytes.fromhex(e["le"]); val = int.from_bytes(le, 'little')
    assert val < R and str(val) == e["dec"] == tx["public_snarkjs"][i]
print("x[6] v_pub_in le =", tx["public"][6]["le"], "=", tx["public"][6]["dec"])
print("== VK ==")
vb = bytes.fromhex(v["vk_hex"]); print("vk length", len(vb))
off = 0
alpha = g1(vb[0:48]); g1_check(alpha, v["vk_snarkjs"]["vk_alpha_1"]); off = 48
for name in ("vk_beta_2", "vk_gamma_2", "vk_delta_2"):
    d = g2(vb[off:off+96]); g2_check(d, v["vk_snarkjs"][name]); off += 96
n_ic = int.from_bytes(vb[off:off+8], 'little'); print("IC length prefix (u64 LE) bytes", vb[off:off+8].hex(), "=", n_ic); off += 8
for i in range(n_ic):
    d = g1(vb[off:off+48]); g1_check(d, v["vk_snarkjs"]["IC"][i]); off += 48
assert off == len(vb) and n_ic == 11
print("VK fully decoded: alpha(48) + 3 x G2(96) + u64 LE(8) + 11 x G1(48) =", off)
import hashlib
print("vk_id = SHA256(vk bytes) =", hashlib.sha256(vb).hexdigest(), "(json:", v["vk_id"] + ")")
