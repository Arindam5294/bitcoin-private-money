"""C's independent reader: scans blocks in order, extracts CPB1 records from ord envelopes,
generic envelopes and OP_RETURN, applies a toy rule (NOT ZK) + nullifier uniqueness."""
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import json
from clib import rpc, sha256, assert_regtest

def parse_pushes(script, i):
    out = []
    while i < len(script):
        op = script[i]; i += 1
        if op == 0x00: out.append(b"")
        elif op < 0x4c: out.append(script[i:i+op]); i += op
        elif op == 0x4c: n = script[i]; out.append(script[i+1:i+1+n]); i += 1 + n
        elif op == 0x4d: n = int.from_bytes(script[i:i+2], "little"); out.append(script[i+2:i+2+n]); i += 2 + n
        elif op == 0x68: return out, i            # OP_ENDIF
        else: out.append(("op", op))
    return out, i

def envelope_records(leaf):
    recs = []
    i = 0
    while True:
        j = leaf.find(b"\x00\x63", i)                # OP_FALSE OP_IF
        if j < 0: return recs
        items, i = parse_pushes(leaf, j + 2)
        if items and items[0] == b"ord":
            # tags until empty push (body tag 0), then body
            k = 1
            while k < len(items) and items[k] != b"": k += 2
            body = b"".join(x for x in items[k+1:] if isinstance(x, bytes))
            if body.startswith(b"CPB1"): recs.append(("ord", body[4:]))
        elif items and items[0] == b"CPB1":
            recs.append(("generic", b"".join(x for x in items[1:] if isinstance(x, bytes))))

def scan(heights):
    spent, results = set(), []
    for h in heights:
        blk = rpc("getblock", rpc("getblockhash", h), 2)
        for ti, tx in enumerate(blk["tx"]):
            found = []
            for vin in tx["vin"]:
                w = vin.get("txinwitness", [])
                if len(w) >= 3:
                    found += envelope_records(bytes.fromhex(w[-2]))
            for vo in tx["vout"]:
                spk = bytes.fromhex(vo["scriptPubKey"]["hex"])
                if spk[:1] == b"\x6a":
                    items, _ = parse_pushes(spk, 1)
                    data = b"".join(x for x in items if isinstance(x, bytes))
                    if data.startswith(b"CPB1"): found.append(("op_return", data[4:]))
            for kind, r in found:
                if len(r) != 96:
                    verdict = "REJECT malformed"
                else:
                    n, s, p = r[:32], r[32:64], r[64:]
                    if p != sha256(b"C-toy-v1" + n + s): verdict = "REJECT invalid-proof"
                    elif n in spent: verdict = "REJECT duplicate-nullifier"
                    else: spent.add(n); verdict = "ACCEPT"
                results.append({"height": h, "tx_index": ti, "txid": tx["txid"], "kind": kind, "verdict": verdict})
    return results

if __name__ == "__main__":
    assert_regtest()
    print(json.dumps(scan([int(x) for x in sys.argv[1:]]), indent=0))
