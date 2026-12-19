#!/usr/bin/env python3
"""Re-runs agent D's prebuilt crypto benchmarks (research/D-crypto/bench) and aggregates samples.

Proxy: D's circuit is R_transfer v0 (2 inputs, 2 outputs, 9 public inputs), not v0.1 (2x3, 10 public
inputs, C13, C14) of spec DRAFT 0.2. Replace with pbit-circuit when D delivers it.
The binaries write into ./out of the current directory, so they run inside a scratch work dir.

The machine is shared with other agents: the 1-minute load average is recorded before every process,
and the script first waits (up to WAIT_MIN minutes) for load1 < MAX_LOAD. Runs above it are marked.

Usage: python3 -I benchmarks/bench_crypto.py <workdir> [runs=10] [max_load=3] [wait_min=30]
Writes benchmarks/results/crypto_samples.csv and crypto_summary.csv.
"""
import csv
import json
import os
import re
import statistics
import subprocess
import sys
import time

D = "research/D-crypto/bench"
ARK = f"{D}/ark-bls12-381/target/release/d-ark-bench"
BATCH = f"{D}/ark-bls12-381/target/release/examples/batch"
SCAN = f"{D}/scan/target/release/d-scan-bench"
RES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results")
WORK = sys.argv[1]
RUNS = int(sys.argv[2]) if len(sys.argv) > 2 else 10
MAX_LOAD = float(sys.argv[3]) if len(sys.argv) > 3 else 3.0
WAIT_MIN = float(sys.argv[4]) if len(sys.argv) > 4 else 30.0
LOADS = []


def run(cmd, threads=None):
    env = dict(os.environ)
    if threads:
        env["RAYON_NUM_THREADS"] = str(threads)
    LOADS.append(os.getloadavg()[0])
    r = subprocess.run(["/usr/bin/time", "-l"] + cmd, cwd=WORK, env=env, capture_output=True, text=True)
    if r.returncode:
        raise RuntimeError(f"{cmd}: {r.stderr[-500:]}")
    rss = int(re.search(r"(\d+)\s+maximum resident set size", r.stderr).group(1))
    j = r.stdout[r.stdout.index("{"):]
    return json.loads(j), rss


def pct(xs, p):
    xs = sorted(xs)
    k = (len(xs) - 1) * p
    lo, hi = int(k), min(int(k) + 1, len(xs) - 1)
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def wait_quiet():
    t0 = time.time()
    while os.getloadavg()[0] >= MAX_LOAD and time.time() - t0 < WAIT_MIN * 60:
        time.sleep(15)
    return round(time.time() - t0)


def main():
    waited = wait_quiet()
    os.makedirs(WORK, exist_ok=True)
    os.makedirs(RES, exist_ok=True)
    samples = []   # (metric, threads, value, unit, run)
    info, rss = run([ARK, "all"])          # setup + prove + verify, writes out/pk.bin etc.
    samples += [("setup_single_party_ms", "default", info["setup_ms"], "ms", 0),
                ("constraints_R1CS", "-", info["num_constraints"], "count", 0),
                ("pk_bytes_compressed", "-", info["pk_bytes_compressed"], "B", 0),
                ("vk_bytes_compressed", "-", info["vk_bytes_compressed"], "B", 0),
                ("proof_bytes", "-", info["proof_bytes_compressed"], "B", 0),
                ("rss_all_mode", "default", rss, "B", 0)]
    for threads in (10, 1):
        for i in range(RUNS):
            info, rss = run([ARK, "prove"], threads)
            for v in info["prove_ms_all"]:
                samples.append(("prove_ms", threads, v, "ms", i))
            samples.append(("pk_load_ms", threads, info["pk_load_ms"], "ms", i))
            samples.append(("rss_prove_process", threads, rss, "B", i))
    for i in range(RUNS):
        info, rss = run([ARK, "verify"], 1)
        samples.append(("verify_ms_median_of_60", 1, info["verify_ms_median"], "ms", i))
        samples.append(("rss_verify_process", 1, rss, "B", i))
    for threads in (1, 10):
        info, rss = run([BATCH], threads)
        for k, v in info.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                samples.append((f"batch_{k}", threads, v, "ms", 0))
    info, rss = run([SCAN])
    for k in ("secp256k1_ecdh_us", "chacha20poly1305_decrypt_89B_us", "sha256_kdf_us", "jubjub_varbase_mul_us"):
        samples.append((f"scan_{k}", 1, info[k], "us", 0))

    with open(os.path.join(RES, "crypto_samples.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "threads", "value", "unit", "run"])
        w.writerows(samples)
    groups = {}
    for m, t, v, u, _ in samples:
        groups.setdefault((m, t, u), []).append(v)
    with open(os.path.join(RES, "crypto_summary.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["metric", "threads", "unit", "n", "median", "p95", "min", "max", "relation"])
        for (m, t, u), vs in sorted(groups.items(), key=lambda x: (x[0][0], str(x[0][1]))):
            w.writerow([m, t, u, len(vs), round(statistics.median(vs), 4), round(pct(vs, 0.95), 4) if len(vs) >= 5 else "",
                        min(vs), max(vs), "n/a (scan primitive)" if m.startswith("scan_") else "R_transfer v0 (D proxy, 2x2)"])
    with open(os.path.join(RES, "crypto_meta.json"), "w") as f:
        json.dump({"utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "runs": RUNS,
                   "binaries": [ARK, BATCH, SCAN], "note": "prebuilt by D; proxy relation v0",
                   "cores": os.cpu_count(), "max_load_threshold": MAX_LOAD, "waited_s": waited,
                   "load1_min": min(LOADS), "load1_max": max(LOADS),
                   "contaminated": max(LOADS) >= MAX_LOAD}, f, indent=1)
    print(open(os.path.join(RES, "crypto_summary.csv")).read())


if __name__ == "__main__":
    main()
