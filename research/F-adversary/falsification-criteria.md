# Criteri di falsificazione — F, v0.1 (2026-12-16)

Fissati prima di leggere le proposte di A–E. Ogni criterio ha la forma: **"l'affermazione X è falsa se l'avversario Y, con i dati Z, ottiene W con probabilità superiore a P rispetto alla baseline B"**. Un criterio non soddisfatto non chiude il progetto: obbliga a riscrivere l'affermazione con il valore misurato.

## 0. Baseline e regole statistiche

| Baseline | Definizione | Uso |
|---|---|---|
| B0 — BTC trasparente | gli stessi pagamenti fatti con tx Bitcoin normali; l'osservatore vede input (cluster del pagatore), output, importi | tetto della perdita: ogni sistema deve stare sotto B0 su ogni dimensione che dichiara privata |
| B1 — pool ideale | l'osservatore vede ingressi/uscite e record ma il suo posteriore sui candidati è uniforme (nessuna fuga oltre all'esistenza dell'evento) | pavimento: nessun sistema reale lo raggiunge; misura la distanza |
| B2 — ipotesi casuale | indovinare a caso tra due ipotesi (vantaggio 0) | test di indistinguibilità |

Regole comuni:
- **Vantaggio** di un distinguitore = |accuratezza − 0,5| su due classi bilanciate. Soglia di falsificazione: vantaggio > 0,02 con intervallo di confidenza al 95% che non contiene 0,02 (servono ≥ 5 000 campioni per classe; con meno campioni il test è "inconcludente", non "superato").
- **Collegamento**: per ogni evento bersaglio (prelievo, record) l'avversario produce un posteriore sui candidati. Metriche: top-1, precisione e richiamo a soglia 0,5 e 0,9, AS effettivo = exp(entropia). Confronto con B1: `AS_eff / AS_ideale` e `top-1 − 1/AS_ideale`.
- **Scenari di riferimento** per la seconda ondata (dati sintetici): N ∈ {100, 1000}, relayer 100%, ritardo medio 6 h, importi liberi; e lo scenario sfavorevole: relayer 0%, ritardo 10 min. Seed fissati; almeno 3 seed.
- Un risultato su mock o su verificatore fittizio non vale come evidenza per i criteri contrassegnati "ZK reale".

---

## 1. Garanzie G1–G5

| ID | Affermazione sotto esame | Avversario / condizione | Dati | È falsa se | Prova minima richiesta |
|---|---|---|---|---|---|
| FC-G1-1 | "Tutto il necessario è nei blocchi, nessun server di consegna" | nessun servizio attivo (relayer, indexer, HTTP spenti) | nodo Core v32.1 regtest + backup del destinatario | il destinatario non rileva o non riesce a spendere un pagamento ricevuto; **un solo byte necessario fuori dai blocchi basta** | log di un ripristino con rete isolata, elenco dei byte letti e loro posizione (txid:vin:witness index / vout) |
| FC-G1-2 | idem, pagamento asincrono | Bob offline durante il pagamento | coordinata pubblica di Bob già nota | Alice ha bisogno di un messaggio di Bob fuori catena per pagare (salvo coordinata già pubblicata) | trascrizione dei messaggi del protocollo con canale per ciascuno |
| FC-G1-3 | "Compatibile ord" | ord 0.29.2 standard | blocchi regtest | ord non indicizza il record come inscription con gli stessi byte di contenuto (o ID diverso da quello dichiarato) | output di `ord` sullo stesso regtest, hash dei byte |
| FC-G2-1 | "Due ricostruzioni indipendenti concordano" | due implementazioni con codice distinto | stessi blocchi | radice, insieme dei nullifier o offerta differiscono in qualunque blocco, inclusa una reorg | confronto blocco per blocco, hash dello stato |
| FC-G2-2 | "Il beneficiario ricostruisce note e prove di appartenenza dal backup" | cache cancellata | backup dichiarato + blocchi dalla genesi del protocollo | non ricostruisce tutte le note spendibili o i percorsi Merkle; elencare i byte mancanti | test di ripristino da zero (T13) |
| FC-G2-3 | "Funziona con un nodo pruned" | nodo con `-prune` | blocchi recenti | il ripristino richiede blocchi potati senza che la dipendenza da un archivio sia dichiarata | test con prune minimo |
| FC-G2-4 | "Ripristino praticabile" | spam avversario (FC-DOS) | un anno di record invalidi a 0,1 sat/vB | il tempo di ripristino sull'hardware di riferimento supera il valore dichiarato o 24 h | misura + estrapolazione dichiarata come tale |
| FC-G3-1 | "Il consenso Bitcoin impedisce la transizione invalida R" | chiunque | una tx valida per Core con record che viola R | Core v32.1 la accetta (`testmempoolaccept` + mining in regtest) e il bene si sposta comunque o lo stato di qualche lettore cambia | tx salvata, esito Core, esito ord, esito client, esito custode |
| FC-G3-2 | "ord e il client concordano sul titolare" | ord standard | stessa tx Runes/inscription | ord assegna il bene a un output diverso da quello che il client considera titolare | output ord + stato client |
| FC-G4-1 | "Uscita senza cooperazione dell'operatore" | relayer/sequencer/custode/coordinatore spenti o ostili da altezza h | backup + blocchi | il titolare non ottiene il bene originario entro tempo T e costo C dichiarati | regtest con operatore fermo; log dell'uscita |
| FC-G4-2 | "Uscita non censurabile" | operatore + miner collusi entro la finestra di contestazione | — | un insieme di soggetti inferiore alla soglia dichiarata blocca l'uscita | analisi + test con miner regtest che esclude la tx |
| FC-G4-3 | "Riserva non spendibile fuori protocollo" | custode | chiavi della riserva | il custode può firmare da solo una spesa della riserva che non corrisponde a un'uscita valida | script della riserva; tentativo in regtest |
| FC-G5-1 | "Specifica, verificatore, parametri e manifest inscrivibili e sufficienti" | macchina pulita | solo ID/txid del manifest | non si recuperano dai blocchi byte che riproducono il verificatore e i vettori di prova (un hash da solo non basta) | ricostruzione da zero, confronto hash |
| FC-G5-2 | "Gli aggiornamenti non catturano il client" | A-DEV | nuovo manifest inscritto | il client adotta nuove regole senza azione esplicita o regola fissata nella versione precedente | test con manifest v2 non autorizzato |
| FC-G5-3 | "Costo una tantum = X" | — | byte effettivi | costo misurato a 1/10/100 sat/vB differisce > 10% da X | tx regtest, vsize del nodo |

## 2. Dimensioni di privacy

| ID | Dimensione | Avversario | Dati | È falsa se | Note |
|---|---|---|---|---|---|
| FC-AMT-1 | Importo | A-CHAIN | tutti i byte pubblici, dimensioni, fee rate, valori degli input di fee, tempi | distinguitore fra record con importo interno 1 e 2^50 (stesso asset, stessa forma) ha vantaggio > 0,02 (B2) | richiede prova ZK reale |
| FC-AMT-2 | Importo | A-CHAIN | formato | la lunghezza o la forma del record dipende dall'importo, o la fee interna è in chiaro e proporzionale all'importo | fallimento deterministico |
| FC-PAY-1 | Pagatore | A-CHAIN | simulatore calibrato sullo scenario di riferimento | top-1 sul pagatore di record `XFER` > 1/AS_ideale + 0,05, oppure AS_eff mediano < 0,5·AS_ideale | va riportato il valore, non solo "superato" |
| FC-PAY-2 | Pagatore | A-NET (Sybil) | prima vista e IP | accuratezza first-spy > 1/n_nodi + 0,05 per record pubblicati dall'utente | salvo obbligo di Tor/relay dichiarato all'utente |
| FC-PAY-3 | Pagatore | A-REL | log del relayer | il relayer collega ≥ 2 record dello stesso utente che ha usato sessioni nuove e Tor, con precisione > 0,5 | — |
| FC-FEE-1 | Commissioni | A-CHAIN | input che paga la fee BTC | l'input appartiene al cluster del pagatore (autopubblicazione): pagatore rivelato con probabilità ≈ 1 | il sistema deve dirlo all'utente o imporre relayer/UTXO dedicati |
| FC-FEE-2 | Commissioni | A-CHAIN | fee rate, `nLockTime`, `nVersion`, `nSequence`, ordine output | distinguitore del software del wallet tra record con vantaggio > 0,02 | — |
| FC-RCV-1 | Destinatario | A-CHAIN | coordinate pubbliche (`KEYREG`) di due candidati | distinguitore "quale dei due ha ricevuto questo record" con vantaggio > 0,02 | view tag, lunghezze, riuso di epk |
| FC-RCV-2 | Destinatario | A-CP (Alice) | la nota inviata a Bob | Alice rileva quando Bob spende quella nota (nullifier calcolabile dal mittente) con probabilità > 1/#spese nel periodo + 0,05 | — |
| FC-BAL-1 | Saldo | A-CHAIN | tutto il pubblico | esiste una quantità pubblica per utente che si aggiorna con il saldo (account, commitment di saldo legato a identità) | — |
| FC-BAL-2 | Saldo | A-IDX | query, eventuale chiave di visione delegata | il client deve consegnare la chiave di visione a un server per funzionare senza dichiararlo | dichiarazione obbligatoria all'utente |
| FC-BAL-3 | Saldo | A-CP Alice + Carla | le note scambiate con Bob | stimano il saldo di Bob meglio di Σ(A→B) − Σ(B→C) (es. leggendo il resto) | — |
| FC-ASSET-1 | Asset | A-CHAIN | come FC-AMT-1 | distinguitore asset A vs asset B dentro il pool con vantaggio > 0,02 | ai bordi l'asset è visibile per costruzione |
| FC-LINK-1 | Collegamento | A-CHAIN | record via relayer | distinguitore "stessi pagatore" vs "pagatori diversi" su coppie di `XFER` con vantaggio > 0,02 | — |
| FC-LINK-2 | Collegamento | A-CHAIN | ingressi, uscite, record | collegamento ingresso→uscita con precisione@0,5 > 0,5 **e** richiamo > 0,05 nello scenario di riferimento | il simulatore di F lo supera già con il modello attuale (vedi REPORT) |
| FC-LINK-3 | Collegamento | A-CP + A-CHAIN | importo e ora del proprio pagamento | Alice indica l'uscita di Bob con top-1 > 1/AS_ideale + 0,05 | — |
| FC-IO-1 | Ingressi/uscite | A-CHAIN (+ A-CUS) | importi e tempi ai bordi | top-1 sui round trip (stesso utente entra ed esce) > 1/AS_ideale + 0,05 | ingressi e uscite sono visibili per costruzione: la falsificazione riguarda la non collegabilità |

## 3. Falsificatore di prove (A-FORGE) — aggiunto su segnalazione del coordinatore

| ID | Affermazione | È falsa se | Prova minima |
|---|---|---|---|
| FC-FORGE-1 | "Solidità di ~128 bit" | la solidità poggia su una curva il cui costo d'attacco stimato è < 2^100 (BN254: ≈ 2^95,4 istruzioni scalari, ePrint 2026/2831) o su un setup fidato senza cerimonia verificabile | parametri del sistema, curva, fonte della stima |
| FC-FORGE-2 | "Il conio dal nulla viene rilevato" | con un verificatore reso volutamente non solido nel test (accetta una prova specifica invalida), il client accetta un `EXIT` che porta Σ uscite > Σ ingressi + emissioni dichiarate senza fermarsi né segnalare | test T18 |
| FC-FORGE-3 | "La perdita massima è limitata a L" | nel test T18 il falsificatore estrae più di L prima dell'allarme | importo estratto vs L |
| FC-FORGE-4 | "Due ricostruzioni concordi certificano lo stato" | le due implementazioni concordano anche sullo stato falsificato (atteso): l'affermazione va ridotta a "determinismo", non "correttezza" | T18 eseguito su entrambe |
| FC-FORGE-5 | "Il sistema di prova si può sostituire" | non esiste un'altezza di deprecazione nel manifest né un percorso di migrazione delle note | manifest + test di migrazione |

## 4. Negazione del servizio e spam

| ID | Affermazione | È falsa se | Riferimento numerico |
|---|---|---|---|
| FC-DOS-1 | "Lo spam costa all'attaccante più di quanto costa ai client" | i secondi di CPU che ogni client spende per rifiutare record invalidi, per BTC speso dall'attaccante a 1 sat/vB, superano 1 000 s/BTC, oppure un blocco pieno di record invalidi richiede > 15 s sull'Apple M4 di riferimento (≈ 60 s, cioè il 10% dell'intervallo medio fra blocchi, su un dispositivo 4 volte più lento: soglia scelta da F, modificabile ma da fissare prima della misura) | modello F: 603 s/BTC e 6 s/blocco con verifica da 1 ms (supera); 2 908 s/BTC e 29 s/blocco con 5 ms (fallisce); 28 845 s/BTC e 288 s/blocco con 50 ms (fallisce) (`sim/results/econ_spam.csv`) |
| FC-DOS-2 | "Il lavoro per record è limitato" | un record può dichiarare più input/output o una prova più grande del massimo fissato, aumentando il lavoro di rifiuto oltre 10× il record minimo | limiti di formato |
| FC-DOS-3 | "Il ripristino resta praticabile sotto spam" | come FC-G2-4 | — |

## 5. Collusioni

| ID | Coalizione | È falsa l'affermazione "nessun singolo operatore può deanonimizzare" se |
|---|---|---|
| FC-COL-1 | A-CHAIN + A-REL | i log del relayer (IP, orario, sessione) più la chain collegano un record a un IP con precisione > 0,5 per utenti che seguono le istruzioni del wallet |
| FC-COL-2 | A-CHAIN + A-IDX | l'indexer identifica le note di un client senza ricevere la chiave di visione con precisione > 0,5 (es. dalle query per altezza o per ID) |
| FC-COL-3 | A-CHAIN + A-CUS | il custode collega ingresso e uscita dello stesso cliente meglio di FC-IO-1 |
