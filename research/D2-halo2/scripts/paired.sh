#!/bin/sh
# Paired verification benchmark, halo2 (this crate) vs Groth16 BLS12-381 (D's vk/proof, read-only),
# alternated in R rounds so both see the same machine load. Usage: sh paired.sh <tag> <rounds>
D=research/D2-halo2
H=$D/r-transfer-halo2/target/release/r-transfer-halo2
G=$D/groth16-baseline/target/release/d2-groth16-baseline
GD=research/D-crypto/bench/ark-bls12-381/out
L=$D/logs/11-paired-$1.log
R=${2:-3}
load() { echo "## $(date -u +%FT%TZ) $(uptime | sed 's/.*load/load/') | $(top -l 2 -n 0 -s 1 | grep 'CPU usage' | tail -1)"; ps -Ao pcpu,comm -r | sed -n 2,3p | awk '{printf "##   %s %s\n", $1, $2}'; }
{
i=1
while [ $i -le $R ]; do
  echo "=== round $i"
  load; RAYON_NUM_THREADS=1 $G $GD 300
  load; RAYON_NUM_THREADS=1 $H bench-verify 100 | grep -E "^verify (valid|invalid)"
  load; RAYON_NUM_THREADS=10 $H bench-verify 100 | grep -E "^verify (valid|invalid)|batch"
  load; RAYON_NUM_THREADS=1 $H lanes2 60 | grep -E "2-lane|proof 4224" | head -4
  i=$((i+1))
done
load
} > $L 2>&1
echo "written $L"
