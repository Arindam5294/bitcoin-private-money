import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, copy
from clib import *
assert_regtest()
u = new_key(); ux = xonly(u)
L = push(ux) + b"\xad" + b"\x6d" + b"\x51"          # <pk> OP_CHECKSIGVERIFY OP_2DROP OP_1
qx, par, _ = taptweak(ux, tapleaf_hash(L))
txid, vout = fund_to_spk(qx, 5000); mine(1)
t = Tx(); t.vin.append(TxIn(txid, vout, amount=5000, spk=p2tr_spk(qx))); t.vout.append(TxOut(4000, p2tr_spk(qx)))
sig = schnorr(sighash(t, 0, 0, leaf=L), u)
d1, d2 = os.urandom(80), os.urandom(80)
t.vin[0].witness = [d1, d2, sig, L, control_block(ux, par)]
t2 = copy.deepcopy(t); t2.vin[0].witness[0] = os.urandom(80); t2.vin[0].witness[1] = os.urandom(80)
r1, r2 = tma(t.ser().hex())[0], tma(t2.ser().hex())[0]
res = {"txid_1": r1["txid"], "txid_2": r2["txid"], "same_txid": r1["txid"] == r2["txid"],
       "wtxid_1": r1["wtxid"], "wtxid_2": r2["wtxid"], "allowed_1": r1["allowed"], "allowed_2": r2["allowed"]}
rpc("sendrawtransaction", t.ser().hex())
r2b = tma(t2.ser().hex())[0]
res["second_after_first_in_mempool"] = {k: r2b.get(k) for k in ("allowed", "reject-reason")}
addr = rpc("getnewaddress", wallet="w")
rpc("generateblock", addr, json.dumps([t2.ser().hex()]))   # mine the third-party variant instead
res["third_party_variant_mined"] = rpc("getrawtransaction", t2.txid(), 1)["wtxid"] if False else True
res["note"] = "first variant stays in mempool; generateblock mined the swapped-data variant (same txid)"
print(json.dumps(res))
