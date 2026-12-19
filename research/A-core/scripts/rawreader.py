"""Independent raw-block reader (no ord dependency).

Fetches raw blocks from Core (getblock <hash> 0), parses every tx with btclib,
extracts envelopes from tapscript leaves (ord-style 'ord' and generic 'PBM1')
and OP_RETURN outputs, and applies a TOY application check.

TOY record format used only in this wave (draft, NOT the frozen protocol format):
    "PBM" | version u8 (=0) | type u8 | body_len u16le | body
    type 0x01 toy-proof: body = statement(32) || proof(32)
    toy validity: proof == SHA256(b"toy" || statement)   <- stand-in, NOT a ZK verifier
    toy nullifier = statement; first occurrence in (height, tx_index, input, envelope) order wins.

usage: python3 -I rawreader.py <from_height> <to_height>
"""
import hashlib
import json
import os
import struct
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btclib import parse_tx, parse_script, hash256  # noqa
from transport import rpc, assert_regtest  # noqa


def split_block(raw):
    # header 80 bytes, then compact tx count, then txs back to back
    from btclib import read_compact
    n, i = read_compact(raw, 80)
    txs = []
    for _ in range(n):
        start = i
        p = parse_tx(raw[i:])
        # compute end offset: locktime end
        end = start + p["offsets"]["locktime"][1]
        txs.append((raw[start:end], p))
        i = end
    return txs


def txid_of(raw, p):
    if "marker_flag" not in p["offsets"]:
        return hash256(raw)[::-1].hex()
    # strip marker/flag and witness
    first_wit = p["vin"][0]["witness_range"][0] if p["vin"] and "witness_range" in p["vin"][0] else None
    legacy = raw[:4] + raw[6:first_wit] + raw[-4:]
    return hash256(legacy)[::-1].hex()


def envelopes_from_leaf(script):
    """Return list of (protocol, pushes) for every OP_FALSE OP_IF <proto> ... OP_ENDIF found."""
    ops = parse_script(script)
    out = []
    i = 0
    while i < len(ops):
        op, data, _ = ops[i]
        if op == 0 and i + 2 < len(ops) and ops[i + 1][0] == 0x63 and ops[i + 2][1] is not None and ops[i + 2][0] != 0:
            proto = ops[i + 2][1]
            j = i + 3
            pushes = []
            ok = False
            while j < len(ops):
                if ops[j][0] == 0x68:
                    ok = True
                    break
                if ops[j][1] is None:
                    break
                pushes.append(ops[j][1])
                j += 1
            if ok:
                out.append((proto, pushes))
                i = j + 1
                continue
        i += 1
    return out


def ord_body(pushes):
    # fields are (tag, value) pairs until an empty push (body tag); body = concat of the rest
    for k in range(0, len(pushes), 2):
        if pushes[k] == b"":
            return dict(fields=[(pushes[x], pushes[x + 1]) for x in range(0, k, 2)], body=b"".join(pushes[k + 1:]))
    return dict(fields=[(pushes[x], pushes[x + 1] if x + 1 < len(pushes) else None) for x in range(0, len(pushes), 2)], body=None)


def toy_check(rec, seen):
    if rec is None or len(rec) < 6 or rec[:3] != b"PBM":
        return "not-a-PBM-record"
    ver, typ = rec[3], rec[4]
    blen = struct.unpack_from("<H", rec, 5)[0] if len(rec) >= 7 else -1
    body = rec[7:]
    if ver != 0:
        return f"unknown-version-{ver}(ignored)"
    if blen != len(body):
        return "malformed-length"
    if typ != 1 or len(body) != 64:
        return "unknown-type"
    st, pf = body[:32], body[32:]
    if pf != hashlib.sha256(b"toy" + st).digest():
        return "REJECT invalid-proof"
    if st in seen:
        return "REJECT duplicate-nullifier"
    seen.add(st)
    return "ACCEPT"


def scan(h0, h1):
    assert_regtest()
    seen = set()
    out = []
    for h in range(h0, h1 + 1):
        bh = rpc("getblockhash", h)
        raw = bytes.fromhex(rpc("getblock", bh, 0))
        for ti, (traw, p) in enumerate(split_block(raw)):
            txid = txid_of(traw, p)
            env_counter = 0
            for ii, vin in enumerate(p["vin"]):
                w = vin.get("witness_raw", [])
                if len(w) >= 2 and w[-1][:1] == b"\x50":
                    w = w[:-1]
                if len(w) < 2:
                    continue
                cb = w[-1]
                if not cb or (cb[0] & 0xFE) != 0xC0 or (len(cb) - 33) % 32:
                    continue
                for proto, pushes in envelopes_from_leaf(w[-2]):
                    if proto == b"ord":
                        ob = ord_body(pushes)
                        rec = ob["body"]
                        ins_id = f"{txid}i{env_counter}"
                        env_counter += 1
                        ctype = dict((k, v) for k, v in ob["fields"] if v is not None).get(b"\x01")
                        out.append(dict(height=h, tx_index=ti, txid=txid, input=ii, kind="ord", inscription_id=ins_id,
                                        content_type=ctype.decode(errors="replace") if ctype else None,
                                        even_unknown_tags=[k.hex() for k, v in ob["fields"] if k and k[0] % 2 == 0 and k[0] not in (2,)],
                                        body_len=len(rec) if rec else 0, toy=toy_check(rec, seen)))
                    elif proto == b"PBM1":
                        rec = b"".join(pushes)
                        out.append(dict(height=h, tx_index=ti, txid=txid, input=ii, kind="generic-PBM1", inscription_id=None,
                                        body_len=len(rec), toy=toy_check(rec, seen)))
            for oi, o in enumerate(p["vout"]):
                spk = bytes.fromhex(o["spk"])
                if spk[:1] == b"\x6a":
                    data = b"".join(d for op, d, _ in parse_script(spk[1:]) if d is not None)
                    if data[:3] == b"PBM":
                        out.append(dict(height=h, tx_index=ti, txid=txid, output=oi, kind="op_return", body_len=len(data),
                                        toy=toy_check(data, seen)))
    return out


if __name__ == "__main__":
    for r in scan(int(sys.argv[1]), int(sys.argv[2])):
        print(json.dumps(r))
