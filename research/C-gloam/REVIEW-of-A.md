# C rivede A — revisione incrociata A↔C (2026-12-16)

## Ambiente

- **Nodo**: Bitcoin Core v32.1.0 regtest, rpc 18503, p2p 18513, `-listen=0 -connect=0`. Verificato `chain: regtest` (`logs/review-A/00_bootstrap.json`); fermato a fine lavoro, altezza 128 (`99_final_state.json`).
- **ord**: 0.29.2, istanza mia su 127.0.0.1:18523 con datadir `ord-data`, fermata a fine lavoro.
- **Codice**: tutto mio (`review-A-scripts/`): serializzazione, tweak taproot, sighash BIP341, reader. Da `third_party/bips/bip-0340/reference.py` uso solo le primitive di curva e Schnorr. Nessun file di A è stato usato o modificato.
- **Controllo del mio sighash**: Core ha accettato spese key-path con hash_type 0x00, 0x01, 0x81 e 0x83; la vsize coincide con quella del nodo (`01_selftest_keypath.json`).
- **Chiavi**: effimere, mai scritte su disco.

## 1. Verifiche indipendenti

**(a) Relayer con `SINGLE|ANYONECANPAY` — confermata** `[REPL]` `10_single_acp.jsonl`
- Il relayer finanzia il commit verso il leaf dell'utente. L'utente firma il reveal con 0x83.
- Il reveal da solo, a fee 0, è rifiutato: "min relay fee not met, 0 < 21".
- Il relayer aggiunge input e resto dopo la firma: witness dell'utente invariato; txid da `c9e2d9f0…` a `54ea15e9…`; accettato e minato all'altezza 112.
- Un byte dell'envelope alterato → "Witness program hash mismatch", sia nel mempool sia con `generateblock`.
- Il relayer abbassa l'output dell'utente da 1000 a 330 sat → "Invalid Schnorr signature", sia nel mempool sia con `generateblock`.
- In più: il relayer può riordinare gli input, se l'output dell'utente si sposta allo stesso indice. Accettato: SINGLE lega la coppia input/output con lo stesso indice, non la posizione.

**(b) Package 1p1c: reveal a fee 0 con output P2A e figlio CPFP — confermata**, in versione 2 e 3 `[REPL]` `20_p2a_1p1c.jsonl`
- Reveal da solo: "min relay fee not met".
- `submitpackage`: "success".
- Reveal e figlio minati nello stesso blocco (altezze 114 e 116).

**(c) Caso discriminante — confermata** `[REPL]` `30`–`34`
- Blocco 118, creato con `generateblock` in ordine fisso, contiene:
  - E1: envelope ord con prova giocattolo valida;
  - E2: envelope ord con prova casuale;
  - E3: replay del corpo di E1;
  - E4: envelope generico con prova casuale.
- Core le ha minate tutte.
- ord ha indicizzato E1, E2 ed E3 come #0, #1, #2 con `charms: []`; per E4 e per l'OP_RETURN (blocco 120) non mostra nulla.
- Il mio reader: E1 ACCEPT, E2 REJECT invalid-proof, E3 REJECT duplicate-nullifier, E4 e OP_RETURN REJECT invalid-proof.
- Errore mio, registrato nel log: il primo OP_RETURN usava l'opcode diretto 0x64 per 100 B. Il mempool lo ha rifiutato ("scriptpubkey"), ma `generateblock` lo ha minato: la standardness degli output è solo policy.

**(d) Pareggio witness/OP_RETURN e costo del batch — confermata esattamente** `[REPL]` `40`, `41`
- Scansione da 150 a 300 B, con vsize misurata dal nodo: la prima taglia in cui commit+reveal costa meno dell'OP_RETURN è **218 B** (generico) e **227 B** (ord).
- A 256 B: 382 / 350 / 357 vB, uguale al §5.1 di A.
- Batch di record da 256 B con prefisso di 2 B: K = 1, 2, 8, 32 → 350, 415, 804, **2.361 vB (73,8 vB/record)**. Senza prefisso: 73,3.

**(e) Tabella §5.4 — confermata per i vB, con una precisazione su TRUC** `[REPL]` `41_batch_and_54.*`
- Pagamento singolo per payload 592 / 2.480 / 4.496 / 8.592 / 59.400 / 152.400 B:
  - totale: 434 / 909 / 1.416 / 2.446 / 15.221 / 38.606 vB;
  - reveal: 280 / 755 / 1.262 / 2.292 / 15.067 / 38.452 vB;
  - identici ad A.
- Limite TRUC 1p1c: 3.456 B → 1.000 vB, accettato; 3.457 B → "too big: 1001 > 1000".
- Groth16 in batch, K = 32: 158,3 vB per pagamento.
- Numero massimo di record per reveal: 668 accettati, 669 "tx-size". Per 59,4 KB: K = 6 sì, 7 no. Per 152,4 KB: K = 2 sì, 3 no.
- **Precisazione**: il tetto di 1.000 vB vale per un figlio TRUC di un genitore TRUC **non confermato**. Con il commit v3 già confermato, un reveal v3 da solo passa fino a 10.000 vB:
  - 8.592 B (2.292 vB) accettato;
  - 38.000 B (9.686 vB) accettato;
  - 40.000 B → "10189 > 10000".
- Quindi la frase "solo Groth16 e Halo2-KZG entrano in un reveal TRUC" (§0, §5.4, §12) vale solo se il commit non è confermato. Le tabelle in sat sono vB × tariffa: con i vB confermati reggono aritmeticamente, ma non le ho ricalcolate riga per riga.

**(f) Malleabilità degli argomenti dello stack — confermata** `[REPL]` `50`, `51`
- Stesso txid `282eee77…`; wtxid `eeab27d9…` contro `29333a9d…`; entrambe le versioni accettate da sole.
- La seconda è rifiutata ("txn-same-nonwitness-data-in-mempool") solo dopo che la prima è entrata nel mempool.
- `generateblock` ha minato la variante del terzo (wtxid `29333a9d…`).

## 2. Cosa A non ha considerato (punto di vista di C)

1. **La fee del relayer può rivelare l'importo e raggruppare gli utenti.** Se fee e destinatario sono campi in chiaro:
   - una fee percentuale rivela l'importo: L2BEAT lo dice di Hinkal, "the fee reveals roughly the amount" `[TERZI]`;
   - un relayer con identità fissa raggruppa i propri utenti.
   - Proposta: fee fissa per classe di record, pagata come nota privata alla chiave schermata del relayer (modello RAILGUN, commitment nella prova). Costo: +1 output, circa +40–70 vB `[INF]` con il modello di A (+25 vB ogni 100 B).
2. **Chi finanzia il commit.** Nella variante SINGLE|ACP gli input del commit sono pubblici.
   - Se li fornisce il wallet dell'utente, il record è collegato ai suoi BTC. Deve finanziarli il relayer, come nel mio test a1.
   - L'output 0 del reveal dovrebbe andare al relayer o essere assorbito nella fee. Non deve creare un UTXO dell'utente, che lo collegherebbe quando lo spende.
3. **Identità del record.** A propone ID = (txid, indice dell'envelope) (§12.5). Ma il txid lo decide il relayer (`c9e2…` → `54ea…`), e una copia del record può comparire in un'altra transazione.
   - Il wallet deve seguire i propri record per nullifier o commitment, non per txid.
   - Nell'esperimento dell'Opportunità 1 di A, una copia con un destinatario della fee diverso da quello vincolato va rifiutata come **prova invalida**, non come nullifier duplicato. Se arriva prima, non deve consumare il nullifier: l'applicazione deve essere atomica.
4. **Costo per il destinatario.**
   - F = 400 B con "note cifrate da 120 B" esclude la cifratura post-quantum: un'intestazione ibrida in stile Gloam pesa 1.167 B per nota `[CODE]`. Con 2 note il payload Groth16 sale a circa 2,9 KB, cioè ~1.007 vB in totale e ~853 vB di reveal `[INF]`: ancora dentro il limite TRUC.
   - CPU per tentativo, misurata in `logs/repl_scan_bench.txt` `[REPL]`: X25519 16,6 µs, P-256 32,5 µs, ML-KEM-768 15,3 µs. Per 1 milione di note: ~17 s in modo classico, ~50 s ibrido.
   - Il costo dominante resta il download dei blocchi completi, perché i record non sono nei filtri BIP158 (§9 di A).
   - A non quantifica la scansione e non propone view tag.
5. **Query del wallet.** Interrogare Electrum, Esplora o ord per indirizzo di commit o per inscription ID rivela l'interesse: ogni record ha un indirizzo di commit unico.
   - Lo schema che protegge è quello di Gloam e Privacy Pools: scaricare **tutti** i record del protocollo.
   - Su Bitcoin un mirror può servirli con il ramo merkle del wtxid fino al witness commitment della coinbase: dimostra l'inclusione, non la completezza.
   - Un nullifier omesso è un problema di sicurezza per il validatore (doppia spesa accettata). Un pagamento omesso è solo un ritardo per il destinatario.
6. **Note al portatore.** Se la nota non vincola la chiave del destinatario (caso Gloam), Bob deve ripubblicarla: ~+434 vB per ogni pagamento ricevuto nello scenario Groth16 `[INF]`.
7. **BN254.** A non l'aveva verificata; io sì: avviso EF del 2026-12-06 ed eprint 2026/2831 di Botrel, con BN254 ≈ 2^95.4 e BLS12-381 ≈ 2^120.4 istruzioni e nessuna rottura pratica `[TERZI]`. Groth16 su BLS12-381 regge come riferimento, ma anche il suo margine è sceso.

## 3. Divergenze tra i due REPORT

| Tema | C | A | Evidenza decisiva | Esito |
|---|---|---|---|---|
| Fee pagata con CPFP/anchor | §4.4: "non risolve" | funziona | test (a) e (b) | **C sbagliava**; corretto in U6 |
| Hash dell'intero payload nella prova | proposto | circolare | §3.6 di A | **C sbagliava**; corretto |
| Prova PQ da 152 KB | ≈37,5 kvB stimati | 38.606 vB misurati | (e) | vale A |
| Reveal TRUC | — | ≤ 3,4 KB | e3: fino a 10.000 vB con commit confermato | A da precisare |
| ID del record | per nullifier | per txid | a1: txid cambiato dal relayer | da integrare; esperimento: due copie in due tx, due lettori devono convergere (B/F) |
| G3 e ord | client o lacuna; validatore indipendente | uguale | (c) | accordo |

## 4. Giudizi sulle conclusioni di A

| Conclusione | Giudizio |
|---|---|
| §2 mappa byte e ID | solida (coerente con la mia serializzazione e con ord `<txid>i0`; mappa non rifatta) |
| §3 sighash e relayer | solida (a, f) |
| §3.6 circolarità | solida |
| §4 regole: 400k WU, TRUC, P2A, 1p1c, envelope | solida; il resto (80 B nello stack, annex, dust, cluster, OP_RETURN 100k) plausibile, non rifatto |
| §4 propagazione | plausibile |
| §5.1–5.2 costi e pareggio | solida |
| §5.3 altre tecniche | plausibile |
| §5.4 vB | solida; la conclusione TRUC va precisata |
| §6 batch generico | solida; altri modi plausibili |
| §7 caso discriminante | solida |
| §8 G5 e recursion | plausibile |
| §9 pruning e BIP158 | plausibile |
| §10 BIP-110 | da verificare (stampa; compito di E) |
| §12 raccomandazione | plausibile; va integrata con i punti 1–5 della sezione 2 |

## Limiti

- Prova giocattolo (SHA256), non ZK.
- Un solo nodo: nessuna propagazione testata.
- Mappa byte e tabelle in sat non rifatte riga per riga.
- Script in `review-A-scripts/`; log in `logs/review-A/`.
