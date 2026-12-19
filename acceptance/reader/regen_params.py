"""Regenerate the Poseidon parameters independently and run the MDS security tests (spec §2.1 obligation).

Usage (from .):
  python3 -I -m acceptance.reader.regen_params [--compare params/poseidon-bls12-381-v0.json]

Writes:
  acceptance/params/poseidon-bls12-381-v0.F.json   same schema as D's export_params_json()
  acceptance/results/poseidon-regen-report.json     checks: MDS tests, reference round numbers, comparison
"""
import argparse
import hashlib
import json
import os
import sys
import time

from .field import R
from . import grain

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
R_F = 8
R_P = {2: 56, 3: 57, 4: 56, 5: 60, 6: 60}


def params_for_width(t):
    lfsr = grain.GrainLFSR(field=1, sbox=0, n=255, t=t, r_f=R_F, r_p=R_P[t])
    flat = grain.round_constants(lfsr, 255, t, R_F, R_P[t])
    ark = [flat[i * t:(i + 1) * t] for i in range(R_F + R_P[t])]
    mds, xs, ys, checks = grain.mds_first_candidate(lfsr, 255, t)
    return ark, mds, xs, ys, checks


def constants_bytes(widths):
    """Byte-level canonical encoding: for each width: ark row-major then mds row-major, 32-byte LE each."""
    b = bytearray()
    for w in widths:
        for row in w["ark"]:
            for x in row:
                b += int(x).to_bytes(32, "little")
        for row in w["mds"]:
            for x in row:
                b += int(x).to_bytes(32, "little")
    return bytes(b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--compare", help="params JSON produced by D (pbit-core export_params_json)")
    ap.add_argument("--skip-reference-mds", action="store_true", help="do not run the redraw procedure")
    a = ap.parse_args()
    t0 = time.time()
    report = {"generated_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
              "reference_script_sha256": hashlib.sha256(open(os.path.join(HERE, "params", "generate_params_poseidon.reference.sage"), "rb").read()).hexdigest(),
              "widths": {}}
    widths = []
    for t in sorted(R_P):
        ark, mds, xs, ys, checks = params_for_width(t)
        a1 = grain.algorithm_1(mds, t)
        a2 = grain.algorithm_2(mds, t)
        a3 = grain.algorithm_3(mds, t)
        irr = grain.minimal_poly_irreducible_up_to(mds, t, 2 * t)
        rf_ref, rp_ref = grain.round_numbers(t)
        entry = {"first_candidate_checks": checks,
                 "algorithm_1": list(a1), "algorithm_2": list(a2), "algorithm_3": list(a3),
                 "first_candidate_passes_reference_tests": bool(a1[0] and a2[0] and a3[0] and checks["distinct"] and checks["no_zero_sum"]),
                 "charpoly_of_M^i_irreducible_i_1_to_2t": irr,
                 "reference_round_numbers_M128_with_margin": {"R_F": rf_ref, "R_P": rp_ref},
                 "spec_round_numbers": {"R_F": R_F, "R_P": R_P[t]},
                 "spec_vs_reference_rounds": "equal" if (rf_ref, rp_ref) == (R_F, R_P[t]) else "DIFFERENT"}
        if not a.skip_reference_mds and not entry["first_candidate_passes_reference_tests"]:
            lfsr = grain.GrainLFSR(1, 0, 255, t, R_F, R_P[t])
            grain.round_constants(lfsr, 255, t, R_F, R_P[t])
            m_ref, tries, res = grain.mds_reference(lfsr, 255, t)
            entry["reference_mds_candidates_drawn"] = tries
            entry["reference_mds_equals_first_candidate"] = (m_ref == mds)
        report["widths"][str(t)] = entry
        widths.append({"width": t, "rate": t - 1, "capacity": 1, "full_rounds": R_F, "partial_rounds": R_P[t], "alpha": 5,
                       "ark": [[str(x) for x in row] for row in ark], "mds": [[str(x) for x in row] for row in mds]})
        print("t=%d done (%.1fs): alg1=%s alg2=%s alg3=%s ref_rounds=(%d,%d)" % (t, time.time() - t0, a1, a2, a3, rf_ref, rp_ref), file=sys.stderr)
    out = {"name": "pbit-poseidon-bls12-381-v0", "field_modulus": str(R), "field_bits": 255,
           "generator": "F acceptance/reader/grain.py: Grain LFSR of generate_params_poseidon.sage (field=1, sbox=0, n=255, t, R_F=8, R_P(t)); constants by rejection sampling; MDS = first Cauchy candidate (skip_matrices=0)",
           "mds_security_tests_applied": True,
           "permutation": "state = (tag, x_1..x_n); R_F/2 full rounds, R_P partial rounds (S-box on state[0]), R_F/2 full rounds; each round: add ark[round], S-box x^alpha, multiply by mds (new_i = sum_j mds[i][j]*state[j]); output state[1]",
           "tags": {"AK": 1, "NK": 2, "OWN": 3, "CM": 4, "NF": 5, "RHO": 6, "MT": 7, "ASSET": 8},
           "widths": widths}
    path = os.path.join(HERE, "params", "poseidon-bls12-381-v0.F.json")
    with open(path, "w") as f:
        json.dump(out, f, indent=2, sort_keys=True)
    cb = constants_bytes(widths)
    report["F_constants_sha256_le32"] = hashlib.sha256(cb).hexdigest()
    report["F_constants_bytes"] = len(cb)
    if a.compare:
        try:
            other = json.load(open(a.compare))
            ow = {int(w["width"]): w for w in other["widths"]}
            cmp = {}
            for w in widths:
                o = ow.get(w["width"])
                cmp[str(w["width"])] = None if o is None else {
                    "ark_equal": [[int(x) for x in r] for r in o["ark"]] == [[int(x) for x in r] for r in w["ark"]],
                    "mds_equal": [[int(x) for x in r] for r in o["mds"]] == [[int(x) for x in r] for r in w["mds"]],
                    "rounds_equal": (int(o["full_rounds"]), int(o["partial_rounds"])) == (w["full_rounds"], w["partial_rounds"])}
            report["comparison_with"] = {"path": a.compare, "sha256_file": hashlib.sha256(open(a.compare, "rb").read()).hexdigest(),
                                         "D_constants_sha256_le32": hashlib.sha256(constants_bytes([ow[t] for t in sorted(ow)])).hexdigest(),
                                         "per_width": cmp}
        except FileNotFoundError:
            report["comparison_with"] = {"path": a.compare, "status": "file not found"}
    rp = os.path.join(HERE, "results", "poseidon-regen-report.json")
    with open(rp, "w") as f:
        json.dump(report, f, indent=2, sort_keys=True)
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
