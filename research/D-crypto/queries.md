# Query di ricerca — agente D (2026-12-16 UTC)

## Query eseguite da D

| # | query / azione | motore o sito | risultati utili | esclusi e motivo |
|---|---|---|---|---|
| 1 | WebFetch https://zips.z.cash/zip-0257 | web | Testo di ZIP 257 (bug Orchard) | — |
| 2 | WebFetch https://zips.z.cash/zip-2005, offset 0 e 100000 | web | Citazioni PQ | Nella prima parte non c'erano le frasi su Groth16; trovate nella seconda |
| 3 | WebFetch https://blog.ethereum.org/2026/12/06/bn254-security-warning | web | Avviso BN254 | Il post non cita paper né bit |
| 4 | WebFetch https://eprint.iacr.org/2026/2831 | web | — | HTTP 403 con WebFetch |
| 5 | `curl` https://eprint.iacr.org/2026/2831 | curl | Abstract completo (HTTP 200) | — |
| 6 | "Tacit shielded pool Bitcoin halo2 KZG envelope "TACIT"" | WebSearch (standard) | Repository z0r0z/tacit, articoli Bankless | Il riassunto del motore parlava di "Groth16 mixer" e non rispondeva sulla curva del pool Bitcoin; risolto leggendo SPEC.md dal clone |
| 7 | `git clone --depth 1` z0r0z/tacit, grep "halo2\|kzg\|bn254\|pot18" | locale | SPEC.md §2.1, §3.10 | — |
| 8 | crates.io API per ark-*, orchard, halo2_*, pasta_curves, zip32, incrementalmerkletree | curl | Versioni (`logs/crates-versions.log`) | — |
| 9 | `npm view` circom2, snarkjs, circomlib, @aztec/bb.js, @noir-lang/noir_wasm, circomlibjs, @noble/* | npm | Versioni e licenze | bb.js e noir non installati: UltraHonk è BN254 (escluso) |
| 10 | Lettura locale `third_party/bips/bip-0352.mediawiki` (grep scan/spend/label/input_hash) | locale | Struttura delle chiavi, label, `K_max`, limite di 1023 caratteri | — |

## Query delegate ai subagenti di ricerca

Le hanno eseguite due subagenti generici avviati da D in questa sessione. I risultati sono nel REPORT con l'etichetta "via subagente".

### Subagente "sistemi monetari"

Tutte WebSearch; dove indicato, in modalità extended.

| # | query | modalità |
|---|---|---|
| 1 | Namada MASP multi-asset shielded pool specification asset generator value base Groth16 BLS12-381 | — |
| 2 | Namada mainnet shielded transfers MASP rewards phase 2026 | — |
| 3 | Namada news 2026 shielded pool governance proposal upgrade | extended |
| 4 | Namada shielded pool exploit June 2026 ATOM IBC | extended |
| 5 | Penumbra Labs shutdown sunset 2025 2026 Penumbra chain | extended |
| 6 | Monero FCMP++ hard fork date 2026 Carrot | extended |
| 7 | getmonero.org blog 2026 FCMP++ stressnet v0.19 beta | filtrata per dominio |
| 8 | FCMP++ proof size bytes per input transaction size 2-input 2-output kayabaNerve | **nessun risultato utile**; dimensione ricavata dal codice |
| 9 | Monero typical 2-input 2-output transaction size bytes CLSAG Bulletproofs+ view tags 1.5 kB | — |
| 10 | getmonero.org network upgrade August 2022 ring size 16 view tags Bulletproofs+ fee changes | — |
| 11 | FCMP++ audit completed 2026 Monero divisors generalized bulletproofs Veridise Cypher Stack report | — |
| 12 | Grin docs transactions interactive slatepack sender receiver both online mimblewimble transaction graph visible before aggregation | — |
| 13 | Bogatyy "Breaking Mimblewimble's privacy model" 96% transactions linked sniffer node Grin | — |
| 14 | Beam mimblewimble Lelantus-MW shielded pool status 2026 BEAM privacy | — |
| 15 | Litecoin MWEB activated block 2265984 May 2022 litecoin.com | — |
| 16 | Litecoin MWEB vulnerability 2026 frozen output pegout fix release 0.21.5 | extended |
| 17 | Liquid Network functionaries 11-of-15 block signing peg-out federation Blockstream docs | — |
| 18 | Liquid Network Simplicity activated mainnet; Elements Bulletproofs rangeproof Liquid confidential transactions size reduction | — |
| 19 | Blockstream Bulletproofs++ Liquid confidential transactions deployment Elements rangeproof replacement | — |

**Fetch falliti:**
- X: HTTP 402
- cryptotimes.io: 403
- defillama: 403
- blockchainposts.com: 429
- Medium (Bogatyy): 403
- litecoin.com: Cloudflare
- protocol.penumbra.zone/main/concepts/transactions_privacy.html: 404

**Non trovati:**
- dimensioni delle tx Namada e Penumbra;
- byte di Beam;
- Bulletproofs su Liquid;
- post-mortem ufficiale dell'exploit Namada.

### Subagente "sistemi di prova"

Tutte WebSearch.

| # | query | esito |
|---|---|---|
| 1 | snarkjs audit report security review iden3 | — |
| 2 | bellman groth16 audit NCC Group Zcash Sapling cryptography review | — |
| 3 | Zcash halo2 Orchard audit report NCC Group 2022 "halo2" | — |
| 4 | z.cash audits page list Sapling Orchard bellman Kudelski QEDIT security audits | — |
| 5 | "powersOfTau28_hez_final" beacon contribution 54 Hermez ethereum block hash | — |
| 6 | Zcash Powers of Tau ceremony completed 87 participants beacon Bitcoin block 2018 | — |
| 7 | Filecoin trusted setup powers of tau BLS12-381 2^27 participants phase 1 completed | — |
| 8 | Aztec Ignition trusted setup ceremony 176 participants 100.8 million points BN254 | — |
| 9 | Ethereum KZG ceremony summoning transcript 4096 8192 16384 32768 G1 powers 65 G2 powers contributions final | — |
| 10 | Ethereum KZG ceremony output reuse for Groth16 phase 1 not possible only 65 G2 powers alpha beta | debole |
| 11 | Barretenberg UltraHonk audit report 2025 2026 Aztec | — |
| 12 | halo2 KZG proof size bytes BN254 SHPLONK benchmark circuit "proof size" | **nessun risultato utile** |
| 13 | RISC Zero receipt size succinct receipt KB groth16 receipt seal bytes dev.risczero.com | — |
| 14 | RISC Zero Groth16 trusted setup ceremony p0tion contributors stark-to-snark 2024 | — |
| 15 | SP1 Groth16 PLONK wrapper trusted setup ceremony Succinct contributors proof size bytes | — |
| 16 | risczero.com blog trusted setup ceremony results "238" contributions | — |
| 17 | SP1 compressed proof size KB STARK "compressed" sp1 recursion proof size bytes | — |
| 18 | Plonky3 audit report security review 2025 2026 | — |
| 19 | BN254 security "103 bits" OR "100 bits" exTNFS Guillevic estimate BLS12-381 "126 bits" | — |
| 20 | Stwo Poseidon2 hashes per second proving benchmark laptop StarkWare M31 | debole |
| 21 | Zcash Sapling spend proof generation time mobile phone seconds memory 40 MB Electric Coin Company | **nessun risultato utile** |
| 22 | Orchard Halo 2 proving time per action seconds benchmark Zcash mobile wallet NU5 | — |
| 23 | "Cultivating Sapling" faster zk-SNARKs Electric Coin blog proving time seconds memory | — |
| 24 | RISC Zero zkVM audit report Veridise Hexens zkVM circuits recursion groth16 2024 2025 | — |

**Fetch falliti:**
- blog Kudelski: redirect
- l2beat: 404
- research.chainsafe.io: DNS
- alephzero.org: 403
- blog cerimonia di risczero: 404
- web.archive.org: bloccato
- HAL 2022/586: HTML al posto del PDF

## Query senza risultati, o lacune dichiarate

- Tempo di prova Sapling su telefono: non trovato.
- Dimensione tipica di una prova halo2-KZG: non trovata, dipende dalla configurazione.
- Un verificatore halo2 indipendente in un altro linguaggio: **non cercato in modo sistematico** [MEM-non verificato che non esista]. Va cercato nella seconda ondata.
