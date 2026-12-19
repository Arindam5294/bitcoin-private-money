<!-- Trascritto dal coordinatore il 2026-12-16 dalla Parte 2 del messaggio finale dell'agente F: il harness impedisce ai sottoagenti di scrivere REPORT.md. Testo non modificato. -->

# REPORT — F, valutazione indipendente (prima ondata)

Data di riferimento: 2026-12-16 UTC. Indipendenza: nessun file di A–E letto. Unico input esterno ricevuto: la segnalazione del coordinatore su BN254, verificata da F sulle fonti primarie (`threat-model.md` §4-bis).

File collegati: `threat-model.md`, `falsification-criteria.md`, `acceptance-plan.md`, `URGENT.md`, `sim/` (codice, CSV, `results/summary.md`, grafici SVG), `sources.md`, `queries.md`, `logs/`.

## 1. Sintesi in linguaggio semplice

- Un sistema che nasconde importi e destinatari dentro la blockchain di Bitcoin **non nasconde i bordi**: chi entra, chi esce, quando, con quale importo e chi paga la commissione Bitcoin restano pubblici. La privacy reale dipende da come le persone usano quei bordi.
- Nel nostro esperimento su dati inventati, chi **mette soldi nel sistema e li ritira lui stesso** pagando la commissione con il proprio portafoglio viene riconosciuto quasi sempre (97-100%), con 100 come con 10 000 utenti. Un servizio che paga le commissioni al posto suo (relayer) riduce questo valore al 35-70%, non a zero.
- Chi **riceve un pagamento e lo ritira entro una decina di minuti** viene collegato a chi l'ha pagato nel 15-67% dei casi con 100-1000 utenti; aspettando in media 6 ore il valore scende sotto il 3% con 1000 utenti.
- Con 10 utenti nessuna regola aiuta: l'osservatore indovina circa una volta su due.
- Pubblicare dati invalidi su Bitcoin costa solo la commissione. Con le regole attuali di Bitcoin Core v32.1 (minimo 0,1 sat/vB) un attaccante potrebbe riempire tutti i blocchi di dati falsi per circa 0,14 BTC al giorno se nessun altro compete per lo spazio. Ogni portafoglio che verifica tutto dovrebbe lavorare da circa 15 minuti a 11 ore al giorno in più, a seconda di quanto è lenta la verifica delle prove.
- Se il sistema di prove viene indebolito (curva BN254, avviso dell'Ethereum Foundation del 6 dicembre 2026), chi lo rompe può creare soldi falsi che tutti i portafogli accettano allo stesso modo; ce se ne accorge solo quando non si riesce più a ritirare.
- Sul piano normativo, i **servizi** attorno al sistema (relayer, sequencer, custode, emittente di credito riscattabile, interfaccia web) ricadono in regimi autorizzativi in UE e Italia e in quelli sulla trasmissione di denaro negli Stati Uniti. Dal 10 luglio 2027 i prestatori di servizi UE non potranno tenere conti che consentono l'anonimizzazione (AMLR art. 79). Lo sviluppo di software non custodiale è trattato diversamente, ma i processi Storm e Samourai restano il riferimento pratico negli USA.

## 2. Verdetti e classificazioni principali di F

| Oggetto | Classificazione F | Evidenza |
|---|---|---|
| Privacy del pagatore con autopubblicazione | Falsificata in via di principio (FC-FEE-1): l'input che paga la fee appartiene al cluster del pagatore | `[INF]` + `[REPL]` simulatore |
| Non collegabilità ingresso→uscita (round trip) con relayer 100% | Falsificata nel modello (FC-IO-1, FC-LINK-2): top-1 35-70% contro 1/AS_ideale ≤ 0,2% (N ≥ 1000) | `[REPL]` Tabella 1 |
| Non collegabilità pagatore→prelievo del ricevente | Dipende dal ritardo: falsificata con ritardo medio 10 min (N ≤ 1000); non falsificata con ≥ 6 h e N ≥ 1000 (top-1 ≤ 2,2%) | `[REPL]` |
| "Due ricostruzioni concordi = stato corretto" | Respinta: garantisce determinismo, non solidità (FC-FORGE-4) | `[INF]` |
| Resistenza allo spam con policy v32.1 | Insufficiente se la verifica costa ≥ 5 ms/prova (FC-DOS-1, soglia 1 000 s/BTC e 15 s/blocco; a 5 ms: 2 908 s/BTC e 29 s/blocco) | `[CODE]` policy.h + `[INF]` + `[REPL]` microbenchmark |
| Scansione per client leggeri tramite BIP 158 | Non applicabile a note in witness/`OP_RETURN` | `[CODE]` bip-0158 |
| Custode UE di una riserva per un pool schermato | Conflitto normativo dal 2027-07-10 (AMLR art. 79) | `[TEAM]` testo GU UE |

## 3. Modello delle minacce (riassunto)

Dettagli in `threat-model.md`: 13 avversari (A-CHAIN, A-NET, A-IDX, A-REL, A-SEQ, A-CUS, A-COORD, A-CP, A-MINER, A-DEV, A-FORGE, A-DEVICE, A-STATE), ciascuno con dati pubblici, informazioni locali, metadati e capacità attive, più 8 coalizioni. Sono elencati anche 18 fattori di deanonimizzazione, ciascuno con la frase per l'utente.

Punti che vincolano le altre squadre:
1. **Bordi pubblici per costruzione**: importo e asset sono visibili a `ENTRY`/`EXIT`; il fee payer è visibile su ogni tx. Nessuna architettura del mandato §3 li elimina senza un servizio (relayer/custode) o un cambiamento d'uso.
2. **BIP 158 non vede witness né `OP_RETURN`** `[CODE]`. La ricerca delle proprie note richiede blocchi completi dalla genesi del protocollo o un indexer (A-IDX).
3. **Nessuno script verifica la prova.** Risposta attesa alla domanda discriminante ("tx valida con prova falsa"):
   - Core accetta;
   - ord indicizza senza giudicare;
   - il client rifiuta;
   - il custode deve rifiutare.
   Il bene sottostante si sposta comunque se è BTC o una Rune in un UTXO controllato da qualcuno. È un'ipotesi da verificare con A e B (T01-T08).
4. **A-FORGE**: con una solidità indebolita il conio dal nulla è accettato da tutti i lettori. Con il solo turnstile, il danno massimo prima dell'allarme è l'intero saldo del pool.

## 4. Simulatore di correlazione (dati sintetici)

### 4.1 Modello

- **Codice**: `sim/pool_sim.mjs` (Node 24, nessuna dipendenza).
- **Risultati**: `sim/results/runs.csv` (216 righe), `sim/results/summary.md`, `sim/results/as_vs_n_6h.svg`, `sim/results/top1_vs_n_6h.svg`.
- **Log**: `logs/sim-main-stderr.log` (272 s su Apple M4).
- **Comandi**: `cd research/F-adversary/sim && node pool_sim.mjs && node summarize.mjs && node econ.mjs`.

**Popolazione**
- N ∈ {10, 100, 1000, 10 000} utenti su 30 giorni; blocchi con intervallo esponenziale di media 600 s.
- Ogni utente fa 1 + Poisson(0,5) depositi, uniformi nei primi 18 giorni.
- Importi log-normali: mediana 10^6 sat, σ = 1,2; metà arrotondati a 1-2 cifre significative.
- Ogni utente ha un cluster di indirizzi noto all'osservatore e uno di 6 fingerprint di wallet (popolarità 40/25/15/10/6/4%).
- Ogni utente usa il relayer con probabilità ρ ∈ {0; 0,5; 0,9; 1}.

**Comportamento** (ogni nota agisce dopo un ritardo Exp(μ), μ ∈ {10 min, 6 h, 72 h}):
- nota propria: paga 55%, ritira 25%, tiene 20%;
- nota ricevuta: ritira 55%, paga 25%, tiene 20%;
- pagamento = frazione U(0,1; 0,9) della nota (metà tonda), con resto.

**Visibile all'osservatore**
- Depositi: cluster, importo, blocco, fingerprint.
- Record `XFER` autopubblicati: cluster del pagatore, blocco.
- Prelievi: importo e blocco; il cluster se la fee la paga l'utente.
  - Con relayer, l'indirizzo è collegato al cluster con probabilità 0,3.
  - Il tipo di indirizzo rivela il wallet con probabilità 0,9.
- Con relayer il record non ha identità; la fee interna (2 000 sat per record, 3 000-15 000 per prelievo) è trattenuta dall'importo.

**Avversario**: Bayes ingenuo **calibrato su una popolazione di addestramento con seed diverso** (conosce i parametri di comportamento, non le scelte individuali). Euristiche:
- H1: istogramma logaritmico dei ritardi evento→prelievo.
- H2: classi d'importo (uguale; entro 20 000 sat; somma di due prelievi entro 2 000 o 40 000 sat; infattibile; altro).
- H3: cluster del fee payer, collegamento dell'indirizzo, fingerprint.

Obiettivo dell'avversario: per ogni prelievo, il "finanziatore immediato" della nota (chi l'ha pagata, o lo stesso prelevatore se la nota è sua).

**Baseline**
- B0, BTC trasparente: precisione = richiamo = 1, AS = 1 per costruzione.
- B1, pool ideale: AS = numero di candidati con eventi visibili prima del prelievo.

### 4.2 Risultati principali `[REPL]`

Media di 3 seed (N = 10 000: un seed). Colonne: "auto" = round trip dello stesso utente; "pag." = prelievo di una nota ricevuta da altri.

| N | relayer | ritardo | top-1 | auto | pag. | P@0,5 | R@0,5 | AS eff. | AS ideale |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 10 | 0% | 6 h | 47,9% | 73,7% | 21,6% | 0,58 | 0,44 | 2,1 | 9 |
| 10 | 100% | 6 h | 60,0% | 83,8% | 41,0% | 0,69 | 0,40 | 3,1 | 7 |
| 100 | 0% | 10 min | 79,8% | 100% | 67,0% | 0,90 | 0,67 | 2,6 | 70 |
| 100 | 100% | 6 h | 28,1% | 61,4% | 5,7% | 0,77 | 0,18 | 22,1 | 61 |
| 1000 | 0% | 10 min | 62,8% | 100% | 37,3% | 0,90 | 0,48 | 3,7 | 714 |
| 1000 | 0% | 6 h | 41,5% | 99,2% | 2,2% | 0,83 | 0,38 | 22,3 | 738 |
| 1000 | 100% | 10 min | 37,2% | 69,5% | 14,8% | 0,85 | 0,21 | 71,3 | 615 |
| 1000 | 100% | 6 h | 21,9% | 52,6% | 0,9% | 0,86 | 0,10 | 169,3 | 655 |
| 10 000 | 0% | 6 h | 41,3% | 99,5% | 0,3% | 0,90 | 0,39 | 39,9 | 7 347 |
| 10 000 | 100% | 6 h | 17,6% | 42,5% | 0,1% | 0,87 | 0,09 | 1 560,6 | 6 539 |
| 10 000 | 100% | 72 h | 14,8% | 35,3% | 0,0% | 0,82 | 0,07 | 3 720,0 | 9 504 |

Lettura:
1. **Il fee payer domina i round trip.** Con ρ = 0 la sola H3 identifica il 100% dei round trip a N = 1000 (Tabella 2 di `summary.md`). Per N ≥ 100 la precisione sopra soglia 0,9 resta ≥ 0,83 in tutte le configurazioni: quando l'avversario è sicuro, ha quasi sempre ragione.
2. **Il volume non salva i round trip.** Da N = 1000 a 10 000, con relayer al 100% e 6 h, il top-1 sui round trip scende solo da 52,6% a 42,5%. Pesano:
   - l'importo uguale all'ingresso meno la fee del relayer (rapporto di verosimiglianza calibrato ≈ 20 per la classe "entro 20 000 sat");
   - il collegamento dell'indirizzo;
   - il fingerprint.
3. **Il ritardo domina i pagamenti.** Prelievi di note ricevute, N = 1000, ρ = 0: top-1 37,3% (10 min), 2,2% (6 h), 0,1% (72 h).
4. **AS effettivo vs ideale.** Caso migliore misurato (N = 10 000, relayer 100%, 72 h): 39% dell'ideale. Caso peggiore (ρ = 0, 10 min, N = 10 000): 0,3%.
5. **Politiche** (N = 1000, ρ = 1, Tabella 3):
   - Batch del relayer ogni 144 blocchi: top-1 da 37,2% a 19,6% a 10 min (pagamenti da 14,8% a 0,4%), al costo di un giorno di attesa.
   - Senza collegamento dell'indirizzo né fingerprint: da 21,9% a 12,9% a 6 h.
   - Tagli fissi con trasferimento di note intere: **peggiorano** a 10 min (51,8%), perché il flusso diventa 1:1 e i tempi lo rivelano.
6. **Somma di due prelievi** (H2b): rapporto di verosimiglianza calibrato ≈ 0,8-1,4, cioè nessuna informazione nel modello. Con tolleranze di decine di migliaia di sat le coincidenze casuali sono frequenti.

### 4.3 Limiti dichiarati

- Comportamento inventato (probabilità, ritardi esponenziali, importi log-normali): i numeri valgono per questo modello, non sono previsioni sull'uso reale.
- Avversario forte per costruzione (clustering completo, parametri di comportamento noti), ma senza dati esterni (KYC, IP).
- Non modellati: rete, fasce orarie, indexer, identità multiple, fusione di note con 2 input, asset multipli.
- N = 10 000 con un solo seed; N = 10 con varianza ±6-20 punti.
- Il Bayes ingenuo assume indipendenza fra euristiche; un classificatore migliore farebbe almeno altrettanto bene per l'avversario. I numeri sono quindi un **limite inferiore** della perdita di privacy in questo modello.

## 5. Economia

### 5.1 Costo di un record (aritmetica dei pesi, non misura) `[INF]`

Il record di riferimento ha 2 input e 2 output: 8 header + 32 radice + 2×32 nullifier + 2×32 commitment + 2×32 epk + 2×100 ciphertext + prova + 64 firma = 496 B + prova. Con una prova da 192 B (Groth16 su BLS12-381 compresso) fa 688 B.

Pesi usati: input P2TR keypath 230 WU, output P2TR 172 WU, overhead 42 WU, envelope ord con content type di 24 B. File: `sim/results/econ_fees.csv`. Le misure vere spettano ad A/E in regtest.

| Architettura | vB/record | 1 sat/vB | 10 sat/vB | 100 sat/vB |
|---|---:|---:|---:|---:|
| Autopubblicazione commit + reveal | 465 | 795 sat* (0,35 $) | 4 980 sat* (2,19 $) | 46 830 sat* (20,55 $) |
| Autopubblicazione `OP_RETURN` | 814 | 814 sat | 8 140 sat | 81 400 sat |
| Relayer, batch da 10 | 202 | 235 sat* | 2 055 sat* | 20 253 sat* |
| Relayer, batch da 100 | 176 | 179 sat* | 1 763 sat* | 17 595 sat* |

\* Include 330 sat di postage per reveal, ripartito sul batch: è valore bloccato, recuperabile spendendo quell'output. Prezzo: 43 886 USD/BTC da https://mempool.space/api/v1/prices (2026-12-16T13:23:47Z); fee raccomandate in quel momento: 1 sat/vB per tutte le fasce.

Confronti:
- Una tx BTC trasparente 1 input → 2 output P2TR pesa 154 vB. Un record autopubblicato costa circa 3 volte tanto; in un batch da 100, circa 1,15 volte.
- Scenario Alice→Bob→Carla (1 `ENTRY` + 2 `XFER`, autopubblicati): ≈ 1 395 vB, più le eventuali uscite.

### 5.2 Chi paga e perché `[INF]`

| Ruolo | Chi paga | Ricavo | Costi e rischi | Incentivo a censurare |
|---|---|---|---|---|
| Utente che autopubblica | l'utente, da un UTXO proprio | — | fee BTC; rivela il pagatore (FC-FEE-1) | — |
| Relayer | il relayer anticipa la fee BTC; l'utente lo rimborsa con fee interna nel bene del pool | margine | variazione del fee rate fra preventivo e inclusione (RBF/CPFP); scorte nel bene del pool da riconvertire con uscite visibili; copia del record da parte di terzi se la fee non è legata alla chiave del relayer (T10); esposizione legale (§6) | alto: non vede il contenuto, quindi per ridurre il rischio legale può chiedere KYC o filtrare per IP |
| Sequencer | utenti via fee interna | margine + risparmio di batch (176 contro 465 vB) | costo di prova, disponibilità dei dati su L1, ingresso forzato per G4 | alto, e controlla anche l'ordine |
| Indexer | nessun meccanismo nel protocollo | abbonamento, donazioni | banda e carico da spam; il pagamento dell'abbonamento è a sua volta un'identità | medio: può omettere record a un client |
| Custode / emittente | utenti (fee di custodia, spread) | fee, rendimento sulla riserva | conformità (MiCA, AMLR, FinCEN), prova di riserva, rischio di furto | alto e in parte obbligatorio (AML sulle uscite) |

Sostenibilità tra 1 e 100 sat/vB:
- A 1 sat/vB un relayer con margine di 100 sat per record e 1 000 record al giorno incassa ≈ 44 $/giorno: insufficiente a coprire costi fissi e rischio legale.
- A 100 sat/vB l'utente paga 7,7-20,6 $ per record.
- Il batching riduce il costo per l'utente ma allunga l'attesa e concentra potere nel sequencer.

### 5.3 Spam di record invalidi

Fatti da Bitcoin Core v32.1 `[CODE]`:
- `DEFAULT_MIN_RELAY_TX_FEE{100}` sat/kvB = 0,1 sat/vB;
- `DEFAULT_BLOCK_MIN_TX_FEE{1}` sat/kvB;
- `MAX_STANDARD_TX_WEIGHT{400'000}` (`src/policy/policy.h` righe 36-70);
- `MAX_BLOCK_WEIGHT{4'000'000}` (`src/consensus/consensus.h` riga 15).

Microbenchmark `[REPL]` (Apple M4, Node 24 / OpenSSL, mediana di 5 ripetizioni; `sim/results/scan_bench.csv`):
- X25519 ECDH con parsing della chiave: 18,6 µs;
- ECDH secp256k1 via OpenSSL: 304 µs (non libsecp256k1, quindi un limite superiore);
- SHA-256 + rifiuto ChaCha20-Poly1305 su 100 B: 4,2 µs.

Il tempo di verifica della prova non è misurato: scenari 1, 5 e 50 ms, da sostituire con le misure di D.

| Record | Verifica | Invalidi per blocco pieno | BTC per blocco a 0,1 / 1 / 10 sat/vB | CPU per client per blocco | CPU al giorno se ogni blocco è pieno | CPU per BTC speso a 1 sat/vB |
|---|---|---:|---|---:|---:|---:|
| 688 B | 1 ms | 5 763 | 0,001 / 0,01 / 0,1 | 6,0 s | 0,24 h | 603 s |
| 688 B | 5 ms | 5 763 | idem | 29,1 s | 1,16 h | 2 908 s |
| 688 B | 50 ms | 5 763 | idem | 288 s | 11,5 h | 28 845 s |
| 1 696 B | 5 ms | 2 338 | idem | 11,8 s | 0,47 h | 1 180 s |
| 5 496 B | 50 ms | 721 | idem | 36,1 s | 1,44 h | 3 611 s |

Conseguenze:
- Con verifiche lente e prove piccole l'asimmetria favorisce l'attaccante.
- Riempire tutti i blocchi di un giorno costa ≥ 0,144 BTC a 0,1 sat/vB, solo se nessuno compete per lo spazio.
- Il ripristino da zero rielabora tutto lo spam storico (G2).
- Delegare la verifica a un indexer sposta il costo sull'indexer ma introduce fiducia.

Contromisure da valutare (B, D): controlli economici prima della prova, limiti di formato, verifica in batch, prova aggregata per blocco da un sequencer sostituibile.

## 6. Obblighi normativi applicabili ai servizi (mappatura, non consulenza)

**Metodo.** Due sotto-agenti di F hanno letto le fonti primarie (elenco in `sources.md`). F ha riletto personalmente gli estratti marcati ✔ (`logs/02-legal-spotcheck.log`, copie in `logs/legal-evidence/`).

**Limiti di accesso**
- EUR-Lex: sfida anti-bot. Testi letti da `publications.europa.eu/resource/celex/...` (stesso testo della GU UE).
- Normattiva e Gazzetta Ufficiale non raggiungibili: testi italiani letti da copie della GU su un sito secondario, confermati da documenti Banca d'Italia/UIF/Consob.
- justice.gov e rechtspraak.nl bloccati: stato ricavato dagli atti dei tribunali dove possibile.

**Ruoli**: REL relayer, SEQ sequencer, CUS custode, ISS emittente di credito riscattabile, WEB interfaccia, DEV sviluppatore non custodiale.

### 6.1 Unione europea

| Norma | Articolo | Data | Ruoli | Contenuto |
|---|---|---|---|---|
| MiCA, Reg. (UE) 2023/1114 (GU L 150, 9.6.2023) | art. 3(1)(16), (17), (26) | si applica dal 30.12.2024 (art. 149) | REL, SEQ, CUS | definizioni di servizi per cripto-attività, custodia per conto dei clienti, trasferimento per conto di terzi |
| MiCA | art. 59 | transitorio UE chiuso il 1.7.2026 (ESMA75-113276571-1679) | REL, SEQ, CUS, WEB | serve l'autorizzazione per prestare servizi per cripto-attività nell'UE |
| MiCA | art. 76(3) ✔ | — | ISS (se quotato) | vietata l'ammissione di cripto-attività con funzione di anonimizzazione integrata, salvo identificazione di titolari e storia |
| MiCA | considerando 22 ✔, 83 ✔ | — | DEV, REL, SEQ | fuori ambito i servizi "in a fully decentralised manner without any intermediary" e i fornitori di wallet non custodiali |
| MiCA | titolo III (ART), art. 48 (EMT) | dal 30.6.2024 | ISS | credito riscattabile in una valuta ufficiale = EMT, riservato a enti creditizi/IMEL. Credito riscattabile in BTC: classificazione **non chiarita** da fonti ufficiali; la risposta EBA alla revisione MiCA (24.9.2026) cita i token "wrapped" come problema di classificazione |
| AMLR, Reg. (UE) 2024/1624 | art. 79(1) ✔; art. 2(1)(25) ✔ | dal 10.7.2027 (art. 90 ✔) | CUS, REL, SEQ se CASP | vietati i conti che consentono anonimizzazione o "increased obfuscation of transactions, including through anonymity-enhancing coins"; il considerando 160 esclude i fornitori di software/wallet self-hosted senza controllo |
| AMLR | art. 40, 19(3) | dal 10.7.2027 | CUS, REL | misure sugli indirizzi self-hosted; CDD sulle operazioni occasionali ≥ 1 000 EUR |
| TFR, Reg. (UE) 2023/1113 | art. 14(5), 16(2); considerando 17 | dal 30.12.2024 | CUS, REL, SEQ se CASP | sopra 1 000 EUR verifica che l'indirizzo self-hosted sia del cliente; "privacy wallets, mixers or tumblers" ad alto rischio; EBA/GL/2024/11 |
| EBA/GL/2024/01 | 21.3(d)(iv) ✔, 21.5(b)(xiv)-(xv) | dal 30.12.2024 | CUS, REL | mixer/tumbler e "anonymity-enhancing activities" aumentano il rischio; tra le funzioni di anonimato citate anche le prove a conoscenza zero non interattive |
| AMLD6, Dir. (UE) 2024/1640; AMLA, Reg. (UE) 2024/1620 | — | recepimento 10.7.2027; AMLA dal 1.7.2025 | tutti, indirettamente | — |

Nessun testo ufficiale UE trovato su relayer o sequencer in quanto tali.

### 6.2 Italia

| Norma | Articolo | Data | Ruoli | Contenuto |
|---|---|---|---|---|
| D.Lgs. 129/2024 (GU n. 215 del 13.9.2024) | art. 3 | in vigore dal 14.9.2024 | tutti i CASP | Consob, sentita Banca d'Italia, autorizza i CASP; Banca d'Italia per gli EMT |
| idem | art. 30 | idem | REL, SEQ, CUS, ISS, WEB | abusivismo: reclusione da sei mesi a quattro anni, multa da 2 066 a 10 329 euro |
| idem | art. 4, c. 11 | idem | WEB | ordini a provider, hosting, motori di ricerca e interfacce online (oscuramento) |
| idem | art. 45 (modificato dal D.L. 95/2025) | transitorio chiuso il 30.6.2026 | ex VASP | comunicato congiunto Banca d'Italia-Consob del 30.6.2026 ✔: 8 CASP autorizzati + 1 notifica bancaria |
| D.Lgs. 231/2007, modificato dal D.Lgs. 204/2024 (GU n. 303 del 28.12.2024) | art. 3, c. 2, lett. v-bis; art. 16-bis | dal 30.12.2024 | CUS, REL, SEQ, WEB se CASP | i CASP sono intermediari finanziari ai fini antiriciclaggio; rischio degli indirizzi auto-ospitati; abrogate le lett. ff) e ff-bis) |

### 6.3 Stati Uniti (federale)

| Norma | Punto | Data | Ruoli | Contenuto |
|---|---|---|---|---|
| 31 CFR 1010.100(ff)(5) | (i)(A), (ii)(A) | in vigore (eCFR 2026-12-14) | REL, SEQ, CUS, ISS, WEB | trasmissione di denaro "by any means"; esenzione per chi fornisce solo comunicazione o accesso alla rete |
| 18 U.S.C. § 1960 | (b)(1)(A)-(C) | invariato dal 2006 | tutti | trasmissione senza licenza, senza registrazione § 5330, o con fondi di provenienza criminale nota |
| FinCEN FIN-2019-G001 ✔ | §4.5.1(a)-(b), §4.2, §4.4, §5.2.2 | 9.5.2019 | REL, SEQ, CUS, DEV, WEB | il fornitore di servizi di anonimizzazione è money transmitter; il fornitore di software di anonimizzazione no |
| FinCEN Section 311 "CVC mixing" | 88 FR 72701 | **ritirata il 6.10.2026** ✔ (91 FR 63513) | CUS, ISS | — |
| Memo DAG Blanche ✔ | §I, nota 2 | 7.4.2025 | tutti | "will no longer target ... mixing and tumbling services, and offline wallets" per gli atti degli utenti; § 1960(b)(1)(C) escluso dalla politica |
| Discorso Galeotti (DOJ) | — | 21.8.2025 | DEV, REL, SEQ | nessuna nuova accusa § 1960(b)(1)(C) per software davvero decentralizzato e non custodiale; non vincolante |
| GENIUS Act, Pub. L. 119-27 ✔ | §2(7)(B), §2(22), §3, §4 | 18.7.2025; efficacia 18.1.2027 (regole finali OCC/FDIC) | ISS | stablecoin di pagamento riscattabile per un importo fisso in valuta nazionale; esclusa "an immutable and self-custodial software interface"; un credito riscattabile in BTC non vi rientra in modo evidente |
| CLARITY Act, H.R. 3633 ✔ | §604 della versione Senato (BRCA) | Camera 17.7.2025; cloture al Senato respinta 49-50 il 15.9.2026 | DEV, REL, SEQ | **non è legge**; S.3611 solo assegnato in commissione |
| OFAC, Tornado Cash | designazioni 8.8.2022 e 8.11.2022; revoca 21.3.2025 | — | tutti | assente dalla lista SDN al 2026-12-16; Semenov ancora listato |

### 6.4 Precedenti giudiziari (stato al 2026-12)

| Caso | Fonte | Stato |
|---|---|---|
| US v. Roman Storm, S.D.N.Y. 1:23-cr-430 | RECAP Dkt 224 ✔, 300 ✔, 313 ✔ | 6.8.2025: colpevole solo del capo 2 (cospirazione per trasmissione senza licenza, §371 / §1960(b)(1)(C)); giuria bloccata su riciclaggio e IEEPA. Rule 29 pendente al 5.12.2026. Nuovo processo sui capi 1 e 3 il **26.4.2027**. Nessuna condanna inflitta, nessuna grazia al 14.12.2026. Il governo lo descrive come chi ha sviluppato "the user interface and relayer network" |
| US v. Rodriguez e Hill (Samourai), S.D.N.Y. 1:24-cr-82 | Dkt 118, 143, 163 ✔ | dichiarazioni di colpevolezza ~30.7.2025; Hill 48 mesi ✔, Rodriguez 5 anni (comunicato DOJ estratto da motore di ricerca); rinuncia all'oggetto §1960(b)(1)(B) citando il memo Blanche; nessun appello in RECAP, nessuna grazia al 14.12.2026 |
| US v. Sterlingov (Bitcoin Fog), D.C. Cir. 24-3161 | opinione ✔ | confermate condanna e pena di 150 mesi il 25.9.2026 |
| Van Loon v. Treasury, 5th Cir. 23-50669 | opinione 26.11.2024; W.D. Tex. Dkt 110-111 | gli smart contract immutabili non sono "property"; designazione annullata con sentenza definitiva (28.4.2025); il registro dei relayer, mutabile, non è stato deciso |
| Pertsev, Rechtbank Oost-Brabant | ECLI:NL:RBOBR:2024:2069 (solo indice di ricerca) | 14.5.2024, 64 mesi; appello **non verificato** |

### 6.5 Mappatura per ruolo `[INF]`

| Ruolo | UE / Italia | USA |
|---|---|---|
| Relayer | possibile "servizio di trasferimento" (MiCA art. 3(1)(26)); nessuna fonte specifica | rischio money transmitter se accetta e trasmette valore; esenzione (ff)(5)(ii)(A) se fornisce solo comunicazione; caso Storm |
| Sequencer | come il relayer, più il controllo dell'ordine | come il relayer |
| Custode | CASP (art. 59, art. 75); AMLR art. 79 dal 10.7.2027; TFR | MSB (FIN-2019-G001 §4.2.1); registrazione § 5330 |
| Emittente di credito | EMT se riscattabile in valuta; in BTC non chiarito; art. 30 D.Lgs. 129/2024 | GENIUS Act se riscattabile in valuta nazionale |
| Interfaccia web | MiCA art. 3(1)(38); oscuramento (art. 4 c. 11 D.Lgs. 129/2024) | FIN-2019-G001 §4.4 |
| Sviluppatore non custodiale | MiCA considerando 22 e 83; AMLR considerando 160 | FIN-2019-G001 §4.5.1(b); memo Blanche; Galeotti; Storm e Samourai mostrano che i procedimenti restano possibili |

Altre giurisdizioni, solo segnalate e lette dal sotto-agente:
- Regno Unito: MLRs 2017 reg. 14A; FSMA (Cryptoassets) Regulations 2026, SI 2026/102, in vigore dal 25.10.2027 secondo la pagina FCA aggiornata all'1.12.2026.
- Svizzera: FINMA Guidance 06/2024 sugli stablecoin.

## 7. Utilità per l'utente finale

1. "Se ricevi e spendi entro pochi minuti, chi guarda la blockchain può collegare i due pagamenti."
2. "Se paghi la commissione Bitcoin con i tuoi soldi, la commissione porta il tuo nome."
3. "Se ritiri esattamente quello che hai messo dentro, l'importo ti tradisce."
4. "Se nel sistema ci sono poche persone, nascondersi tra loro è facile da smascherare."
5. "Ritirare sullo stesso indirizzo da cui hai depositato, o unire dopo i soldi ritirati, annulla la privacy."
6. "Se il tuo portafoglio chiede a un server 'ci sono pagamenti per me?', quel server impara quali sono i tuoi."
7. "Chi ruba la tua chiave di lettura vede tutti i tuoi pagamenti passati, anche se non può spenderli."
8. "Chi ti paga sa quanto ti ha dato e quando: se esci subito dopo, può riconoscerti."
9. "Se la matematica che protegge il sistema viene indebolita, qualcuno potrebbe stampare soldi falsi indistinguibili da quelli veri; te ne accorgeresti solo quando non riesci più a ritirare."
10. "Aspettare il prossimo gruppo di pagamenti protegge, ma rende il pagamento più lento."

## 8. Divergenze attese

| Ruolo | Divergenza | Esperimento |
|---|---|---|
| D | Groth16 su BN254 | FC-FORGE-1; verifiche misurate contro FC-DOS-1 |
| C, E | "il relayer dà privacy al pagatore" | P4 e T15 |
| A, B | "due lettori concordano" come prova di sicurezza | T18 |
| E | uscita senza fiducia con bridge ottimistico o federazione | T17 |
| B | indexer neutro | FC-COL-2 |
| Coordinatore | privacy come proprietà binaria | ogni affermazione con l'AS effettivo misurato e lo scenario |

## 9. Domande aperte e limiti

- Tempi di verifica delle prove reali (D) e dimensioni misurate dei record (A/E): i numeri del §5 sono parametrici.
- Propagazione in v32.1 delle tx con inscription e filtri dei miner: non verificati (competenza di A).
- Il simulatore non modella rete, indexer, ora del giorno, pool multi-asset.
- Fonti legali: accessi diretti falliti come al §6; appello Pertsev non verificato; RECAP aggiornato fino al 5.12.2026 (Storm) e al 4.8.2026 (Samourai).
- `projects.csv` contiene solo l'intestazione: nessun progetto analizzato da F in questa ondata.

## Opportunità

1. **Avviso di privacy calibrato nel wallet.** Prima di pubblicare, il wallet stima con dati pubblici già scaricati la probabilità che un'uscita venga collegata (il modello calibrato del simulatore) e propone "attendi N ore" o "usa il relayer". F non conosce wallet di pool schermati che lo facciano `[MEM-non verificato]`.
   - Primo ostacolo: la calibrazione richiede un modello del comportamento della popolazione; se è sbagliato, rassicura a torto.
   - Esperimento: nel simulatore, politica "ritarda finché l'AS stimato ≥ soglia", misurando top-1 e attesa media rispetto a un ritardo fisso.
   - Effetto per l'utente: una scelta esplicita tra velocità e privacy.
2. **Turnstile pubblico con limite di velocità delle uscite, verificabile da qualunque lettore** (anche uno basato su ord). Ogni lettore calcola Σ ingressi − Σ uscite per asset e si ferma se il valore diventa negativo; un tetto di uscite per blocco limita quanto un falsificatore estrae prima che l'anomalia sia visibile.
   - Primo ostacolo: il tetto rende le uscite lente e un attaccante può occuparlo (griefing).
   - Esperimento: T18 con tetto variabile e coda di uscite sotto spam, misurando la perdita massima e l'attesa degli utenti onesti.
   - Effetto per l'utente: ritiri a volte in coda, in cambio di un danno massimo noto in caso di rottura crittografica.
