"""Independent tx/taproot/BIP341-sighash helpers for C's review of A.

Written by C from BIP141/340/341/342 text; only curve arithmetic and Schnorr
signing come from the BIP340 reference implementation in third_party/bips
(loaded by path, read-only). No code from research/A-core is used.
Keys are ephemeral (os.urandom) and never written to disk or logs.
"""
import hashlib, importlib.util, json, os, struct, subprocess

_REF = "third_party/bips/bip-0340/reference.py"
_spec = importlib.util.spec_from_file_location("bip340ref", _REF)
ref = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ref)

C = "research/C-gloam"
CLI = ["bitcoin-cli", "-regtest", f"-datadir={C}/regtest", "-rpcport=18503"]


def rpc(*args, wallet=None):
    cmd = list(CLI) + ([f"-rpcwallet={wallet}"] if wallet else []) + [str(a) for a in args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip())
    out = r.stdout.strip()
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return out


def assert_regtest():
    assert rpc("getblockchaininfo")["chain"] == "regtest", "NOT REGTEST: stop"


# ---------- serialization ----------
def varint(n):
    if n < 0xfd: return bytes([n])
    if n <= 0xffff: return b"\xfd" + struct.pack("<H", n)
    if n <= 0xffffffff: return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)

def ser_bytes(b): return varint(len(b)) + b
def sha256(b): return hashlib.sha256(b).digest()
def dsha(b): return sha256(sha256(b))

class TxIn:
    def __init__(self, txid_hex, vout, sequence=0xfffffffd, amount=0, spk=b""):
        self.txid = bytes.fromhex(txid_hex)[::-1]; self.vout = vout
        self.sequence = sequence; self.amount = amount; self.spk = spk
        self.witness = []
    def outpoint(self): return self.txid + struct.pack("<I", self.vout)

class TxOut:
    def __init__(self, value, spk): self.value = value; self.spk = spk
    def ser(self): return struct.pack("<q", self.value) + ser_bytes(self.spk)

class Tx:
    def __init__(self, version=2, locktime=0):
        self.version = version; self.locktime = locktime; self.vin = []; self.vout = []
    def ser_base(self):
        s = struct.pack("<i", self.version) + varint(len(self.vin))
        for i in self.vin: s += i.outpoint() + ser_bytes(b"") + struct.pack("<I", i.sequence)
        s += varint(len(self.vout)) + b"".join(o.ser() for o in self.vout)
        return s + struct.pack("<I", self.locktime)
    def ser(self):
        if not any(i.witness for i in self.vin): return self.ser_base()
        s = struct.pack("<i", self.version) + b"\x00\x01" + varint(len(self.vin))
        for i in self.vin: s += i.outpoint() + ser_bytes(b"") + struct.pack("<I", i.sequence)
        s += varint(len(self.vout)) + b"".join(o.ser() for o in self.vout)
        for i in self.vin: s += varint(len(i.witness)) + b"".join(ser_bytes(w) for w in i.witness)
        return s + struct.pack("<I", self.locktime)
    def txid(self): return dsha(self.ser_base())[::-1].hex()
    def weight(self):
        return len(self.ser_base()) * 3 + len(self.ser())
    def vsize(self): return (self.weight() + 3) // 4


# ---------- taproot ----------
def xonly(sk_int):
    P = ref.point_mul(ref.G, sk_int); return ref.bytes_from_int(ref.x(P))

def tapleaf_hash(script, ver=0xc0):
    return ref.tagged_hash("TapLeaf", bytes([ver]) + ser_bytes(script))

def taptweak(internal_x, merkle_root=b""):
    t = ref.int_from_bytes(ref.tagged_hash("TapTweak", internal_x + merkle_root))
    P = ref.lift_x(ref.int_from_bytes(internal_x))
    Q = ref.point_add(P, ref.point_mul(ref.G, t))
    return ref.bytes_from_int(ref.x(Q)), (0 if ref.has_even_y(Q) else 1), t

def p2tr_spk(qx): return b"\x51\x20" + qx

def tweaked_seckey(sk_int, merkle_root=b""):
    P = ref.point_mul(ref.G, sk_int)
    d = sk_int if ref.has_even_y(P) else ref.n - sk_int
    _, _, t = taptweak(ref.bytes_from_int(ref.x(P)), merkle_root)
    return (d + t) % ref.n

def new_key(): return ref.int_from_bytes(os.urandom(32)) % (ref.n - 1) + 1

def schnorr(msg32, sk_int):
    return ref.schnorr_sign(msg32, ref.bytes_from_int(sk_int), os.urandom(32))


# ---------- BIP341 signature message ----------
SIGHASH_DEFAULT, SIGHASH_ALL, SIGHASH_NONE, SIGHASH_SINGLE, SIGHASH_ACP = 0, 1, 2, 3, 0x80

def sighash(tx, idx, hash_type, leaf=None, annex=None):
    out_type = SIGHASH_ALL if hash_type == 0 else hash_type & 3
    acp = bool(hash_type & SIGHASH_ACP)
    m = bytes([0x00, hash_type]) + struct.pack("<i", tx.version) + struct.pack("<I", tx.locktime)
    if not acp:
        m += sha256(b"".join(i.outpoint() for i in tx.vin))
        m += sha256(b"".join(struct.pack("<q", i.amount) for i in tx.vin))
        m += sha256(b"".join(ser_bytes(i.spk) for i in tx.vin))
        m += sha256(b"".join(struct.pack("<I", i.sequence) for i in tx.vin))
    if out_type == SIGHASH_ALL:
        m += sha256(b"".join(o.ser() for o in tx.vout))
    ext = 1 if leaf is not None else 0
    m += bytes([ext * 2 + (1 if annex is not None else 0)])
    me = tx.vin[idx]
    if acp:
        m += me.outpoint() + struct.pack("<q", me.amount) + ser_bytes(me.spk) + struct.pack("<I", me.sequence)
    else:
        m += struct.pack("<I", idx)
    if annex is not None:
        m += sha256(ser_bytes(annex))
    if out_type == SIGHASH_SINGLE:
        if idx >= len(tx.vout): raise ValueError("SINGLE without matching output")
        m += sha256(tx.vout[idx].ser())
    if leaf is not None:
        m += tapleaf_hash(leaf) + b"\x00" + b"\xff\xff\xff\xff"
    return ref.tagged_hash("TapSighash", m)


# ---------- scripts ----------
def push(data):
    n = len(data)
    if n == 0: return b"\x00"
    if n < 0x4c: return bytes([n]) + data
    if n <= 0xff: return b"\x4c" + bytes([n]) + data
    if n <= 520: return b"\x4d" + struct.pack("<H", n) + data
    raise ValueError("push > 520")

def pushes(data):
    return b"".join(push(data[i:i + 520]) for i in range(0, len(data), 520))

def generic_envelope_leaf(pk_x, payload, magic=b"CPB1"):
    """<pk> OP_CHECKSIG OP_FALSE OP_IF <magic> <payload in <=520 B pushes> OP_ENDIF"""
    return push(pk_x) + b"\xac" + b"\x00\x63" + push(magic) + pushes(payload) + b"\x68"

def ord_envelope_leaf(pk_x, body, content_type=b"application/octet-stream"):
    """ord envelope as described in docs.ordinals.com/inscriptions.html (tag 1 = content type, tag 0 = body)."""
    return (push(pk_x) + b"\xac" + b"\x00\x63" + push(b"ord") + push(b"\x01") + push(content_type)
            + b"\x00" + pushes(body) + b"\x68")

def control_block(internal_x, parity, ver=0xc0):
    return bytes([ver | parity]) + internal_x

P2A_SPK = bytes.fromhex("51024e73")


# ---------- wallet funding ----------
def addr_for_xonly(qx):
    d = rpc("getdescriptorinfo", f"rawtr({qx.hex()})")["descriptor"]
    return rpc("deriveaddresses", d)[0]

def fund_to_spk(qx, sats, wallet="w"):
    """Core wallet pays `sats` to P2TR(qx); returns (txid, vout)."""
    addr = addr_for_xonly(qx)
    txid = rpc("sendtoaddress", addr, f"{sats/1e8:.8f}", wallet=wallet)
    tx = rpc("getrawtransaction", txid, 1)
    spk_hex = p2tr_spk(qx).hex()
    for o in tx["vout"]:
        if o["scriptPubKey"]["hex"] == spk_hex: return txid, o["n"]
    raise RuntimeError("output not found")

def mine(n=1, wallet="w"):
    a = rpc("getnewaddress", wallet=wallet)
    return rpc("generatetoaddress", n, a)

def tma(*hexes):
    return rpc("testmempoolaccept", json.dumps(list(hexes)))
