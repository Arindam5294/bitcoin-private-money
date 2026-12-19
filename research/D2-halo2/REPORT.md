<!-- Trascritto dal coordinatore il 2026-12-19 dal messaggio finale di D2 (Write rifiutato dal harness). Testo non modificato. -->

# REPORT — D2, R_transfer v0.1 in Halo2

## 1. Implementazione

### Librerie (versioni fissate con `=`, build `--offline`)

- `halo2_proofs` 0.4.2, feature di default (batch, glv, multicore);
- `halo2_gadgets` 0.6.0;
- `halo2_poseidon` 0.2.1;
- `pasta_curves` 0.6.4;
- `sha2` 0.10.9, `hmac` 0.12.1, `rand` 0.10.5, `libc` 0.2.191.

Gadget riusati:
- `Pow5Chip` + `Sponge` con `P128Pow5T3` (gli stessi parametri di Orchard);
- `CondSwapChip` per i livelli Merkle;
- `LookupRangeCheckConfig<Fp,8>`: 8 parole da 8 bit, `z_8 = 0`, quindi scomposizione esatta a 64 bit.

Codice mio:
- un `Domain` con il tag nella capacità: stato iniziale `(0,0,tag)`, padding a zero, output l'elemento 0. I tag 1–8 sono disgiunti dalle capacità `ConstantLength` (L·2^64);
- una spugna nativa che chiama `Spec::try_permute`. Un test la confronta con `halo2_poseidon::Hash` e dà lo stesso risultato;
- sei gate: C4 `(root−anchor)·v=0`, C10, C11, C12 `e=ext²`, C13 `(nf0−nf1)·inv=1`, C14 `(v_in0+v_pub_in)·inv=1`;
- il caricamento della tabella [0,256).

Differenze dalla spec, scritta per BLS12-381:
- campo p di Pallas, codifica canonica < p;
- Poseidon a larghezza 3: RHO costa 2 permutazioni, CM 3;
- `vk_id = SHA256(Debug(vk.pinned()))`, perché halo2 0.4 non serializza la VK;
- `epk` e ciphertext sono byte casuali;
- seed sintetico, ma KDF HMAC-SHA512 come in §3.2.

Struttura:

| | Layout A (k=12) | Layout B (k=11, 2 corsie) |
|---|---:|---:|
| righe usate / disponibili | 3.753 / 4.096 | 1.910 / 2.048 |
| colonne advice / fixed / instance | 5 / 14 / 1 | 9 / 22 / 1 |
| lookup / colonne di permutazione / grado | 1 / 9 / 6 | 1 / 16 / 6 |
| permutazioni Poseidon | 90 | 90 |
| prova (misurata, uguale alla stima di `CircuitCost`) | 3.232 B | 4.224 B |

Con `LANES=1` la VK resta identica dopo la modifica (`vk_id c2c1e74f…`).

### Dipendenze di terzi

Ho rivisto 13 `build.rs` (`logs/07`):
- chiamano solo `rustc --version` o `--print target-features`;
- `libc` lancia sonde `freebsd-version`/`emcc` solo per quei target;
- scrivono solo in `OUT_DIR`, nessun accesso di rete.

I tre crate halo2 non hanno `build.rs`.

## 2. Test [REPL]

| Test | Esito | Log |
|---|---|---|
| scenario: tx0 MINT 100, tx1 100→37/63/0, tx2 37→12/25/0 | 3 prove verificate. Il validatore ricalcola x da record + catena. Finale: 9 foglie, 6 nullifier | 02 |
| input pubblico +1 (10 × 3 tx), prove reali | 30/30 rifiutati | 02 |
| prova di un'altra tx; 7 bit invertiti; troncata | rifiutate | 02 |
| prova + 7 byte in coda | **accettata** | 02 |
| un campo di M cambiato (6 campi + `vk_id`) | 7/7 rifiutati | 02 |
| V2 `nf+p`; V4 replay | rifiutati | 02 |
| 45 casi MockProver: P0–P3 accettati, compreso 2^64−1; N1 wrap → C6; N2 2^64; N3 input 2^64+5 → C2; N4 v_pub=p−37 → C9; N5 nf0=nf1 → C13; N6 vacuo → C14; N7 38 invece di 37 → C10; N8 asset → C11; N9 nota inesistente, N10 nota altrui, N11 anchor vecchio → C4; 30 istanze alterate | 0 esiti inattesi | 03 |
| N1, N5, N6, N7 provati per davvero | prova prodotta, `verify=false` | 03 |
| mutazione, 12 mutanti | 11 uccisi; il mutante C6 verifica l'inflazione con una prova reale; il mutante C12 sopravvive solo in MockProver | 04 |
| `cargo test --release --offline` | 4/4 verdi | 05 |

## 3. Misure (Apple M4, 10 core; finestre con CPU libera ≥ 80%)

| Misura | A (k=12) | B (k=11) | Groth16 BLS12-381 |
|---|---|---|---|
| prova | 3.232 B | 4.224 B | 192 B |
| keygen (Params + vk + pk), 10 thread / 1 thread | 0,37 s / 1,23 s | 0,24 s / 0,81 s | setup per circuito + pk da 6,1 MB (D) |
| prove, 10 thread (mediana) | 259 ms (p95 262) | 213 ms | 0,29–0,30 s (D) |
| prove, 1 thread | 824 ms | 612 ms | 0,95 s (D) |
| verify, 1 thread CPU, mediana / p95 | 11,9–12,2 / 12,0–12,5 ms | 6,9–7,3 / 7,0–7,3 ms | 1,21–1,26 / 1,27–1,36 ms; 1,39 con la deserializzazione |
| verify, 10 thread, tempo reale | 3,2 ms (p95 4,0) | 1,9 ms (p95 2,3) | — |
| verify di una prova invalida | uguale alla valida | uguale | uguale |
| batch, per prova (n=128) | 0,65 ms a 1 thread; 0,14 ms a 10 thread | non misurato | 0,244 ms (spec, D) |
| RAM di picco: prover / verificatore da zero | 99 MB / 12 MB | 97 MB* | 141 / 17 MB (D) |

\* processo `lanes2`, MockProver incluso.

Fonti: `logs/10-bench-quiet1`, `11-paired-quiet1`, `12-pairs-pairs1`, `13-prove-quiet`. Le misure prese con carico alto sono nei log ma escluse.

## 4. Costo del record intero (modello di E, `benchmarks/results/cost_model.csv`)

Ipotesi: 286,28 vB fissi per carrier; il record Groth16 da 664 B costa 167,72 vB marginali; per un record più grande il marginale è 167,72 + (prova − 192)/4 [INF]. Le intestazioni delle push da 520 B aggiungono 4,5 vB (A) e 6,0 vB (B).

| | record B | marginale vB | singolo vB | reveal vB | TRUC ≤ 1.000 | K=32 vB/record | K=128 vB/record | punteggio §5.3 |
|---|---:|---:|---:|---:|---|---:|---:|---:|
| Groth16 | 664 | 167,7 | 454 | 300 | sì | 176,7 | 170,0 | 3,70 |
| Halo2 A | 3.704 | 927,7 | 1.214 | 1.060 | no | 936,7 | 930,0 | 2,53 |
| Halo2 B | 4.696 | 1.175,7 | 1.462 | 1.308 | no | 1.184,7 | 1.178,0 | 2,30 |

Commissioni a 10 sat/vB, singolo / batch:
- Groth16: 4.540 / 1.767 sat;
- A: 12.140 / 9.367 sat;
- B: 14.620 / 11.847 sat.

Spam, CPU per vB di record invalido (metodo di D, vB = marginale del record):
- Groth16: 8,26;
- A: **12,93**;
- B: **5,95**.

Con un record invalido per carrier (+286 vB): 3,05 / 9,88 / 4,79. Con un carrier a catena (~131 vB, A): A arriva a 11,3 (`logs/20-cost.log`).

## 5. Stato di revisione e rischi

| # | Rischio | Valutazione |
|---|---|---|
| R1 | circuito mio, non auditato | rischio dominante. Mitigato in parte dalla suite di mutazione; serve una revisione indipendente |
| R2 | `halo2_gadgets`: ZIP 257 (corretto in 0.5.0) e SHA-256 rimosso in 0.6.0 | i gadget che uso (Poseidon, CondSwap, LookupRangeCheck) sono quelli di Orchard, nello scope zkSecurity 2026 [TEAM]. Il mio uso però differisce: tabella K=8 caricata da me, `Domain` personalizzato |
| R3 | `halo2_proofs` 0.4.1–0.4.2 cambia MSM e batch del verificatore dopo l'audit di luglio | delta non auditato proprio nel componente che garantisce la soundness |
| R4 | un solo verificatore | Groth16 ne ha due (arkworks e snarkjs) |
| R5 | byte in coda accettati | serve la lunghezza esatta in V1; non usare i byte della prova come identificatore |
| R6 | `transcript_repr` e `vk_id` dipendono dal formato `Debug` del crate | vanno fissati versione e lock; per G5 vanno inscritti sorgente e `Cargo.lock` |
| R7 | verifica lineare in 2^k | ogni crescita della relazione (VE) riduce il margine di spam |
| + | parametri Poseidon | quelli già in produzione in Orchard, invece delle costanti BLS12-381 generate da D, che hanno ancora un obbligo aperto |
| + | setup e download | nessun setup fidato, nessun file da scaricare |

## 6. Verdetto su §5.5

- **(a)** Superata a livello di circuito e di prova. I test di sistema vanno rieseguiti nel prototipo, con la regola della lunghezza esatta.
- **(b)** Superata solo dal layout B, con 5,9 µs/vB contro 8,3 di Groth16.
- **(c)** Misurata: B costa 3,2× Groth16 in pubblicazione singola e 6,7× in batch.

Se il coordinatore passa a P2, deve farlo con il layout B, dichiarando i costi e il problema del TRUC.

## 7. Limiti

- Macchina condivisa: variabilità documentata nei log.
- Telefono e secondo verificatore assenti.
- Variante B non sottoposta alla suite di mutazione.
- Cifratura delle note, V5 e trasporto fuori ambito.
- Fonte W4 (CVE-2026-54496) vista solo nei risultati di ricerca, non aperta.

## Opportunità

Scegliere il layout halo2 in base al rapporto CPU/byte invece che ai soli byte: più colonne e meno righe fanno pagare all'attaccante più vB per ogni millisecondo di verifica.
- **Primo ostacolo:** il limite TRUC di 1.000 vB, che costringe ad aspettare la conferma del commit.
- **Esperimento:** su regtest, pacchetto con commit confermato più reveal TRUC fino a 10.000 vB per un record da 4,7 KB, misurando latenza e fee.
- **Effetto per l'utente:** niente proving key da scaricare e prova in meno di 1 s, ma commissioni 3–7× più alte e conferma in due tempi se si autopubblica.

## Comandi

```sh
cd research/D2-halo2/r-transfer-halo2
~/.cargo/bin/cargo build --release --offline && ~/.cargo/bin/cargo test --release --offline
B=target/release/r-transfer-halo2
$B info; $B scenario; $B negative; $B mutation; $B lanes2 50
RAYON_NUM_THREADS=1 $B bench-verify 200; RAYON_NUM_THREADS=1 $B bench-verify2 20
sh ../scripts/paired2.sh <tag> 12; python3 -I ../scripts/cost.py 12.0 1.386 3232 4224
```
