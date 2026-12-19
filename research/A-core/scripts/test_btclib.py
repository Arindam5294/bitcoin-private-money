"""Validate btclib against BIP340 test vectors and BIP341 wallet test vectors."""
import csv, json, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btclib import *
BIPS = "third_party/bips"
ok = fail = 0
with open(BIPS + "/bip-0340/test-vectors.csv") as f:
    r = csv.reader(f); next(r)
    for row in r:
        idx, sk, pk, aux, msg, sig, res, _ = row
        pk, msg, sig = bytes.fromhex(pk), bytes.fromhex(msg), bytes.fromhex(sig)
        if sk:
            assert pubkey_gen(bytes.fromhex(sk)) == pk
            s = schnorr_sign(msg, bytes.fromhex(sk), bytes.fromhex(aux))
            if s == sig: ok += 1
            else: fail += 1; print("sign fail", idx)
        try:
            v = schnorr_verify(msg, pk, sig)
        except Exception:
            v = False
        if v == (res == "TRUE"): ok += 1
        else: fail += 1; print("verify fail", idx)
print("BIP340 vectors: ok", ok, "fail", fail)
tv = json.load(open(BIPS + "/bip-0341/wallet-test-vectors.json"))
ok = fail = 0
for t in tv["scriptPubKey"]:
    g = t["given"]; i = t["intermediary"]; e = t["expected"]
    internal = bytes.fromhex(g["internalPubkey"])
    mr = bytes.fromhex(i["merkleRoot"]) if i["merkleRoot"] else None
    q, parity = taproot_tweak_pubkey(internal, mr)
    if q.hex() == i["tweakedPubkey"] and p2tr_addr(q, "bc") == e["bip350Address"]: ok += 1
    else: fail += 1; print("spk fail", g)
    if "leafHashes" in i and g["scriptTree"] is not None:
        # check first leaf hash
        def leaves(tree):
            if isinstance(tree, list):
                for x in tree: yield from leaves(x)
            else: yield tree
        for lf, lh in zip(leaves(g["scriptTree"]), i["leafHashes"]):
            if tapleaf_hash(bytes.fromhex(lf["script"]), lf["leafVersion"]).hex() == lh: ok += 1
            else: fail += 1; print("leaf fail")
kps = tv["keyPathSpending"][0]
raw = bytes.fromhex(kps["given"]["rawUnsignedTx"])
p = parse_tx(raw)
tx = Tx(p["version"], p["locktime"])
for v in p["vin"]:
    tx.vin.append(TxIn(v["txid"], v["vout"], v["sequence"]))
for o in p["vout"]:
    tx.vout.append(TxOut(o["value"], bytes.fromhex(o["spk"])))
spent = [TxOut(u["amountSats"], bytes.fromhex(u["scriptPubKey"])) for u in kps["given"]["utxosSpent"]]
for inp in kps["inputSpending"]:
    g = inp["given"]; im = inp["intermediary"]
    sh = sighash_taproot(tx, g["txinIndex"], spent, g["hashType"], annex=None)
    if sh.hex() == im["sigHash"]: ok += 1
    else: fail += 1; print("sighash fail", g["txinIndex"], g["hashType"])
    tsk = taproot_tweak_seckey(bytes.fromhex(g["internalPrivkey"]), bytes.fromhex(g["merkleRoot"]) if g["merkleRoot"] else None)
    if tsk.hex() == im["tweakedPrivkey"]: ok += 1
    else: fail += 1; print("tweak fail")
print("BIP341 vectors: ok", ok, "fail", fail)
