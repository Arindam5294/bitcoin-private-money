#!/usr/bin/env python3
"""Cost of `getblock` at verbosity 0/1/2/3 on given heights (JSON-RPC, Python client).
Verbosity 3 carries the prevouts that the V-1 fee floor needs; verbosity 0 is the raw block.

Usage: python3 -I benchmarks/bench_fetch.py <datadir> <rpcport> <height> [<height> ...]
Writes benchmarks/results/fetch_verbosity.json.
"""
import json
import os
import statistics
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scan_blocks as S  # noqa: E402


def main():
    S.configure(sys.argv[1], sys.argv[2])
    out = {"load1_start": round(os.getloadavg()[0], 2)}
    for h in map(int, sys.argv[3:]):
        bh = S.rpc("getblockhash", h)
        for v in (0, 1, 2, 3):
            ts = []
            for _ in range(7):
                t0 = time.perf_counter()
                r = S.rpc("getblock", bh, v)
                ts.append((time.perf_counter() - t0) * 1e3)
            out[f"h{h}_verbosity{v}_ms_median"] = round(statistics.median(ts), 1)
            out[f"h{h}_verbosity{v}_response_bytes"] = len(r) // 2 if v == 0 else len(json.dumps(r))
    out["load1_end"] = round(os.getloadavg()[0], 2)
    out["note"] = "JSON-RPC over localhost, Python client, 7 samples per point"
    with open(os.path.join(S.RES, "fetch_verbosity.json"), "w") as f:
        json.dump(out, f, indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
