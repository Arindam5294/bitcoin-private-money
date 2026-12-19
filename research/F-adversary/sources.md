# Fonti — F (accesso 2026-12-16 UTC salvo diversa indicazione)

Legenda: ✔ = letto personalmente da F; (S) = letto da un sotto-agente di F nella stessa sessione (rapporto integrato nel REPORT); (sec) = fonte secondaria. Le copie scaricate dai sotto-agenti stanno nello scratchpad di sessione `<scratchpad>/legal-{us,eu}/` (volatile); copie durevoli di una selezione in `logs/legal-evidence/`.

## Repository locali (commit fissati dalla carta)
- ✔ bitcoin/bitcoin v32.1 @ f0de87f040621468b956f01f526a43a010310501 — `src/policy/policy.h` righe 36, 38, 48, 62, 68, 70, 80, 84; `src/consensus/consensus.h` riga 15.
- ✔ bitcoin/bips @ c383715916d7c25d3840c9689b9c03eb00cfbfe4 — `bip-0158.mediawiki` righe 267-282; `bip-0352.mediawiki` righe 36, 99; `bip-0326.mediawiki` righe 24-48.

## Dati di rete (sola lettura)
- ✔ https://mempool.space/api/v1/fees/recommended, /api/v1/prices, /api/v1/mining/blocks/fee-rates/1m, /api/blocks/tip/height — 2026-12-16T13:23:47Z (`logs/01-mempool-fees.log`).

## Crittografia (avversario A-FORGE)
- ✔ https://blog.ethereum.org/2026/12/06/bn254-security-warning — Drake, Sanso, 2026-12-06.
- ✔ https://eprint.iacr.org/2026/2831 — Botrel, "Twisted Towers: Fully Costed Special Tower NFS Attacks on BLS12-381 and BN254" (abstract; copia in `logs/legal-evidence/eprint_2026_2831.html`).

## Letteratura su deanonimizzazione (abstract)
- ✔ https://arxiv.org/abs/1805.03180 — Kappos, Yousaf, Maller, Meiklejohn, "An Empirical Analysis of Anonymity in Zcash" (USENIX Security 2018).
- ✔ https://arxiv.org/abs/1712.01210 — Quesnelle, "On the linkability of Zcash transactions" (2017).
- ✔ https://arxiv.org/abs/2201.09035 — Wang et al., "On How Zero-Knowledge Proof Blockchain Mixers Improve, and Worsen User Privacy" (WWW 2023).
- ✔ https://arxiv.org/abs/2005.14051 — "Blockchain is Watching You: Profiling and Deanonymizing Ethereum Users" (abstract: nessun numero sulle euristiche Tornado Cash).
- ✔ (solo risultati di ricerca) https://arxiv.org/abs/1405.7418 — Biryukov, Khovratovich, Pustogarov, CCS 2014; https://arxiv.org/abs/1805.11060 — Dandelion++; https://arxiv.org/pdf/1701.04439 — Dandelion.
- ✔ https://mail-archive.com/bitcoin-dev@lists.linuxfoundation.org/msg12014.html — alicexbt, 2022-10-12, fingerprint `nVersion`/`nLockTime`.

## Normativa UE (testo della GU UE via repository Cellar; EUR-Lex bloccato da sfida WAF)
- ✔ Reg. (UE) 2023/1114 (MiCA) — https://publications.europa.eu/resource/celex/32023R1114 (art. 76(3), cons. 22, cons. 83 riletti da F); (S) art. 3, 48, 59, 143, 149.
- ✔ Reg. (UE) 2024/1624 (AMLR) — https://publications.europa.eu/resource/celex/32024R1624 (art. 79, art. 2(1)(25), art. 90); (S) art. 3, 19(3), 40, cons. 160.
- (S) Reg. (UE) 2023/1113 (TFR) — https://publications.europa.eu/resource/celex/32023R1113 (art. 3(19)-(20), 14(5), 16(2), cons. 17, art. 38, 40).
- (S) Dir. (UE) 2024/1640 (AMLD6) — https://publications.europa.eu/resource/celex/32024L1640.
- (S) Reg. (UE) 2024/1620 (AMLA) — https://publications.europa.eu/resource/celex/32024R1620.
- ✔ EBA/GL/2024/01 (fattori di rischio ML/TF, linea guida 21) — https://www.eba.europa.eu/sites/default/files/2024-01/ (PDF "Final Amending Guidelines on MLTF Risk Factors"), estratto 21.3(d)(iv) riletto da F.
- (S) EBA/GL/2024/11 (Travel Rule) — pagina EBA "guidelines-information-requirements-relation-transfers-funds-and-certain-crypto-assets-transfers".
- (S) ESMA Q&A 2071 (20.6.2024), Q&A 2417 (18.6.2026); dichiarazione ESMA75-113276571-1679 (17.4.2026); risposta EBA alla revisione MiCA (24.9.2026).

## Normativa italiana
- ✔ Comunicato congiunto Banca d'Italia-Consob 30.6.2026 — https://www.bancaditalia.it/media/comunicati/documenti/2026-01/CS_Congiunto_BI_CONSOB_Periodo_Transitorio_Mica.pdf (copia in `logs/legal-evidence/`).
- (S)(sec) D.Lgs. 129/2024 — copia GU su https://www.dirittobancario.it/wp-content/uploads/2024/09/Decreto-Legislativo-05-settembre-2024-n.-129.pdf; GU n. 215 del 13.9.2024 confermata da UIF, Quaderni dell'antiriciclaggio, Rassegna normativa II-2024.
- (S)(sec) D.Lgs. 204/2024 — https://www.dirittobancario.it/wp-content/uploads/2024/12/Decreto-legislativo-27-dicembre-2024-n.-204.pdf; GU n. 303 del 28.12.2024.
- (S) Banca d'Italia, avviso 2.7.2025; FAQ CASP; Provvedimento 23.7.2025; Consob Comunicazione n. 1/24 (12.9.2024).

## Normativa USA
- ✔ FinCEN FIN-2019-G001 — https://www.fincen.gov/resources/statutes-regulations/guidance/application-fincens-regulations-certain-business-models (testo PDF riletto: §4.5.1(a)-(b)).
- (S) 31 CFR 1010.100, 1022.380 — eCFR API al 2026-12-14; 18 U.S.C. 1960 e 31 U.S.C. 5330 — https://www.law.cornell.edu/uscode/text/18/1960, /31/5330.
- (S) 88 FR 72701 — https://www.federalregister.gov/documents/2023/10/23/2023-23449/...
- ✔ 91 FR 63513 (ritiro, 2026-10-06) — https://www.federalregister.gov/documents/2026/10/06/2026-20429/proposal-of-special-measure-regarding-convertible-virtual-currency-mixing-as-a-class-of-transactions
- ✔ Memo DAG Blanche 7.4.2025 — https://www.justice.gov/dag/media/1395781/dl?inline=
- (S) Discorso Galeotti 21.8.2025 — https://www.justice.gov/opa/speech/acting-assistant-attorney-general-matthew-r-galeotti-delivers-remarks-american
- ✔ GENIUS Act, Pub. L. 119-27 — https://www.congress.gov/119/plaws/publ27/PLAW-119publ27.htm (definizioni lette da F); (S) regole finali OCC 91 FR 67000 e FDIC 91 FR 82356.
- ✔ H.R. 3633 azioni (congress.gov API) — cloture 15.9.2026 49-50; (S) testi https://www.congress.gov/119/bills/hr3633/BILLS-119hr3633eh.htm e ...rs.htm.
- (S) OFAC — https://home.treasury.gov/news/press-releases/jy0916, jy1087, sb0057, jy1702, jy0768, jy1933; https://ofac.treasury.gov/recent-actions/20250321; SDN https://www.treasury.gov/ofac/downloads/sdn.csv (2026-12-16).
- (S) DOJ clemency — https://www.justice.gov/pardon/clemency-grants-president-donald-j-trump-2025-present (aggiornata 14.12.2026).

## Atti giudiziari
- ✔ US v. Storm — https://storage.courtlistener.com/recap/gov.uscourts.nysd.604938/gov.uscourts.nysd.604938.224.0.pdf, ...300.0.pdf, ...313.0.pdf (HTTP 200 verificato); (S) Dkt 1, 105, 226, 229, 230, 241, 271-312.
- ✔ US v. Rodriguez/Hill — https://storage.courtlistener.com/recap/gov.uscourts.nysd.620167/gov.uscourts.nysd.620167.163.0.pdf (pag. 2); (S) Dkt 118, 143, 173-179.
- ✔ US v. Sterlingov — https://media.cadc.uscourts.gov/opinions/docs/2026/09/24-3161-2194974.pdf
- (S) Van Loon — https://www.ca5.uscourts.gov/opinions/pub/23/23-50669-CV0.pdf; W.D. Tex. RECAP txwd.1211705 Dkt 107, 110, 111.
- (S, non aperto: 403) Pertsev — ECLI:NL:RBOBR:2024:2069 (solo indice di ricerca).

## Altre giurisdizioni (S)
- https://www.legislation.gov.uk/uksi/2017/692/regulation/14A; https://www.fca.org.uk/firms/new-regime-cryptoasset-regulation (aggiornata 01/12/2026).
- FINMA Guidance 06/2024 (26.7.2024), finma.ch.

## Revisione incrociata (fase 6, 2026-12-16) — file interni letti da F
- research/A-core/REPORT.md (§3, §4, §5.4, §6, §7, §9), A-core/REVIEW-of-C.md, A-core/URGENT.md
- research/B-ordinals/REPORT.md (incl. Addendum), B-ordinals/REVIEW-of-E.md, B-ordinals/URGENT.md, B-ordinals/logs/tacit-chain-linkage.txt (letto: prime righe, blocchi 979887-980180)
- research/C-gloam/REPORT.md (incl. Errata), C-gloam/URGENT.md
- research/E-custody/REPORT.md, E-custody/REVIEW-of-B.md, E-custody/URGENT.md, E-custody/logs/review-B/tacit-sample-asset-check.E.txt
- research/D-crypto/URGENT.md
I valori [REPL]/[CHAIN] di altri ruoli sono citati con la loro etichetta, non replicati da F.

## Revisione di D (2026-12-16)
- research/D-crypto/REPORT.md, relation-draft.md, URGENT.md, bench/results.csv, bench/cost_per_payment.csv, bench/ark-bls12-381/src/main.rs (letto per intero), logs/ark-bls12-381-verify.log, logs/snarkjs-verify-ark-bls12-381.log
- [CODE] ~/.cargo/registry ark-crypto-primitives-0.6.1 src/sponge/poseidon/mod.rs righe 124-153 (absorb_internal), src/sponge/absorb.rs righe 302-326 (nessun prefisso di lunghezza); ark-groth16-0.6.0 src/prover.rs riga 231 (rerandomize_proof); ark-relations-0.6.0 gr1cs (which_is_unsatisfied)
- Copia di lavoro e attacchi: research/F-adversary/attack-D/ (log 01-06)
