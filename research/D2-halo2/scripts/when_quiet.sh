#!/bin/sh
# Waits (max ~45 min) until instantaneous CPU idle (top) is >= $1 % on two consecutive checks,
# then runs the paired verification benchmark and the full bench suite with tag $2.
T=${1:-75}; TAG=${2:-quiet}
D=research/D2-halo2
n=0; ok=0
while [ $n -lt 150 ]; do
  idle=$(top -l 2 -n 0 -s 1 | grep 'CPU usage' | tail -1 | sed 's/.* \([0-9.]*\)% idle.*/\1/')
  if awk "BEGIN{exit !($idle >= $T)}"; then ok=$((ok+1)); else ok=0; fi
  if [ $ok -ge 2 ]; then
    echo "quiet window at $(date -u +%T) idle=$idle"
    sh $D/scripts/paired.sh $TAG 3
    sh $D/scripts/bench.sh $TAG
    echo "done $(date -u +%T)"; exit 0
  fi
  n=$((n+1)); sleep 15
done
echo "no quiet window (idle >= $T) in ~45 min; last idle=$idle"
