"""Inscription experiments on regtest (agent B): parent/child authority and unknown even tags.

I1  envelope names a parent (tag 3) but the reveal does NOT spend the parent -> expect parents == []
I2  reveal spends the parent UTXO (held by K2/Bob) as input 1 -> expect parents == [P]
I3  envelope carries an unknown EVEN tag (22) with application data -> expect cursed/unbound handling
Results: logs/inscr-exp/results.json
"""
import json
import os
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import btx  # noqa: E402

ORD = "http://127.0.0.1:18522"
LOG = f"{btx.B}/logs/inscr-exp"
os.makedirs(LOG, exist_ok=True)
btx.assert_regtest()

K1, K2 = btx.get_key("K1"), btx.get_key("K2")
SPK1, _, TSK1 = btx.keypath_output(K1)
SPK2, _, TSK2 = btx.keypath_output(K2)
# parent: inscription created in S11b, sitting on K2's output 0 of that reveal
PARENT_TX = "c83c47fafacd2b4dbbac4a788631d7cb952bcbcaca7d13cea38cb389e2a48480"
PARENT_ID = PARENT_TX + "i0"
PARENT_BYTES = bytes.fromhex(PARENT_TX)[::-1]  # InscriptionId value: txid LE, index 0 omitted


def ord_get(path):
    req = urllib.request.Request(ORD + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def mine():
    btx.bcli("generatetoaddress", 1, btx.bcli("getnewaddress", wallet="funder"))
    target = btx.bcli("getblockcount")
    for _ in range(60):
        if ord_get("/blockcount") >= target + 1:
            return
        time.sleep(0.5)


def fund_k1(sats):
    addr = btx.address_for_spk(SPK1)
    t = btx.bcli("sendtoaddress", addr, sats / 1e8, wallet="funder")
    mine()
    raw = btx.bcli("getrawtransaction", t, 1)
    v = [o["n"] for o in raw["vout"] if o["scriptPubKey"]["hex"] == SPK1.hex()][0]
    return t, v


def commit_reveal(label, fields, extra_inputs=(), outputs_fn=None, commit_val=13000):
    leaf_k, int_k = btx.get_key("LEAF"), btx.get_key("INTERNAL")
    body = f"agent-B {label}".encode()
    script = btx.envelope_script(btx.xonly(leaf_k), b"text/plain", body, extra_fields=fields)
    spk_c, cb, _ = btx.scriptpath_output(int_k, script)
    f = fund_k1(100000)
    fval = btx.get_txout(*f)[0]
    ctx = {"version": 2, "locktime": 0, "vin": [{"txid": f[0], "vout": f[1]}],
           "vout": [{"value": commit_val, "spk": spk_c}, {"value": fval - commit_val - 2000, "spk": SPK1}]}
    btx.sign_keypath(ctx, 0, [btx.get_txout(*f)], TSK1)
    c = btx.broadcast(ctx, f"{label}-commit", logdir=LOG)
    mine()
    ins = [(c["txid"], 0)] + list(extra_inputs)
    rtx = {"version": 2, "locktime": 0, "vin": [{"txid": t, "vout": v} for t, v in ins], "vout": outputs_fn()}
    spent = [btx.get_txout(t, v) for t, v in ins]
    btx.sign_scriptpath(rtx, 0, spent, leaf_k, script, cb)
    for i, (_val, spk) in enumerate(spent[1:], start=1):
        btx.sign_keypath(rtx, i, spent, {SPK1.hex(): TSK1, SPK2.hex(): TSK2}[spk.hex()])
    r = btx.broadcast(rtx, label, logdir=LOG)
    mine()
    time.sleep(1)
    rec = {"label": label, "commit": c["txid"], "reveal": r.get("txid"), "accepted": r["testmempoolaccept"].get("allowed")}
    try:
        ins_json = ord_get(f"/inscription/{r['txid']}i0")
        rec["ord"] = {k: ins_json.get(k) for k in ("id", "number", "parents", "charms", "satpoint", "address", "metaprotocol")}
    except Exception as e:  # noqa: BLE001
        rec["ord"] = {"error": str(e)}
    return rec


results = []
results.append(commit_reveal(
    "I1-claims-parent-without-spending", [(3, PARENT_BYTES)],
    outputs_fn=lambda: [{"value": 10000, "spk": SPK1}]))
results.append(commit_reveal(
    "I2-spends-parent", [(3, PARENT_BYTES)], extra_inputs=[(PARENT_TX, 0)],
    outputs_fn=lambda: [{"value": 10000, "spk": SPK1}, {"value": 10000, "spk": SPK2}]))
results.append(commit_reveal(
    "I3-unknown-even-tag", [(22, b"application-data")],
    outputs_fn=lambda: [{"value": 10000, "spk": SPK1}]))
results.append({"parent_after": {k: ord_get(f"/inscription/{PARENT_ID}").get(k) for k in ("children", "child_count", "satpoint")}})
json.dump(results, open(f"{LOG}/results.json", "w"), indent=1)
print(json.dumps(results, indent=1))
