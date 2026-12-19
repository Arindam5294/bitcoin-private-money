import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, struct
from clib import *
assert_regtest()
F = new_key(); fq, _, _ = taptweak(xonly(F))
f_txid, f_vout = fund_to_spk(fq, 20_000_000); mine(1)
FUND = 20_000_000
used = set()

def keyspend(tx, idx, sk): tx.vin[idx].witness = [schnorr(sighash(tx, idx, 0), tweaked_seckey(sk))]

def cr_pair(payload, version=2, fund=(None, None, None)):
    ftx, fv, famt = fund if fund[0] else (f_txid, f_vout, FUND)
    u = new_key(); ux = xonly(u); L = generic_envelope_leaf(ux, payload)
    qx, par, _ = taptweak(ux, tapleaf_hash(L))
    rev = Tx(version=version); rev.vin.append(TxIn("00" * 32, 0, spk=p2tr_spk(qx)))
    rev.vout.append(TxOut(546, p2tr_spk(fq))); rev.vin[0].witness = [b"\x00" * 64, L, control_block(ux, par)]
    rfee = rev.vsize() * 1
    com = Tx(version=version); com.vin.append(TxIn(ftx, fv, amount=famt, spk=p2tr_spk(fq)))
    com.vout = [TxOut(546 + rfee, p2tr_spk(qx)), TxOut(0, p2tr_spk(fq))]
    com.vout[1].value = famt - 546 - rfee - (com.vsize() * 2 + 10); keyspend(com, 0, F)
    rev.vin[0] = TxIn(com.txid(), 0, amount=546 + rfee, spk=p2tr_spk(qx))
    rev.vin[0].witness = [schnorr(sighash(rev, 0, 0, leaf=L), u), L, control_block(ux, par)]
    return com, rev

def measure(payload, version=2):
    c, r = cr_pair(payload, version)
    res = tma(c.ser().hex(), r.ser().hex())
    ok = all(x.get("allowed", False) for x in res)
    return {"payload": len(payload), "ok": ok, "commit_vsize": res[0].get("vsize"), "reveal_vsize": res[1].get("vsize"),
            "total": (res[0].get("vsize", 0) + res[1].get("vsize", 0)) if ok else None,
            "my_reveal_vsize": r.vsize(), "my_reveal_weight": r.weight(),
            "reject": [x.get("reject-reason") or x.get("package-error") or x.get("reject-details") for x in res if not x.get("allowed", False)], "raw_if_rejected": (None if ok else res)}

def batch(rec_len, K, prefix=2):
    recs = b"".join(struct.pack("<H" if prefix == 2 else "<I", rec_len) + os.urandom(rec_len) for _ in range(K)) if prefix else os.urandom(rec_len * K)
    m = measure(recs); m["K"] = K; m["rec_len"] = rec_len; m["prefix"] = prefix
    if m["total"]: m["vB_per_record"] = round(m["total"] / K, 1)
    return m

out = {}
out["d2_batch_256"] = [batch(256, K, 2) for K in (1, 2, 8, 32)] + [batch(256, 32, 0)]
out["e1_single"] = [measure(os.urandom(n)) for n in (592, 2480, 4496, 8592, 59400, 152400)]
out["e2_truc_unconfirmed_commit"] = [measure(os.urandom(n), version=3) for n in (592, 2480, 3456, 3457, 4496)]
out["e4_batch_groth16_K32"] = batch(592, 32, 2)
out["e5_max_records"] = [batch(592, 668, 2), batch(592, 669, 2), batch(59400, 6, 4), batch(59400, 7, 4), batch(152400, 2, 4), batch(152400, 3, 4)]
# e3: confirmed v3 commit, then v3 reveal alone (TRUC without unconfirmed parent)
e3 = []
for n in (8592, 38000, 40000):
    c, r = cr_pair(os.urandom(n), version=3)
    rpc("sendrawtransaction", c.ser().hex()); mine(1)
    # re-fund for next iteration from the commit's change output
    rr = tma(r.ser().hex())[0]
    e3.append({"payload": n, "reveal_alone_v3_confirmed_parent": {k: rr.get(k) for k in ("allowed", "vsize", "reject-reason", "reject-details")}, "my_vsize": r.vsize()})
    f_txid, f_vout, FUND = c.txid(), 1, c.vout[1].value
out["e3_truc_confirmed_commit"] = e3
json.dump(out, open(sys.argv[1], "w"), indent=1)
for k, v in out.items():
    for row in (v if isinstance(v, list) else [v]):
        print(k, json.dumps({x: row.get(x) for x in ("K", "payload", "ok", "commit_vsize", "reveal_vsize", "total", "vB_per_record", "reject", "reveal_alone_v3_confirmed_parent") if x in row}))
