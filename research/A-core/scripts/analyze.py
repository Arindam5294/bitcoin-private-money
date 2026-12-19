"""Cost tables, break-even, and the 400 KB two-part inscription (G5).

Reads logs/20_sizes_measurements.csv, logs/50_batch_R256.csv; writes logs/21_costs.md and logs/22_breakeven.txt.
Weight formulas are evaluated with btclib (validated: calc == node for all measured txs).
"""
import csv
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

RATES = [1, 5, 10, 25, 50, 100]
L = A + "/logs"


def model_vsize(kind, n):
    """Total vB (sum of per-tx vsize) for one record of n bytes; 1-in key-path funding, P2TR change/postage."""
    k = Key(b"\x01" * 32)
    if kind in ("ord", "generic"):
        leaf = leaf_for(kind, os.urandom(n) if n else b"", k.xonly)
        c = Commit(leaf, k)
        _, w = reveal_fee_estimate(c, [USER.keypath_spk()], 1)
        return 154 + (w + 3) // 4, 154, (w + 3) // 4
    if kind == "chain_generic":
        leaf = leaf_for("generic", os.urandom(n), k.xonly)
        c = Commit(leaf, k)
        _, w = reveal_fee_estimate(c, [c.spk], 1)
        return (w + 3) // 4, 0, (w + 3) // 4
    if kind == "opreturn1":
        tx = Tx(); tx.vin.append(TxIn("00" * 32, 0)); tx.vin[0].witness = [b"\x00" * 64]
        tx.vout.append(TxOut(0, bytes([OP_RETURN]) + push_raw(os.urandom(n)) if n <= 65535 else b""))
        tx.vout.append(TxOut(0, USER.keypath_spk()))
        return tx.vsize(), 0, tx.vsize()
    raise ValueError(kind)


def main():
    rows = list(csv.DictReader(open(f"{L}/20_sizes_measurements.csv")))
    tot = {}
    for r in rows:
        key = (r["transport"], int(r["payload"]))
        tot.setdefault(key, 0)
        tot[key] += int(r["vsize_node"])
    sizes = sorted({k[1] for k in tot})
    kinds = ["ord", "generic", "opreturn1", "opreturn80"]
    out = ["## Total vsize (vB, sum over commit+reveal or single tx), measured on node (Core v32.1 regtest)", "",
           "| payload B | " + " | ".join(kinds) + " | chained generic (model) |", "|---|" + "---|" * (len(kinds) + 1)]
    for s in sizes:
        out.append(f"| {s} | " + " | ".join(str(tot[(k, s)]) for k in kinds) + f" | {model_vsize('chain_generic', s)[0]} |")
    out += ["", "## Fee in sat at given feerate (vsize x rate; fees only, postage/dust not included)", ""]
    out.append("| transport | payload B | " + " | ".join(f"{r} sat/vB" for r in RATES) + " |")
    out.append("|---|---|" + "---|" * len(RATES))
    for k in kinds:
        for s in sizes:
            v = tot[(k, s)]
            out.append(f"| {k} | {s} | " + " | ".join(str(v * r) for r in RATES) + " |")
    open(f"{L}/21_costs.md", "w").write("\n".join(out) + "\n")
    print("\n".join(out[:12]))
    # break-even witness (commit+reveal) vs single OP_RETURN
    be = {}
    for kind in ("ord", "generic", "chain_generic"):
        for n in range(1, 4000):
            if model_vsize(kind, n)[0] < model_vsize("opreturn1", n)[0]:
                be[kind] = n
                break
    lines = [f"break-even payload size (first n where {k} total vB < single-OP_RETURN tx vB): {v} B" for k, v in be.items()]
    # validate model vs measured
    for s in sizes:
        for k in ("ord", "generic", "opreturn1"):
            m = model_vsize(k, s)[0]
            lines.append(f"model check {k} {s}: model {m} measured {tot[(k, s)]}")
    open(f"{L}/22_breakeven.txt", "w").write("\n".join(lines) + "\n")
    print("\n".join(lines))


def g5_400k():
    """Inscribe 400 KiB as two ord-compatible inscriptions from ONE commit tx with two outputs."""
    assert_regtest()
    data = open(f"{A}/payloads/blob_400k.bin", "rb").read()
    parts = [data[:len(data) // 2], data[len(data) // 2:]]
    cs = []
    for p in parts:
        k = Key()
        cs.append(Commit(leaf_for("ord", p, k.xonly), k))
    fees = [reveal_fee_estimate(c, [USER.keypath_spk()], 1)[0] for c in cs]
    utxos = [get_utxo() for _ in range(1)]
    ctx, cfee = build_commit(utxos[0], [(c.spk, 546 + f) for c, f in zip(cs, fees)], 1)
    submit(ctx)
    res = {"commit": ctx.txid(), "commit_vsize": ctx.vsize(), "reveals": []}
    for i, (c, f) in enumerate(zip(cs, fees)):
        r, _ = build_reveal([(c, ctx.txid(), i, 546 + f)], [TxOut(0, USER.keypath_spk())], 1, fee_override=f)
        t = tma([r])[0]
        try:
            submit(r)
            note = "accepted with unconfirmed commit"
        except RuntimeError as e:
            note = "rejected while commit+other reveal unconfirmed: " + str(e).split("error message:")[-1].strip() + "; mined 1 block and resubmitted"
            mine(1)
            submit(r)
        res["reveals"].append(dict(txid=r.txid(), vsize=r.vsize(), weight=r.weight(), allowed=t.get("allowed"), note=note))
    mine(1)
    res["total_vsize"] = res["commit_vsize"] + sum(x["vsize"] for x in res["reveals"])
    res["fees_sat_at"] = {r: res["total_vsize"] * r for r in RATES}
    json.dump(res, open(f"{L}/81_g5_400k_two_parts.json", "w"), indent=1)
    print(json.dumps(res, indent=1))


if __name__ == "__main__":
    if sys.argv[1:] == ["g5"]:
        g5_400k()
    else:
        main()
