"""Minimal 'project indexer' view vs ord view for the same regtest transactions (agent B).
Reads logs/runes-exp/state.json; for each tx extracts what a PrivateBIT-style app indexer would read:
  - OP_RETURN outputs without OP_13 starting with b'PBIT'
  - odd tag 33 values inside the runestone (LEB128)
  - inscriptions with metaprotocol 'privatebit-test'
and prints them next to ord's balances."""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import btx

def leb(buf):
    out, n, sh = [], 0, 0
    for b in buf:
        n |= (b & 0x7F) << sh; sh += 7
        if not b & 0x80:
            out.append(n); n, sh = 0, 0
    return out

def pushes(script, start):
    i, data = start, b""
    while i < len(script):
        op = script[i]
        if 1 <= op <= 75: data += script[i+1:i+1+op]; i += 1 + op
        elif op == 0x4c: n = script[i+1]; data += script[i+2:i+2+n]; i += 2 + n
        elif op == 0x4d: n = int.from_bytes(script[i+1:i+3], "little"); data += script[i+3:i+3+n]; i += 3 + n
        else: return data, False
    return data, True

st = json.load(open(f"{btx.B}/logs/runes-exp/state.json"))
rows = []
for r in st["results"]:
    if "sent" not in r: continue
    tx = btx.bcli("getrawtransaction", r["txid"], 1)
    app = []
    for o in tx["vout"]:
        s = bytes.fromhex(o["scriptPubKey"]["hex"])
        if s[:1] == b"\x6a" and s[1:2] != b"\x5d":
            d, _ = pushes(s, 1)
            if d.startswith(b"PBIT"): app.append(f"vout{o['n']}:PBIT-note({len(d)-4}B)")
        if s[:2] == b"\x6a\x5d":
            d, ok = pushes(s, 2)
            ints = leb(d)
            tags = [ints[i+1] for i in range(0, len(ints)-1, 2) if ints[i] == 33 and 0 not in ints[:i]]
            if tags: app.append(f"vout{o['n']}:tag33x{len(tags)}")
    for ins in r.get("ord_decode", {}).get("inscriptions", []):
        if ins.get("payload", {}).get("metaprotocol") == "privatebit-test":
            app.append(f"inscription(input{ins['input']},metaprotocol=privatebit-test)")
    ordv = " ".join(f"v{o['vout']}:{o['owner']}={o.get('runes_units','-')}" for o in r["final_outputs"] if o["owner"] != "OP_RETURN")
    rows.append((r["label"], ordv, ", ".join(app) or "-"))
for l, o, a in rows:
    print(f"| {l} | {o} | {a} |")
