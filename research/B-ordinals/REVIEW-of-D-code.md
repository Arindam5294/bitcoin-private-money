# Revisione indipendente del codice di D (revisore: B)

Data: 2026-12-17 UTC. Spec di riferimento: `spec/PBIT-v0.md` DRAFT 0.4.

File letti per intero:
- `crates/pbit-core/src/{field,poseidon,note,merkle}.rs`;
- `crates/pbit-circuit/src/{lib,circuit,gadget,tests,vectors}.rs`;
- `research/D-crypto/relation-draft.md` §4.

Prove pratiche su una copia nello scratchpad (`B-review-D-1797505713`, workspace separato, `pbit-core` letto dal repo senza modifiche). Il codice dei test è in `logs/review-D/review_b_tests.rs`, l'esito in `logs/review-D/*.log`. File di D non modificati.

## 1. Esito per sezione della spec

| Sezione | Esito | Evidenza |
|---|---|---|
| §2.1 Poseidon: tag nella capacità, una permutazione, uscita `state[1]`, R_F = 8, R_P per larghezza, Grain LFSR con `field_size` 255, `skip_matrices` 0 | **conforme** | [CODE] `poseidon.rs::hash`: `state[0] = tag`; absorb di n elementi con rate n senza permutare; lo squeeze ne applica una. Il test di D `manual_permutation_matches_sponge` lo riproduce a mano. Il gadget legge le **stesse** costanti esportate (`gadget.rs::configs` legge `export_params_json`), e `gadget_matches_native_poseidon` è verde |
| §2.1 test MDS | **aperto** (dichiarato) | `mds_security_tests_applied: false`; obbligo di F |
| §3.2 derivazioni `ask`, `nsk`, `ivk_enc` (fallback `enc1`) | **conforme** | [CODE] riduzione LE a 512 bit mod r; mod n_secp con una sottrazione condizionale (b < 2^256 < 2n) |
| §3.2 `commit_key_i` | **divergente** (Δ4) | [CODE] `note.rs::commit_key`: va in panico se il risultato è 0, mentre la 0.4 prescrive il label `"commit1/" ‖ u32(i)`. Vedi D-1 |
| §4 nota, cm, nf, rho, asset, rcm | **conforme** | [CODE] `Note::cm`, `nullifier`, `rho_out` (j come elemento di F), `asset_from_manifest_id`, `rcm_from_rseed` |
| §4 albero | **conforme** | [CODE] foglia vuota 0, `H_MT(l, r)`, convenzione dei bit coerente fra `path`, `root_from_path` e gadget; `truncate` ricalcola lungo l'ultima foglia; test con radice ricostruita da zero |
| §5 C1–C14 con 3 output | **tutti presenti** | [CODE] `circuit.rs`, confronto riga per riga nel §2 |
| Ordine degli input pubblici = `Record::public_inputs` | **conforme** | [CODE] `x[0..9]` = (anchor, nf0, nf1, cm0, cm1, cm2, v_pub_in, v_pub_out, asset_pub, ext_hash). [REPL] `pbit-ledger/tests/real_groth16.rs`: prove di `prove()` verificate dal ledger con gli input costruiti da `Record::public_inputs` |
| §6.2 / V2 prova: sulla curva, nel sottogruppo, non all'infinito | **conforme** | [CODE] `proof_from_bytes` (`Validate::Yes` + `is_zero`); test di D `malformed_proof_points_are_rejected` |
| VK | **conforme e rigida** | [CODE] `vk_from_bytes`: esattamente 11 punti IC, niente punti all'infinito, γ ≠ δ, nessun byte in coda, ricodifica canonica identica |

## 2. Vincoli del circuito confrontati con relation-draft §4 e spec §5

| Vincolo | Implementazione | Nota |
|---|---|---|
| C1 | `ak = h(AK, ask)`, `nk = h(NK, nsk)`, `apk = h(OWN, ak, nk)` | ok |
| C2, C6 | 64 `Boolean::new_witness` (booleanità imposta) e ricomposizione lineare | ok; 2^64 < r, quindi nessun aliasing |
| C3 | `H_CM(apk, v, asset, rho, rcm)`: owner = spender | ok |
| C4 | `left = select(b, sib, cur)`, `right = cur + sib − left`; `cur == anchor` condizionato a `!is_dummy` (IsZero su v) | ok; il dummy (v = 0) non è verificato, per progetto (R2) |
| C5 | `H_NF(nk, cm) == nf_i` | ok. `nk` è legato alla nota tramite `a_pk = H_OWN(ak, nk)` dentro cm, quindi ogni nota ha un solo nullifier |
| C7, C8 | `rho_j = H_RHO(nf0, nf1, j)` dagli input pubblici; `H_CM(owner, v, asset, rho_j, rcm) == cm_j` | ok. rho è derivato da nullifier unici: niente "faerie gold" |
| C9 | bit testimone presi dal valore pubblico, ricomposti e uguagliati all'input pubblico | ok (R5: 2^64 e r − 1 rifiutati) |
| C10 | `v_in0 + v_in1 + v_pub_in == Σ v_out + v_pub_out` | ok, < 4·2^64 < r |
| C11 | `(asset − asset_pub)·(v_pub_in + v_pub_out) = 0` | ok; vedi D-4 |
| C12 | `ext_hash.square()` (variabile ausiliaria) | ok |
| C13 | `(nf0 − nf1)·inv = 1` | ok |
| C14 | `(v_in0 + v_pub_in)·inv = 1` | ok |
| Coerenza dell'asset fra input e output | una sola variabile `asset` per tutti i cm | ok (R1a, R1b) |

Nessun vincolo mancante o sotto-vincolato trovato rispetto a relation-draft e spec 0.4.

## 3. Prove pratiche [REPL]

Comando: `cargo test --release -p pbit-circuit review_b` nella copia. Risultato: 6/6 come atteso. La suite completa di D nella copia dà 19/21; i 2 vettoriali falliscono solo perché la copia non ha `vectors/crypto`. Nel repo, `cargo test --release --locked -p pbit-circuit vectors` dà 2/2.

| Id | Prova | Esito |
|---|---|---|
| R1a | nota d'ingresso con asset A nell'albero; testimone con asset B (output e nf ricalcolati con B) | **insoddisfacibile**; `prove()` restituisce errore |
| R1b | testimone con asset A, output 0 impegnato con asset B | **insoddisfacibile** (C8) |
| R2 | bit 0, 1, 5, 31 del path invertiti sull'input reale / sul dummy | reale: **insoddisfacibile**; dummy: soddisfacibile, come previsto da C4 |
| R3 | proof ri-randomizzata (s·A, s⁻¹·B, C) | **verifica**, con byte diversi; anche in `batch_verify` (D-3) |
| R4 | TRANSFER con `asset_pub = 987654321` | **soddisfacibile** (D-4) |
| R5 | `v_pub_in = 2^64` e `v_pub_in = r − 1` | **insoddisfacibile** |

## 4. Osservazioni, gravità e correzioni proposte

| Id | Gravità | Osservazione | Correzione proposta |
|---|---|---|---|
| D-1 | bassa (probabilità 2^-256, ma è conformità) | `commit_key` va in panico invece di applicare il fallback Δ4 `"commit1/" ‖ u32(i)` | applicare lo stesso schema di `ivk_enc`; aggiungere un test che forza il ramo, per esempio con una funzione interna che accetta il digest |
| D-2 | bassa | `batch_verify` usa pesi presi da `thread_rng`. L'esito su un batch invalido non è riproducibile, con probabilità ≤ 2^-128; inoltre un peso può valere 0 (`u128::rand`), e allora un batch di un solo item invalido passa con probabilità 2^-128 | pesi deterministici alla Fiat–Shamir: `r_i = 1 + (SHA256("PBIT/v0/batch" ‖ vk_id ‖ x_1..x_n ‖ proof_1..proof_n ‖ u32 i) mod 2^128 − 1)`. Due lettori danno allora lo stesso esito sugli stessi byte, e trovare un batch falso che passa richiede ~2^128 tentativi |
| D-3 | informativa | Le prove Groth16 sono malleabili (R3): i byte della prova non identificano un record. Il ledger di B deduplica per nullifier (`NullifierSpent`), quindi una copia ri-randomizzata è un duplicato innocuo. Che `ext_hash` non si possa cambiare dipende dalla estraibilità per simulazione debole di Groth16 [MEM-non verificato: risultato di letteratura, da citare con riferimento] | wallet e relayer non devono deduplicare per proof o txid (spec §7.1 già lo dice per i txid); citare la fonte nella spec §5 |
| D-4 | informativa | Senza valori pubblici, `asset_pub` è libero (R4). La correttezza dell'asset dei MINT dipende dal validatore, che deve porre `asset_pub = asset` per MINT/BURN e `0` per TRANSFER. Per induzione sull'albero, tutti i cm restano dell'asset del deployment | `pbit-ledger` lo fa già (`Record::public_inputs`, V5). Si può aggiungere una frase in §5 |
| D-5 | informativa | Test MDS non applicati | obbligo di F, già aperto in §11 |
| D-6 | bassa (portabilità dei test) | `vectors.rs` legge `../../vectors/crypto` da `CARGO_MANIFEST_DIR`: in una copia i test falliscono con "missing" anziché saltare con un messaggio | nessuna correzione necessaria per il repo; documentarlo |

Nessuna osservazione di gravità media o alta.

## 5. Correzione nel mio codice indotta dalla 0.4

La V2 della 0.4 rifiuta il punto all'infinito nella prova. Il mio codec (`record.rs::check_proof_points`) non lo faceva. Ora lo rifiuta:
- vettore nuovo `vectors/records/neg_proof_point_infinity.json`;
- `cargo test --release --locked -p pbit-core -p pbit-ledger`: 30 + 18 + 1 passati.
