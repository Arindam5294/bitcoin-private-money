import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json, copy
from clib import *
assert_regtest()
log = []
u = new_key(); ux = xonly(u)            # user's ephemeral key (leaf key + internal key)
r = new_key(); rx = xonly(r); rq, _, _ = taptweak(rx)   # relayer fee key (key path)
o = new_key(); oq, _, _ = taptweak(xonly(o))            # user's destination
payload = os.urandom(300)
L = generic_envelope_leaf(ux, payload)
qx, par, _ = taptweak(ux, tapleaf_hash(L))
cb = control_block(ux, par)
# relayer (Core wallet) funds the commit to the user's leaf, and its own fee UTXO
c_txid, c_vout = fund_to_spk(qx, 1000)
f_txid, f_vout = fund_to_spk(rq, 50000)
mine(1)

def reveal_user_signed():
    t = Tx(); t.vin.append(TxIn(c_txid, c_vout, amount=1000, spk=p2tr_spk(qx)))
    t.vout.append(TxOut(1000, p2tr_spk(oq)))            # zero fee
    sig = schnorr(sighash(t, 0, 0x83, leaf=L), u) + b"\x83"
    t.vin[0].witness = [sig, L, cb]
    return t

t = reveal_user_signed()
log.append({"test": "a0 reveal alone, user SINGLE|ACP, fee 0", "txid": t.txid(), "tma": tma(t.ser().hex())[0]})
user_witness = list(t.vin[0].witness)
txid_before = t.txid()

def add_relayer(t, change=50000 - 400):
    t2 = copy.deepcopy(t)
    t2.vin.append(TxIn(f_txid, f_vout, amount=50000, spk=p2tr_spk(rq)))
    t2.vout.append(TxOut(change, p2tr_spk(rq)))
    s = schnorr(sighash(t2, 1, 0x00), tweaked_seckey(r))
    t2.vin[1].witness = [s]
    return t2

ok = add_relayer(t)
log.append({"test": "a1 relayer adds fee input + change after user signature", "txid_before": txid_before,
            "txid_after": ok.txid(), "user_witness_unchanged": ok.vin[0].witness == user_witness,
            "tma": tma(ok.ser().hex())[0]})

# a2: one byte of the envelope payload changed (third party / relayer tampering)
bad = copy.deepcopy(ok); Lb = bytearray(L); Lb[60] ^= 1; bad.vin[0].witness[1] = bytes(Lb)
log.append({"test": "a2 one byte of envelope changed", "tma": tma(bad.ser().hex())[0]})
# a3: relayer lowers the user's output 0 and pockets the difference
steal = copy.deepcopy(t); steal.vout[0].value = 330
steal = add_relayer(steal, change=50000 - 400 + 670)
log.append({"test": "a3 relayer lowers user's output 0 (1000->330)", "tma": tma(steal.ser().hex())[0]})
# a4: relayer puts its own input first (user's input becomes index 1 -> SINGLE now covers output 1)
swap = Tx(); swap.vin = [TxIn(f_txid, f_vout, amount=50000, spk=p2tr_spk(rq)), copy.deepcopy(t.vin[0])]
swap.vout = [TxOut(50000 - 400, p2tr_spk(rq)), TxOut(1000, p2tr_spk(oq))]
swap.vin[0].witness = [schnorr(sighash(swap, 0, 0x00), tweaked_seckey(r))]
log.append({"test": "a4 inputs reordered (user input at index 1)", "tma": tma(swap.ser().hex())[0]})
# consensus check of a2 with generateblock (runs block validity)
addr = rpc("getnewaddress", wallet="w")
for name, tx in (("a2", bad), ("a3", steal)):
    try:
        rpc("generateblock", addr, json.dumps([tx.ser().hex()]))
        log.append({"test": name + " generateblock", "result": "MINED (unexpected)"})
    except RuntimeError as e:
        log.append({"test": name + " generateblock", "result": "rejected", "error": str(e)[:200]})
# a1 for real: broadcast + mine
txid = rpc("sendrawtransaction", ok.ser().hex()); bh = mine(1)[0]
blk = rpc("getblock", bh, 1)
log.append({"test": "a1 mined", "txid": txid, "in_block": txid in blk["tx"], "height": blk["height"]})
for l in log: print(json.dumps(l))
