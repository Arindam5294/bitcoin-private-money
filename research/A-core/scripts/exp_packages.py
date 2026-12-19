"""Fee bumping, packages and chains for commit/reveal (Core v32.1 policy).

K1 RBF of a reveal; K2 CPFP of a reveal; K3 1p1c package with 0-fee commit;
K4 TRUC (v3) commit+reveal size limits; K5 P2A ephemeral anchor on a 0-fee reveal;
K6 chained commit/reveal (each tx reveals record i and commits record i+1) up to the cluster limit.
Output: logs/40_packages.jsonl, logs/41_chain.csv
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

OUT = f"{A}/logs/40_packages.jsonl"
P2A_SPK = bytes.fromhex("51024e73")


def record(test, **kw):
    kw["test"] = test
    print(json.dumps(kw)[:400])
    with open(OUT, "a") as f:
        f.write(json.dumps(kw) + "\n")


def tmr(txs):
    return [(x.get("allowed"), x.get("reject-reason"), (x.get("reject-details") or "")[:160]) for x in tma(txs)]


def submitpackage(txs):
    try:
        return rpc("submitpackage", [t.hex() for t in txs], stdin_args=True)
    except RuntimeError as e:
        return {"error": str(e)[:300]}


def new_commit(payload, rate=2.0, value=None, version=2, commit_fee=None):
    k = Key()
    c = Commit(leaf_for("generic", payload, k.xonly), k)
    rfee, _ = reveal_fee_estimate(c, [USER.keypath_spk()], rate)
    v = value if value is not None else 1000 + rfee
    ctx, cfee = build_commit(get_utxo(), [(c.spk, v)], rate, version=version, fee_override=commit_fee)
    return c, ctx, v


def k1_rbf():
    c, ctx, v = new_commit(os.urandom(512), value=20000)
    submit(ctx); mine(1)
    r1, f1 = build_reveal([(c, ctx.txid(), 0, v)], [TxOut(0, USER.keypath_spk())], 1.0)
    submit(r1)
    vs = r1.vsize()
    r2, _ = build_reveal([(c, ctx.txid(), 0, v)], [TxOut(0, USER.keypath_spk())], 0, fee_override=f1 + 1)
    a = tmr([r2])
    inc = -(-vs // 10)  # ceil(0.1 sat/vB * vsize)
    r3, _ = build_reveal([(c, ctx.txid(), 0, v)], [TxOut(0, USER.keypath_spk())], 0, fee_override=f1 + inc)
    b = tmr([r3])
    r4, _ = build_reveal([(c, ctx.txid(), 0, v)], [TxOut(0, USER.keypath_spk())], 0, fee_override=f1 + inc - 1)
    b2 = tmr([r4])
    try:
        submit(r3); replaced = r1.txid() not in rpc("getrawmempool")
    except RuntimeError as e:
        replaced = str(e)
    record("K1 RBF of reveal (same leaf, higher fee)", reveal_vsize=vs, fee1=f1, try_plus1=a,
           try_plus_incremental=b, incremental_sat=inc, try_plus_incremental_minus1=b2,
           original_evicted=replaced, note="sequence 0xfffffffd; full-RBF default since v28")
    mine(1)


def k2_cpfp():
    c, ctx, v = new_commit(os.urandom(512), value=20000)
    submit(ctx); mine(1)
    r, f = build_reveal([(c, ctx.txid(), 0, v)], [TxOut(0, USER.keypath_spk())], 0.1)
    submit(r)
    child = Tx(); child.vin.append(TxIn(r.txid(), 0)); child.vout.append(TxOut(0, USER.keypath_spk()))
    rv = r.vout[0].value
    child.vin[0].witness = [b"\x00" * 64]
    cf = fee_for(child.vsize() + r.vsize(), 20) - f
    child.vout[0].value = rv - cf
    child.vin[0].witness = [USER.sign_keypath(child, 0, [TxOut(rv, USER.keypath_spk())])]
    submit(child)
    e = rpc("getmempoolentry", r.txid())
    cl = rpc("getmempoolcluster", r.txid())
    record("K2 CPFP of a 0.1 sat/vB reveal by a 20 sat/vB-package child", reveal_fee=f, reveal_vsize=r.vsize(),
           child_fee=cf, child_vsize=child.vsize(), mempoolentry_chunk={k: e.get(k) for k in e if "chunk" in k or k in ("fees",)},
           cluster=cl)
    mine(1)
    record("K2 both mined", reveal_block=block_position(r.txid()), child_block=block_position(child.txid()))


def k3_1p1c():
    payload = os.urandom(1024)
    k = Key()
    c = Commit(leaf_for("generic", payload, k.xonly), k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 1000 + 2000)], 0, fee_override=0)
    r, f = build_reveal([(c, ctx.txid(), 0, 3000)], [TxOut(0, USER.keypath_spk())], 0, fee_override=2000)
    pkg_rate = 2000 / (ctx.vsize() + r.vsize())
    alone2 = tmr([ctx])
    res = submitpackage([ctx, r])
    record("K3 1p1c: commit with 0 fee + reveal paying for both (v2, non-TRUC)", commit_alone=alone2,
           package_feerate_sat_vb=round(pkg_rate, 3), submitpackage=res)
    mine(1)


def k4_truc():
    out = {}
    for size in (1024, 3600, 4096):
        payload = os.urandom(size)
        k = Key()
        c = Commit(leaf_for("generic", payload, k.xonly), k)
        ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], 0, version=3, fee_override=0)
        _, w_est = reveal_fee_estimate(c, [USER.keypath_spk()], 1)
        r, f = build_reveal([(c, ctx.txid(), 0, 20000)], [TxOut(0, USER.keypath_spk())], 0, version=3,
                            fee_override=2 * (ctx.vsize() + (w_est + 3) // 4))
        res = submitpackage([ctx, r])
        record(f"K4 TRUC v3 commit(0 fee)+reveal payload {size} B", reveal_vsize=r.vsize(), commit_vsize=ctx.vsize(),
               submitpackage=res if "error" in res else res.get("package_msg"),
               tx_results={k2: (v2.get("error") or "ok") for k2, v2 in res.get("tx-results", {}).items()} if isinstance(res, dict) else None)
    mine(1)


def k5_p2a():
    payload = os.urandom(1024)
    k = Key()
    c = Commit(leaf_for("generic", payload, k.xonly), k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 1000)], 2.0)
    submit(ctx); mine(1)
    # 0-fee reveal: postage 1000 to user, P2A 0 sat
    r, _ = build_reveal([(c, ctx.txid(), 0, 1000)], [TxOut(1000, USER.keypath_spk()), TxOut(0, P2A_SPK)], 0,
                        fee_override=0, fee_from_output=False)
    alone = tmr([r])
    # relayer child: spends P2A (empty witness) + relayer utxo
    relayer = Key()
    txid, vout, val = get_utxo()
    ch = Tx(); ch.vin.append(TxIn(r.txid(), 1)); ch.vin.append(TxIn(txid, vout))
    ch.vout.append(TxOut(0, USER.keypath_spk()))
    spent = [TxOut(0, P2A_SPK), TxOut(val, USER.keypath_spk())]
    ch.vin[1].witness = [b"\x00" * 64]
    fee = fee_for(ch.vsize() + r.vsize(), 5)
    ch.vout[0].value = val - fee
    ch.vin[0].witness = []
    ch.vin[1].witness = [USER.sign_keypath(ch, 1, spent)]
    res = submitpackage([r, ch])
    record("K5 0-fee reveal with P2A anchor + third-party child (ephemeral dust, 1p1c)", reveal_alone=alone,
           reveal_vsize=r.vsize(), child_vsize=ch.vsize(), child_fee=fee, submitpackage=res)
    mine(1)
    record("K5 mined", reveal=block_position(r.txid()), child=block_position(ch.txid()))


def k6_chain(n_records=70, size=256):
    """tx0: funding -> commit(rec1). tx_i: reveal rec_i, output0 = commit(rec_{i+1})."""
    rows = []
    rate = 1.0
    keys = [Key() for _ in range(n_records + 1)]
    payloads = [os.urandom(size) for _ in range(n_records + 1)]
    commits = [Commit(leaf_for("generic", payloads[i], keys[i].xonly), keys[i]) for i in range(n_records + 1)]
    value = 900_000
    ctx, cfee = build_commit(get_utxo(), [(commits[1].spk, value)], rate)
    submit(ctx)
    rows.append(dict(i=0, txid=ctx.txid(), weight=ctx.weight(), vsize=ctx.vsize(), fee=cfee, accepted=True, reason=""))
    prev_txid, prev_val = ctx.txid(), value
    accepted = 1
    for i in range(1, n_records):
        nxt = commits[i + 1]
        tx = Tx(); tx.vin.append(TxIn(prev_txid, 0)); tx.vout.append(TxOut(0, nxt.spk))
        cur = commits[i]
        tx.vin[0].witness = [b"\x00" * 64, cur.leaf, cur.cb]
        fee = fee_for(tx.vsize(), rate)
        tx.vout[0].value = prev_val - fee
        sh = sighash_taproot(tx, 0, [TxOut(prev_val, cur.spk)], 0, leaf_hash=cur.leaf_hash)
        tx.vin[0].witness = [schnorr_sign(sh, cur.key.sk), cur.leaf, cur.cb]
        try:
            submit(tx)
            ok, reason = True, ""
            accepted += 1
        except RuntimeError as e:
            ok, reason = False, str(e).split("error message:")[-1].strip()[:120]
        rows.append(dict(i=i, txid=tx.txid(), weight=tx.weight(), vsize=tx.vsize(), fee=fee, accepted=ok, reason=reason))
        if not ok:
            # mine what is in the mempool, then retry this tx
            mine(1)
            submit(tx)
            rows[-1]["accepted"] = "after 1 block"
        prev_txid, prev_val = tx.txid(), prev_val - fee
    mine(1)
    with open(f"{A}/logs/41_chain.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    rej = [r for r in rows if r["accepted"] != True]
    rv = [r["weight"] for r in rows[1:]]
    record(f"K6 chained commit/reveal, {n_records - 1} records of {size} B", first_rejected=rej[:1],
           accepted_before_first_reject=len([r for r in rows if r["accepted"] is True]),
           reveal_weight_min=min(rv), reveal_weight_max=max(rv), commit0_weight=rows[0]["weight"])


if __name__ == "__main__":
    assert_regtest()
    which = sys.argv[1:] or ["k1", "k2", "k3", "k4", "k5", "k6"]
    fns = {"k1": k1_rbf, "k2": k2_cpfp, "k3": k3_1p1c, "k4": k4_truc, "k5": k5_p2a, "k6": k6_chain}
    for w in which:
        fns[w]()
