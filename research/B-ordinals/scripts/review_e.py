"""Agent B cross-review of agent E (regtest only).
R-a  E1 replication + envelope variant: stray OP_SUCCESS (0x50) inside an ord envelope branch.
R-e  'recipient coordinate as seal-UTXO lineage' mapped onto ord parent/child:
     genesis record, rotation (child spends parent), equivocation (2 children in one spend).
Log: logs/review-E/review_e.json"""
import json, os, sys, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
import btx
ORD = "http://127.0.0.1:18522"
OUT = f"{btx.B}/logs/review-E"
btx.assert_regtest()
K1 = btx.get_key("K1"); SPK1, _, TSK1 = btx.keypath_output(K1)

def ord_get(p):
    with urllib.request.urlopen(urllib.request.Request(ORD + p, headers={"Accept": "application/json"})) as r:
        return json.loads(r.read())

def mine(n=1):
    btx.bcli("generatetoaddress", n, btx.bcli("getnewaddress", wallet="funder"))
    t = btx.bcli("getblockcount")
    for _ in range(240):
        if ord_get("/blockcount") >= t + 1: return
        time.sleep(0.5)

def fund(spk, sats):
    a = btx.address_for_spk(spk)
    t = btx.bcli("sendtoaddress", a, sats / 1e8, wallet="funder"); mine()
    raw = btx.bcli("getrawtransaction", t, 1)
    return t, [o["n"] for o in raw["vout"] if o["scriptPubKey"]["hex"] == spk.hex()][0]

def vsize(txid): return btx.bcli("getrawtransaction", txid, 1)["vsize"]
res = {}

# ---------------- R-a ----------------
def anyone_spend(label, script, sign_key=None):
    int_k = btx.get_key("INTERNAL")
    spk, cb, _ = btx.scriptpath_output(int_k, script)
    t, v = fund(spk, 50000)
    tx = {"version": 2, "locktime": 0, "vin": [{"txid": t, "vout": v}], "vout": [{"value": 49000, "spk": SPK1}]}
    tx["vin"][0]["witness"] = [script, cb]            # NO signature
    raw = btx.ser_tx(tx).hex()
    tma = btx.bcli("testmempoolaccept", json.dumps([raw]))[0]
    try:
        blk = btx.bcli("generateblock", btx.bcli("getnewaddress", wallet="funder"), json.dumps([raw]))
        gb = {"included": True, "hash": blk["hash"]}
    except RuntimeError as e:
        gb = {"included": False, "error": str(e)[:200]}
    mine()
    import subprocess
    p = f"{OUT}/{label}.bin"; open(p, "wb").write(bytes.fromhex(raw))
    dec = subprocess.run(["ord", "--chain", "regtest", "--data-dir", "<scratchpad>/ordtmp",
                          "decode", "--file", p], capture_output=True, text=True).stdout
    res[label] = {"testmempoolaccept": {k: tma.get(k) for k in ("allowed", "reject-reason")}, "generateblock": gb,
                  "ord_decode_inscriptions": len(json.loads(dec)["inscriptions"]) if dec else None}

pk = btx.xonly(btx.get_key("LEAF"))
anyone_spend("Ra1-leaf-only-OP_CAT", b"\x7e")
env_ok = btx.envelope_script(pk, b"text/plain", b"agent-B review")
env_bad = env_ok[:-1] + b"\x50" + b"\x68"          # stray OP_SUCCESS80 before OP_ENDIF, inside OP_FALSE OP_IF
anyone_spend("Ra2-envelope-with-stray-0x50", env_bad)
anyone_spend("Ra3-envelope-correct-no-sig-control", env_ok)

# ---------------- R-e ----------------
def reveal(label, envelopes, extra_inputs, outputs):
    """envelopes: list of (fields, body) put in one leaf script; returns reveal txid"""
    leaf_k, int_k = btx.get_key("LEAF"), btx.get_key("INTERNAL")
    script = btx.push(btx.xonly(leaf_k)) + b"\xac"
    for fields, body in envelopes:
        script += btx.envelope_script(b"\x00" * 32, b"application/json", body, fields)[34:]  # strip '<32B> CHECKSIG'
    spk_c, cb, _ = btx.scriptpath_output(int_k, script)
    f = fund(SPK1, 100000); fv = btx.get_txout(*f)[0]
    ctx = {"version": 2, "locktime": 0, "vin": [{"txid": f[0], "vout": f[1]}],
           "vout": [{"value": 13000, "spk": spk_c}, {"value": fv - 13000 - 2000, "spk": SPK1}]}
    btx.sign_keypath(ctx, 0, [btx.get_txout(*f)], TSK1)
    c = btx.broadcast(ctx, label + "-commit", logdir=OUT); mine()
    ins = [(c["txid"], 0)] + extra_inputs
    rtx = {"version": 2, "locktime": 0, "vin": [{"txid": t, "vout": v} for t, v in ins], "vout": outputs}
    spent = [btx.get_txout(t, v) for t, v in ins]
    btx.sign_scriptpath(rtx, 0, spent, leaf_k, script, cb)
    for i in range(1, len(ins)): btx.sign_keypath(rtx, i, spent, TSK1)
    r = btx.broadcast(rtx, label, logdir=OUT); mine(); time.sleep(1)
    return {"commit": c["txid"], "commit_vsize": vsize(c["txid"]), "reveal": r.get("txid"),
            "reveal_vsize": vsize(r["txid"]) if r.get("sent") else None, "allowed": r["testmempoolaccept"].get("allowed"),
            "script_len": len(script)}

rec = lambda v: json.dumps({"p": "pbit-coord", "v": v, "scan": "02" + "11" * 32, "spend": "03" + "22" * 32,
                             "sig": "33" * 64}, separators=(",", ":")).encode()
g = reveal("Re1-genesis", [([], rec(0))], [], [{"value": 10000, "spk": SPK1}])
G = g["reveal"]; Gid = G + "i0"; Gb = bytes.fromhex(G)[::-1]
res["Re1-genesis"] = g
r1 = reveal("Re2-rotation", [([(3, Gb)], rec(1))], [(G, 0)],
            [{"value": 10000, "spk": SPK1}, {"value": 10000, "spk": SPK1}])
res["Re2-rotation"] = r1
# parent now sits at r1 reveal vout1 (offset 3000)
r2 = reveal("Re3-equivocation-two-children-one-spend", [([(3, Gb)], rec(2)), ([(3, Gb)], rec(99))], [(r1["reveal"], 1)],
            [{"value": 10000, "spk": SPK1}, {"value": 10000, "spk": SPK1}])
res["Re3-equivocation"] = r2
for k, t in (("Re2-rotation", r1["reveal"]), ("Re3-equivocation", r2["reveal"])):
    out = []
    for i in range(3):
        try:
            j = ord_get(f"/inscription/{t}i{i}"); out.append({"id": j["id"], "parents": j["parents"], "charms": j["charms"], "satpoint": j["satpoint"]})
        except Exception:
            break
    res[k]["ord_children"] = out
res["genesis_children"] = ord_get(f"/r/children/{Gid}")
res["genesis_after"] = {k: ord_get(f"/inscription/{Gid}").get(k) for k in ("child_count", "satpoint")}
json.dump(res, open(f"{OUT}/review_e.json", "w"), indent=1)
print(json.dumps(res, indent=1))
