"""Records, payload framing, envelope, message M and ext_hash (spec PBIT-v0 §6, §7.1).

Written from spec/PBIT-v0.md DRAFT 0.2. Python 3.9 stdlib only. Decoding is strict: any deviation
raises Reject with a reason code. Encoders exist only to build test vectors.
"""
import hashlib
import struct

from .field import R, NonCanonical, from_le32_canonical

MAGIC_REGTEST = bytes([0xFA, 0xBF, 0xB5, 0xDA])  # spec §1; byte order as in crates/pbit-core/src/lib.rs
KIND_TRANSFER, KIND_MINT, KIND_BURN = 1, 2, 3
FIXED_LEN = 663
CT_LEN = 89
MEMO_MAX = 512
DEST_MAX = 80
EXPIRY_NONE = 0xFFFFFFFF


class Reject(Exception):
    def __init__(self, code, detail=""):
        super().__init__(code if not detail else "%s: %s" % (code, detail))
        self.code = code

# ------------------------------------------------------------------ CompactSize (minimal encoding REQUIRED)


def read_varint(b: bytes, off: int):
    if off >= len(b):
        raise Reject("V1_FORMAT", "varint truncated")
    first = b[off]
    if first < 0xFD:
        return first, off + 1
    size = {0xFD: 2, 0xFE: 4, 0xFF: 8}[first]
    if off + 1 + size > len(b):
        raise Reject("V1_FORMAT", "varint truncated")
    v = int.from_bytes(b[off + 1:off + 1 + size], "little")
    if v < {2: 0xFD, 4: 0x10000, 8: 0x100000000}[size]:
        raise Reject("V1_FORMAT", "non-minimal varint")
    return v, off + 1 + size


def write_varint(n: int) -> bytes:
    if n < 0xFD:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + n.to_bytes(2, "little")
    if n <= 0xFFFFFFFF:
        return b"\xfe" + n.to_bytes(4, "little")
    return b"\xff" + n.to_bytes(8, "little")


def read_varbytes(b: bytes, off: int, limit=None):
    n, off = read_varint(b, off)
    if limit is not None and n > limit:
        raise Reject("V1_FORMAT", "length %d > %d" % (n, limit))
    if off + n > len(b):
        raise Reject("V1_FORMAT", "varbytes truncated")
    return b[off:off + n], off + n

# ------------------------------------------------------------------ record


class Record:
    __slots__ = ("raw", "version", "kind", "vk_index", "anchor_height", "expiry_height", "nf", "cm", "epk", "ct",
                 "proof", "v_pub_in", "v_pub_out", "issuer_sig", "dest", "memo")


def decode_record(raw: bytes) -> Record:
    """V1 (format) + V2 (canonical field elements). Point validity (epk, proof) is checked by the ledger."""
    if len(raw) < FIXED_LEN + 1:
        raise Reject("V1_FORMAT", "short record")
    r = Record()
    r.raw = raw
    r.version, r.kind, r.vk_index = raw[0], raw[1], raw[2]
    if r.version != 0x00:
        raise Reject("V1_UNKNOWN_VERSION")
    if r.kind not in (KIND_TRANSFER, KIND_MINT, KIND_BURN):
        raise Reject("V1_UNKNOWN_KIND")
    r.anchor_height, r.expiry_height = struct.unpack_from("<II", raw, 3)
    try:
        r.nf = [from_le32_canonical(raw[11 + 32 * i:43 + 32 * i]) for i in range(2)]
        r.cm = [from_le32_canonical(raw[75 + 32 * i:107 + 32 * i]) for i in range(3)]
    except NonCanonical:
        raise Reject("V2_NONCANONICAL")
    r.epk = raw[171:204]
    r.ct = [raw[204 + CT_LEN * j:204 + CT_LEN * (j + 1)] for j in range(3)]
    r.proof = raw[471:663]
    off = FIXED_LEN
    r.v_pub_in = r.v_pub_out = 0
    r.issuer_sig = None
    r.dest = b""
    if r.kind == KIND_MINT:
        if off + 72 > len(raw):
            raise Reject("V1_FORMAT", "short MINT tail")
        r.v_pub_in = struct.unpack_from("<Q", raw, off)[0]
        r.issuer_sig = raw[off + 8:off + 72]
        off += 72
    elif r.kind == KIND_BURN:
        if off + 8 > len(raw):
            raise Reject("V1_FORMAT", "short BURN tail")
        r.v_pub_out = struct.unpack_from("<Q", raw, off)[0]
        r.dest, off = read_varbytes(raw, off + 8, DEST_MAX)
    r.memo, off = read_varbytes(raw, off, MEMO_MAX)
    if off != len(raw):
        raise Reject("V1_FORMAT", "trailing bytes")
    return r


def encode_record(kind, vk_index, anchor_height, expiry_height, nf, cm, epk, ct, proof,
                  v_pub_in=0, v_pub_out=0, issuer_sig=b"\x00" * 64, dest=b"", memo=b"", version=0) -> bytes:
    """Test-vector encoder. Field elements are given as 32-byte strings (to allow non-canonical tests)."""
    assert len(nf) == 2 and len(cm) == 3 and len(epk) == 33 and len(ct) == 3 and len(proof) == 192
    b = bytes([version, kind, vk_index]) + struct.pack("<II", anchor_height, expiry_height)
    b += b"".join(nf) + b"".join(cm) + epk + b"".join(ct) + proof
    if kind == KIND_MINT:
        b += struct.pack("<Q", v_pub_in) + issuer_sig
    elif kind == KIND_BURN:
        b += struct.pack("<Q", v_pub_out) + write_varint(len(dest)) + dest
    return b + write_varint(len(memo)) + memo


def message_m(r: Record, magic: bytes, vk_id: bytes, anchor_block_hash: bytes) -> bytes:
    """Spec §6.3. anchor_block_hash in internal byte order."""
    m = magic + bytes([r.version, r.kind]) + vk_id + struct.pack("<I", r.anchor_height) + anchor_block_hash
    m += struct.pack("<I", r.expiry_height) + r.epk + r.ct[0] + r.ct[1] + r.ct[2]
    if r.kind == KIND_MINT:
        m += struct.pack("<Q", r.v_pub_in)
    elif r.kind == KIND_BURN:
        m += struct.pack("<Q", r.v_pub_out) + write_varint(len(r.dest)) + r.dest
    return m + write_varint(len(r.memo)) + r.memo


def ext_hash(m: bytes) -> int:
    return int.from_bytes(hashlib.sha256(b"PBIT/v0/ext" + m).digest(), "big") % (1 << 253)


def mint_sighash(raw: bytes) -> bytes:
    return hashlib.sha256(b"PBIT/v0/mint" + raw[0:671]).digest()


def public_inputs(r: Record, anchor: int, asset: int, ext: int):
    asset_pub = asset if r.kind in (KIND_MINT, KIND_BURN) else 0
    return [anchor, r.nf[0], r.nf[1], r.cm[0], r.cm[1], r.cm[2], r.v_pub_in, r.v_pub_out, asset_pub, ext]

# ------------------------------------------------------------------ payload framing


def decode_payload(payload: bytes):
    n, off = read_varint(payload, 0)
    out = []
    for _ in range(n):
        rec, off = read_varbytes(payload, off)
        out.append(rec)
    if off != len(payload):
        raise Reject("ENVELOPE_PAYLOAD", "trailing bytes")
    return out


def encode_payload(records) -> bytes:
    return write_varint(len(records)) + b"".join(write_varint(len(x)) + x for x in records)

# ------------------------------------------------------------------ envelope (§7.1)


def _read_push(s: bytes, i: int):
    """Returns (data, next_index) for a minimal push in the spec sense, else raises Reject."""
    op = s[i]
    if 1 <= op <= 75:
        n, j = op, i + 1
    elif op == 0x4C:
        if i + 1 >= len(s):
            raise Reject("ENVELOPE", "truncated")
        n, j = s[i + 1], i + 2
        if n < 76:
            raise Reject("ENVELOPE", "non-minimal PUSHDATA1")
    elif op == 0x4D:
        if i + 2 >= len(s):
            raise Reject("ENVELOPE", "truncated")
        n, j = int.from_bytes(s[i + 1:i + 3], "little"), i + 3
        if n < 256 or n > 520:
            raise Reject("ENVELOPE", "PUSHDATA2 length out of range")
    else:
        raise Reject("ENVELOPE", "non-push opcode 0x%02x" % op)
    if j + n > len(s):
        raise Reject("ENVELOPE", "push truncated")
    return s[j:j + n], j + n


def parse_envelope(script: bytes):
    """Return the payload of a PBIT envelope, or raise Reject. Exact layout of spec §7.1."""
    if len(script) < 37 or script[0] != 0x20 or script[33] != 0xAC or script[34] != 0x00 or script[35] != 0x63:
        raise Reject("ENVELOPE", "not a PBIT envelope")
    i = 36
    pushes = []
    while True:
        if i >= len(script):
            raise Reject("ENVELOPE", "missing OP_ENDIF")
        if script[i] == 0x68:
            if i != len(script) - 1:
                raise Reject("ENVELOPE", "bytes after OP_ENDIF")
            break
        data, i = _read_push(script, i)
        pushes.append(data)
    if len(pushes) < 3 or pushes[0] != b"PBIT":
        raise Reject("ENVELOPE", "not a PBIT envelope")
    if pushes[1] != b"\x00":
        raise Reject("ENVELOPE_UNKNOWN_VERSION")
    return b"".join(pushes[2:])


def tapscript_of_input(witness_hex, prevout_spk_hex=None):
    """Spec 0.7 §7.1 (Δ7, E): only taproot script-path spends are read. The prevout scriptPubKey is
    witness v1 with a 32-byte program (OP_1 <32>), the witness has >= 2 elements, no annex (last element
    not starting with 0x50), and the last element is a control block (33 + 32k bytes, k <= 128, first
    byte & 0xfe == 0xc0). The tapscript is the second-to-last element. Anything else: None (not read).
    prevout_spk_hex=None is accepted only by unit tests that feed witnesses without a prevout."""
    if prevout_spk_hex is not None:
        spk = bytes.fromhex(prevout_spk_hex)
        if not (len(spk) == 34 and spk[0] == 0x51 and spk[1] == 0x20):
            return None
    if len(witness_hex) < 2:
        return None
    last = bytes.fromhex(witness_hex[-1])
    if last[:1] == b"\x50":
        return None  # annex present
    n = len(last)
    if n < 33 or (n - 33) % 32 != 0 or (n - 33) // 32 > 128 or (last[0] & 0xFE) != 0xC0:
        return None  # last element is not a control block: not a script-path spend
    return bytes.fromhex(witness_hex[-2])


def build_envelope_script(xonly_key: bytes, payload: bytes, chunk=520) -> bytes:
    """Encoder for tests: canonical pushes only."""
    def push(d):
        n = len(d)
        if n <= 75:
            return bytes([n]) + d
        if n <= 255:
            return b"\x4c" + bytes([n]) + d
        return b"\x4d" + n.to_bytes(2, "little") + d
    s = b"\x20" + xonly_key + b"\xac\x00\x63" + push(b"PBIT") + push(b"\x00")
    for k in range(0, len(payload), chunk):
        s += push(payload[k:k + chunk])
    return s + b"\x68"
