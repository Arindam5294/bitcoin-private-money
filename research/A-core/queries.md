# Query — ruolo A

Data di tutte le query: 2026-12-16 (UTC). La gran parte del lavoro è lettura del codice locale e replica su regtest. Il web serve solo per i punti sotto.

| # | Query / URL | Motore | Risultati utili | Esclusi / motivo |
|---|---|---|---|---|
| 1 | `BIP-110 reduced data softfork chain split 2026` | WebSearch (standard) | theblock.co 2026-08-08 (split al blocco 961.632, catena minoritaria a 961.633); crowdfundinsider, cryptoslate | Pagine kucoin.com escluse: aggregatori. Numeri da giornali non verificati on-chain (ruolo E). |
| 2 | WebFetch `https://theblock.co/news/ecosystems/2026-08-08-bitcoins-bip-110-supporters-split-onto-minority-chain-as-main-network-pulls-ahead-411213` | WebFetch | blocco di fork 961.632, 2 blocchi sulla catena BIP-110, 2,53% di segnalazione nel periodo precedente | il software dei nodi BIP-110 non è nominato |
| 3 | WebFetch `https://raw.githubusercontent.com/bitcoin/bitcoin/v22.0/src/policy/policy.h` | WebFetch | `MAX_STANDARD_TAPSCRIPT_STACK_ITEM_SIZE = 80` esiste già in v22.0: la regola non è nuova | — |
| 4 | `Bitcoin Stamps SRC-20 encoding bare multisig P2WSH specification github stampchain` | WebSearch | OLGA.md (mikeinspace/stamps), whitepaper su pages.dev | spark.money, dextools, binance, ledger esclusi: secondari. Conflitto sull'altezza di attivazione di OLGA (833000 contro 865000). |
| 5 | WebFetch `https://github.com/mikeinspace/stamps/blob/main/OLGA.md` | WebFetch | 32 B per output P2WSH, prefisso di lunghezza da 2 B, attivazione a 833000 | valore per output non indicato |
| 6 | WebFetch `https://docs.atomicals.xyz/protocol-overview` | WebFetch | **fallito**: ENOTFOUND (dominio non risolto) | — |
| 7 | `atomicals protocol envelope "atom" OP_FALSE OP_IF tapscript CBOR commit reveal atomicals-js` | WebSearch | guida della community (specification.html) | arxiv, dev.to, cat-envelope esclusi: non primari |
| 8 | WebFetch `https://atomicals-community.github.io/atomicals-guide/reference-and-tools/specification.html` | WebFetch | layout `OP_FALSE OP_IF 0x0461746F6D <op> <CBOR> OP_ENDIF`; la specifica dichiara che il riferimento è il codice | stringhe delle operazioni non elencate; codice atomicals-js non letto |

## Ricerche locali (grep e lettura del codice)
- Core v32.1: `policy/policy.{h,cpp}`, `script/interpreter.cpp` (SignatureHashSchnorr, ExecuteWitnessScript, VerifyWitnessProgram), `validation.cpp` (PreChecks), `policy/{truc_policy,packages,ephemeral_policy,rbf,feerate}.*`, `kernel/mempool_limits.h`, `node/mempool_args.cpp`, `blockfilter.cpp`, `net_processing.cpp`, `init.cpp`, `doc/release-notes*.md` (29.0–32.1).
- ord 0.29.2: `inscriptions/{envelope,inscription,tag,media}.rs`, `wallet/batch/plan.rs`, `index/updater/inscription_updater.rs`, `chain.rs`, `subcommand/server.rs`, `subcommand/server/r.rs`, `docs/src/inscriptions/recursion.md`.
- bips@c383715: 0054, 0110, 0118, 0119, 0158, 0340 (reference.py, test vectors), 0341 (wallet-test-vectors.json), 0342, 0345–0349, 0360, 0441–0446.

## Query non eseguite o senza risultato
- Tariffe di mainnet correnti: non consultate. I costi sono scenari a 1, 5, 10, 25, 50 e 100 sat/vB, come chiede il mandato.
- Diffusione reale delle policy datacarrier sulla rete pubblica (quota di nodi Knots o con `datacarriersize=83`): non misurata. Fuori dall'ambito regtest; ruolo F o E se serve.
