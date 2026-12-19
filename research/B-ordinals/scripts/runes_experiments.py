"""Runes experiments on regtest (agent B).

Rune under test: PRIVATE•BIT•RUNE, id 128:1, divisibility 0.
Precondition: K1 holds the rune UTXO 1d6800fc...8531:0 (1500 units) produced by
`ord wallet send` (see logs/send-to-K1.json).

Each scenario builds a transaction by hand, checks Bitcoin Core policy with
testmempoolaccept, broadcasts it, mines one block, then records what ord 0.29.2
(server with --index-runes) reports for every output and for the rune entry.
Results: logs/runes-exp/results.json
"""
import json
import os
import subprocess
import sys
import time
import urllib.request

sys.path.insert(0, os.path.dirname(__file__))
import btx  # noqa: E402

RUNE = (128, 1)
ORD = "http://127.0.0.1:18522"
LOG = f"{btx.B}/logs/runes-exp"
os.makedirs(LOG, exist_ok=True)
STATE = f"{LOG}/state.json"
POSTAGE = 10000
FEE = 3000  # sats per tx, generous for regtest

btx.assert_regtest()

K1 = btx.get_key("K1")  # Alice / wallet under test
K2 = btx.get_key("K2")  # Bob
K3 = btx.get_key("K3")  # "pool" key held by a single operator
SPK1, _, TSK1 = btx.keypath_output(K1)
SPK2, _, TSK2 = btx.keypath_output(K2)
SPK3, _, TSK3 = btx.keypath_output(K3)
NAMES = {SPK1.hex(): "K1(Alice)", SPK2.hex(): "K2(Bob)", SPK3.hex(): "K3(pool)"}
TSK = {SPK1.hex(): TSK1, SPK2.hex(): TSK2, SPK3.hex(): TSK3}

NOTE = btx.sha256(b"PrivateBIT synthetic note ciphertext v0") * 2  # 64 bytes, not secret
COMMIT = btx.sha256(b"PrivateBIT synthetic note commitment v0")  # 32 bytes


def ord_get(path):
    req = urllib.request.Request(ORD + path, headers={"Accept": "application/json"})
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read())


def ord_sync():
    target = btx.bcli("getblockcount")
    for _ in range(60):
        # ord /blockcount = indexed height + 1 (block count), bitcoind getblockcount = height
        if ord_get("/blockcount") >= target + 1:
            return
        time.sleep(0.5)
    raise RuntimeError("ord did not sync")


def ord_decode(txid):
    cmd = [
        "ord", "--chain", "regtest", "--bitcoin-rpc-url", "http://127.0.0.1:18502",
        "--cookie-file", f"{btx.B}/regtest/regtest/.cookie", "--data-dir", f"{btx.B}/ord-data",
        "--index-runes", "--index-addresses", "decode", "--txid", txid,
    ]
    out = subprocess.run(cmd, capture_output=True, text=True)
    try:
        d = json.loads(out.stdout)
    except json.JSONDecodeError:
        return {"error": out.stderr.strip()}
    # drop inscription bodies (bytes arrays) for compact logs
    for ins in d.get("inscriptions", []):
        p = ins.get("payload", {})
        for k in ("body", "content_type", "metaprotocol", "metadata"):
            if isinstance(p.get(k), list):
                p[k] = bytes(p[k]).hex() if k != "content_type" and k != "metaprotocol" else bytes(p[k]).decode(errors="replace")
    return d


def mine(n=1):
    addr = btx.bcli("getnewaddress", wallet="funder")
    btx.bcli("generatetoaddress", n, addr)
    ord_sync()


def rune_entry():
    return ord_get("/rune/128:1")["entry"]


def output_view(txid, vout):
    try:
        o = ord_get(f"/output/{txid}:{vout}")
    except Exception as e:  # noqa: BLE001
        return {"error": str(e)}
    return {"runes": o.get("runes"), "inscriptions": o.get("inscriptions"), "address": o.get("address")}


def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return {"rune_utxos": [], "fee_utxos": [], "results": []}


def save_state(s):
    json.dump(s, open(STATE, "w"), indent=1)


def fee_utxo(state):
    return state["fee_utxos"].pop(0)


def build(inputs, outputs):
    tx = {"version": 2, "locktime": 0,
          "vin": [{"txid": t, "vout": v} for (t, v, *_rest) in inputs],
          "vout": outputs}
    spent = [btx.get_txout(t, v) for (t, v, *_rest) in inputs]
    return tx, spent


def sign_all_keypath(tx, spent, skip=()):
    for i, (_val, spk) in enumerate(spent):
        if i in skip:
            continue
        btx.sign_keypath(tx, i, spent, TSK[spk.hex()])


def record(state, label, desc, tx, expect, extra=None):
    rec = btx.broadcast(tx, label)
    rec["description"] = desc
    rec["expected_by_code_reading"] = expect
    rec["burned_before"] = rune_entry()["burned"]
    rec["mints_before"] = rune_entry()["mints"]
    if "sent" in rec:
        mine()
        rec["ord_decode"] = ord_decode(rec["txid"])
        rec["outputs"] = []
        for n, o in enumerate(tx["vout"]):
            v = output_view(rec["txid"], n) if o["spk"][:1] != b"\x6a" else {"op_return": o["spk"].hex()}
            v["vout"] = n
            v["owner"] = NAMES.get(o["spk"].hex(), "OP_RETURN" if o["spk"][:1] == b"\x6a" else "other")
            rec["outputs"].append(v)
        e = rune_entry()
        rec["burned_after"] = e["burned"]
        rec["mints_after"] = e["mints"]
        rec["weight"] = btx.bcli("getrawtransaction", rec["txid"], 1)["weight"]
    if extra:
        rec.update(extra)
    state["results"].append(rec)
    save_state(state)
    print(json.dumps({k: rec.get(k) for k in ("label", "txid", "burned_before", "burned_after")}))
    return rec


def rs(fields=(), edicts=(), trailing=(), suffix=b"", extra_script=b""):
    p = btx.runestone_payload(fields, edicts, trailing)
    return btx.runestone_script(p, extra_script=extra_script, raw_payload_suffix=suffix)


def out(spk, value=POSTAGE):
    return {"value": value, "spk": spk}


def run():
    state = load_state()

    # ---------------------------------------------------------------- setup
    if not state["rune_utxos"]:
        # fee utxos for K1
        addr1 = btx.address_for_spk(SPK1)
        amounts = {addr1: 0.001}
        txids = []
        for _ in range(30):
            txids.append(btx.bcli("sendtoaddress", addr1, 0.001, wallet="funder"))
        mine()
        for t in txids:
            raw = btx.bcli("getrawtransaction", t, 1)
            for o in raw["vout"]:
                if o["scriptPubKey"]["hex"] == SPK1.hex():
                    state["fee_utxos"].append([t, o["n"]])
        # split 1500 units into 15 x 100 with explicit edicts
        src = ["1d6800fcfeec131164f2e8a0d40ac1349651ba71a94e7ccd09b7428d08728531", 0]
        f, f2 = fee_utxo(state), fee_utxo(state)
        outputs = [out(SPK1) for _ in range(15)]
        in_val = btx.get_txout(*src)[0] + btx.get_txout(*f)[0] + btx.get_txout(*f2)[0]
        outputs.append(out(SPK1, in_val - 15 * POSTAGE - FEE))
        outputs.append({"value": 0, "spk": rs(edicts=[(128, 1, 100, i) for i in range(15)])})
        # ord's encipher sorts edicts by id and keeps order otherwise; our encoder sorts tuples,
        # which preserves output order for equal ids
        tx, spent = build([src, f, f2], outputs)
        sign_all_keypath(tx, spent)
        rec = record(state, "S00-split", "split 1500 into 15x100 with 15 explicit edicts", tx,
                     "outputs 0..14 get 100 each; 0 burned")
        assert "sent" in rec, rec
        state["rune_utxos"] = [[rec["txid"], i] for i in range(15)]
        state["fee_utxos"].append([rec["txid"], 15])
        save_state(state)

    def take():
        r = state["rune_utxos"].pop(0)
        save_state(state)
        return r

    done = {r["label"] for r in state["results"]}

    def scenario(label, desc, expect, outputs_fn, extra_inputs=(), trailing_fee_spk=SPK1):
        if label in done:
            return
        r = take()
        f = fee_utxo(state)
        ins = [r, f] + list(extra_inputs)
        in_val = sum(btx.get_txout(t, v)[0] for (t, v) in ins)
        outputs = outputs_fn()
        used = sum(o["value"] for o in outputs)
        # BTC change appended at the end only if requested by outputs_fn via marker
        for o in outputs:
            if o.get("change"):
                o["value"] = in_val - (used - o["value"]) - FEE
                del o["change"]
        tx, spent = build(ins, outputs)
        sign_all_keypath(tx, spent)
        return record(state, label, desc, tx, expect)

    def chg(spk=SPK1):
        return {"value": 0, "spk": spk, "change": True}

    ID = (128, 1)

    scenario("S01a-baseline-pointer",
             "Alice pays 37 to Bob: edict 37->vout0, pointer=1 (change)",
             "Bob 37, Alice 63, burned +0",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S01b-baseline-no-pointer",
             "edict 37->vout0, no pointer: remainder goes to first non-OP_RETURN output",
             "Bob 100 (37 + 63 implicit), Alice 0, burned +0",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(edicts=[(*ID, 37, 0)])}])

    scenario("S02-second-opreturn-appdata",
             "vout0 = OP_RETURN <64-byte synthetic ciphertext> (no OP_13), runestone later at vout3",
             "Bob(vout1) 37, Alice(vout2) 63, burned +0; app OP_RETURN ignored by ord",
             lambda: [{"value": 0, "spk": btx.op_return(b"PBIT" + NOTE)}, out(SPK2), chg(),
                      {"value": 0, "spk": rs(fields=[(22, 2)], edicts=[(*ID, 37, 1)])}])

    c1 = int.from_bytes(COMMIT[:16], "little")
    c2 = int.from_bytes(COMMIT[16:], "little")

    scenario("S03-unknown-odd-tag",
             "runestone carries 32-byte commitment as two u128 under unknown ODD tag 33",
             "Bob 37, Alice 63, burned +0 (odd tags ignored)",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(33, c1), (33, c2), (22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S04-unknown-even-tag",
             "same as S03 but tag 32 (EVEN, unrecognized)",
             "cenotaph (UnrecognizedEvenTag): all 100 input units burned",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(32, c1), (32, c2), (22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S05-trailing-ints-after-edicts",
             "commitment appended as two integers after the edict in the body",
             "cenotaph (TrailingIntegers): 100 burned",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)], trailing=[c1, c2])}])

    scenario("S06-raw-bytes-appended",
             "64-byte synthetic ciphertext pushed as extra data push inside the runestone OP_RETURN",
             "payload pushes are concatenated: ciphertext is parsed as varints -> likely cenotaph (flaw depends on bytes)",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)]) + btx.push(NOTE)}])

    scenario("S07-opcode-in-runestone",
             "runestone followed by OP_1 (0x51) as a 'version byte'",
             "cenotaph (Opcode): 100 burned",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)], extra_script=b"\x51")}])

    scenario("S08a-two-runestones-valid-first",
             "vout2 valid runestone, vout3 second OP_RETURN OP_13 with even tag",
             "only first runestone is read: Bob 37, Alice 63, burned +0",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])},
                      {"value": 0, "spk": rs(fields=[(32, c1)])}])

    scenario("S08b-two-runestones-invalid-first",
             "vout2 OP_RETURN OP_13 with even tag, vout3 valid runestone",
             "first (invalid) runestone wins: cenotaph, 100 burned",
             lambda: [out(SPK2), chg(), {"value": 0, "spk": rs(fields=[(32, c1)])},
                      {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S09-edict-to-appdata-opreturn",
             "edict 37 -> vout0 which is an app-data OP_RETURN (note anchor), pointer=1",
             "37 burned, Alice 63",
             lambda: [{"value": 0, "spk": btx.op_return(b"PBIT" + COMMIT)}, chg(),
                      {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S10-pointer-to-opreturn",
             "edict 37->Bob(vout0); pointer=1 points to app-data OP_RETURN",
             "Bob 37, 63 burned",
             lambda: [out(SPK2), {"value": 0, "spk": btx.op_return(b"PBIT" + COMMIT)}, chg(),
                      {"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])}])

    scenario("S12-only-opreturn-outputs",
             "no runestone; the only outputs are OP_RETURN (data-only tx spending a runic UTXO)",
             "100 burned (no non-OP_RETURN output for default allocation)",
             lambda: [{"value": 0, "spk": btx.op_return(b"PBIT" + NOTE)}])

    scenario("S14a-naive-pool-deposit",
             "Alice 'deposits' 100 to a single-key pool K3 plus an OP_RETURN note; no runestone",
             "K3 holds 100 (implicit allocation to first non-OP_RETURN output); ord shows K3 as holder",
             lambda: [out(SPK3), {"value": 0, "spk": btx.op_return(b"PBIT" + COMMIT)}, chg()])

    # S14b: pool operator spends the pooled runes out of protocol, to an arbitrary key (K2)
    if "S14b-pool-key-spends-out-of-protocol" not in done:
        dep = [r for r in state["results"] if r["label"] == "S14a-naive-pool-deposit"][0]
        pool_utxo = [dep["txid"], 0]
        f = fee_utxo(state)
        ins = [pool_utxo, f]
        in_val = sum(btx.get_txout(t, v)[0] for (t, v) in ins)
        tx, spent = build(ins, [out(SPK2), out(SPK1, in_val - POSTAGE - FEE)])
        sign_all_keypath(tx, spent)
        record(state, "S14b-pool-key-spends-out-of-protocol",
               "K3 alone signs a tx moving the pooled UTXO to K2; no runestone, no proof", tx,
               "Bitcoin and ord accept; K2 holds 100; no note/proof is consulted by anyone")

    # ---------------------------------------------------------------- mints
    def mint_scenario(label, desc, expect, fields):
        if label in done:
            return
        f = fee_utxo(state)
        in_val = btx.get_txout(*f)[0]
        tx, spent = build([f], [out(SPK1), out(SPK1, in_val - POSTAGE - FEE),
                                {"value": 0, "spk": rs(fields=fields)}])
        sign_all_keypath(tx, spent)
        record(state, label, desc, tx, expect)

    mint_scenario("S13a-mint-with-odd-appdata",
                  "mint 128:1 with commitment under odd tag 33",
                  "mint ok: vout0 +100, mints +1",
                  [(20, 128), (20, 1), (33, c1)])
    mint_scenario("S13b-mint-in-cenotaph",
                  "mint 128:1 with even tag 32",
                  "cenotaph: mints +1 but the 100 minted are burned",
                  [(20, 128), (20, 1), (32, c1)])

    # ---------------------------------------------------------------- inscription + runes in one reveal
    def inscribe_scenario(label, desc, expect, with_runestone):
        if label in done:
            return
        r = take()
        f = fee_utxo(state)
        leaf_k = btx.get_key("LEAF")
        int_k = btx.get_key("INTERNAL")
        script = btx.envelope_script(
            btx.xonly(leaf_k), b"application/octet-stream", NOTE,
            extra_fields=[(7, b"privatebit-test")],  # metaprotocol tag 7
        )
        spk_c, cb, _lh = btx.scriptpath_output(int_k, script)
        # commit
        f_val = btx.get_txout(*f)[0]
        commit_val = 20000
        ctx, cspent = build([f], [{"value": commit_val, "spk": spk_c}, out(SPK1, f_val - commit_val - FEE)])
        sign_all_keypath(ctx, cspent)
        crec = btx.broadcast(ctx, label + "-commit")
        mine()
        # reveal: input0 = commit (envelope), input1 = runic utxo
        ins = [[crec["txid"], 0], r]
        in_val = commit_val + btx.get_txout(*r)[0]
        outs = [out(SPK2), out(SPK1, in_val - POSTAGE - FEE)]
        if with_runestone:
            outs.append({"value": 0, "spk": rs(fields=[(22, 1)], edicts=[(*ID, 37, 0)])})
        tx, spent = build(ins, outs)
        btx.sign_scriptpath(tx, 0, spent, leaf_k, script, cb)
        btx.sign_keypath(tx, 1, spent, TSK1)
        record(state, label, desc, tx, expect,
               extra={"commit_txid": crec["txid"], "envelope_script_len": len(script)})

    inscribe_scenario("S11a-inscription-plus-runestone",
                      "reveal: input0 envelope (metaprotocol=privatebit-test, 64-byte body), input1 runic; runestone edict 37->Bob, pointer 1",
                      "inscription on Bob's vout0 offset 0; Bob 37 runes, Alice 63; burned +0",
                      True)
    inscribe_scenario("S11b-inscription-no-runestone",
                      "same reveal shape without runestone",
                      "inscription and all 100 runes land on vout0 (first non-OP_RETURN)",
                      False)

    print("remaining rune utxos", len(state["rune_utxos"]), "fee utxos", len(state["fee_utxos"]))


def verify():
    """Re-query ord for every scenario output after full sync (first pass had an
    off-by-one in ord_sync: /blockcount is a count, not a height)."""
    ord_sync()
    time.sleep(2)
    state = load_state()
    for r in state["results"]:
        if "sent" not in r:
            continue
        raw = btx.bcli("getrawtransaction", r["txid"], 1)
        fin = []
        for o in raw["vout"]:
            spk = o["scriptPubKey"]["hex"]
            if spk.startswith("6a"):
                fin.append({"vout": o["n"], "owner": "OP_RETURN", "spk": spk})
                continue
            v = ord_get(f"/output/{r['txid']}:{o['n']}")
            amt = sum(x["amount"] for x in (v.get("runes") or {}).values())
            fin.append({"vout": o["n"], "owner": NAMES.get(spk, "other"), "runes_units": amt,
                        "inscriptions": v.get("inscriptions"), "spent": v.get("spent")})
        r["final_outputs"] = fin
        r["ord_decode"] = ord_decode(r["txid"])
    state["final_rune_entry"] = rune_entry()
    state["final_height"] = btx.bcli("getblockcount")
    save_state(state)
    print(json.dumps(state["final_rune_entry"]))


if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "verify":
    verify()
    sys.exit(0)


if __name__ == "__main__":
    run()
