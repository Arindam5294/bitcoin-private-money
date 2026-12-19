#!/bin/bash
# C1/C2/C3 regtest check (C). Node: research/C-gloam/w2/regtest, rpc 18503. Issuer key never printed.
set -u
sleep 1.2  # a block mined in the same second as an invalidated one can hash the same
W2=research/C-gloam/w2
PBIT=<scratchpad>/target-c/release/pbit
S=<scratchpad>/e2e
B="$W2/bcli"
MINER=$(cat "$W2/miner_addr")
H="--home $W2/home-issuer"
say() { echo; echo "### $*"; }
run() { echo "\$ $*" | sed "s#$PBIT#pbit#; s#$W2#w2#g"; "$@" 2>&1 | sed "s#$W2#w2#g"; }
mint() { echo "\$ pbit mint $1 --home w2/home-issuer --issuer-key <test key, not logged>"; "$PBIT" mint "$1" $H --issuer-key "$(cat $W2/deploy/issuer.key)" 2>&1 | grep -v -i 'issuer key'; }
mempool() { echo "mempool: $($B getrawmempool | tr -d ' \n')"; }
gen() { $B generatetoaddress "$1" "$MINER" >/dev/null; echo "(mined $1 block(s), tip $($B getblockcount))"; }

say "chain check"; $B getblockchaininfo | grep '"chain"'
say "C1: manifest pin"
python3 -I - "$W2/deploy/issuer.json" "$S" <<'PY'
import json,sys
d=json.load(open(sys.argv[1])); base=sys.argv[1].rsplit('/',1)[0]
for k in ('manifest_path','vk_path','pk_path'):
    if not d[k].startswith('/'): d[k]=base+'/'+d[k]
m=open(d['manifest_path']).read().replace('"supply_cap":21000000','"supply_cap":42000000'); assert '42000000' in m
open(sys.argv[2]+'/forged-manifest.json','w').write(m)
d['manifest_path']=sys.argv[2]+'/forged-manifest.json'
json.dump(d,open(sys.argv[2]+'/forged-deployment.json','w'))
PY
rm -rf "$S/home-pin"
echo "\$ pbit init --home <scratch> --deployment <issuer.json with supply_cap 42000000 in the manifest copy>"
"$PBIT" init --home "$S/home-pin" --deployment "$S/forged-deployment.json" 2>&1 | grep -v -E '^ *[0-9]+\. '
ls "$S/home-pin" 2>/dev/null || echo "(no wallet created)"

say "sync of the existing issuer wallet (pinned manifest)"
run "$PBIT" sync $H | tail -3

say "C3: self-published mint, then a one-block reorg before it is mined"
mint 3
mempool
TIP=$($B getblockcount); $B invalidateblock "$($B getblockhash $TIP)"; echo "(invalidated block $TIP)"; sleep 1.2
mempool
gen 1
mempool
run "$PBIT" sync $H | grep -v -E '^Balance|^ +[0-9]+ |Anonymity|records in'
mempool
say "cancel of a revealed payment is refused"
ID=$(python3 -I -c "import json;print(max(o['id'] for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox']))")
run "$PBIT" cancel "$ID" $H | tail -1
gen 1
run "$PBIT" history $H | grep "#$ID"
gen 5
run "$PBIT" sync $H | grep -E "#$ID|Synced"

say "C3: commit dropped by a reorg, then pbit cancel (commit sent alone, then swept by key path)"
mint 2
ID2=$(python3 -I -c "import json;print(max(o['id'] for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox']))")
TIP=$($B getblockcount); $B invalidateblock "$($B getblockhash $TIP)"; echo "(invalidated block $TIP)"; sleep 1.2
gen 1
mempool
run "$PBIT" cancel "$ID2" $H | grep -v -E '^Balance|^ +[0-9]+ |Anonymity|records in'
mempool
python3 -I -c "
import json;o=[o for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox'] if o['id']==$ID2][0];p=o['publication']
print('wallet.json keeps: commit', p['commit']['txid'][:16], len(p['commit']['hex'])//2, 'B; reveal', p['reveal']['txid'][:16], len(p['reveal']['hex'])//2, 'B; cancel', p['cancel']['txid'][:16], len(p['cancel']['hex'])//2, 'B')"
CANCEL=$(python3 -I -c "import json;o=[o for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox'] if o['id']==$ID2][0];print(o['publication']['cancel']['txid'])")
echo "cancel witness items: $($B getrawtransaction $CANCEL 1 | python3 -I -c 'import json,sys;t=json.load(sys.stdin);print([len(w)//2 for w in t["vin"][0]["txinwitness"]])')"
run "$PBIT" publish --id "$ID2" $H | tail -1
gen 1
run "$PBIT" sync $H | grep -E "#$ID2|Synced"
mempool
run "$PBIT" history $H | grep "#$ID2"
EXP=$(python3 -I -c "import json;print([o for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox'] if o['id']==$ID2][0]['expiry_height'])")
gen $((EXP - $($B getblockcount) + 1))
run "$PBIT" sync $H | grep -E "#$ID2|Synced"
python3 -I -c "import json;print('outbox ids:', [o['id'] for o in json.load(open('$W2/home-issuer/wallet.json'))['outbox']])"
