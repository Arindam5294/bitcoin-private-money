# Fonti — agente E

Accesso: 2026-12-16 UTC salvo indicazione. "Letto" = pagina aperta in questa sessione; "codice" = repository clonato in `src/` (commit in `logs/clones.txt`) o in `third_party/`.

## Codice e specifiche (letti)
| Fonte | Commit / versione | Cosa |
|---|---|---|
| third_party/bitcoin-v32.1 | f0de87f040621468b956f01f526a43a010310501 | `src/kernel/chainparams.cpp`, `src/consensus/params.h`, `src/script/script.cpp` (IsOpSuccess), `src/script/interpreter.cpp`, `src/script/script.h`, `src/policy/policy.h`, `src/policy/truc_policy.h`, `doc/release-notes.md`, `src/secp256k1/src/modules/silentpayments` |
| third_party/bips | c383715916d7c25d3840c9689b9c03eb00cfbfe4 | BIP 47, 77, 78, 110, 119, 321, 323, 345, 347, 348, 349, 352, 353, 360, 440, 441, 442, 443, 446, 448 (header in `logs/bip_headers.txt`, `logs/consensus_bips.txt`) |
| https://github.com/zk-coins/node | develop/main 166d2b6 (2026-06-09); staging c0f429e (2026-08-21) | README, `node/src/publisher.rs`, `node/src/lib.rs`, `node/src/router.rs` |
| https://github.com/zk-coins/app | d4647d1 (2026-06-20) | assenza di codice Nostr |
| https://github.com/ZeroSync/ZKCoins | a91939f (2025-05-23) | prototipo citato dai docs |
| https://github.com/chainwayxyz/clementine | a35129b07e5829aa535999cc2f564309e51ff6be (2026-11-23) | `THREAT_MODEL.md`, `docs/design.md`, `docs/sp1.md`, `core/src/config/protocol.rs`, `core/src/builder/address.rs`, `core/src/builder/transaction/mod.rs` |
| https://github.com/BitVM/BitVM | c620dbf (2026-10-21) | README, `bitvm/src/chunk/api.rs`, `bridge/src/constants.rs`, `Cargo.toml` |
| https://github.com/arkade-os/arkd | 1a52d06 (2026-12-14) | `internal/config/config.go`, `pkg/ark-lib/script/vtxo_script.go`, `pkg/ark-lib/tree/` |
| https://github.com/RGB-Tools/rgb-lib | ada5e56 (2026-12-15) | `Cargo.toml`, `Cargo.lock`, README |
| https://github.com/lightning/bolts | 1914628 (2026-10-19) | `04-onion-routing.md` (Route Blinding), `12-offer-encoding.md` |
| https://raw.githubusercontent.com/fedimint/fedimint/master/README.md | master al 2026-12-16 | README |

## Pagine web lette
| URL | Uso |
|---|---|
| https://docs.zkcoins.com/requirements/ | requisiti zkCoins |
| https://docs.zkcoins.com/ | panoramica, link al codice |
| https://docs.zkcoins.com/risks/ | rischi, BTC, finalità, disponibilità |
| https://docs.zkcoins.com/specification/ | solo i primi 100k caratteri |
| https://eprint.iacr.org/2025/068 | abstract e storia (HTML via curl; PDF bloccato) |
| https://shieldedcsv.com/ | link (nessun contenuto tecnico) |
| https://bitcoinops.org/en/newsletters/ | elenco 2026 |
| https://bitcoinops.org/en/newsletters/2026/12/11/ | #435: PQ, Sparrow 2.5.7, BTCPay rimuove BIP 78, LND #11713 |
| https://bitcoinops.org/en/newsletters/2026/12/04/ | #434: PQ, BIP 54, 0xc2/varops, LN-Symmetry signet, Eclair |
| https://bitcoinops.org/en/newsletters/2026/11/27/ | #433: 31.3/30.5, NOP vs OP_SUCCESS |
| https://bitcoinops.org/en/topics/op_checktemplateverify/ | cronologia CTV |
| https://bitcoinops.org/en/topics/ark/ | cronologia Ark 2026 |
| https://delvingbitcoin.org/t/bip-119-ctv-activation-client/2242 | parametri del client CTV, risposte |
| https://delvingbitcoin.org/t/bitcoin-inquisition-29-4/2739 | elenco attivazioni signet |
| https://delvingbitcoin.org/t/rgb-consensus-production-release-v0-12/1822 | RGB v0.12 |
| https://lightning.engineering/posts/2026-06-23-tapd-0.8-launch/ | Taproot Assets v0.8 |
| https://lightning.engineering/posts/2025-12-16-tapd-0.7-launch/ | Taproot Assets v0.7 |
| https://petsymposium.org/popets/2026/popets-2026-0061.php | coinjoin dopo il 2024 |
| https://docs.arkadeos.com/learn/core-concepts/vtxo-lifecycle-and-liveness.md | scadenza e sweep dei VTXO |
| https://second.tech/docs/changelog.md | changelog Bark 2026 (due letture: offset 0 e 100000) |
| https://raw.githubusercontent.com/blinkbitcoin/spark-unilateral-exit/d47fe9b209cf57ca26a6fd7a855ef47388384182/docs/mainnet-exit-case-study.md | uscita Spark reale |
| https://docs.spark.money/learn/trust-model | modello di fiducia Spark |
| https://docs.spark.money/learn/limitations | limiti Spark |
| https://docs.citrea.xyz/essentials/clementine-trust-minimized-bitcoin-bridge | parametri Clementine |
| https://www.blog.citrea.xyz/citrea-mainnet-is-live | lancio mainnet 2026-01-27 |
| https://www.blog.citrea.xyz/clementine-v2-with-garbled-circuits-and-toop/ | Clementine v2 |
| https://www.usenix.org/system/files/conference/usenixsecurity26/sec26_prepub_woll.pdf | BitVM2 (PDF scaricato e convertito in testo nello scratchpad) |
| https://citrea.xyz/clementine_whitepaper.pdf | whitepaper Clementine (PDF) |
| https://bitvm.org/bitvm_bridge.pdf | scaricato, non citato nel REPORT |
| https://help.blockstream.com/liquid-network/faqs/how-does-the-liquid-federations-multisig-work.md | 11-di-15, timelock, chiavi d'emergenza (pagina aggiornata 2026-08-06) |
| https://help.blockstream.com/liquid-network/faqs/how-does-liquid-bitcoin-lbtc-work.md | peg-out solo membri |
| https://elementsproject.org/features/confidential-transactions | cosa nasconde CT |
| https://t.me/s/liquid/104 | canale ufficiale Liquid, incidente settembre 2026 |
| https://trmlabs.com/resources/blog/2026s-biggest-hack-to-date-attackers-drained-usd-319-million-in-bitcoin-from-liquid-network-then-returned-85-of-funds | cronologia incidente Liquid |
| https://theblock.co/news/ecosystems/2026-08-08-bitcoins-bip-110-supporters-split-onto-minority-chain-as-main-network-pulls-ahead-411213 | BIP-110 |
| https://www.theblock.co/news/ecosystems/2026-06-10-bitcoin-layer-2-botanix-to-wind-down-network-urges-users-to-withdraw-assets-404216 | Botanix |
| https://lightec.gitbook.io/lightecxyz/op_zkp-opcode-upgrade-proposal | OP_ZKP |
| https://docs.fedimint.org/crypto/tbs.html | firme cieche a soglia Fedimint (curl) |
| https://github.com/JoinMarket-Org/joinmarket-clientserver | stato "archived … Nov 4, 2026" (curl) |

## Osservazioni di catena (sola lettura)
| Fonte | Dati | File |
|---|---|---|
| https://mempool.space/api/v1/blocks/{h} | versioni dei blocchi 980204–980413, 2026-12-16 13:04–13:06 UTC | `logs/mainnet_block_versions_2026-12-16.txt` |

## Fonti viste solo come snippet di ricerca (non usate come prova primaria)
spark.money (varie), kucoin, cryptobriefing, decrypt, rootdata, phemex, blockworks (Bitlayer), rootstock roadmap, alpenlabs blog, stacks.co blog, bips.dev, crypto.news, cointelegraph.
