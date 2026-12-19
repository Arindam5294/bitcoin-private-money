#!/usr/bin/env python3
"""Reader-side benchmark: fetch blocks over JSON-RPC (getblock verbosity 3) and extract PBIT records
with a strict envelope reader (rules proposed in research/E-custody/REVIEW-of-spec.md rows 2, 3, 5).

It counts the records found (must equal the records published by bench_transport.py) and times
block retrieval and parsing per block. Python reference reader: the Rust reader of A/B will be faster.

Usage: python3 -I benchmarks/scan_blocks.py <datadir> <rpcport> <from_height>
Writes benchmarks/results/scan_blocks.csv and scan_summary.json.
"""
import base64
import json
import os
import statistics
import sys
import time
import urllib.request

RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
CONF = {}


def configure(datadir, rpcport):
    CONF["port"] = rpcport
    CONF["cookie"] = open(os.path.join(datadir, "regtest", ".cookie")).read().strip()


def rpc(method, *params):
    COOKIE = CONF["cookie"]
    req = urllib.request.Request(f"http://127.0.0.1:{CONF['port']}/",
                                 data=json.dumps({"jsonrpc": "1.0", "id": 0, "method": method, "params": list(params)}).encode(),
                                 headers={"Authorization": "Basic " + base64.b64encode(COOKIE.encode()).decode(),
                                          "Content-Type": "application/json"})
    r = json.loads(urllib.request.urlopen(req, timeout=60).read())
    if r.get("error"):
        raise RuntimeError(r["error"])
    return r["result"]


def read_pushes(s, i):
    """Pushes until OP_ENDIF; None if any non-push, non-minimal push or OP_0/OP_n is found."""
    out = []
    while i < len(s):
        op = s[i]
        if op == 0x68:
            return out, i + 1
        if 1 <= op <= 75:
            n, h = op, 1
        elif op == 0x4c:
            n, h = s[i + 1], 2
            if n <= 75:
                return None, i
        elif op == 0x4d:
            n, h = int.from_bytes(s[i + 1:i + 3], "little"), 3
            if n <= 255 or n > 520:
                return None, i
        else:
            return None, i
        if i + h + n > len(s):
            return None, i
        out.append(s[i + h:i + h + n])
        i += h + n
    return None, i


def varint(b, p):
    x = b[p]
    if x < 0xfd:
        return x, p + 1
    if x == 0xfd:
        v, q = int.from_bytes(b[p + 1:p + 3], "little"), p + 3
        return (v, q) if v >= 0xfd else (None, q)
    if x == 0xfe:
        v, q = int.from_bytes(b[p + 1:p + 5], "little"), p + 5
        return (v, q) if v > 0xffff else (None, q)
    v, q = int.from_bytes(b[p + 1:p + 9], "little"), p + 9
    return (v, q) if v > 0xffffffff else (None, q)


def records_of_input(vin):
    pv = vin.get("prevout", {})
    if pv.get("scriptPubKey", {}).get("type") != "witness_v1_taproot":
        return []
    w = [bytes.fromhex(x) for x in vin.get("txinwitness", [])]
    if len(w) < 2 or (w[-1][:1] == b"\x50"):
        return []
    ctrl, s = w[-1], w[-2]
    if len(ctrl) < 33 or (len(ctrl) - 33) % 32 or (ctrl[0] & 0xfe) != 0xc0:
        return []
    if len(s) < 36 or s[0] != 0x20 or s[33] != 0xac or s[34:36] != b"\x00\x63":
        return []
    pushes, end = read_pushes(s, 36)
    if pushes is None or end != len(s) or len(pushes) < 3 or pushes[0] != b"PBIT" or pushes[1] != b"\x00":
        return []
    pl = b"".join(pushes[2:])
    n, p = varint(pl, 0)
    if not n:
        return []
    recs = []
    for _ in range(n):
        if p >= len(pl):
            return []
        ln, p = varint(pl, p)
        if ln is None or p + ln > len(pl):
            return []
        recs.append(pl[p:p + ln])
        p += ln
    return recs if p == len(pl) else []


def main():
    configure(sys.argv[1], sys.argv[2])
    FROM = int(sys.argv[3])
    tip = rpc("getblockcount")
    rows, total_recs = [], 0
    t_all = time.perf_counter()
    for h in range(FROM, tip + 1):
        t0 = time.perf_counter()
        blk = rpc("getblock", rpc("getblockhash", h), 3)
        t1 = time.perf_counter()
        nrec = 0
        for tx in blk["tx"]:
            for vin in tx["vin"]:
                nrec += len(records_of_input(vin))
        t2 = time.perf_counter()
        total_recs += nrec
        rows.append({"height": h, "n_tx": len(blk["tx"]), "weight": blk["weight"], "records": nrec,
                     "fetch_ms": round((t1 - t0) * 1e3, 3), "parse_ms": round((t2 - t1) * 1e3, 3)})
    elapsed = time.perf_counter() - t_all
    os.makedirs(RES, exist_ok=True)
    with open(os.path.join(RES, "scan_blocks.csv"), "w") as f:
        f.write(",".join(rows[0].keys()) + "\n")
        for r in rows:
            f.write(",".join(str(v) for v in r.values()) + "\n")
    with_recs = [r for r in rows if r["records"]]
    pct = lambda xs, q: sorted(xs)[min(len(xs) - 1, int(round(q * (len(xs) - 1))))]
    summ = {"load1_at_end": round(os.getloadavg()[0], 2), "blocks": len(rows), "records_found": total_recs, "elapsed_s": round(elapsed, 3),
            "fetch_ms_median": statistics.median(r["fetch_ms"] for r in rows),
            "fetch_ms_p95": pct([r["fetch_ms"] for r in rows], 0.95),
            "parse_ms_median_blocks_with_records": statistics.median(r["parse_ms"] for r in with_recs) if with_recs else None,
            "parse_us_per_record": round(sum(r["parse_ms"] for r in with_recs) * 1e3 / max(1, total_recs), 2),
            "reader": "Python strict reader (benchmarks/scan_blocks.py), JSON-RPC getblock verbosity 3"}
    with open(os.path.join(RES, "scan_summary.json"), "w") as f:
        json.dump(summ, f, indent=1)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    main()
