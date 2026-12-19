#!/bin/sh
# Short alternating pairs, single thread: Groth16 (D's files, n=60) then halo2 1-lane (n=20)
# then halo2 2-lane (n=20). Pairs close in time see similar load; report per-pair medians.
# Usage: sh paired2.sh <tag> <pairs>
D=research/D2-halo2
H=$D/r-transfer-halo2/target/release/r-transfer-halo2
G=$D/groth16-baseline/target/release/d2-groth16-baseline
GD=research/D-crypto/bench/ark-bls12-381/out
L=$D/logs/12-pairs-$1.log
N=${2:-15}
export RAYON_NUM_THREADS=1
{
i=1
while [ $i -le $N ]; do
  echo "=== pair $i $(date -u +%T) $(top -l 2 -n 0 -s 1 | grep 'CPU usage' | tail -1)"
  $G $GD 60 | grep -E "valid \\(prepared|invalid"
  $H bench-verify 20 | grep -E "^verify (valid|invalid \\(cm)"
  $H bench-verify2 20
  $G $GD 60 | grep -E "valid \\(prepared|invalid"
  i=$((i+1))
done
} > $L 2>&1
echo "written $L"
