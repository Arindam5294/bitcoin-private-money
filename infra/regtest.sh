#!/usr/bin/env bash
# Isolated Bitcoin Core regtest harness (coordinator-owned common interface).
# Usage: infra/regtest.sh <start|stop|cli|status> <name> [rpcport] [p2pport] [-- extra bitcoind args]
# Refuses to continue unless getblockchaininfo reports chain == "regtest".
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CMD="${1:?start|stop|cli|status}"; NAME="${2:?node name}"; shift 2
RPCPORT="${RPCPORT:-18600}"; P2PPORT="${P2PPORT:-18610}"
DATADIR="${DATADIR:-$ROOT/.regtest/$NAME}"
CLI=(bitcoin-cli -regtest -datadir="$DATADIR" -rpcport="$RPCPORT")

assert_regtest() {
  local chain
  chain="$("${CLI[@]}" getblockchaininfo | jq -r .chain)"
  if [[ "$chain" != "regtest" ]]; then
    echo "FATAL: node reports chain=$chain, expected regtest. Stopping." >&2
    "${CLI[@]}" stop >/dev/null 2>&1 || true
    exit 1
  fi
}

case "$CMD" in
  start)
    mkdir -p "$DATADIR"
    bitcoind -regtest -datadir="$DATADIR" -rpcport="$RPCPORT" -port="$P2PPORT" \
      -listen=0 -connect=0 -dnsseed=0 -fixedseeds=0 -fallbackfee=0.0001 \
      -txindex=1 -server=1 -daemon "$@" >/dev/null
    for _ in $(seq 1 60); do "${CLI[@]}" getblockchaininfo >/dev/null 2>&1 && break; sleep 0.5; done
    assert_regtest
    echo "regtest node '$NAME' up: datadir=$DATADIR rpc=$RPCPORT p2p=$P2PPORT"
    ;;
  stop)   "${CLI[@]}" stop ;;
  status) assert_regtest; "${CLI[@]}" getblockchaininfo | jq '{chain,blocks,bestblockhash}' ;;
  cli)    assert_regtest; "${CLI[@]}" "$@" ;;
  *) echo "unknown command $CMD" >&2; exit 2 ;;
esac
