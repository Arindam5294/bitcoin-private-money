# Query log — D2 (Halo2 experiment)

Data: 2026-12-17 (UTC). Strumenti: WebFetch, WebSearch (motore del harness), lettura locale del registro cargo.

| # | Query / URL | Motore / sito | Risultati utili | Esclusi e motivo |
|---|---|---|---|---|
| 1 | `https://zips.z.cash/zip-0257` | WebFetch | ZIP 257 Final, creato 2026-06-09: bug nel gadget di moltiplicazione scalare a base variabile di halo2_gadgets; corretto in halo2_gadgets v0.5.0 e orchard v0.14.0; segnalato il 2026-05-29 | — |
| 2 | `https://github.com/zcash/halo2` | WebFetch | nessun elenco di audit né numeri di versione sulla pagina; MSRV 1.88 | pagina senza dati sugli audit |
| 3 | `zcash halo2 audit 2026 halo2_proofs halo2_gadgets audit report` | WebSearch (standard) | rapporto zkSecurity "Audit of Zcash: Orchard"; CVE-2026-54496 / GHSA-ww9q-8r59-xv46 (solo come titoli di risultato); Least Authority, audit assistito da AI (data non trovata) | dannywillems.github.io (fonte secondaria, non usata); ptsecurity, gitlab advisories, quillaudits (duplicati, non letti) |
| 4 | `https://reports.zksecurity.xyz/reports/zcash-orchard.md` | WebFetch | data 2026-07-14; scope: tag `halo2_gadgets-0.5.0` con halo2_gadgets, halo2_proofs (verificatore PLONK, transcript, PCS), halo2_poseidon; 4 finding, nessuno in halo2_proofs/poseidon/lookup/cond_swap; finding informativo "verification accepts trailing bytes" (in orchard) | — |

Query senza risultati utili: nessuna oltre a #2.

Letture locali (nessuna rete): sorgenti nel registro cargo `~/.cargo/registry/src/index.crates.io-1949cf8c6b5b557f/` di `halo2_proofs-0.4.2`, `halo2_gadgets-0.6.0`, `halo2_poseidon-0.2.1`, `pasta_curves-0.6.4` e dei `build.rs` elencati in REPORT §2.3.
