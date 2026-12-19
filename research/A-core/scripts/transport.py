"""Transport builders for regtest experiments (role A).

All transactions are built and signed here (btclib), and only submitted /
decoded / mined through bitcoin-cli of the role-A regtest node (rpc 18501).
Secret keys live only in memory or in the session scratchpad, never in logs.
"""
import json
import math
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btclib import *  # noqa

A = "research/A-core"
BC = [A + "/scripts/bc1"]
KEYFILE = "<scratchpad>/a_core_keys.json"

DUST_P2TR = 330


def rpc(*args, node=None, wallet=None, stdin_args=False):
    cmd = list(node or BC)
    if wallet:
        cmd.append("-rpcwallet=" + wallet)
    if stdin_args:
        # pass large args through -stdin to avoid ARG_MAX
        cmd += ["-stdin", args[0]]
        inp = "\n".join(str(a) if not isinstance(a, (list, dict)) else json.dumps(a) for a in args[1:]) + "\n"
        p = subprocess.run(cmd, input=inp, capture_output=True, text=True)
    else:
        cmd += [str(a) if not isinstance(a, (list, dict, bool)) else json.dumps(a) for a in args]
        p = subprocess.run(cmd, capture_output=True, text=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.strip() or p.stdout.strip())
    out = p.stdout.strip()
    try:
        return json.loads(out)
    except Exception:
        return out


def assert_regtest(node=None):
    info = rpc("getblockchaininfo", node=node)
    assert info["chain"] == "regtest", info["chain"]
    return info


class Key:
    def __init__(self, sk=None):
        self.sk = sk or os.urandom(32)
        self.xonly = pubkey_gen(self.sk)

    # key-path P2TR (BIP86-style tweak, no script tree)
    def keypath_out(self):
        q, _ = taproot_tweak_pubkey(self.xonly, None)
        return q

    def keypath_spk(self):
        return p2tr_spk(self.keypath_out())

    def keypath_addr(self):
        return p2tr_addr(self.keypath_out())

    def sign_keypath(self, tx, idx, spent, hash_type=SIGHASH_DEFAULT, annex=None):
        sh = sighash_taproot(tx, idx, spent, hash_type, annex=annex)
        return sig_with_type(schnorr_sign(sh, taproot_tweak_seckey(self.sk, None)), hash_type)


def load_keys():
    if os.path.exists(KEYFILE):
        d = json.load(open(KEYFILE))
        return Key(bytes.fromhex(d["user"]))
    k = Key()
    os.makedirs(os.path.dirname(KEYFILE), exist_ok=True)
    json.dump({"user": k.sk.hex()}, open(KEYFILE, "w"))
    return k


USER = load_keys()


def fund_utxos(n, amount_btc=0.01):
    """Create n key-path UTXOs for USER: funder wallet pays one output to USER,
    then USER splits it with a self-built tx (Core rejects duplicated addresses)."""
    addr = USER.keypath_addr()
    total = round(n * amount_btc + 0.001, 8)
    txid = rpc("-named", "send", "outputs=" + json.dumps([{addr: total}]), "fee_rate=2", wallet="funder")["txid"]
    t = rpc("getrawtransaction", txid, 1)
    vout = [o["n"] for o in t["vout"] if o["scriptPubKey"].get("address") == addr][0]
    val = int(round(total * 1e8))
    tx = Tx()
    tx.vin.append(TxIn(txid, vout))
    each = int(round(amount_btc * 1e8))
    for _ in range(n):
        tx.vout.append(TxOut(each, USER.keypath_spk()))
    spent = [TxOut(val, USER.keypath_spk())]
    tx.vin[0].witness = [b"\x00" * 64]
    fee = fee_for(tx.vsize(), 2)
    tx.vout.append(TxOut(val - each * n - fee, USER.keypath_spk()))
    tx.vin[0].witness = [b"\x00" * 64]
    fee = fee_for(tx.vsize(), 2)
    tx.vout[-1].value = val - each * n - fee
    tx.vin[0].witness = [USER.sign_keypath(tx, 0, spent)]
    submit(tx)
    mine(1)
    return [(tx.txid(), i, each) for i in range(n)]


_UTXO_POOL = []


def get_utxo():
    global _UTXO_POOL
    if not _UTXO_POOL:
        _UTXO_POOL = fund_utxos(60)
    return _UTXO_POOL.pop()


def mine(n=1):
    addr = rpc("getnewaddress", wallet="funder")
    return rpc("generatetoaddress", n, addr)


def fee_for(vsize, rate):
    return int(math.ceil(vsize * rate))


# --------------------------------------------------------------- leaf scripts
def leaf_for(kind, payload, pk, content_type=b"application/octet-stream", records=None):
    """Return tapleaf script. kind in {'ord', 'generic', 'ord_batch', 'generic_batch'}."""
    if kind == "ord":
        return checksig_leaf(pk) + ord_envelope(payload, content_type)
    if kind == "generic":
        return checksig_leaf(pk) + generic_envelope(payload)
    if kind == "ord_batch":
        return checksig_leaf(pk) + b"".join(ord_envelope(r, content_type) for r in records)
    if kind == "generic_batch":
        # one envelope, records concatenated with 2-byte length prefixes (application framing)
        blob = b"".join(struct.pack("<H", len(r)) + r for r in records)
        return checksig_leaf(pk) + generic_envelope(blob)
    raise ValueError(kind)


class Commit:
    """A P2TR output committing to a single tapleaf; internal key == leaf key (as ord does)."""

    def __init__(self, leaf, key=None):
        self.key = key or Key()
        self.leaf = leaf
        self.leaf_hash = tapleaf_hash(leaf)
        self.out_key, self.parity = taproot_tweak_pubkey(self.key.xonly, self.leaf_hash)
        self.spk = p2tr_spk(self.out_key)
        self.cb = control_block(self.key.xonly, self.parity)

    def addr(self):
        return p2tr_addr(self.out_key)


def build_commit(utxo, commit_values, rate, extra_outputs=(), version=2, fee_override=None):
    """utxo -> [commit outputs...] + change (USER key path)."""
    txid, vout, val = utxo
    tx = Tx(version=version)
    tx.vin.append(TxIn(txid, vout))
    for spk, v in commit_values:
        tx.vout.append(TxOut(v, spk))
    for o in extra_outputs:
        tx.vout.append(o)
    tx.vout.append(TxOut(0, USER.keypath_spk()))
    spent = [TxOut(val, USER.keypath_spk())]
    # size estimate with dummy 64B sig
    tx.vin[0].witness = [b"\x00" * 64]
    fee = fee_override if fee_override is not None else fee_for(tx.vsize(), rate)
    tx.vout[-1].value = val - sum(v for _, v in commit_values) - sum(o.value for o in extra_outputs) - fee
    assert tx.vout[-1].value >= DUST_P2TR, "insufficient funds"
    tx.vin[0].witness = [USER.sign_keypath(tx, 0, spent)]
    return tx, fee


def build_reveal(commits_with_outpoints, outputs, rate, hash_type=SIGHASH_DEFAULT, version=2,
                 fee_override=None, extra_stack=None, fee_from_output=True):
    """commits_with_outpoints: list of (Commit, txid, vout, value).
    outputs: list of TxOut; if fee_from_output, the last output absorbs the fee."""
    tx = Tx(version=version)
    for c, txid, vout, _ in commits_with_outpoints:
        tx.vin.append(TxIn(txid, vout))
    for o in outputs:
        tx.vout.append(TxOut(o.value, o.spk))
    spent = [TxOut(v, c.spk) for c, _, _, v in commits_with_outpoints]
    # dummy witness for sizing
    for i, (c, _, _, _) in enumerate(commits_with_outpoints):
        st = list(extra_stack[i]) if extra_stack else []
        tx.vin[i].witness = st + [b"\x00" * (64 if hash_type == 0 else 65), c.leaf, c.cb]
    vs = tx.vsize()
    fee = fee_override if fee_override is not None else fee_for(vs, rate)
    if fee_from_output:
        total_in = sum(v for _, _, _, v in commits_with_outpoints)
        tx.vout[-1].value = total_in - sum(o.value for o in tx.vout[:-1]) - fee
        assert tx.vout[-1].value >= 0
    for i, (c, _, _, _) in enumerate(commits_with_outpoints):
        sh = sighash_taproot(tx, i, spent, hash_type, leaf_hash=c.leaf_hash)
        sig = sig_with_type(schnorr_sign(sh, c.key.sk), hash_type)
        st = list(extra_stack[i]) if extra_stack else []
        tx.vin[i].witness = st + [sig, c.leaf, c.cb]
    return tx, fee


def reveal_fee_estimate(commit, n_outputs_spk, rate, hash_type=SIGHASH_DEFAULT, extra_stack=None):
    tx = Tx()
    tx.vin.append(TxIn("00" * 32, 0))
    for spk in n_outputs_spk:
        tx.vout.append(TxOut(0, spk))
    st = list(extra_stack) if extra_stack else []
    tx.vin[0].witness = st + [b"\x00" * (64 if hash_type == 0 else 65), commit.leaf, commit.cb]
    return fee_for(tx.vsize(), rate), tx.weight()


def submit(tx, label=None):
    return rpc("sendrawtransaction", tx.hex(), 0, 0, stdin_args=True)


def tma(txs, maxfeerate=0):
    return rpc("testmempoolaccept", [t.hex() for t in txs], maxfeerate, stdin_args=True)


def node_view(txid):
    """weight/vsize as reported by the node (mempool or chain via txindex)."""
    t = rpc("getrawtransaction", txid, 1)
    return {"size": t["size"], "vsize": t["vsize"], "weight": t["weight"], "wtxid": t["hash"]}


def block_position(txid):
    t = rpc("getrawtransaction", txid, 1)
    bh = t.get("blockhash")
    if not bh:
        return None
    b = rpc("getblock", bh, 1)
    return {"height": b["height"], "index": b["tx"].index(txid), "blockhash": bh}


def save_tx(name, tx):
    open(f"{A}/logs/tx/{name}.hex", "w").write(tx.hex())


os.makedirs(A + "/logs/tx", exist_ok=True)
