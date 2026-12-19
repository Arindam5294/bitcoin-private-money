import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, copy
from clib import *
assert_regtest()
log = []
def one(version):
    u = new_key(); ux = xonly(u)
    r = new_key(); rq, _, _ = taptweak(xonly(r))
    oq, _, _ = taptweak(xonly(new_key()))
    L = generic_envelope_leaf(ux, os.urandom(300))
    qx, par, _ = taptweak(ux, tapleaf_hash(L))
    c_txid, c_vout = fund_to_spk(qx, 1000); f_txid, f_vout = fund_to_spk(rq, 50000); mine(1)
    rev = Tx(version=version); rev.vin.append(TxIn(c_txid, c_vout, amount=1000, spk=p2tr_spk(qx)))
    rev.vout = [TxOut(1000, p2tr_spk(oq)), TxOut(0, P2A_SPK)]   # fee 0, ephemeral P2A dust
    rev.vin[0].witness = [schnorr(sighash(rev, 0, 0x00, leaf=L), u), L, control_block(ux, par)]
    child = Tx(version=version)
    child.vin = [TxIn(rev.txid(), 1, amount=0, spk=P2A_SPK), TxIn(f_txid, f_vout, amount=50000, spk=p2tr_spk(rq))]
    child.vout = [TxOut(50000 - 1000, p2tr_spk(rq))]
    child.vin[1].witness = [schnorr(sighash(child, 1, 0x00), tweaked_seckey(r))]   # P2A input: empty witness
    res = {"version": version, "reveal_vsize_mine": rev.vsize(), "child_vsize_mine": child.vsize()}
    res["reveal_alone"] = tma(rev.ser().hex())[0]
    try:
        res["submitpackage"] = rpc("submitpackage", json.dumps([rev.ser().hex(), child.ser().hex()]))
    except RuntimeError as e:
        res["submitpackage_error"] = str(e)[:300]
    mp = rpc("getrawmempool")
    res["in_mempool"] = {"reveal": rev.txid() in mp, "child": child.txid() in mp}
    bh = mine(1)[0]; blk = rpc("getblock", bh, 1)
    res["mined_same_block"] = {"height": blk["height"], "reveal": rev.txid() in blk["tx"], "child": child.txid() in blk["tx"]}
    return res
for v in (2, 3):
    print(json.dumps(one(v)))
