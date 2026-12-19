"""Task 5: several records per transaction.

For K in {1,2,8,32} records of R bytes each:
 ord_batch      K ord envelopes in one tapleaf (1 commit output, 1 reveal input)
 generic_batch  1 generic envelope containing K length-prefixed records
 multi_input    K commit outputs, reveal with K script-path inputs (1 generic envelope each)
 opreturn_multi K OP_RETURN outputs in one tx
Output: logs/50_batch.csv
"""
import csv
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

RATE = 2.0
R = int(sys.argv[1]) if len(sys.argv) > 1 else 256


def ord_get(path):
    req = urllib.request.Request("http://127.0.0.1:18521" + path, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}


def run():
    assert_regtest()
    rows = []
    for K in (1, 2, 8, 32):
        recs = [os.urandom(R) for _ in range(K)]
        # single-leaf variants
        for kind in ("ord_batch", "generic_batch"):
            k = Key()
            c = Commit(leaf_for(kind, None, k.xonly, records=recs), k)
            rfee, _ = reveal_fee_estimate(c, [USER.keypath_spk()], RATE)
            ctx, cfee = build_commit(get_utxo(), [(c.spk, 546 + rfee)], RATE)
            rtx, _ = build_reveal([(c, ctx.txid(), 0, 546 + rfee)], [TxOut(0, USER.keypath_spk())], RATE, fee_override=rfee)
            submit(ctx); submit(rtx)
            rows.append(dict(kind=kind, K=K, R=R, commit_w=ctx.weight(), reveal_w=rtx.weight(), total_w=ctx.weight() + rtx.weight(),
                             total_vb=ctx.vsize() + rtx.vsize(), reveal_txid=rtx.txid(), node_reveal_w=node_view(rtx.txid())["weight"]))
        # multi-input
        cs = []
        for i in range(K):
            k = Key()
            cs.append(Commit(leaf_for("generic", recs[i], k.xonly), k))
        per = 1000
        ctx, cfee = build_commit(get_utxo(), [(c.spk, per) for c in cs], RATE)
        rtx, rfee = build_reveal([(c, ctx.txid(), i, per) for i, c in enumerate(cs)], [TxOut(0, USER.keypath_spk())], RATE)
        submit(ctx); submit(rtx)
        rows.append(dict(kind="multi_input", K=K, R=R, commit_w=ctx.weight(), reveal_w=rtx.weight(),
                         total_w=ctx.weight() + rtx.weight(), total_vb=ctx.vsize() + rtx.vsize(), reveal_txid=rtx.txid(),
                         node_reveal_w=node_view(rtx.txid())["weight"]))
        # OP_RETURN multi
        tx, fee = build_commit(get_utxo(), [], RATE, extra_outputs=[TxOut(0, bytes([OP_RETURN]) + push_raw(r)) for r in recs])
        submit(tx)
        rows.append(dict(kind="opreturn_multi", K=K, R=R, commit_w="", reveal_w=tx.weight(), total_w=tx.weight(),
                         total_vb=tx.vsize(), reveal_txid=tx.txid(), node_reveal_w=node_view(tx.txid())["weight"]))
    mine(1)
    time.sleep(2)
    for r in rows:
        r["per_record_vb"] = round(r["total_vb"] / r["K"], 1)
        d = ord_get(f"/decode/{r['reveal_txid']}")
        r["ord_envelopes"] = len(d.get("inscriptions", []))
        if r["kind"] == "ord_batch":
            last = ord_get(f"/inscription/{r['reveal_txid']}i{r['K'] - 1}")
            r["ord_last_inscription"] = f"{last.get('id')} number={last.get('number')} charms={last.get('charms')} satpoint={last.get('satpoint')}"
    fields = ["kind", "K", "R", "commit_w", "reveal_w", "node_reveal_w", "total_w", "total_vb", "per_record_vb", "reveal_txid",
              "ord_envelopes", "ord_last_inscription"]
    with open(f"{A}/logs/50_batch_R{R}.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    for r in rows:
        print(r["kind"].ljust(15), r["K"], r["total_vb"], r["per_record_vb"], r["ord_envelopes"], r.get("ord_last_inscription", ""))


if __name__ == "__main__":
    run()
