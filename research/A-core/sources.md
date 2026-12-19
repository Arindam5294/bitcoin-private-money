# Fonti — ruolo A

Accesso: 2026-12-16 (UTC) per tutte.

## Codice locale (sola lettura)
| Fonte | Riferimento | Uso |
|---|---|---|
| bitcoin/bitcoin | tag v32.1, commit f0de87f040621468b956f01f526a43a010310501, `third_party/bitcoin-v32.1/` | policy, consenso, sighash, mempool, filtri, pruning |
| ordinals/ord | tag 0.29.2, commit 5df8612aaa25223a1cca9254a2d03ef99e9b9c2b, `third_party/ord-0.29.2/` | envelope, builder di commit/reveal, indexer, server e recursion |
| bitcoin/bips | master c383715916d7c25d3840c9689b9c03eb00cfbfe4, `third_party/bips/` | BIP 340/341/342 (test vector usati), 158, 54, 110, 119, 347, 348, 443, ecc. |

File e funzioni citati nel REPORT:
- `src/policy/policy.h` (costanti di policy), `src/policy/policy.cpp` (`GetDustThreshold`, `IsStandardTx`, `IsWitnessStandard`, `ValidateInputsStandardness`, `CheckSigopsBIP54`)
- `src/script/interpreter.cpp` (`EvalScript` righe 438–490, `SignatureHashSchnorr` 1493–1567, `ExecuteWitnessScript` 1842–1880, `VerifyWitnessProgram` 1927–2015)
- `src/script/script.h` (`MAX_SCRIPT_ELEMENT_SIZE`, `MAX_STACK_SIZE`, `ANNEX_TAG`), `src/consensus/consensus.h`
- `src/validation.cpp` (`MemPoolAccept::PreChecks` 779–957, `CheckFeeRate` ~700)
- `src/policy/truc_policy.h`, `src/policy/packages.{h,cpp}`, `src/policy/ephemeral_policy.h`, `src/policy/rbf.h`, `src/policy/feerate.cpp`
- `src/kernel/mempool_limits.h`, `src/node/mempool_args.cpp`, `src/kernel/mempool_options.h`
- `src/blockfilter.cpp` (`BasicFilterElements`), `src/net_processing.cpp` (`NODE_NETWORK_LIMITED_MIN_BLOCKS`), `src/init.cpp` (incompatibilità tra prune e txindex)
- `doc/release-notes.md` (32.1), `doc/release-notes/release-notes-30.0.md`, `release-notes-31.0.md`
- ord: `src/inscriptions/envelope.rs`, `src/inscriptions/inscription.rs` (`append_reveal_script_to_builder`), `src/inscriptions/tag.rs`, `src/inscriptions/media.rs`, `src/wallet/batch/plan.rs` (righe 360–700), `src/index/updater/inscription_updater.rs` (75–260), `src/chain.rs` (jubilee_height), `src/subcommand/server.rs` (router 217–345), `src/subcommand/server/r.rs` (content_response, tx, block, utxo), `docs/src/inscriptions/recursion.md`

## Web
| URL | Contenuto usato | Etichetta |
|---|---|---|
| https://raw.githubusercontent.com/bitcoin/bitcoin/v22.0/src/policy/policy.h | `MAX_STANDARD_TAPSCRIPT_STACK_ITEM_SIZE = 80` già in v22.0 | [CODE] |
| https://theblock.co/news/ecosystems/2026-08-08-bitcoins-bip-110-supporters-split-onto-minority-chain-as-main-network-pulls-ahead-411213 | split BIP-110 al blocco 961.632, catena minoritaria a 961.633 | [TEAM]/stampa, non verificato on-chain |
| https://github.com/mikeinspace/stamps/blob/main/OLGA.md | encoding OLGA in P2WSH da 32 B, attivazione a 833000 | [TEAM] |
| https://bitcoinstamps-xyz.pages.dev/bitcoin-stamps-whitepaper.html | (dal riassunto della ricerca) OLGA a 865000: in conflitto con OLGA.md | [TEAM], non letto per intero |
| https://atomicals-community.github.io/atomicals-guide/reference-and-tools/specification.html | layout dell'envelope "atom" | [TEAM] |

## Software eseguito
- `bitcoind`/`bitcoin-cli` v32.1.0 (`/opt/homebrew/bin`), `ord` 0.29.2. Python 3.9.6 solo con la stdlib; libreria propria `scripts/btclib.py`, verificata con i test vector BIP340 (27/27) e BIP341 (33/33): `logs/01_btclib_test_vectors.log`.
