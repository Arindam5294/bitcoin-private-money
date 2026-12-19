"""Whole-record cost of a PBIT v0.1 TRANSFER record carrying a halo2 proof, vs Groth16 BLS12-381.
Primary model (coordinator's instruction, E's regtest measurements in benchmarks/results/cost_model.csv,
read 2026-12-19): fixed cost per carrier transaction (commit + reveal without its record) 286.28 vB;
marginal 664-B Groth16 record in the same envelope 167.72 vB; reveal carrying 1 record 300 vB.
Larger record: marginal = 167.72 + (proof - 192)/4 vB (witness bytes weigh 1/4) [INF]; the extra
520-byte push headers add 3 B per chunk (A §5.1), reported separately.
Usage: python3 -I cost.py <halo2_verify_cpu_ms> <groth16_verify_cpu_ms> <proof_bytes>..."""
import math, sys

FIXED, MARG_G16, REVEAL1_G16, REC_G16, PROOF_G16 = 286.28, 167.72, 300, 664, 192
t_h = float(sys.argv[1]); t_g = float(sys.argv[2]); proofs = [int(x) for x in sys.argv[3:]]

def score(x):  # decision.md §5.3 [R1] cost anchor: log interpolation 154 vB (5) .. 10000 vB (0)
    return 5 * (1 - math.log(x / 154) / math.log(10000 / 154))

print("| sistema | prova B | record B | marginale vB/record | +push 520 B | singolo (commit+reveal) vB | reveal singolo vB | TRUC (<= 1.000 vB) con commit non confermato | batch K=32 vB/rec | batch K=128 vB/rec | punteggio costo §5.3 (singolo) |")
print("|---|---:|---:|---:|---:|---:|---:|---|---:|---:|---:|")
for name, proof in [("Groth16 BLS12-381", PROOF_G16)] + [(f"Halo2-IPA Pasta", p) for p in proofs] + [("Halo2 Orchard proxy (2 azioni)", 7264)]:
    rec = REC_G16 - PROOF_G16 + proof
    marg = MARG_G16 + (proof - PROOF_G16) / 4
    extra_push = 3 * (math.ceil(rec / 520) - math.ceil(REC_G16 / 520)) / 4
    single = FIXED + marg
    reveal = REVEAL1_G16 + (proof - PROOF_G16) / 4
    print(f"| {name} | {proof} | {rec} | {marg:.1f} | +{extra_push:.1f} | {single:.0f} | {reveal:.0f} | {'si' if reveal <= 1000 else 'no'} | {FIXED/32 + marg:.1f} | {FIXED/128 + marg:.1f} | {score(single):.2f} |")
print()
print("fee in sat, single / batch K=32, at 1 / 5 / 10 / 25 / 50 / 100 sat/vB:")
for name, proof in [("Groth16", PROOF_G16)] + [(f"Halo2 {p} B", p) for p in proofs]:
    marg = MARG_G16 + (proof - PROOF_G16) / 4
    s, b = FIXED + marg, FIXED / 32 + marg
    print(f"  {name}: " + " / ".join(f"{s*f:,.0f}" for f in (1, 5, 10, 25, 50, 100)) + "  |  " + " / ".join(f"{b*f:,.0f}" for f in (1, 5, 10, 25, 50, 100)))
print()
print("spam: verifier CPU per vB of an invalid record (vB = marginal vB of the record, E's model):")
print(f"  Groth16: {t_g:.3f} ms / {MARG_G16:.1f} vB = {t_g*1000/MARG_G16:.2f} us/vB")
for p in proofs:
    marg = MARG_G16 + (p - PROOF_G16) / 4
    print(f"  Halo2 {p} B: verify CPU {sys.argv[1]} ms (see per-layout values below) -> threshold 10 us/vB allows {10*marg/1000:.2f} ms")
