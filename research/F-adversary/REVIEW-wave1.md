# F — Revisione della prima ondata contro i criteri FC-* (fase 6, prima parte)

Data: 2026-12-16 UTC. Letti: A (REPORT, REVIEW-of-C, URGENT), B (REPORT con Addendum, REVIEW-of-E, URGENT), C (REPORT con Errata, URGENT), E (REPORT, REVIEW-of-B, URGENT), D (URGENT). Nuovi file: `sim/review_runs.mjs`, `sim/econ_review.mjs`, `sim/results/runs_review.csv`, `sim/results/summary_review.md`, `sim/results/econ_review.csv`; il simulatore è passato alla v2 (asset, ritardo minimo, uscite a tagli) e riproduce esattamente la v1 con i parametri di default.

## 1. Le affermazioni forti reggono ai criteri?

| Affermazione | Fonte | Esito | Ragione |
|---|---|---|---|
| Se il relayer finanzia commit e reveal, nel record non compare nessun UTXO dell'utente | C Errata 3-4; A §3.4 | **sì** | FC-FEE-1 superato per `XFER` ed `EXIT`; il relayer non può alterare il leaf firmato (consenso, A) |
| …quindi il relayer "toglie ogni impronta BTC dell'utente" e il suo wallet "non è collegato ai pagamenti" | A Opportunità 1 | **no** | (1) l'ingresso parte da un UTXO dell'utente; (2) con `SINGLE\|ANYONECANPAY` l'utente firma `nVersion` e `nLockTime` (A §3), quindi l'impronta del wallet resta (FC-FEE-2, test P6); (3) l'indirizzo d'uscita è pubblico. Simulatore R0, relayer al 100%: i round trip restano collegati nel 52,6-69,5% dei casi (N = 1000) e nel 54,9% (N = 10 000, 10 min) `[REPL]` |
| Tacit nasconde il mittente | B §4, §5.1 | **no** | B U8 `[CHAIN]`: lo stesso indirizzo finanzia lo shield, il commit della spend e riceve l'exit; con autopubblicazione FC-FEE-1 fallisce per costruzione |
| Tacit nasconde il destinatario | B §4 | **no** ai bordi, **non testabile** dentro il pool | l'exit verso l'indirizzo dello shield è osservato (E, review-B) e riproduce FC-IO-1; dentro il pool servirebbe P3 |
| Tacit nasconde l'importo | B §4 | **non testabile** | prova valida e commitment Pedersen (B, E), ma P1 non è stato eseguito |
| Tacit nasconde l'asset | implicito in B | **no** | campo `asset` pubblico in 10 tx su 10 (E `[CHAIN]`); oggi il pool contiene solo TAC, quindi la fuga non partiziona nulla |
| In Tacit una contraffazione non sarebbe rilevabile on-chain | B Addendum | **sì** | coerente con FC-FORGE-2: gli importi nascosti ai bordi eliminano il turnstile. Il compromesso privacy↔rilevabilità è strutturale `[INF]` |
| Un nuovo asset soddisfa G1 | B §7 | **non testabile** | plausibile (ct_note e pk_eph stanno nei blocchi), ma T13 senza servizi non è stato eseguito |
| …e G2 | B §7 | **no**, come scritto | FC-G2-2: i record ospitati A9 di Tacit sono byte fuori dai blocchi (E); FC-G2-3: servono un nodo archivio e blocchi completi (A §9), dipendenza da dichiarare |
| …e G4 | B §7 | **sì** per il bene interno, **vuota** per i BTC | il titolare può autopubblicare senza operatore (T14 da eseguire); non c'è BTC da recuperare |
| Core e ord accettano una prova falsa, solo il validatore la scarta | A §7; C §3 | **sì** | D1-D6 in regtest coincidono con gli esiti attesi di T01, T04(a) e T08 |
| Oggi non esiste un pool privato di BTC con uscita unilaterale | E §0.1 | **sì** | FC-G4-1/3: nessun controesempio; Liquid (E U1) è il caso reale di FORGE con custode |
| Uscite a taglio fisso verso Silent Payments | E Opportunità 2 | **in parte** | il riuso dell'indirizzo conta (riga successiva); i tagli da soli non aiutano nel mio modello (R5: 44,3% contro 37,2% a 10 min) |
| Riuso dell'indirizzo d'uscita | R3 | dato | p = 0 → 1: round trip dal 60,4% al 90,4% (10 min), dal 36,3% al 92,2% (6 h) |
| Coordinata come lineage di seal UTXO | E Opportunità 4 | **non falsificata** sulla disponibilità | l'indirizzo del seal è pubblico e collegabile (B); con due figli in una spesa (B, Re3) serve la regola "un record per spesa" |
| Importi uguali in ingresso e in uscita collegano | C U4 `[CHAIN]` | **sì** | nel modello il rapporto di verosimiglianza calibrato vale 20-87× per la classe "uguale o entro 20 000 sat" |

## 2. Economia ricalcolata con le misure di A

`sim/results/econ_review.csv` `[REPL di A + INF]`:

| Candidato | vB singolo (A) | vB in batch, K = 32 (A) | USD singolo a 1 / 10 / 100 sat/vB | USD in batch |
|---|---:|---:|---|---|
| Groth16 BLS12-381 (592 B) | 434 | 158,3 | 0,19 / 1,90 / 19,05 | 0,07 / 0,69 / 6,95 |
| Halo2-KZG 2080 B | 909 | 633,0 | 0,40 / 3,99 / 39,89 | 0,28 / 2,78 / 27,78 |
| hash-based 152 KB | 38.606 | 38.464 | 16,94 / 169,43 / 1.694,26 | ≈ |

Record da 256 B: 73,8 vB in batch (A §6). Confronto con una tx trasparente P2TR 1→2 (154 vB): ×2,8 da solo, ×1,03 in batch. Alice→Bob→Carla (1 `ENTRY` + 2 `XFER`): 1.302 vB pubblicati da sé, 475 vB in batch.

**Divergenze dai miei numeri** (465 vB singolo, 176 vB in batch da 100): l'aritmetica coincide, cambia solo il payload. Io avevo ipotizzato 688 B (2 ciphertext da 100 B, 2 epk, firma), A 592 B (F = 400 B). I 96 B in più valgono ~24 vB nel witness: 465 − 24 = 441 vB, cioè esattamente la cifra di A con envelope ord. Il batch segue la stessa regola: 592/4 + overhead/K ≈ 158. Il payload resta un'ipotesi finché B non congela il formato.

**Spam con i numeri misurati.** Record invalidi impacchettati nel reveal standard più grande. Soglia FC-DOS-1: ≤ 1.000 s per BTC e ≤ 15 s per blocco.

| Candidato | Record per blocco pieno | Verifica | s per blocco | s di CPU per BTC a 1 sat/vB | FC-DOS-1 |
|---|---:|---|---:|---:|---|
| Groth16 BLS12-381 | 6.669 | 1 ms (ipotesi) | 7,0 | 697 | supera |
| Groth16 BLS12-381 | 6.669 | 2 ms (ipotesi) | 13,6 | 1.364 | fallisce |
| Halo2-KZG | 1.597 | **2,2 ms** (misurato da B ed E sulla prova Tacit) | 3,6 | 359 | supera, ma è BN254 |
| hash-based 152 KB | 19 | 10-50 ms (ipotesi) | 0,2-1,0 | 20-100 | supera |

Conseguenza: la vulnerabilità allo spam cresce col rapporto tempo di verifica / byte del record. Le prove piccole costano meno all'attaccante per ogni verifica che impongono. Groth16 su BLS12-381 supera FC-DOS-1 solo se la verifica sta sotto ~1,4 ms: serve la misura di D.

Throughput Groth16 in batch: 864, 9.072 e 45.360 pagamenti al giorno con lo 0,1%, l'1% e il 5% del peso dei blocchi.

## 3. Simulatore v2 con i parametri emersi dai report

Fonte: `sim/results/summary_review.md`, 119 job, 3 seed (1 per N = 10 000). Euristica `noamount` = importi nascosti ai bordi, come Tacit.

| Scenario | N | ritardo | top-1 | round trip | pagamenti | AS eff. / ideale |
|---|---:|---|---:|---:|---:|---:|
| R0 relayer 100% (commit pagato dal relayer) | 1000 | 10 min | 37,2% | 69,5% | 14,8% | 71 / 615 |
| R0 | 1000 | 6 h | 21,9% | 52,6% | 0,9% | 169 / 655 |
| R0, importi nascosti ai bordi | 1000 | 6 h | 13,5% | 32,6% | 0,5% | 236 / 655 |
| R1 regime Tacit (relayer 50%, riuso 0,6, importi nascosti) | 30 | 10 min | 59,9% | 82,4% | 43,5% | 2,6 / 17 |
| R1 | 100 | 6 h | 34,7% | 81,0% | 4,7% | 16 / 66 |
| R2, 5 asset, nessun relayer, asset nascosto nei record | 1000 | 10 min | 59,3% | 99,9% | 30,9% | 3,6 / 601 |
| R2, asset **pubblico** nei record | 1000 | 10 min | 75,4% | 99,8% | 58,3% | 1,8 / 264 |
| R2, asset pubblico, 6 h | 1000 | 6 h | 46,2% (contro 41,0%) | 99,2% | 9,8% (contro 0,8%) | 7,6 / 270 |
| R4 ritardo minimo 6 h, utenti impazienti | 1000 | 10 min | 25,4% | 58,8% | 1,3% | 124 / 649 |
| R4 ritardo minimo 24 h | 1000 | 10 min | 22,8% | 55,4% | 0,4% | 190 / 775 |
| **R6 combinato** | 1000 | 10 min | **11,4%** | 20,3% | 3,5% | 145 / 665 |
| R6 combinato | 1000 | 6 h | **5,0%** | 9,4% | 1,1% | 260 / 689 |
| R6 combinato | 10 000 | 10 min | **4,5%** | 9,3% | 0,2% | 1.178 / 6.425 |
| R6 combinato | 30 | 10 min | 40,3% | 48,4% | 34,0% | 5,9 / 16 |

R6 combinato = relayer 100%, batch ogni 6 blocchi, ritardo minimo 6 h, indirizzo d'uscita collegato con p = 0,05, tipo d'indirizzo uniforme, uscite multiple di 10^5 sat.

Letture:
- **Asset pubblico nei record**: conta solo dove il pagatore autopubblica, ma lì quasi raddoppia il collegamento dei pagamenti (30,9% → 58,3%).
- **Ritardo minimo fisso**: crea una "zona morta" che informa l'avversario. A basso volume (N = 100, 6 h) il combinato collega i pagamenti più del riferimento (11,8% contro 5,7%). Conviene un ritardo casuale ad alta varianza, non una soglia fissa.
- **Volume**: con 30 utenti nessuna combinazione scende sotto il 40%. Tacit, con 412 tx in ~80 giorni, sta nella fascia N ≈ 30-100 del modello `[INF]`.

## 4. Requisiti di progetto che, secondo i dati, cambiano di più la privacy reale

1. **Relayer obbligatorio per `XFER` ed `EXIT`.** Il relayer finanzia commit e reveal e la sua fee è vincolata nella prova. Meglio ancora se pubblica il record nel proprio reveal, così l'utente non firma campi Bitcoin (A §3.4d).
   - Effetto: round trip da 99-100% a 53-70% (N = 1000).
   - È la leva singola più forte.
   - Va accompagnata dal fallback dell'autopubblicazione, con avviso all'utente (T14).
2. **Ritardo casuale imposto dal wallet**: almeno qualche ora, con varianza alta, oppure un batch del relayer.
   - Effetto sui pagamenti: dal 14,8% all'1,3% (ritardo minimo 6 h) o allo 0,4% (batch giornaliero, v1).
   - Costo: attesa per l'utente, da dichiarare.
3. **Igiene dell'uscita.** Indirizzo nuovo e mai legato all'ingresso (Silent Payments, proposta di E), tipo d'indirizzo uniforme, nessun consolidamento suggerito.
   - Effetto: con il riuso osservato su Tacit i round trip arrivano all'80-92%; senza scendono al 36-60%.
4. **Asset fuori dai record `XFER`**, oppure un pool mono-asset.
   - Effetto: evita il raddoppio del collegamento dei pagamenti (R2).
5. **Importi ai bordi: scelta esplicita fra privacy e rilevabilità.**
   - Nasconderli toglie 7-8 punti di top-1 ma rende impossibile il turnstile (FORGE non rilevabile, come in Tacit).
   - Raccomandazione `[INF]`: importi ai bordi pubblici con turnstile per asset, e un wallet che avvisa quando l'uscita uguaglia l'ingresso.
   - I tagli da 10^5 sat non bastano nel modello.

Effetto combinato misurato: da 37,2% a 11,4% (N = 1000, 10 min); da 23,4% a 4,5% (N = 10 000). Resta lontano dal pool ideale (AS 145 contro 665). Sotto ~100 utenti attivi nessun requisito porta il collegamento sotto il 15-40%.

## 5. Domanda discriminante e T01-T08

A §7 (D1-D6) conferma gli esiti previsti per T01, T04(a) e T08. Correzioni applicate in `acceptance-plan.md`:

- **T07**: un byte alterato nel leaf della stessa tx è **rifiutato per consenso** (A: "Witness program hash mismatch"). La mia tabella diceva Core = A. Ora ci sono due casi: (a) rifiuto di Core; (b) copia alterata in un nuovo commit/reveal di terzi, accettata da Core e rifiutata dal client.
- **T08**: push > 520 B rifiutata per consenso; elemento di stack > 80 B e annex rifiutati dal mempool ma validi in blocco. Il tag pari ignoto dà `unbound` in ord.
- **T04**:
  - (d) codifica non canonica `nf + r` (D U2);
  - (e) stesso nullifier in due tx non in conflitto: il mempool le accetta entrambe e l'ordine lo sceglie il miner (A).
- **T09(b)**: split di catena con la stessa genesi (BIP-110). Il dominio non distingue i rami; l'esito atteso va definito (il client segue la catena con più lavoro).
- **T25 (Rune)**: per un bene Rune ord non è neutrale. Un runestone difettoso brucia o sposta il bene anche con prova valida (B U1, S04-S10). Per le Rune la colonna "ord" decide il titolare.
- **T26**: byte OP_SUCCESS fuori da una push. Commit valido in blocco e spendibile senza firma (A, B, E): l'encoder deve rifiutare.
- **P6**: campi tx firmati con `SINGLE|ANYONECANPAY`.

Esito: T01-T08 reggono per inscription e dati generici, con le correzioni a T07 e T08. Per le Rune la risposta alla domanda discriminante cambia, perché ord decide il titolare.

## Limiti

- Il simulatore usa dati e comportamenti inventati. Il "regime Tacit" è un'analogia di volume e di comportamento, non una misura della privacy di Tacit.
- I tempi di verifica Groth16 BLS12-381 e hash-based sono ipotesi, in attesa di D.
- Non ho rieseguito esperimenti degli altri ruoli: i loro valori `[REPL]` e `[CHAIN]` sono citati, non replicati da F.
