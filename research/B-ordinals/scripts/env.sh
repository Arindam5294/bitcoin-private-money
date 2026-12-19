# Agent B regtest environment (regtest only, ports 18502/18512/18522)
export B=research/B-ordinals
bcli() { bitcoin-cli -regtest -datadir=$B/regtest -rpcport=18502 "$@"; }
ordc() { ord --chain regtest --bitcoin-rpc-url http://127.0.0.1:18502 --cookie-file $B/regtest/regtest/.cookie --data-dir $B/ord-data --index-runes --index-addresses "$@"; }
ordw() { ordc wallet --server-url http://127.0.0.1:18522 "$@"; }
