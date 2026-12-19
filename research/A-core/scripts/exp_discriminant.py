"""Task 6: reveals that Core accepts and mines but the application validator rejects.

All in ONE block:
 D1 ord envelope, valid toy proof           -> ACCEPT (first occurrence of nullifier S1)
 D2 ord envelope, random proof (64 B)        -> Core: valid; ord: inscription; app: REJECT invalid-proof
 D3 generic PBM1 envelope, random proof      -> Core: valid; ord: nothing; app: REJECT invalid-proof
 D4 ord envelope with unknown even tag 0x04  -> ord: 'unbound' inscription; app sees same body
 D5 replay of D1 body in another tx          -> Core: valid; ord: new inscription; app: REJECT duplicate-nullifier
 D6 OP_RETURN with random proof              -> Core: valid; ord: nothing; app: REJECT invalid-proof
Output: logs/60_discriminant.json (+ rawreader output)
"""
import hashlib
import json
import os
import struct
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa
import rawreader

CT = b"application/vnd.pbm.toy"


def rec(statement, proof):
    body = statement + proof
    return b"PBM" + bytes([0, 1]) + struct.pack("<H", len(body)) + body


def ord_get(path):
    req = urllib.request.Request("http://127.0.0.1:18521" + path, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}


def reveal_with_leaf(leaf_builder):
    k = Key()
    leaf = leaf_builder(k)
    c = Commit(leaf, k)
    rfee, _ = reveal_fee_estimate(c, [USER.keypath_spk()], 2)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 546 + rfee)], 2)
    rtx, _ = build_reveal([(c, ctx.txid(), 0, 546 + rfee)], [TxOut(0, USER.keypath_spk())], 2, fee_override=rfee)
    return ctx, rtx


def main():
    assert_regtest()
    s1 = os.urandom(32)
    good = rec(s1, hashlib.sha256(b"toy" + s1).digest())
    bad = rec(os.urandom(32), os.urandom(32))
    bad2 = rec(os.urandom(32), os.urandom(32))
    cases = {
        "D1_ord_valid": lambda k: checksig_leaf(k.xonly) + ord_envelope(good, CT),
        "D2_ord_random_proof": lambda k: checksig_leaf(k.xonly) + ord_envelope(bad, CT),
        "D3_generic_random_proof": lambda k: checksig_leaf(k.xonly) + generic_envelope(bad2),
        "D4_ord_unknown_even_tag": lambda k: checksig_leaf(k.xonly) + ord_envelope(bad, CT, extra_fields=[(b"\x04", b"x")]),
        "D5_ord_replay_of_D1": lambda k: checksig_leaf(k.xonly) + ord_envelope(good, CT),
    }
    commits, reveals = [], {}
    for name, fn in cases.items():
        ctx, rtx = reveal_with_leaf(fn)
        submit(ctx)
        commits.append(ctx)
        reveals[name] = rtx
    mine(1)  # commits in block N
    # reveals all in block N+1, in this order (generateblock keeps the given order)
    d6, _ = build_commit(get_utxo(), [], 2, extra_outputs=[TxOut(0, bytes([OP_RETURN]) + push_raw(rec(os.urandom(32), os.urandom(32))))])
    order = list(reveals.values()) + [d6]
    res_tma = {n: tma([t])[0].get("allowed") for n, t in list(reveals.items()) + [("D6_opreturn_random_proof", d6)]}
    addr = rpc("getnewaddress", wallet="funder")
    bh = rpc("generateblock", addr, [t.hex() for t in order], stdin_args=True)["hash"]
    blk = rpc("getblock", bh, 1)
    height = blk["height"]
    time.sleep(2)
    out = {"block_height": height, "block_hash": bh, "mempool_testaccept": res_tma, "cases": {}}
    for n, t in list(reveals.items()) + [("D6_opreturn_random_proof", d6)]:
        save_tx(f"discriminant_{n}", t)
        ins = ord_get(f"/inscription/{t.txid()}i0")
        out["cases"][n] = dict(txid=t.txid(), wtxid=t.wtxid(), block_index=blk["tx"].index(t.txid()),
                               ord=({k: ins.get(k) for k in ("id", "number", "charms", "content_type", "content_length")}
                                    if "id" in ins else "no inscription"))
    out["rawreader"] = rawreader.scan(height, height)
    json.dump(out, open(f"{A}/logs/60_discriminant.json", "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
