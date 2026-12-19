"""Local propagation between two of our own regtest nodes (NOT representative of mainnet).

node1 (rpc 18501, listens on 127.0.0.1:18511) <- node2 (rpc 18541, connect=127.0.0.1:18511)
Phase given by argv[1] (label of node2 config, e.g. 'default' or 'datacarrier83').
Each tx is submitted to node1; we then poll node2's mempool for up to 40 s.
Output: logs/90_propagation_<label>.jsonl
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

N2 = [A + "/scripts/bc2"]
LABEL = sys.argv[1] if len(sys.argv) > 1 else "default"
OUT = f"{A}/logs/90_propagation_{LABEL}.jsonl"


def wait_in_node2(txids, timeout=40):
    t0 = time.time()
    while time.time() - t0 < timeout:
        mp = set(rpc("getrawmempool", node=N2))
        if all(t in mp for t in txids):
            return True, round(time.time() - t0, 1)
        time.sleep(1)
    mp = set(rpc("getrawmempool", node=N2))
    return [t in mp for t in txids], timeout


def record(test, **kw):
    kw["test"] = test
    kw["node2_config"] = LABEL
    print(json.dumps(kw)[:300])
    with open(OUT, "a") as f:
        f.write(json.dumps(kw) + "\n")


def main():
    assert_regtest(); assert_regtest(N2)
    # make sure node2 is synced
    mine(1)
    time.sleep(3)
    # 1) ord-compatible inscription commit+reveal (1024 B)
    k = Key()
    c = Commit(leaf_for("ord", os.urandom(1024), k.xonly), k)
    rfee, _ = reveal_fee_estimate(c, [USER.keypath_spk()], 2)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 546 + rfee)], 2)
    rtx, _ = build_reveal([(c, ctx.txid(), 0, 546 + rfee)], [TxOut(0, USER.keypath_spk())], 2, fee_override=rfee)
    submit(ctx); submit(rtx)
    ok, t = wait_in_node2([ctx.txid(), rtx.txid()])
    record("ord inscription commit+reveal 1024 B", node1="accepted", node2=ok, seconds=t)
    # 2) OP_RETURN 1024 B and 80 B
    for n in (80, 1024):
        tx, _ = build_commit(get_utxo(), [], 2, extra_outputs=[TxOut(0, bytes([OP_RETURN]) + push_raw(os.urandom(n)))])
        submit(tx)
        ok, t = wait_in_node2([tx.txid()])
        n2 = tma([tx]) if ok is not True else None
        record(f"OP_RETURN {n} B payload (spk {len(tx.vout[0].spk)} B)", node1="accepted", node2=ok, seconds=t,
               node2_testmempoolaccept=rpc("testmempoolaccept", [tx.hex()], node=N2) if ok is not True else None)
    # 3) 1p1c: 0-fee commit + reveal paying for both, submitted as package to node1
    k = Key()
    c = Commit(leaf_for("generic", os.urandom(1024), k.xonly), k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 3000)], 0, fee_override=0)
    rtx, _ = build_reveal([(c, ctx.txid(), 0, 3000)], [TxOut(0, USER.keypath_spk())], 0, fee_override=2000)
    res = rpc("submitpackage", [ctx.hex(), rtx.hex()], stdin_args=True)
    ok, t = wait_in_node2([ctx.txid(), rtx.txid()], timeout=60)
    record("1p1c package: 0-fee commit + fee-paying reveal", node1=res.get("package_msg"), node2=ok, seconds=t)
    mine(1)
    time.sleep(3)
    record("after mining", node1_height=rpc("getblockcount"), node2_height=rpc("getblockcount", node=N2),
           node2_mempool_size=len(rpc("getrawmempool", node=N2)))


if __name__ == "__main__":
    main()
