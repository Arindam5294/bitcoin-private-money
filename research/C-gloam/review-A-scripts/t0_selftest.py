import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, sys
from clib import *
assert_regtest()
try: rpc("createwallet", "w")
except RuntimeError as e: print("wallet:", e)
if rpc("getblockcount") < 110: mine(110)
# key-path spend of my own P2TR with SIGHASH_DEFAULT and SIGHASH_ALL|ACP, to validate sighash code
res = {}
for ht in (0x00, 0x01, 0x81, 0x83):
    k = new_key(); px = xonly(k); qx, par, _ = taptweak(px)
    txid, vout = fund_to_spk(qx, 20000)
    tx = Tx(); tx.vin.append(TxIn(txid, vout, amount=20000, spk=p2tr_spk(qx)))
    tx.vout.append(TxOut(19000, p2tr_spk(qx)))
    sig = schnorr(sighash(tx, 0, ht), tweaked_seckey(k))
    tx.vin[0].witness = [sig + (bytes([ht]) if ht else b"")]
    r = tma(tx.ser().hex())[0]
    res[hex(ht)] = {"allowed": r["allowed"], "vsize": r.get("vsize"), "my_vsize": tx.vsize(), "reject": r.get("reject-reason")}
print(json.dumps(res))
