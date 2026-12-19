#!/bin/sh
# D2 benchmarks. Usage: sh bench.sh <tag>. Writes logs/10-bench-<tag>.log
# The machine is shared with other agents: load average and top CPU consumers are logged
# before and after every measurement.
set -e
D=research/D2-halo2
B=$D/r-transfer-halo2/target/release/r-transfer-halo2
L=$D/logs/10-bench-$1.log
load() { echo "## $(date -u +%FT%TZ) $(uptime | sed 's/.*load/load/') | $(top -l 2 -n 0 -s 1 | grep 'CPU usage' | tail -1)"; ps -Ao pcpu,comm -r | sed -n 2,4p | awk '{printf "##   %s %s\n", $1, $2}'; }
{
load; echo "### prove, 10 threads"; RAYON_NUM_THREADS=10 $B bench-prove 10
load; echo "### prove, 1 thread";   RAYON_NUM_THREADS=1  $B bench-prove 5
load; echo "### verify, 10 threads"; RAYON_NUM_THREADS=10 $B bench-verify 200
load; echo "### verify, 1 thread";  RAYON_NUM_THREADS=1  $B bench-verify 200
load; echo "### peak RSS: keygen + 1 proof, 10 threads"; RAYON_NUM_THREADS=10 /usr/bin/time -l $B ram-prove 2>&1 | grep -E "ram-prove|maximum resident|real"
load; echo "### peak RSS: keygen + 1 proof, 1 thread"; RAYON_NUM_THREADS=1 /usr/bin/time -l $B ram-prove 2>&1 | grep -E "ram-prove|maximum resident|real"
load; echo "### peak RSS: verifier from scratch (Params::new + keygen_vk + verify), 1 thread"; RAYON_NUM_THREADS=1 /usr/bin/time -l $B ram-verify 2>&1 | grep -E "ram-verify|maximum resident|real"
load
} > $L 2>&1
echo "written $L"
