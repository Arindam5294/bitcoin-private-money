# Fonti — D2 (Halo2 experiment)

Accesso: 2026-12-17 (UTC) salvo dove indicato.

## Codice (crates.io, letti dal registro cargo locale; checksum in `r-transfer-halo2/Cargo.lock`)
| Crate | Versione | Checksum (Cargo.lock) | Cosa ho letto |
|---|---|---|---|
| halo2_proofs | 0.4.2 | c4c92149f3c17fd0947ca02500915aed3918f81bb2c66dab83ff6ea5ffc09ac9 | `src/plonk/verifier.rs` (VK e istanze nel transcript, righe ~146-153), `src/poly/commitment.rs` (`commit_lagrange_instance`), `src/dev/cost.rs` (`CircuitCost`), `src/plonk/verifier/batch.rs`, `CHANGELOG.md` (0.4.0-0.4.2) |
| halo2_gadgets | 0.6.0 | 8862c7f2d99964760016516103fcc621352e77a505b22b0fc25140f09e4b8bb0 | `src/poseidon.rs`, `src/poseidon/pow5.rs`, `src/utilities/cond_swap.rs`, `src/utilities/lookup_range_check.rs`, `CHANGELOG.md` (0.5.0 fix ZIP 257, 0.6.0 rimozione del gadget SHA-256) |
| halo2_poseidon | 0.2.1 | 5788200909f5f2eab561f72bdaf2f61d2315e9bf8690d73545b46bde17834b65 | `src/lib.rs` (`Domain`, `ConstantLength`, sponge nativo), `src/p128pow5t3.rs` |
| pasta_curves | 0.6.4 | e4600446f600184497beb7dbe6edfc7a6edb5c999a75f4fd4808f4757063152f | `Cargo.toml` (feature) |

## Web
| Id | URL | Stato | Uso |
|---|---|---|---|
| W1 | https://zips.z.cash/zip-0257 | Final, 2026-06-09 | bug ZIP 257, versioni corrette |
| W2 | https://reports.zksecurity.xyz/reports/zcash-orchard.md | rapporto 2026-07-14 | scope e finding dell'audit 2026 |
| W3 | https://github.com/zcash/halo2 | pagina repo | nessun dato su audit (negativo) |
| W4 | https://osv.dev/vulnerability/CVE-2026-54496 | **non aperto**: visto solo come risultato di ricerca | id dell'avviso |

## Documenti interni letti
- `research/CHARTER.md`, `decision.md` §5.2-§5.5 e §9, `spec/PBIT-v0.md` (DRAFT 0.2), `research/D-crypto/relation-draft.md`, `research/D-crypto/REPORT.md` (§4.1-§4.3), `research/D-crypto/REVIEW-of-F.md` (definizione di µs/vB), `research/F-adversary/REVIEW-of-D.md`, `research/A-core/REPORT.md` §5.1 e §5.4.
- File di D usati in sola lettura per la misura appaiata Groth16: `research/D-crypto/bench/ark-bls12-381/out/{vk.bin,proof_tx1.bin,public_tx1.json}` e `Cargo.lock` (copiato).
