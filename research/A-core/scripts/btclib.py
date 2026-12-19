"""Minimal Bitcoin library for regtest experiments (Python 3.9 stdlib only).

Derived from the BIP340 reference implementation in
third_party/bips/bip-0340/reference.py (bitcoin/bips@c383715) and from the
BIP341/342 specification. Not constant-time, not for real funds.
"""
import hashlib
import os
import struct

# ---------------------------------------------------------------- secp256k1
P = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEFFFFFC2F
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)


def tagged_hash(tag, msg):
    th = hashlib.sha256(tag.encode()).digest()
    return hashlib.sha256(th + th + msg).digest()


def sha256(b):
    return hashlib.sha256(b).digest()


def hash256(b):
    return sha256(sha256(b))


# Jacobian coordinates for speed
def _jac_double(p1):
    x1, y1, z1 = p1
    if y1 == 0:
        return (0, 0, 0)
    s = (4 * x1 * y1 * y1) % P
    m = (3 * x1 * x1) % P
    x3 = (m * m - 2 * s) % P
    y3 = (m * (s - x3) - 8 * y1 * y1 * y1 * y1) % P
    z3 = (2 * y1 * z1) % P
    return (x3, y3, z3)


def _jac_add(p1, p2):
    if p1[2] == 0:
        return p2
    if p2[2] == 0:
        return p1
    x1, y1, z1 = p1
    x2, y2, z2 = p2
    z1z1 = z1 * z1 % P
    z2z2 = z2 * z2 % P
    u1 = x1 * z2z2 % P
    u2 = x2 * z1z1 % P
    s1 = y1 * z2 * z2z2 % P
    s2 = y2 * z1 * z1z1 % P
    if u1 == u2:
        if s1 != s2:
            return (0, 0, 0)
        return _jac_double(p1)
    h = (u2 - u1) % P
    r = (s2 - s1) % P
    h2 = h * h % P
    h3 = h * h2 % P
    u1h2 = u1 * h2 % P
    x3 = (r * r - h3 - 2 * u1h2) % P
    y3 = (r * (u1h2 - x3) - s1 * h3) % P
    z3 = h * z1 * z2 % P
    return (x3, y3, z3)


def _to_affine(pj):
    if pj[2] == 0:
        return None
    zi = pow(pj[2], P - 2, P)
    zi2 = zi * zi % P
    return (pj[0] * zi2 % P, pj[1] * zi2 * zi % P)


def point_mul(pt, k):
    r = (0, 0, 0)
    a = (pt[0], pt[1], 1)
    while k:
        if k & 1:
            r = _jac_add(r, a)
        a = _jac_double(a)
        k >>= 1
    return _to_affine(r)


def point_add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    return _to_affine(_jac_add((p1[0], p1[1], 1), (p2[0], p2[1], 1)))


def lift_x(x):
    if x >= P:
        return None
    y_sq = (pow(x, 3, P) + 7) % P
    y = pow(y_sq, (P + 1) // 4, P)
    if pow(y, 2, P) != y_sq:
        return None
    return (x, y if y & 1 == 0 else P - y)


def i2b(x):
    return x.to_bytes(32, "big")


def b2i(b):
    return int.from_bytes(b, "big")


def xonly(pt):
    return i2b(pt[0])


def pubkey_gen(seckey):
    d = b2i(seckey)
    assert 1 <= d < N
    return xonly(point_mul(G, d))


def schnorr_sign(msg, seckey, aux_rand=None):
    if aux_rand is None:
        aux_rand = os.urandom(32)
    d0 = b2i(seckey)
    assert 1 <= d0 < N
    Pt = point_mul(G, d0)
    d = d0 if Pt[1] % 2 == 0 else N - d0
    t = bytes(a ^ b for a, b in zip(i2b(d), tagged_hash("BIP0340/aux", aux_rand)))
    k0 = b2i(tagged_hash("BIP0340/nonce", t + xonly(Pt) + msg)) % N
    assert k0 != 0
    R = point_mul(G, k0)
    k = N - k0 if R[1] % 2 else k0
    e = b2i(tagged_hash("BIP0340/challenge", xonly(R) + xonly(Pt) + msg)) % N
    sig = xonly(R) + i2b((k + e * d) % N)
    assert schnorr_verify(msg, xonly(Pt), sig)
    return sig


def schnorr_verify(msg, pubkey, sig):
    Pt = lift_x(b2i(pubkey))
    r = b2i(sig[:32])
    s = b2i(sig[32:])
    if Pt is None or r >= P or s >= N:
        return False
    e = b2i(tagged_hash("BIP0340/challenge", sig[:32] + pubkey + msg)) % N
    R = point_add(point_mul(G, s), point_mul(Pt, N - e))
    return R is not None and R[1] % 2 == 0 and R[0] == r


# ---------------------------------------------------------------- taproot
def tapleaf_hash(script, leaf_version=0xC0):
    return tagged_hash("TapLeaf", bytes([leaf_version]) + ser_compact(len(script)) + script)


def tapbranch_hash(a, b):
    if b < a:
        a, b = b, a
    return tagged_hash("TapBranch", a + b)


def taproot_tweak_pubkey(internal_xonly, merkle_root):
    """Returns (output_xonly, parity)."""
    t = b2i(tagged_hash("TapTweak", internal_xonly + (merkle_root or b"")))
    assert t < N
    Pt = lift_x(b2i(internal_xonly))
    Q = point_add(Pt, point_mul(G, t))
    return xonly(Q), Q[1] & 1


def taproot_tweak_seckey(seckey, merkle_root):
    d0 = b2i(seckey)
    Pt = point_mul(G, d0)
    d = d0 if Pt[1] % 2 == 0 else N - d0
    t = b2i(tagged_hash("TapTweak", xonly(Pt) + (merkle_root or b"")))
    return i2b((d + t) % N)


def control_block(internal_xonly, parity, path=(), leaf_version=0xC0):
    return bytes([leaf_version | parity]) + internal_xonly + b"".join(path)


def p2tr_spk(output_xonly):
    return b"\x51\x20" + output_xonly


# ---------------------------------------------------------------- script
OP_0 = 0x00
OP_PUSHDATA1 = 0x4C
OP_PUSHDATA2 = 0x4D
OP_1 = 0x51
OP_IF = 0x63
OP_ENDIF = 0x68
OP_DROP = 0x75
OP_2DROP = 0x6D
OP_RETURN = 0x6A
OP_CHECKSIG = 0xAC
OP_CHECKSIGVERIFY = 0xAD
OP_CHECKMULTISIG = 0xAE


def push(data):
    """Minimal push encoding (as required by MINIMALDATA where executed)."""
    n = len(data)
    if n == 0:
        return bytes([OP_0])
    if n == 1 and 1 <= data[0] <= 16:
        return bytes([0x50 + data[0]])
    if n == 1 and data[0] == 0x81:
        return bytes([0x4F])
    if n <= 75:
        return bytes([n]) + data
    if n <= 255:
        return bytes([OP_PUSHDATA1, n]) + data
    if n <= 65535:
        return bytes([OP_PUSHDATA2]) + struct.pack("<H", n) + data
    return bytes([0x4E]) + struct.pack("<I", n) + data


def push_raw(data):
    """Direct push without converting 1-byte values to OP_n (ord uses push_slice which does this)."""
    n = len(data)
    if n == 0:
        return bytes([OP_0])
    if n <= 75:
        return bytes([n]) + data
    if n <= 255:
        return bytes([OP_PUSHDATA1, n]) + data
    return bytes([OP_PUSHDATA2]) + struct.pack("<H", n) + data


def chunks(b, size=520):
    return [b[i:i + size] for i in range(0, len(b), size)]


def ord_envelope(body, content_type=b"application/octet-stream", extra_fields=()):
    """Byte-identical to ord 0.29.2 Inscription::append_reveal_script_to_builder for
    content_type + body (fields pushed with push_slice -> direct pushes)."""
    s = bytes([OP_0, OP_IF]) + push_raw(b"ord")
    if content_type is not None:
        s += push_raw(b"\x01") + push_raw(content_type)
    for tag, val in extra_fields:
        s += push_raw(tag) + push_raw(val)
    if body is not None:
        s += push_raw(b"")
        for c in chunks(body):
            s += push_raw(c)
    s += bytes([OP_ENDIF])
    return s


def generic_envelope(body, magic=b"PBM1"):
    """Non-ord envelope: OP_FALSE OP_IF <magic> <chunks...> OP_ENDIF."""
    s = bytes([OP_0, OP_IF]) + push_raw(magic)
    for c in chunks(body):
        s += push_raw(c)
    return s + bytes([OP_ENDIF])


def checksig_leaf(xonly_pk):
    return push_raw(xonly_pk) + bytes([OP_CHECKSIG])


# ---------------------------------------------------------------- tx
def ser_compact(n):
    if n < 253:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xFFFFFFFF:
        return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)


def read_compact(b, i):
    v = b[i]
    if v < 253:
        return v, i + 1
    if v == 253:
        return struct.unpack_from("<H", b, i + 1)[0], i + 3
    if v == 254:
        return struct.unpack_from("<I", b, i + 1)[0], i + 5
    return struct.unpack_from("<Q", b, i + 1)[0], i + 9


class TxIn:
    def __init__(self, txid_hex, vout, sequence=0xFFFFFFFD, script_sig=b""):
        self.prev_txid = bytes.fromhex(txid_hex)[::-1]
        self.vout = vout
        self.sequence = sequence
        self.script_sig = script_sig
        self.witness = []

    def outpoint(self):
        return self.prev_txid + struct.pack("<I", self.vout)


class TxOut:
    def __init__(self, value, spk):
        self.value = value
        self.spk = spk

    def ser(self):
        return struct.pack("<q", self.value) + ser_compact(len(self.spk)) + self.spk


class Tx:
    def __init__(self, version=2, locktime=0):
        self.version = version
        self.locktime = locktime
        self.vin = []
        self.vout = []

    def ser_legacy(self):
        b = struct.pack("<i", self.version) + ser_compact(len(self.vin))
        for i in self.vin:
            b += i.outpoint() + ser_compact(len(i.script_sig)) + i.script_sig + struct.pack("<I", i.sequence)
        b += ser_compact(len(self.vout)) + b"".join(o.ser() for o in self.vout)
        return b + struct.pack("<I", self.locktime)

    def has_witness(self):
        return any(i.witness for i in self.vin)

    def ser(self):
        if not self.has_witness():
            return self.ser_legacy()
        b = struct.pack("<i", self.version) + b"\x00\x01" + ser_compact(len(self.vin))
        for i in self.vin:
            b += i.outpoint() + ser_compact(len(i.script_sig)) + i.script_sig + struct.pack("<I", i.sequence)
        b += ser_compact(len(self.vout)) + b"".join(o.ser() for o in self.vout)
        for i in self.vin:
            b += ser_compact(len(i.witness)) + b"".join(ser_compact(len(w)) + w for w in i.witness)
        return b + struct.pack("<I", self.locktime)

    def txid(self):
        return hash256(self.ser_legacy())[::-1].hex()

    def wtxid(self):
        return hash256(self.ser())[::-1].hex()

    def weight(self):
        base = len(self.ser_legacy())
        total = len(self.ser())
        return base * 3 + total

    def vsize(self):
        return (self.weight() + 3) // 4

    def hex(self):
        return self.ser().hex()


SIGHASH_DEFAULT = 0x00
SIGHASH_ALL = 0x01
SIGHASH_NONE = 0x02
SIGHASH_SINGLE = 0x03
SIGHASH_ANYONECANPAY = 0x80


def sighash_taproot(tx, in_pos, spent_outputs, hash_type=SIGHASH_DEFAULT, leaf_hash=None, annex=None,
                    codesep_pos=0xFFFFFFFF):
    """BIP341 SigMsg + BIP342 extension; mirrors SignatureHashSchnorr in
    bitcoin-v32.1/src/script/interpreter.cpp."""
    assert hash_type in (0, 1, 2, 3, 0x81, 0x82, 0x83)
    out_type = SIGHASH_ALL if hash_type == 0 else hash_type & 3
    acp = hash_type & SIGHASH_ANYONECANPAY
    m = b"\x00" + bytes([hash_type]) + struct.pack("<i", tx.version) + struct.pack("<I", tx.locktime)
    if not acp:
        m += sha256(b"".join(i.outpoint() for i in tx.vin))
        m += sha256(b"".join(struct.pack("<q", o.value) for o in spent_outputs))
        m += sha256(b"".join(ser_compact(len(o.spk)) + o.spk for o in spent_outputs))
        m += sha256(b"".join(struct.pack("<I", i.sequence) for i in tx.vin))
    if out_type == SIGHASH_ALL:
        m += sha256(b"".join(o.ser() for o in tx.vout))
    ext_flag = 1 if leaf_hash is not None else 0
    m += bytes([ext_flag * 2 + (1 if annex is not None else 0)])
    if acp:
        i = tx.vin[in_pos]
        so = spent_outputs[in_pos]
        m += i.outpoint() + so.ser() + struct.pack("<I", i.sequence)
    else:
        m += struct.pack("<I", in_pos)
    if annex is not None:
        m += sha256(ser_compact(len(annex)) + annex)
    if out_type == SIGHASH_SINGLE:
        m += sha256(tx.vout[in_pos].ser())
    if leaf_hash is not None:
        m += leaf_hash + b"\x00" + struct.pack("<I", codesep_pos)
    return tagged_hash("TapSighash", m)


def sig_with_type(sig64, hash_type):
    return sig64 if hash_type == SIGHASH_DEFAULT else sig64 + bytes([hash_type])


# ---------------------------------------------------------------- bech32m
_CHARSET = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _polymod(values):
    gen = [0x3B6A57B2, 0x26508E6D, 0x1EA119FA, 0x3D4233DD, 0x2A1462B3]
    chk = 1
    for v in values:
        b = chk >> 25
        chk = (chk & 0x1FFFFFF) << 5 ^ v
        for i in range(5):
            chk ^= gen[i] if ((b >> i) & 1) else 0
    return chk


def _hrp_expand(hrp):
    return [ord(x) >> 5 for x in hrp] + [0] + [ord(x) & 31 for x in hrp]


def _convertbits(data, frombits, tobits, pad=True):
    acc = 0
    bits = 0
    ret = []
    maxv = (1 << tobits) - 1
    for value in data:
        acc = (acc << frombits) | value
        bits += frombits
        while bits >= tobits:
            bits -= tobits
            ret.append((acc >> bits) & maxv)
    if pad and bits:
        ret.append((acc << (tobits - bits)) & maxv)
    return ret


def segwit_addr(witver, prog, hrp="bcrt"):
    const = 0x2BC830A3 if witver > 0 else 1
    data = [witver] + _convertbits(prog, 8, 5)
    values = _hrp_expand(hrp) + data
    pm = _polymod(values + [0] * 6) ^ const
    checksum = [(pm >> 5 * (5 - i)) & 31 for i in range(6)]
    return hrp + "1" + "".join(_CHARSET[d] for d in data + checksum)


def p2tr_addr(output_xonly, hrp="bcrt"):
    return segwit_addr(1, output_xonly, hrp)


# ---------------------------------------------------------------- parsing helpers
def parse_script(script):
    """Return list of (opcode, data_or_None, offset)."""
    out = []
    i = 0
    while i < len(script):
        op = script[i]
        start = i
        i += 1
        if 1 <= op <= 75:
            out.append((op, script[i:i + op], start))
            i += op
        elif op == OP_PUSHDATA1:
            n = script[i]
            out.append((op, script[i + 1:i + 1 + n], start))
            i += 1 + n
        elif op == OP_PUSHDATA2:
            n = struct.unpack_from("<H", script, i)[0]
            out.append((op, script[i + 2:i + 2 + n], start))
            i += 2 + n
        elif op == 0x4E:
            n = struct.unpack_from("<I", script, i)[0]
            out.append((op, script[i + 4:i + 4 + n], start))
            i += 4 + n
        elif op == 0:
            out.append((op, b"", start))
        else:
            out.append((op, None, start))
    return out


def parse_tx(raw):
    """Parse a serialized tx; returns dict with byte offsets for the witness map."""
    b = raw
    i = 0
    d = {"offsets": {}}
    d["version"] = struct.unpack_from("<i", b, 0)[0]
    i = 4
    segwit = b[4] == 0 and b[5] == 1
    if segwit:
        d["offsets"]["marker_flag"] = (4, 6)
        i = 6
    nin, i = read_compact(b, i)
    vin = []
    for _ in range(nin):
        s = i
        txid = b[i:i + 32][::-1].hex()
        vout = struct.unpack_from("<I", b, i + 32)[0]
        i += 36
        ln, i = read_compact(b, i)
        ss = b[i:i + ln]
        i += ln
        seq = struct.unpack_from("<I", b, i)[0]
        i += 4
        vin.append({"txid": txid, "vout": vout, "scriptSig": ss.hex(), "sequence": seq, "range": (s, i)})
    nout, i = read_compact(b, i)
    vout = []
    for _ in range(nout):
        s = i
        val = struct.unpack_from("<q", b, i)[0]
        i += 8
        ln, i = read_compact(b, i)
        spk = b[i:i + ln]
        i += ln
        vout.append({"value": val, "spk": spk.hex(), "range": (s, i)})
    if segwit:
        for inp in vin:
            ws = i
            n, i = read_compact(b, i)
            items = []
            for _ in range(n):
                s = i
                ln, i = read_compact(b, i)
                items.append({"len": ln, "range": (s, i + ln), "data_start": i})
                inp.setdefault("witness_raw", []).append(b[i:i + ln])
                i += ln
            inp["witness"] = items
            inp["witness_range"] = (ws, i)
    d["locktime"] = struct.unpack_from("<I", b, i)[0]
    d["offsets"]["locktime"] = (i, i + 4)
    d["vin"] = vin
    d["vout"] = vout
    return d
