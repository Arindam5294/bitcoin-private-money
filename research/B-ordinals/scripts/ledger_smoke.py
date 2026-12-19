"""Agent B: smoke test of `pbit-ledger sync` against a real regtest bitcoind (rpc 18502).
Publishes two PBIT envelopes (spec §7.1 template, canonical pushes) carrying the TRANSFER vector record:
 - E1 at >= 1 sat/vB through the mempool;
 - E2 at < 1 sat/vB, mined with generateblock (consensus-valid, below the V-1 floor).
The manifest has no verifying key, so a well-formed record is rejected with UnknownVk.
Usage: python3 -I ledger_smoke.py <phase: publish>"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import btx

btx.assert_regtest()
OUT = f"{btx.B}/logs/ledger-smoke"
os.makedirs(OUT, exist_ok=True)
rec = bytes.fromhex(json.load(open("vectors/records/transfer.json"))["record_hex"])

def canon_push(d):
    n = len(d); assert 1 <= n <= 520
    if n <= 75: return bytes([n]) + d
    if n <= 255: return b"\x4c" + bytes([n]) + d
    return b"\x4d" + n.to_bytes(2, "little") + d

def leaf(xonly, payload):
    s = canon_push(xonly) + b"\xac\x00\x63" + canon_push(b"PBIT") + canon_push(b"\x00")
    for i in range(0, len(payload), 520): s += canon_push(payload[i:i + 520])
    return s + b"\x68"

payload = bytes([1]) + bytes.fromhex("fd") + len(rec).to_bytes(2, "little") + rec   # varint(1) || varbytes(rec)
sk = btx.get_key("PBIT-ENV")
script = leaf(btx.xonly(sk), payload)
K1 = btx.get_key("K1"); SPK1, _, TSK1 = btx.keypath_output(K1)
res = {}
for label, fee, via in (("E1", 3000, "mempool"), ("E2", 100, "generateblock")):
    spk_c, cb, _ = btx.scriptpath_output(btx.get_key("INTERNAL"), script)
    addr = btx.address_for_spk(spk_c)
    t = btx.bcli("sendtoaddress", addr, 0.0002, wallet="funder")
    btx.bcli("generatetoaddress", 1, btx.bcli("getnewaddress", wallet="funder"))
    raw = btx.bcli("getrawtransaction", t, 1)
    v = [o["n"] for o in raw["vout"] if o["scriptPubKey"]["hex"] == spk_c.hex()][0]
    tx = {"version": 2, "locktime": 0, "vin": [{"txid": t, "vout": v}], "vout": [{"value": 20000 - fee, "spk": SPK1}]}
    btx.sign_scriptpath(tx, 0, [btx.get_txout(t, v)], sk, script, cb)
    rawhex = btx.ser_tx(tx).hex()
    if via == "mempool":
        r = btx.bcli("sendrawtransaction", rawhex)
        btx.bcli("generatetoaddress", 1, btx.bcli("getnewaddress", wallet="funder"))
    else:
        tma = btx.bcli("testmempoolaccept", json.dumps([rawhex]))[0]
        r = btx.bcli("generateblock", btx.bcli("getnewaddress", wallet="funder"), json.dumps([rawhex]))["hash"]
        res[label + "_testmempoolaccept"] = {k: tma.get(k) for k in ("allowed", "reject-reason")}
    d = btx.bcli("getrawtransaction", btx.txid(tx), 1)
    res[label] = {"txid": btx.txid(tx), "vsize": d["vsize"], "fee_sat": fee, "feerate": round(fee / d["vsize"], 3), "height": btx.bcli("getblockcount")}
json.dump(res, open(f"{OUT}/publish.json", "w"), indent=1)
print(json.dumps(res, indent=1))
