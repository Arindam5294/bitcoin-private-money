# Revisione incrociata D → F (2026-12-16 UTC)

**Letti:** in `research/F-adversary/` i file `REPORT.md`, `threat-model.md`, `falsification-criteria.md`, `acceptance-plan.md`, `REVIEW-wave1.md`, `URGENT.md` e `sim/*.mjs`. Gli SHA-256 dei file copiati sono in `review-F/sim_orig.sha256`.

**Copia di lavoro:** `review-F/`. Contiene:
- `sim_orig/`: copia non modificata del simulatore;
- `sim_patched/`: copia con interruttori di revisione; i valori di default corrispondono a F;
- gli script `run_review*.mjs` e `spam_recalc.mjs`.

Non ho modificato nessun file di F.

## 1. Correttezza crittografica del modello

| Punto di F | Giudizio | Correzione |
|---|---|---|
| A-FORGE: "curva indebolita, setup compromesso, bug del circuito o del verificatore" → conio e spesa di note inesistenti | **corretto** sulla soundness | Distinguere le tre cause, perché portata e rimedio cambiano: (a) la rottura della curva colpisce tutte le VK a pairing; (b) un setup compromesso colpisce una sola VK e si rimedia con una nuova cerimonia; (c) un sotto-vincolo del circuito colpisce un circuito, è sfruttabile da chiunque lo trovi ed è il caso osservato nel 2026 (ZIP 257). A-FORGE **non** rompe la privacy, perché la prova resta zero-knowledge, e non può spendere note specifiche di una vittima: per farlo servirebbe `nk`. Il danno passa per il conio e l'uscita, come F scrive. |
| FC-FORGE-1 (< 2^100 o setup senza cerimonia verificabile) | falsificabile e coerente | Il mio prototipo **oggi lo fallisce** per costruzione: il setup è di una sola parte. Va accettato solo su regtest. Groth16-BLS12-381 (2^120.4), Halo2-IPA e hash-based superano la soglia sulla curva. |
| FC-FORGE-2/3/4/5 | solidi | FC-FORGE-4 ("concordanza ≠ correttezza") coincide con la mia V8: turnstile. |
| **Manca FC-FORGE-6** | — | "Il circuito impone la relazione" è falso se un test di mutazione (togliere o perturbare un vincolo) oppure un test differenziale tra due codifiche indipendenti trova un testimone che soddisfa il circuito ma viola `relation-draft.md`. È il criterio che avrebbe intercettato il bug di Orchard. |
| A-DEVICE: "lettura retroattiva", "non spende senza chiave di spesa" | corretto, da precisare | Nel mio schema le chiavi danno accessi diversi: `(ak, nk, ivk)` rivela entrate, momento delle spese (via nullifier) e importi pagati (per conservazione), ma non i destinatari se manca l'out-ciphertext; `ivk` da sola rivela solo le entrate; `ask` serve per spendere. Non c'è forward secrecy: compromettere `ivk` decifra tutto il passato. |
| A-STATE | corretto per i dati di servizio | Manca la coalizione **A-STATE + avversario quantistico (HNDL)**: chi archivia la catena oggi decifra domani. |
| **Avversario quantistico assente** (`grep` di quant/harvest/HNDL: 0 occorrenze in F) | **lacuna** | Con un DLP rotto si perdono due cose distinte. **Solidità futura:** è un caso di A-FORGE. **Privacy passata:** il mandato vuole la coordinata pubblicata su Bitcoin. Indirizzo pubblico più ciphertext ECDH danno valore, asset e `rcm` di ogni nota. Poiché ogni record contiene anche il resto cifrato all'indirizzo (pubblico) del mittente, l'avversario ricostruisce **mittente → destinatario con importi** per ogni coppia di indirizzi pubblicati [INF da S3 ZIP 2005 "Harvest Now, Decrypt Later"]. La frase per l'utente al fattore 14 ("non quanto ricevi") è vera solo finché vale il DLP. |
| FC-FEE-1 | solido | Aggiunta crittografica: nella mia relazione una fee al relayer in asset interno passa da `v_pub_out`, e C11 rende allora **pubblico l'asset** di ogni trasferimento via relayer. È proprio il caso R2 di F, che raddoppia il collegamento dei pagamenti. Rimedi: pool mono-asset, oppure variante 2×3 con la fee come nota privata (≈ +700 vincoli e ≈ +121 B per record [INF]). |
| FC-DOS-1 | falsificabile, ma dipende dalla tariffa | Proposta: esprimerlo in **µs di CPU per vB**, indipendente dalla fee. 1000 s/BTC a 1 sat/vB equivale a 10 µs/vB; 15 s per blocco equivale a 15 µs/vB. Il costo dell'attaccante andrebbe poi riportato alla tariffa minima reale (0,1 sat/vB). |

## 2. Simulatore

**Riproducibilità.** La copia non modificata riproduce esattamente i numeri di F.
- R0, N=1000, 10 min: 37,2% / 69,5% / 14,8%.
- R6: 11,4% (10 min) e 5,0% (6 h). [REPL `logs/review-F-sim.log`]
- I seed sono deterministici.
- Addestramento (seed 100000+s) e test (seed s) sono separati: **nessun leakage** del ground truth.

**Errori trovati**, in ordine di effetto:

1. **Il peso del fingerprint è stimato male.**
   - `cal.pi` è calcolato come P(match). Andrebbe usato il peso di mistura `(P(match) − Σp²)/(1 − Σp²)`.
   - Con `pFpDest = 0` (R6) l'avversario usa `pi ≈ 0,25` invece di 0. Dà quindi un peso fino a circa 10× agli utenti con wallet raro, cosa che lo **indebolisce**.
2. **Prior uniforme sugli utenti.** Il punteggio usa la *media* dei LR degli eventi dell'utente, non la somma. Il codice lo implementa ma la descrizione ("Bayes ingenuo") non lo dichiara. Un prior proporzionale all'attività è più forte.
3. **Le uscite a tagli scartano il resto.** Con `exitUnit` il commento dice "il resto resta nel pool", ma la nota del resto non viene creata, quindi non genera eventi futuri. Effetto non quantificato.
4. **Pareggi a favore del primo evento.** Effetto nullo: ≤ 0,4 punti.
5. **Tre seed sono pochi.** La deviazione standard tra seed è di 0,8–1,2 punti, quindi l'IC95 con t(2) è circa ±2,5 punti. Un run con N=1000 costa circa 100 ms: con 20 seed l'IC95 scende a circa ±0,5.

Effetto delle correzioni 1+2 con 20 seed [REPL `logs/review-F-sim-20seeds.log`]:

| Configurazione | F | Corretto | Round trip F → corretto |
|---|---:|---:|---:|
| R0, 10 min | 37,0% ± 0,5 | 37,3% ± 0,5 | 69,4 → 70,0% |
| R6, 10 min | 11,6% ± 0,5 | **13,3% ± 0,4** | 20,5 → **25,3%** |
| R6, 6 h | 5,2% ± 0,3 | **6,1% ± 0,3** | 9,5 → 11,0% |

Prese da sole, le due correzioni portano R6 (10 min) a 12,1% e 12,5%.

Lettura: **le conclusioni qualitative di F reggono**. I valori di R6 sono però un limite *inferiore* del collegamento: un avversario calibrato meglio guadagna circa 1–2 punti sul top-1 e fino a circa 5 punti sui round trip. Un dato in più: con `pFpDest = 0,9` R6 sale a 21,5% (10 min). Il tipo d'indirizzo uniforme è quindi metà del guadagno di R6.

## 3. Spam con le misure reali

**Nuove misure** (1 thread, M4) [REPL `logs/groth16-batch-verify.log`]:

| Operazione | Costo |
|---|---|
| Verifica singola | 1,307 ms (`prepare_inputs` 0,54 + pairing 0,77) |
| Deserializzazione della prova con controllo di curva e sottogruppo | 0,165 ms |
| Scansione | 0,018 ms (un ECDH per record più 2 AEAD) |
| **Totale per record invalido** | **1,49 ms** |

**Verifica in batch** (combinazione lineare casuale da 128 bit, con input pubblici aggregati prima della MSM; codice D):

| Dimensione del batch | ms per prova, 1 thread | ms per prova, 10 thread |
|---|---:|---:|
| n=8 | 0,43 | — |
| n=64 | 0,27 | — |
| n=668 | 0,244 | 0,140 |

Una sola prova alterata nel batch fa rifiutare il batch, per ogni n.

**FC-DOS-1 ricalcolato** con il modello di F (`review-F/spam_recalc_D.csv`):

| Strategia dei client (record da 541 B; 592 B tra parentesi) | Migliore risposta dell'attaccante | s/blocco | s/BTC a 1 sat/vB | Cede sotto | FC-DOS-1 |
|---|---|---:|---:|---:|---|
| S1: verifica individuale | spam impacchettato (7.288 record per blocco) | 10,9 (9,9) | **1.086 (993)** | 1,09 sat/vB | **fallisce** (supera di poco con 592 B) |
| S2: batch con regola **tutto-o-niente per tx** | 1 record per tx (il batch non aiuta) | 6,1 | 605 | 0,61 sat/vB | supera |
| S3: verifica prima di un record a caso, poi S2 | 1 record per tx | 6,1 | 605 | 0,61 sat/vB | supera |

**Lettura**
- Con la verifica individuale il criterio è sul filo e cede **già a 1 sat/vB** per il record da 541 B. Il paradosso indicato da F è confermato: record più piccoli rendono lo spam più efficace per ogni secondo di CPU imposto.
- Alla tariffa minima di Core (0,1 sat/vB) S1 è circa 11 volte oltre la soglia, e anche S2/S3 lo sono circa 6 volte.
- **FC-G2-4** (ripristino ≤ 24 h dopo un anno di spam) cede quando lo spam supera il **15%** del peso dei blocchi con S1, oppure il **27%** con S2/S3, su un solo core. Il costo per l'attaccante è di circa 79 BTC/anno a 1 sat/vB, circa 8 BTC a 0,1 sat/vB. La verifica è parallelizzabile: 10 core alzano la soglia di circa 10 volte.

**Contromisure**, in ordine:
1. **Regola di protocollo "tutto-o-niente per transazione portante".** Togli all'attaccante il guadagno dell'impacchettamento: ×1,8 sul caso peggiore. Costo: un relayer deve verificare i record prima di aggregarli.
2. **Verifica in batch.** ×5,4 sul traffico onesto: 0,244 contro 1,31 ms. Contro lo spam non aiuta senza la regola 1, perché un batch fallito impone comunque di isolare le prove invalide.
3. **Controlli economici prima della prova**, nell'ordine:
   - formato e limiti, che rispondono anche a FC-DOS-2: la forma 2×2 e la prova di lunghezza fissa rendono il lavoro costante;
   - codifica canonica;
   - anchor nota;
   - nullifier freschi;
   - `ext_hash`;
   - tariffa minima della tx portante come regola di protocollo;
   - solo dopo, deserializzazione e prova.

   Un attaccante accorto supera i primi cinque controlli. Solo la tariffa minima alza il suo costo, e la alza allo stesso modo per gli utenti onesti.
4. **Verificare in parallelo** su tutti i core.

## 4. Test crittografici mancanti in `acceptance-plan.md`

| ID proposto | Caso | Esito atteso |
|---|---|---|
| T27 | Punto della prova non sulla curva; sulla curva ma fuori dal sottogruppo primo (G1 e G2 di BLS12-381) | R `MALFORMED` in deserializzazione con validazione (0,165 ms); obbligatorio anche per la solidità della verifica in batch |
| T28 | A, B o C uguale al punto all'infinito; bit di flag incoerenti nella codifica compressa; x ≥ p | R `MALFORMED` |
| T29 | Prova di **un'altra relazione** o di un'altra versione sulla stessa curva; `vk_id` di una versione deprecata dopo l'altezza H | R `PROOF_INVALID` / `UNKNOWN_VERSION` |
| T30 | VK sospetta: γ = δ (fase 2 assente) o VK non corrispondente al manifest | il client rifiuta di caricarla |
| T31 | Prova **ri-randomizzata** (`rerandomize_proof`) di un record già applicato, in un'altra tx | R `NF_SPENT`; l'ID del record non deve dipendere dai byte della prova |
| T32 | Un byte alterato in M (ciphertext, rete, destinazione di riscatto) con la prova originale | R `PROOF_INVALID` (V6/V7) |
| T33 | Test di mutazione e differenziale del circuito (FC-FORGE-6): arkworks contro circom su `--prime bls12381`, stessi vettori | nessun testimone accettato da una codifica e rifiutato dall'altra |
| T34 | Batch con una sola prova invalida; regola tutto-o-niente | batch rifiutato (misurato); record onesti di altre tx non toccati |
| T35 | Indirizzo con chiave di cifratura non valida (fuori dalla curva o nel sottogruppo piccolo Jubjub, variante E2) | il wallet mittente rifiuta |
| T36 | Vettori Poseidon `H_tag` identici tra wallet, ledger e circuito | hash uguali |

Correzioni a test esistenti:
- **T02.** Nella v0 non c'è firma separata: una chiave sbagliata produce `PROOF_INVALID`, non `AUTH_INVALID`.
- **T05.** Il "RANGE" non è un codice osservabile. Va testato a livello di vincoli (testimone insoddisfacibile, misurato: 37 → 38 rifiutato) più T18 per il caso con verificatore non solido.
- **T19.** Va ripetuto con S1 e con S2.

## 5. Divergenze, evidenza decisiva, esperimento

| # | Divergenza | Evidenza | Esperimento che la risolve |
|---|---|---|---|
| 1 | F: Groth16 supera FC-DOS-1 se la verifica è sotto circa 1,4 ms. D: il costo reale per record è 1,49 ms, quindi fallisce di poco con 541 B | `logs/groth16-batch-verify.log` | T19 su regtest con il verificatore reale, S1 contro S2, s/blocco misurati |
| 2 | Payload 592 B (A/F) contro 541 B (D) | ipotesi diverse sui campi | B congela il formato; si ricalcola `spam_recalc.mjs` |
| 3 | "Fee del relayer vincolata nella prova" (F) contro "rivela l'asset" (C11 di D) | `relation-draft.md` C11 | P2 con fee come `v_pub_out` e come terzo output |
| 4 | Valori di R6 come stima centrale (F) contro limite inferiore (D) | §2: da +0,9 a +1,7 punti | 20 seed, avversario corretto, nel run ufficiale |
| 5 | Modello senza avversario quantistico | §1 | Aggiungere A-QUANTUM/HNDL e misurare il costo di ML-KEM per output (O4 di D) |

## 6. Giudizi sulle conclusioni principali di F

| Conclusione di F | Giudizio |
|---|---|
| Pagatore rivelato con autopubblicazione (FC-FEE-1) | **solida**: per costruzione; la crittografia non la cambia |
| "Due ricostruzioni concordi ≠ correttezza" (FC-FORGE-4) e turnstile necessario | **solida** |
| BIP 158 non vede le note in witness/OP_RETURN | **solida**, `[CODE]` confermato in lettura |
| Round trip collegati al 35–70% con relayer al 100% | **plausibile**: dipende dal modello; l'avversario è leggermente sub-ottimo |
| Collegamento pagatore→prelievo dipendente dal ritardo | **plausibile** |
| R6 combinato: 11,4% / 5,0% / 4,5% | **plausibile, da aggiornare**: +1–2 punti con l'avversario corretto, 20 seed |
| Asset pubblico che raddoppia il collegamento (R2), zona morta del ritardo fisso, tagli insufficienti | **plausibili**: non ricontrollati singolarmente |
| Resistenza allo spam "insufficiente se ≥ 5 ms" | **da rifare** con le misure: a 1,49 ms il criterio fallisce di poco con S1 e regge con S2/S3 (§3) |
| Costi in USD per pagamento | **plausibile**: dipende dal payload, divergenza 2 |
| Modello A-FORGE / A-DEVICE / A-STATE | **plausibile**: corretto su ciò che dice; manca l'avversario quantistico/HNDL |
| AMLR art. 79, Storm | **non valutato**: fuori dalla competenza di D |
