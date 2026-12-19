import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, struct
from clib import *
assert_regtest()
F = new_key(); fq, _, _ = taptweak(xonly(F))
f_txid, f_vout = fund_to_spk(fq, 5_000_000); mine(1)
FUND = 5_000_000

def opret_spk(data):
    n = len(data)
    if n <= 75: p = bytes([n])
    elif n <= 255: p = b"\x4c" + bytes([n])
    elif n <= 65535: p = b"\x4d" + struct.pack("<H", n)
    else: p = b"\x4e" + struct.pack("<I", n)
    return b"\x6a" + p + data

def keyspend(tx, idx, sk):
    tx.vin[idx].witness = [schnorr(sighash(tx, idx, 0), tweaked_seckey(sk))]

def cr_pair(payload, kind="gen", version=2, reveal_fee_rate=1):
    u = new_key(); ux = xonly(u)
    L = generic_envelope_leaf(ux, payload) if kind == "gen" else ord_envelope_leaf(ux, payload)
    qx, par, _ = taptweak(ux, tapleaf_hash(L))
    # reveal first (to know its vsize), commit value = 546 + reveal fee
    rev = Tx(version=version); rev.vin.append(TxIn("00" * 32, 0, amount=0, spk=p2tr_spk(qx)))
    rev.vout.append(TxOut(546, p2tr_spk(fq)))
    rev.vin[0].witness = [b"\x00" * 64, L, control_block(ux, par)]
    rfee = rev.vsize() * reveal_fee_rate
    com = Tx(version=version); com.vin.append(TxIn(f_txid, f_vout, amount=FUND, spk=p2tr_spk(fq)))
    com.vout = [TxOut(546 + rfee, p2tr_spk(qx)), TxOut(0, p2tr_spk(fq))]
    cfee = com.vsize() * 2 + 10
    com.vout[1].value = FUND - 546 - rfee - cfee
    keyspend(com, 0, F)
    rev.vin[0] = TxIn(com.txid(), 0, amount=546 + rfee, spk=p2tr_spk(qx))
    rev.vin[0].witness = [schnorr(sighash(rev, 0, 0, leaf=L), u), L, control_block(ux, par)]
    return com, rev

def opret_tx(payload):
    t = Tx(); t.vin.append(TxIn(f_txid, f_vout, amount=FUND, spk=p2tr_spk(fq)))
    t.vout = [TxOut(0, opret_spk(payload)), TxOut(FUND - 200_000, p2tr_spk(fq))]
    keyspend(t, 0, F); return t

def node_pair(com, rev):
    r = tma(com.ser().hex(), rev.ser().hex())
    return r

out = {"breakeven_scan": [], "checks": {}}
# (d1) break-even scan, measured by the node
first = {"gen": None, "ord": None}
for n in range(150, 301):
    p = os.urandom(n)
    o = tma(opret_tx(p).ser().hex())[0]
    row = {"n": n, "opreturn_vsize": o.get("vsize"), "opreturn_ok": o["allowed"]}
    for kind in ("gen", "ord"):
        c, rv = cr_pair(p, kind)
        rr = node_pair(c, rv)
        ok = all(x["allowed"] for x in rr)
        row[kind] = rr[0].get("vsize", 0) + rr[1].get("vsize", 0) if ok else ("REJ", [x.get("reject-reason") for x in rr])
        if ok and first[kind] is None and row[kind] < row["opreturn_vsize"]: first[kind] = n
    out["breakeven_scan"].append(row)
out["checks"]["breakeven_first_n_where_CR_cheaper"] = first
for l in out["breakeven_scan"]:
    if l["n"] in (200, 217, 218, 219, 226, 227, 228, 256):
        print(json.dumps(l))
print(json.dumps(out["checks"]))
json.dump(out, open(sys.argv[1], "w"))
