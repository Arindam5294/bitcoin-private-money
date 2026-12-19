"""Minimal regtest transaction toolkit for agent B experiments.

Only for regtest. Uses the BIP340 reference implementation from
third_party/bips (bitcoin/bips@c383715) for Schnorr signatures and implements
BIP341 key-path / script-path signing for SIGHASH_DEFAULT.

Private keys are ephemeral, generated with os.urandom and stored only in the
session scratchpad (KEYFILE), never in logs or reports.
"""
import hashlib
import importlib.util
import json
import os
import struct
import subprocess

B = "research/B-ordinals"
KEYFILE = os.environ.get(
    "B_KEYFILE", "<scratchpad>/b-keys.json"
)
_spec = importlib.util.spec_from_file_location(
    "bip340", "third_party/bips/bip-0340/reference.py"
)
bip340 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bip340)

N = bip340.n
G = bip340.G


# ---------------------------------------------------------------- RPC helpers
def bcli(*args, wallet=None):
    cmd = ["bitcoin-cli", "-regtest", f"-datadir={B}/regtest", "-rpcport=18502"]
    if wallet:
        cmd.append(f"-rpcwallet={wallet}")
    cmd += [str(a) for a in args]
    out = subprocess.run(cmd, capture_output=True, text=True)
    if out.returncode != 0:
        raise RuntimeError(f"bitcoin-cli {args[0]} failed: {out.stderr.strip()}")
    s = out.stdout.strip()
    try:
        return json.loads(s)
    except json.JSONDecodeError:
        return s


def assert_regtest():
    info = bcli("getblockchaininfo")
    assert info["chain"] == "regtest", "refusing to run: not regtest"


# ---------------------------------------------------------------- encoding
def sha256(b):
    return hashlib.sha256(b).digest()


def tagged_hash(tag, msg):
    return bip340.tagged_hash(tag, msg)


def compact(n):
    if n < 0xFD:
        return bytes([n])
    if n <= 0xFFFF:
        return b"\xfd" + struct.pack("<H", n)
    if n <= 0xFFFFFFFF:
        return b"\xfe" + struct.pack("<I", n)
    return b"\xff" + struct.pack("<Q", n)


def push(data: bytes) -> bytes:
    """Script push of `data` (minimal for length; data itself never converted to OP_n)."""
    n = len(data)
    if n == 0:
        return b"\x00"
    if n <= 75:
        return bytes([n]) + data
    if n <= 255:
        return b"\x4c" + bytes([n]) + data
    if n <= 520:
        return b"\x4d" + struct.pack("<H", n) + data
    raise ValueError("push > 520 bytes")


def leb128(n: int) -> bytes:
    out = bytearray()
    while n >> 7:
        out.append((n & 0x7F) | 0x80)
        n >>= 7
    out.append(n)
    return bytes(out)


# ---------------------------------------------------------------- runestones
def runestone_payload(fields=(), edicts=(), raw_ints_after_edicts=()):
    """fields: list of (tag, value); edicts: list of (block, tx, amount, output)
    (absolute ids, sorted and delta-encoded here as in ord's encipher)."""
    p = b"".join(leb128(t) + leb128(v) for t, v in fields)
    if edicts or raw_ints_after_edicts:
        p += leb128(0)
        prev = (0, 0)
        for (blk, tx, amt, out) in sorted(edicts):
            dblk = blk - prev[0]
            dtx = tx - prev[1] if dblk == 0 else tx
            p += leb128(dblk) + leb128(dtx) + leb128(amt) + leb128(out)
            prev = (blk, tx)
        p += b"".join(leb128(i) for i in raw_ints_after_edicts)
    return p


def runestone_script(payload: bytes, extra_script: bytes = b"", raw_payload_suffix: bytes = b""):
    """OP_RETURN OP_13 <payload pushes...> [extra_script]."""
    data = payload + raw_payload_suffix
    s = b"\x6a\x5d"
    for i in range(0, len(data), 520):
        s += push(data[i : i + 520])
    return s + extra_script


def op_return(data: bytes) -> bytes:
    return b"\x6a" + push(data)


# ---------------------------------------------------------------- keys
def load_keys():
    if os.path.exists(KEYFILE):
        return json.load(open(KEYFILE))
    return {}


def save_keys(k):
    os.makedirs(os.path.dirname(KEYFILE), exist_ok=True)
    with open(KEYFILE, "w") as f:
        json.dump(k, f)
    os.chmod(KEYFILE, 0o600)


def get_key(name):
    k = load_keys()
    if name not in k:
        while True:
            sk = os.urandom(32)
            if 0 < int.from_bytes(sk, "big") < N:
                break
        k[name] = sk.hex()
        save_keys(k)
    return bytes.fromhex(k[name])


def xonly(sk: bytes) -> bytes:
    return bip340.pubkey_gen(sk)


def taptweak(internal_x: bytes, merkle_root: bytes = b""):
    t = int.from_bytes(tagged_hash("TapTweak", internal_x + merkle_root), "big")
    P = bip340.lift_x(int.from_bytes(internal_x, "big"))
    Q = bip340.point_add(P, bip340.point_mul(G, t))
    return t, Q


def keypath_output(sk: bytes):
    """BIP86-style output: no script tree. Returns (spk, output_xonly, tweaked_sk)."""
    d = int.from_bytes(sk, "big")
    P = bip340.point_mul(G, d)
    if not bip340.has_even_y(P):
        d = N - d
    px = bip340.bytes_from_point(P)
    t, Q = taptweak(px)
    dt = (d + t) % N
    qx = bip340.bytes_from_point(Q)
    return b"\x51\x20" + qx, qx, dt.to_bytes(32, "big")


def leaf_hash(script: bytes) -> bytes:
    return tagged_hash("TapLeaf", b"\xc0" + compact(len(script)) + script)


def scriptpath_output(internal_sk: bytes, script: bytes):
    """Single-leaf tree. Returns (spk, control_block, leaf_hash)."""
    px = xonly(internal_sk)
    lh = leaf_hash(script)
    t, Q = taptweak(px, lh)
    parity = 0 if bip340.has_even_y(Q) else 1
    cb = bytes([0xC0 | parity]) + px
    return b"\x51\x20" + bip340.bytes_from_point(Q), cb, lh


def address_for_spk(spk: bytes) -> str:
    assert spk[:2] == b"\x51\x20"
    desc = f"rawtr({spk[2:].hex()})"
    info = bcli("getdescriptorinfo", desc)
    return bcli("deriveaddresses", info["descriptor"])[0]


# ---------------------------------------------------------------- envelope
def envelope_script(pubkey_x: bytes, content_type: bytes, body: bytes, extra_fields=()):
    """<pk> OP_CHECKSIG OP_FALSE OP_IF 'ord' <tag 1> <ctype> [fields] OP_0 <body chunks> OP_ENDIF"""
    s = push(pubkey_x) + b"\xac" + b"\x00\x63" + push(b"ord")
    s += push(b"\x01") + push(content_type)
    for tag, val in extra_fields:
        s += push(bytes([tag])) + push(val)
    s += b"\x00"
    for i in range(0, len(body), 520):
        s += push(body[i : i + 520])
    s += b"\x68"
    return s


# ---------------------------------------------------------------- transactions
def ser_outpoint(txid_hex, vout):
    return bytes.fromhex(txid_hex)[::-1] + struct.pack("<I", vout)


def ser_output(value, spk):
    return struct.pack("<q", value) + compact(len(spk)) + spk


def ser_tx(tx, witness=True):
    has_w = witness and any(i.get("witness") for i in tx["vin"])
    s = struct.pack("<i", tx["version"])
    if has_w:
        s += b"\x00\x01"
    s += compact(len(tx["vin"]))
    for i in tx["vin"]:
        s += ser_outpoint(i["txid"], i["vout"]) + compact(0) + struct.pack("<I", i.get("sequence", 0xFFFFFFFD))
    s += compact(len(tx["vout"]))
    for o in tx["vout"]:
        s += ser_output(o["value"], o["spk"])
    if has_w:
        for i in tx["vin"]:
            w = i.get("witness", [])
            s += compact(len(w)) + b"".join(compact(len(x)) + x for x in w)
    s += struct.pack("<I", tx["locktime"])
    return s


def txid(tx):
    return sha256(sha256(ser_tx(tx, witness=False)))[::-1].hex()


def taproot_sighash(tx, idx, spent, leaf=None, hash_type=0):
    """BIP341 SigMsg for SIGHASH_DEFAULT; spent = list of (value, spk) for every input."""
    assert hash_type == 0
    m = b"\x00" + bytes([hash_type])
    m += struct.pack("<i", tx["version"]) + struct.pack("<I", tx["locktime"])
    m += sha256(b"".join(ser_outpoint(i["txid"], i["vout"]) for i in tx["vin"]))
    m += sha256(b"".join(struct.pack("<q", v) for v, _ in spent))
    m += sha256(b"".join(compact(len(spk)) + spk for _, spk in spent))
    m += sha256(b"".join(struct.pack("<I", i.get("sequence", 0xFFFFFFFD)) for i in tx["vin"]))
    m += sha256(b"".join(ser_output(o["value"], o["spk"]) for o in tx["vout"]))
    ext = 1 if leaf is not None else 0
    m += bytes([ext * 2]) + struct.pack("<I", idx)
    if leaf is not None:
        m += leaf + b"\x00" + b"\xff\xff\xff\xff"
    return tagged_hash("TapSighash", m)


def sign_keypath(tx, idx, spent, tweaked_sk):
    msg = taproot_sighash(tx, idx, spent)
    sig = bip340.schnorr_sign(msg, tweaked_sk, os.urandom(32))
    tx["vin"][idx]["witness"] = [sig]


def sign_scriptpath(tx, idx, spent, leaf_sk, script, control_block):
    lh = leaf_hash(script)
    msg = taproot_sighash(tx, idx, spent, leaf=lh)
    sig = bip340.schnorr_sign(msg, leaf_sk, os.urandom(32))
    tx["vin"][idx]["witness"] = [sig, script, control_block]


def get_txout(txid_hex, vout):
    raw = bcli("getrawtransaction", txid_hex, 1)
    o = raw["vout"][vout]
    return round(o["value"] * 1e8), bytes.fromhex(o["scriptPubKey"]["hex"])


def broadcast(tx, label, logdir=f"{B}/logs/runes-exp"):
    os.makedirs(logdir, exist_ok=True)
    raw = ser_tx(tx).hex()
    tma = bcli("testmempoolaccept", json.dumps([raw]))[0]
    rec = {"label": label, "txid": txid(tx), "testmempoolaccept": tma}
    with open(f"{logdir}/{label}.rawtx.hex", "w") as f:
        f.write(raw + "\n")
    if tma.get("allowed"):
        rec["sent"] = bcli("sendrawtransaction", raw)
    return rec
