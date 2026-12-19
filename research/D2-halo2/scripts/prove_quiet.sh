#!/bin/sh
# Waits for CPU idle >= 75% (two checks 15 s apart, max ~30 min), then times keygen and proving
# for both layouts. Log: logs/13-prove-quiet.log
D=research/D2-halo2
H=$D/r-transfer-halo2/target/release/r-transfer-halo2
L=$D/logs/13-prove-quiet.log
idle() { top -l 2 -n 0 -s 1 | grep 'CPU usage' | tail -1; }
n=0; ok=0
while [ $n -lt 100 ]; do
  i=$(idle | sed 's/.* \([0-9.]*\)% idle.*/\1/')
  if awk "BEGIN{exit !($i >= 75)}"; then ok=$((ok+1)); else ok=0; fi
  [ $ok -ge 2 ] && break
  n=$((n+1)); sleep 15
done
{
echo "## start $(date -u +%T) $(idle)"
echo "### 1-lane k=12, 10 threads"; RAYON_NUM_THREADS=10 $H bench-prove 10
echo "## $(date -u +%T) $(idle)"
echo "### 1-lane k=12, 1 thread"; RAYON_NUM_THREADS=1 $H bench-prove 3
echo "## $(date -u +%T) $(idle)"
echo "### 2-lane k=11, 10 threads"; RAYON_NUM_THREADS=10 $H lanes2 50 | grep -E "keygen|prove|2-lane|proof size"
echo "## $(date -u +%T) $(idle)"
echo "### 2-lane k=11, 1 thread"; RAYON_NUM_THREADS=1 $H lanes2 20 | grep -E "keygen|prove|2-lane"
echo "## $(date -u +%T) $(idle)"
echo "### peak RSS 2-lane k=11 (lanes2 mode: MockProver suite + keygen + 8 proofs), 10 threads"; RAYON_NUM_THREADS=10 /usr/bin/time -l $H lanes2 5 2>&1 | grep -E "maximum resident|real"
echo "## end $(date -u +%T) $(idle)"
} > $L 2>&1
echo "written $L"
