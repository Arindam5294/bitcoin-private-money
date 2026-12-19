# Fonti — agente D (accesso 2026-12-16 UTC)

**Come leggere le colonne**
- **Chi l'ha letta**
  - **D**: letta direttamente da D.
  - **sub**: letta in questa sessione da un subagente di ricerca di D, che ha riportato citazione e riga. Non riletta da D.
  - **coord**: riportata dal coordinatore.
- **Etichetta**: l'evidenza dichiarata nel REPORT.

## Fonti web e documenti

| id | fonte | commit/versione | chi l'ha letta | uso |
|---|---|---|---|---|
| S1 | https://zips.z.cash/protocol/protocol.pdf | "v2026.9.1-264-g4a2c78 [NU7]", 2026-12-15; tex @ zcash/zips 4a2c78ac8a79 | sub | dimensioni §7.1/7.3–7.5, §4.18, §4.20, §5.3, §5.4.10.2 |
| S2 | https://zips.z.cash/zip-0257 | Final | **D** (WebFetch) | bug di soundness Orchard, halo2_gadgets v0.5.0, orchard v0.14.0 |
| S3 | https://zips.z.cash/zip-2005 | Final | **D** (WebFetch, due parti) | PQ: Groth16 "lose soundness", HNDL, ZK e privacy, commitment che "lose binding" |
| S4 | https://zips.z.cash/zip-0226, https://zips.z.cash/zip-0227 | Draft | sub | ZSA non pianificato |
| S5 | https://zips.z.cash/zip-0219 | Draft, 2026-10-27 | sub | Sapling: valore solo in uscita da NU8 |
| S6 | https://zips.z.cash/zip-0307 | — | sub | compact output da 116 B |
| S7 | https://zips.z.cash/ (indice), https://zips.z.cash/zip-0258, https://zips.z.cash/zip-0259 | — | sub | NU6.3, NU7 attivato il 2026-11-06 a h 3543405 |
| S8 | github.com/namada-net/masp | 7c0ecb372dbf26fb16e25e73e3150931ea8b5425 | sub | MASP Groth16 BLS12-381 |
| S8b | https://github.com/anoma/masp/raw/main/docs/multi-asset-shielded-pool.pdf | — | sub | asset generator |
| S8c | https://specs.namada.net/modules/masp/trusted-setup | — | sub | fase 2 propria |
| S8d | https://specs.namada.net/modules/masp/convert-circuit | — | sub | circuito Convert |
| S8e | https://forum.namada.net/t/adjusting-shielded-set-rewards-to-align-with-pmf-experiments/1889 | — | sub | prop. #36 |
| S9 | github.com/penumbra-zone/penumbra | 36a31c17974c23a7e84cc02c64f0062ae57e79b1 | sub | Groth16 BLS12-377, 192 B |
| S9b | https://protocol.penumbra.zone/main/shielded_pool/note_ciphertexts.html | — | sub | ciphertext 176 B |
| S9c | https://hdevalence.ca/blog/2025-04-15-penumbra-labs/ | — | sub | — |
| S10 | https://www.getmonero.org/2022/04/20/network-upgrade-july-2022.html | — | sub | anello 16, view tag |
| S10b | https://getmonero.org/2020/12/24/Bulletproofs+-in-Monero.html | — | sub | BP+ |
| S10c | github.com/seraphis-migration/monero | 01a30a80a46b52292d4a6d2093066e793ba80e9b | sub | — |
| S10d | monero-oxide | 31c26d96eaadbba910ffe3613ad8b4cf9c598a93 | sub | — |
| S10e | https://github.com/jeffro256/fcmp-carrot-plan | — | sub | piano FCMP++ |
| S10f | https://raw.githubusercontent.com/jeffro256/carrot/master/carrot.md | — | sub | Carrot |
| S10g | https://reports.zksecurity.xyz/reports/generalized-bulletproofs.md | — | sub | audit |
| S10h | https://ccs.getmonero.org/proposals/fcmp++-integration-audit.html | — | sub | — |
| S10i | https://xmrchain.net/ (blocco 3829214) | — | sub | dimensioni osservate |
| S11 | github.com/mimblewimble/grin | dbaff34f7751ee23316fbbfe5806b47c546776ca | sub | — |
| S11b | https://docs.grin.mw/about-grin/transactions/ | — | sub | — |
| S11c | https://www.beam.mw/blog/news/hardfork-six | — | sub | — |
| S12 | https://github.com/litecoin-project/lips | HEAD 73cb2a6c | sub | — |
| S12b | litecoin-project/litecoin | 817a1574fa96190d65247cf1d789f89fc96415db | sub | — |
| S12c | https://github.com/litecoin-project/litecoin/releases/tag/v0.21.5.5 | — | sub | — |
| S12d | https://news.bitcoin.com/litecoin-postmortem-mweb-bug-let-attacker-fake-85034-ltc-pegout-before-devs-froze-funds/ | — | sub | stampa |
| S13 | https://github.com/ElementsProject/ELIPs/blob/master/elip-0200.mediawiki | HEAD 5ea864e9 | sub | — |
| S13b | https://elementsproject.org/features/confidential-transactions/investigation | — | sub | — |
| S13c | BlockstreamResearch/secp256k1-zkp | a2c9ab39 | sub | — |
| S13d | https://help.blockstream.com/liquid-network/faqs/how-does-the-liquid-federations-multisig-work.md | — | sub | — |
| S14 | github.com/cashubtc/nuts | 804d4915d928ae088d15d5df113c3c8238be946f | sub | — |
| S14b | github.com/fedimint/fedimint | 69e4a7835828025382b00c26bcd235add1cf1dbf | sub | — |
| S14c | https://docs.fedimint.org/crypto/tbs.html | — | sub | — |
| S15 | https://blog.ethereum.org/2026/12/06/bn254-security-warning | 2026-12-06 | **D** (WebFetch) | avviso BN254 |
| S16 | https://eprint.iacr.org/2026/2831 | — | **D** (curl, HTTP 200, `logs/eprint-2026-2831.html`) | 2^95.4 / 2^120.4 |
| S17 | https://www.ietf.org/archive/id/draft-irtf-cfrg-pairing-friendly-curves-16.txt | — | sub | ~100 bit BN254, ~126 bit BLS12-381 |
| S18 | https://github.com/arkworks-rs/groth16 | 8f0904a7d7a2 | sub | README "academic proof-of-concept" |
| S19 | https://github.com/zkcrypto/bellman | b726862a4ece | sub | — |
| S20 | https://github.com/Consensys/gnark | 7b7aff6e6cfb (v0.16.5) | sub | audit elencati nel README |
| S21 | snarkjs 0.8.0 (npm) | — | **D** (codice in `bench/circom/node_modules/snarkjs/src/groth16_verify.js`, esecuzione) | — |
| S21b | snarkjs README | — | sub | — |
| S22 | iden3/circom tag v2.2.3 | ad44e915a12bb047b05745c2884aad9cc8326bc6 | **D** (compilato) | — |
| S22b | circomlib 2.0.5 (npm) | — | **D** | — |
| S23 | iden3 rapidsnark v0.1.0 | — | sub | — |
| S24 | https://hackmd.io/@jbaylina/S1XuzpJXw | — | sub | Hermez ptau |
| S24b | https://github.com/privacy-scaling-explorations/perpetualpowersoftau | b077232729db | sub | — |
| S25 | https://github.com/ebfull/powersoftau | 542941595917 | sub | Zcash PoT 2^21 |
| S25b | https://zodl.com/completion-of-the-sapling-mpc | — | sub | Zcash PoT, 87 contributi |
| S26 | https://github.com/arielgabizon/perpetualpowersoftau | b6c79904b0e8 | sub | Filecoin 2^27 |
| S26b | https://filecoin.io/blog/posts/trusted-setup-complete/ | — | sub | — |
| S27 | https://github.com/AztecProtocol/ignition-verification | — | sub | — |
| S28 | https://github.com/ethereum/kzg-ceremony-specs | a25ad74a6cbb | sub | 65 potenze in G2 |
| S28b | https://blog.ethereum.org/2024/01/23/kzg-wrap | — | sub | — |
| S29 | AztecProtocol/aztec-packages (barretenberg) | e999dfc7ded7 | sub | lunghezza prova UltraHonk |
| S29b | https://cantina.xyz/portfolio/e7c7e651-d2b0-448c-9ef7-24bcd3d63892 | — | sub | — |
| S30 | https://github.com/zcash/halo2 | b33517b13ab3 | sub | — |
| S30b | https://reports.zksecurity.xyz/reports/zcash-orchard.md | — | sub | — |
| S30c | https://www.nccgroup.com/research/public-report-zcash-nu5-cryptography-review/ | — | sub | — |
| S31 | https://github.com/privacy-scaling-explorations/halo2 | 198e9ae30d32 | sub | archiviato |
| S32 | https://dev.risczero.com/api/recursion | — | sub | ~200 kB |
| S32b | https://dev.risczero.com/api/trusted-setup-ceremony | — | sub | — |
| S32c | risc0 | 31f6d18c3aac | sub | — |
| S33 | https://docs.succinct.xyz/docs/sp1/generating-proofs/proof-types | — | sub | — |
| S33b | SP1 | main 6080826679e5 | sub | — |
| S34 | https://docs.starknet.io/learn/S-two-book/benchmarks.md | — | sub | benchmark del vendor |
| S35 | Plonky3 | 0d803737b681 | sub | — |
| S35b | Stwo | d5a6afa9be3b | sub | — |
| S36 | https://github.com/dalek-cryptography/bulletproofs | be67b6d5f5ad | sub | — |
| S36b | https://eprint.iacr.org/2017/1066 | — | sub | — |
| S36c | https://eprint.iacr.org/2020/735 | — | sub | — |
| S37 | https://zkmopro.org/docs/performance | — | sub | prestazioni mobile |
| S38 | `third_party/bips/bip-0352.mediawiki` | bips c383715916d7c25d3840c9689b9c03eb00cfbfe4 | **D** (lettura locale) | Silent Payments |
| S39 | https://github.com/z0r0z/tacit | 8c3647f59560e260929e4e97644e0109af25a872 | **D** (clone in `src/tacit`, SPEC.md §2.1, §3.10) | Halo2-KZG su Hermez pot18 = BN254 |
| S40 | crate orchard 0.17.0 (crates.io, 2026-12-14) | — | **D** (sorgente estratto in `src/crates/orchard-0.17.0`, bench eseguito) | — |
| S41 | crate ark-crypto-primitives 0.6.1, ark-groth16 0.6.0, ark-relations 0.6.0, ark-r1cs-std 0.6.0 | — | **D** (sorgenti in `src/crates/`) | `find_poseidon_ark_and_mds` |
| S42 | Gloam passato a Spartan + Ligero (transfer ≈ 152 KB, shield ≈ 59 KB), gloamtrade/gloam@fe67a83 | — | **coord** (da C), non verificato da D | — |
| S43 | crates.io API: versioni arkworks, orchard, halo2 | — | **D** (`logs/crates-versions.log`) | — |

## Repository e pacchetti usati per le misure

| componente | versione/commit | licenza |
|---|---|---|
| iden3/circom | v2.2.3 @ad44e915 | GPL-3.0 |
| snarkjs | 0.8.0 (npm) | GPL-3.0 |
| circomlib | 2.0.5 | GPL-3.0 (npm) |
| circomlibjs | 0.1.7 | GPL-3.0 |
| circom2 | 0.2.23 (installato, non usato per le misure) | GPL-3.0 |
| @noble/* | 2.5.0 (installati, non usati per le misure) | MIT |
| arkworks | 0.6.0 (ark-crypto-primitives 0.6.1) | MIT/Apache-2.0 |
| orchard | 0.17.0, con halo2_proofs 0.4.2 e halo2_gadgets 0.6.0 | MIT/Apache-2.0 |
| secp256k1 (crate) | 0.31 | CC0 |
| chacha20poly1305 | 0.10 | — |
| ark-ed-on-bls12-381 | 0.6.0 | — |

I lockfile sono in `bench/*/Cargo.lock` e in `bench/circom/package-lock.json`.

Il codice di terzi è stato rivisto prima del build:
- circom `parser/build.rs` = lalrpop;
- npm con `--ignore-scripts`;
- i crate arkworks e orchard sono stati compilati, non eseguiti oltre il bench.
