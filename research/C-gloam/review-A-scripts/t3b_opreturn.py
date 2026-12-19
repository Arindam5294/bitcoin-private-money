import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from clib import *
assert_regtest()
k5 = new_key(); q5, _, _ = taptweak(xonly(k5)); t5, v5 = fund_to_spk(q5, 10000); mine(1)
data = b"CPB1" + os.urandom(96)
t = Tx(); t.vin.append(TxIn(t5, v5, amount=10000, spk=p2tr_spk(q5)))
t.vout = [TxOut(0, b"\x6a\x4c" + bytes([len(data)]) + data), TxOut(9000, p2tr_spk(q5))]
t.vin[0].witness = [schnorr(sighash(t, 0, 0), tweaked_seckey(k5))]
m = {"case": "E5b OP_RETURN (PUSHDATA1) random proof", "txid": t.txid(),
     "mempool": {k: v for k, v in tma(t.ser().hex())[0].items() if k in ("allowed", "reject-reason", "vsize")}}
rpc("sendrawtransaction", t.ser().hex()); bh = mine(1)[0]; blk = rpc("getblock", bh, 1)
m["height"] = blk["height"]; m["block_index"] = blk["tx"].index(t.txid())
m["note"] = "E5 in block 118 used a direct push opcode 0x64 for 100 B (my construction error): mempool 'scriptpubkey', mined by generateblock"
print(json.dumps(m))
