import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, struct
from clib import *
assert_regtest()
def rec(nullifier, statement, proof): return nullifier + statement + proof
def toy_proof(n, s): return sha256(b"C-toy-v1" + n + s)
n1, s1 = os.urandom(32), os.urandom(32)
good = rec(n1, s1, toy_proof(n1, s1))
bad = rec(os.urandom(32), os.urandom(32), os.urandom(32))
bad2 = rec(os.urandom(32), os.urandom(32), os.urandom(32))
bad3 = rec(os.urandom(32), os.urandom(32), os.urandom(32))
cases = [("E1 ord valid", "ord", good), ("E2 ord random proof", "ord", bad),
         ("E3 ord replay of E1", "ord", good), ("E4 generic random proof", "gen", bad2)]
prepared = []
for name, kind, body in cases:
    u = new_key(); ux = xonly(u)
    L = ord_envelope_leaf(ux, b"CPB1" + body, b"application/x-cpb") if kind == "ord" else generic_envelope_leaf(ux, body)
    qx, par, _ = taptweak(ux, tapleaf_hash(L))
    txid, vout = fund_to_spk(qx, 10000)
    prepared.append((name, u, ux, L, qx, par, txid, vout))
# E5: OP_RETURN with random proof
k5 = new_key(); q5, _, _ = taptweak(xonly(k5)); t5, v5 = fund_to_spk(q5, 10000)
mine(1)
raw = []; meta = []
for name, u, ux, L, qx, par, txid, vout in prepared:
    t = Tx(); t.vin.append(TxIn(txid, vout, amount=10000, spk=p2tr_spk(qx)))
    t.vout.append(TxOut(9000, p2tr_spk(qx)))
    t.vin[0].witness = [schnorr(sighash(t, 0, 0, leaf=L), u), L, control_block(ux, par)]
    raw.append(t.ser().hex()); meta.append({"case": name, "txid": t.txid()})
t = Tx(); t.vin.append(TxIn(t5, v5, amount=10000, spk=p2tr_spk(q5)))
data = b"CPB1" + bad3
t.vout = [TxOut(0, b"\x6a" + bytes([len(data)]) + data), TxOut(9000, p2tr_spk(q5))]
t.vin[0].witness = [schnorr(sighash(t, 0, 0), tweaked_seckey(k5))]
raw.append(t.ser().hex()); meta.append({"case": "E5 OP_RETURN random proof", "txid": t.txid()})
for m, h in zip(meta, raw):
    m["mempool"] = {k: v for k, v in tma(h)[0].items() if k in ("allowed", "reject-reason")}
addr = rpc("getnewaddress", wallet="w")
bh = rpc("generateblock", addr, json.dumps(raw))["hash"]
blk = rpc("getblock", bh, 1)
for m in meta:
    m["block_index"] = blk["tx"].index(m["txid"]) if m["txid"] in blk["tx"] else None
print(json.dumps({"block": bh, "height": blk["height"], "cases": meta}))
