"""Task 4: transport comparison for payload sizes 128..16384 B.

(a) ord-compatible inscription (commit + reveal)
(b) generic tapscript envelope, non-ord magic (commit + reveal)
(c1) one OP_RETURN output carrying the whole payload (single tx)
(c2) OP_RETURN outputs of 80-byte chunks (single tx)
All txs: 1 key-path P2TR funding input; change to P2TR. Measured on the node.
"""
import csv
import json
import os
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

SIZES = [128, 256, 512, 1024, 4096, 16384]
RATE = 2.0
POSTAGE = 546
ORD = "http://127.0.0.1:18521"


def ord_get(path):
    req = urllib.request.Request(ORD + path, headers={"Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            return json.loads(r.read())
    except Exception as e:
        return {"error": str(e)}


def run():
    assert_regtest()
    rows = []
    pending_ord = []
    for size in SIZES:
        payload = os.urandom(size)
        open(f"{A}/payloads/rand_{size}.bin", "wb").write(payload)
        for kind in ("ord", "generic"):
            rk = Key()
            leaf = leaf_for(kind, payload, rk.xonly)
            c = Commit(leaf, rk)
            rfee, _ = reveal_fee_estimate(c, [USER.keypath_spk()], RATE)
            ctx, cfee = build_commit(get_utxo(), [(c.spk, POSTAGE + rfee)], RATE)
            rtx, rfee2 = build_reveal([(c, ctx.txid(), 0, POSTAGE + rfee)], [TxOut(0, USER.keypath_spk())], RATE,
                                      fee_override=rfee)
            res = tma([ctx, rtx])
            ok = all(r.get("allowed") for r in res)
            submit(ctx); submit(rtx)
            save_tx(f"sizes_{kind}_{size}_commit", ctx); save_tx(f"sizes_{kind}_{size}_reveal", rtx)
            for role, t, fee in (("commit", ctx, cfee), ("reveal", rtx, rfee)):
                nv = node_view(t.txid())
                rows.append(dict(transport=kind, payload=size, tx=role, txid=t.txid(), wtxid=t.wtxid(),
                                 weight_calc=t.weight(), vsize_calc=t.vsize(), weight_node=nv["weight"],
                                 vsize_node=nv["vsize"], size_bytes=nv["size"], base_bytes=len(t.ser_legacy()),
                                 fee_sat=fee, tma_allowed=ok, leaf_len=len(leaf) if role == "reveal" else ""))
            if kind == "ord":
                pending_ord.append((size, rtx.txid()))
            else:
                pending_ord.append((size, rtx.txid()))
        # OP_RETURN single
        for kind in ("opreturn1", "opreturn80"):
            utxo = get_utxo()
            if kind == "opreturn1":
                outs = [TxOut(0, bytes([OP_RETURN]) + push_raw(payload))]
            else:
                outs = [TxOut(0, bytes([OP_RETURN]) + push_raw(ch)) for ch in chunks(payload, 80)]
            tx, fee = build_commit(utxo, [], RATE, extra_outputs=outs)
            res = tma([tx])
            ok = res[0].get("allowed")
            if ok:
                submit(tx)
            save_tx(f"sizes_{kind}_{size}", tx)
            nv = node_view(tx.txid()) if ok else {"weight": "", "vsize": "", "size": ""}
            rows.append(dict(transport=kind, payload=size, tx="single", txid=tx.txid(), wtxid=tx.wtxid(),
                             weight_calc=tx.weight(), vsize_calc=tx.vsize(), weight_node=nv["weight"],
                             vsize_node=nv["vsize"], size_bytes=nv["size"], base_bytes=len(tx.ser_legacy()),
                             fee_sat=fee, tma_allowed=ok if ok else json.dumps(res[0].get("reject-reason")),
                             leaf_len=""))
    mine(1)
    for r in rows:
        bp = block_position(r["txid"]) if r["tma_allowed"] is True else None
        r["block_height"] = bp["height"] if bp else ""
        r["block_index"] = bp["index"] if bp else ""
    import time
    time.sleep(2)
    ordview = {}
    for r in rows:
        if r["tx"] in ("reveal", "single"):
            d = ord_get(f"/decode/{r['txid']}")
            n_insc = len(d.get("inscriptions", [])) if "inscriptions" in d else d
            ins = ord_get(f"/inscription/{r['txid']}i0")
            r["ord_envelopes"] = n_insc
            r["ord_inscription"] = (f"id={ins.get('id')} number={ins.get('number')} content_length={ins.get('content_length')} charms={ins.get('charms')}"
                                    if "id" in ins else "none")
    fields = ["transport", "payload", "tx", "txid", "wtxid", "base_bytes", "size_bytes", "weight_calc", "weight_node",
              "vsize_calc", "vsize_node", "fee_sat", "tma_allowed", "leaf_len", "block_height", "block_index",
              "ord_envelopes", "ord_inscription"]
    with open(f"{A}/logs/20_sizes_measurements.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in fields})
    print("rows", len(rows))
    mism = [r for r in rows if r["weight_node"] != "" and (r["weight_node"] != r["weight_calc"] or r["vsize_node"] != r["vsize_calc"])]
    print("calc/node mismatches:", len(mism))


if __name__ == "__main__":
    run()
