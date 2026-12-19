# Modello delle minacce — F (valutazione indipendente), v0.1

Data: 2026-12-16 (UTC). Autore: F. Stato: fissato **prima** di leggere i lavori di A–E (regola d'indipendenza del mandato). Si applica a tutte le architetture del mandato §3; dove un avversario non esiste in un'architettura (es. nessun custode in A2), la riga resta e vale "non applicabile, verificare che sia davvero assente".

Etichette: `[TEAM]` `[CODE]` `[CHAIN]` `[REPL]` `[INF]` `[MEM-non verificato]` come da carta §3.

---

## 0. Sistema di riferimento (astratto)

Per non dipendere dalle proposte degli altri ruoli descrivo un sistema generico. Ogni proposta concreta dovrà dire come si mappa su queste voci. Le voci che non sa mappare sono già un risultato.

| Elemento | Contenuto | Dove sta |
|---|---|---|
| Record `ENTRY` (shield) | importo e asset in ingresso, origine trasparente (UTXO/Rune/inscription/BTC verso un custode), commitment della nuova nota, nota cifrata | tx Bitcoin, pubblico |
| Record `XFER` (trasferimento interno) | radice ammessa, nullifier degli input, commitment degli output, note cifrate (epk + ciphertext), prova, autorizzazione, campo fee interna | tx Bitcoin, pubblico |
| Record `EXIT` (unshield) | nullifier, importo e asset in uscita, destinazione trasparente, prova | tx Bitcoin, pubblico |
| Record `KEYREG` | coordinata pubblica del destinatario, autenticazione, rotazione | tx Bitcoin, pubblico |
| Ricevute (facoltative) | conferme cifrate | tx Bitcoin o canale separato |
| Tx Bitcoin portante | input che pagano la fee (UTXO di qualcuno), output di resto, postage, `nVersion`, `nLockTime`, `nSequence`, fee rate, peso, posizione nel blocco | pubblico |
| Propagazione | primo nodo che annuncia la tx, IP, orario di prima vista | peer di rete |
| Scansione del wallet | download di blocchi o query a un indexer/server | indexer, ISP |
| Servizi opzionali | relayer (paga la fee BTC), sequencer (batch), custode/bridge (riserva BTC), coordinatore (protocolli a più round), interfaccia web | operatori |

Fatto tecnico che condiziona tutto il modello: i filtri compatti BIP 158 di tipo base contengono solo gli script degli output (esclusi gli `OP_RETURN`) e gli script spesi dagli input; **non indicizzano dati witness né `OP_RETURN`** `[CODE]` (third_party/bips@c383715, `bip-0158.mediawiki`, sezione "Contents", righe 267-282). Un client leggero non può quindi trovare le proprie note cifrate in inscription o `OP_RETURN` tramite BIP 158: deve scaricare tutti i blocchi dalla genesi del protocollo (o dalla propria "birthday height"), oppure interrogare un indexer, che diventa un avversario (A-IDX) `[INF]`.

---

## 1. Cosa si protegge

1. **Valore**: niente furto, inflazione, congelamento, doppia spesa del bene interno.
2. **Privacy**, otto dimensioni separate: importo, pagatore, destinatario, saldo, asset, collegamento fra pagamenti, pubblicazione delle commissioni, visibilità di ingressi e uscite.
3. **Recuperabilità**: G2 (ricostruzione da blocchi + backup) e G4 (uscita senza cooperazione).
4. **Vivacità e resistenza alla censura**: un pagamento valido viene incluso entro un tempo limitato a un costo prevedibile.

---

## 2. Avversari

Convenzioni: *passivo* = osserva; *attivo* = devia dal protocollo. Ogni avversario è considerato con capacità di calcolo illimitate salvo rompere le primitive crittografiche, e con accesso a dati esterni realistici (KYC degli exchange, indirizzi pubblicati, social).

### 2.1 Tabella per avversario

| ID | Avversario | Dati pubblici che usa | Informazioni locali | Metadati | Capacità attive | Cosa NON deve poter fare |
|---|---|---|---|---|---|---|
| A-CHAIN | Osservatore della chain (analista, explorer, ord) | tutti i blocchi; tutti i record; indice ord; importi e asset a ENTRY/EXIT; input che pagano le fee; output di resto; fingerprint delle tx; altezza e posizione | database di clustering (CIOH, change detection), etichette KYC da exchange | orari di blocco; pattern ricorrenti (ora del giorno, giorni) | nessuna (passivo), ma può fare pagamenti propri per marcare | collegare XFER a pagatore/destinatario; leggere importo/asset interni; collegare ENTRY↔EXIT meglio della baseline del pool ideale |
| A-NET | Peer di rete (anche Sybil, molte connessioni) | la tx prima della conferma | — | IP del primo annunciante, orario di prima vista, ordine di annuncio, versione/user agent del nodo | eclipse di un client, ritardo selettivo, rilancio | associare IP a un record XFER pubblicato direttamente dall'utente |
| A-IDX | Indexer / server di scansione / API (Electrum-like, ord server, explorer) | come A-CHAIN | query del client: indirizzi, outpoint, chiavi di visione delegate, range di altezze, ID di inscription | IP, orario, fingerprint del client, frequenza di sync | omissione di record (censura per il client), risposte false se il client non verifica, profilazione | sapere quali note appartengono al client; impedire al client di ricostruire lo stato se il client ha accesso ai blocchi |
| A-REL | Relayer (paga la fee BTC per l'utente) | come A-CHAIN | il record prima della pubblicazione; la fee interna ricevuta; account/API key | IP, orario, sessione, ripetizioni dallo stesso client | censura, ritardo, riordino, replay del record in un'altra tx, cambio del fee rate, front-running se il record lo consente | modificare il record; incassare una fee non destinata a lui; collegare record diversi dello stesso utente meglio di un osservatore se l'utente usa Tor e identità di sessione nuove |
| A-SEQ | Sequencer / batcher | come A-REL, sull'insieme del batch | stato intermedio, ordine | come A-REL | censura, ordinamento nel batch, trattenimento dei dati (se non pubblica su L1), arresto | rendere i fondi irrecuperabili; impedire l'ingresso forzato; produrre uno stato non derivabile dai dati su L1 |
| A-CUS | Bridge / custode / federazione (architetture 3, 6, 7, credito riscattabile) | come A-CHAIN | KYC dei depositanti/prelevatori se regolato; chiavi della riserva | IP, account, banca | congelamento, furto, censura delle uscite, emissione oltre la riserva, collusione con lo Stato | spendere la riserva senza un'uscita valida (G4); emettere senza riserva |
| A-COORD | Coordinatore di protocolli a più round (firme, ricevute, CoinJoin-like) | come A-CHAIN | mappa input↔output se non accecata | IP, tempi dei round | DoS, Sybil (riempire il round con proprie identità), round taggati | collegare input e output dello stesso utente; bloccare per sempre un pagamento |
| A-CP | Controparte (Alice vede Bob? Bob vede Carla?) | come A-CHAIN | la propria nota inviata/ricevuta, l'importo, l'eventuale memo, la coordinata del destinatario | canale fuori banda (chat, fattura), IP se c'è interazione | invio di note con ciphertext illeggibile; dust per marcare; ricevute false; ripudio | Alice: sapere quando Bob spende la nota ricevuta, o il suo saldo. Carla: sapere che i fondi di Bob venivano da Alice. Bob: sapere il saldo residuo di Alice |
| A-MINER | Miner / pool | come A-CHAIN | mempool propria | — | censura di tx con record, filtri su inscription, riordino nel blocco, reorg brevi | impedire stabilmente l'inclusione a fee di mercato; cambiare l'esito applicativo di un record valido già incluso in profondità |
| A-DEV | Sviluppatori / governance / partecipanti al setup | spec, manifest, parametri | rifiuti tossici del setup se trusted | — | aggiornamento malevolo, parametri trappola, backdoor nel verificatore | far accettare a un client già installato regole nuove senza azione esplicita; inflazione non rilevabile (se setup trusted compromesso: va dichiarato come rischio residuo) |
| A-DEVICE | Furto o compromissione del dispositivo, perdita delle chiavi | — | seed, chiave di visione, database locale, cache | — | spesa, lettura retroattiva della storia | spendere senza la chiave di spesa (se separata dalla chiave di visione) |
| A-FORGE | Falsificatore di prove (curva indebolita, setup compromesso, bug del circuito o del verificatore) | come A-CHAIN | capacità di produrre una prova accettata per un'affermazione falsa | — | pubblica record `XFER`/`EXIT` validi per il client ma falsi: note create dal nulla, spesa di note inesistenti; nessuno script Bitcoin lo ferma | far crescere l'offerta interna oltre gli ingressi senza che un controllo pubblico lo segnali; uscire con più valore di quanto sia mai entrato |
| A-STATE | Autorità (sequestro di log, ordini, sanzioni) | come A-CHAIN | log di relayer/indexer/custode, KYC | — | ordini di blocco ai fornitori (es. oscuramento di interfacce: D.Lgs. 129/2024 art. 4, c. 11, vedi REPORT §Normativa) | ottenere dati che il protocollo non produce |

### 2.2 Collusioni da considerare

| Coalizione | Cosa ottiene in più | Criterio collegato |
|---|---|---|
| A-CHAIN + A-NET | IP del pagatore anche se l'importo è nascosto: chi pubblica direttamente da casa si identifica | FC-PAY-2 |
| A-CHAIN + A-REL | tutti i record passati dal relayer collegati a IP/account; con KYC del relayer = identità | FC-PAY-3 |
| A-CHAIN + A-IDX | quali output/record appartengono a un client; se il client delega la chiave di visione, tutta la sua storia | FC-COL-2, FC-BAL-2 |
| A-CHAIN + A-CUS | ENTRY e EXIT con identità: il round trip è collegabile con certezza se l'importo coincide | FC-IO-1 |
| A-CP (Alice) + A-CHAIN | Alice conosce l'importo e l'orario del pagamento a Bob: se Bob esce entro poco con importo compatibile, Alice collega l'uscita a Bob | FC-LINK-3 |
| A-CP (Alice) + A-CP (Carla) | Alice sa cosa ha dato a Bob, Carla sa cosa ha ricevuto da Bob: insieme stimano il saldo e la catena di Bob | FC-BAL-3 |
| A-SEQ + A-MINER | censura mirata e riordino; esclusione di uscite forzate | FC-G4-2 |
| A-DEV + chiunque | nuove regole accettate senza consenso del client | FC-G5-2 |

---

## 3. Fattori di deanonimizzazione

Colonna "Sim": se il simulatore (`sim/pool_sim.mjs`) lo misura. Frase utente: versione per chi non è tecnico.

| # | Fattore | Meccanismo | Avversari | Sim | Frase per l'utente |
|---|---|---|---|---|---|
| 1 | Volume ridotto | l'anonymity set effettivo è limitato dai candidati attivi nella stessa finestra temporale, non dal totale storico | A-CHAIN | sì (N = 10…10 000) | "Se nel sistema ci sono poche persone, nascondersi tra loro è facile da smascherare." |
| 2 | Tempi ravvicinati | deposito→prelievo, ricezione→uscita, record→uscita entro minuti | A-CHAIN, A-NET | sì (ritardo medio 10 min, 6 h, 72 h) | "Se ricevi e spendi entro pochi minuti, chi guarda la blockchain può collegare i due pagamenti." |
| 3 | Importi unici o tondi | l'importo d'ingresso ricompare all'uscita (meno la fee), o due uscite sommano a un ingresso | A-CHAIN, A-CUS | sì (classi esatto/somma/infattibile) | "Se ritiri esattamente quello che hai messo dentro, l'importo ti tradisce." |
| 4 | Chi paga la fee BTC | la tx che pubblica il record spende un UTXO del cluster dell'utente | A-CHAIN | sì (frazione relayer 0…1) | "Se paghi la commissione Bitcoin con i tuoi soldi, la commissione porta il tuo nome." |
| 5 | Resto | il resto della fee torna al cluster dell'utente e lo collega ai record successivi | A-CHAIN | implicito nel cluster | "Il resto della commissione torna nel tuo portafoglio e lega tra loro i tuoi pagamenti." |
| 6 | Dimensione dei batch | un batch piccolo o raro restringe i candidati; un batch con un solo record non nasconde il tempo | A-CHAIN, A-SEQ | sì (batch 1, 6, 144 blocchi) | "Aspettare il prossimo gruppo protegge, ma rende il pagamento più lento." |
| 7 | Query del wallet | il client chiede a un server i record che lo riguardano; BIP 158 non copre witness/`OP_RETURN` | A-IDX, A-NET | no (qualitativo) | "Se il tuo portafoglio chiede a un server 'ci sono pagamenti per me?', quel server impara quali sono i tuoi." |
| 8 | Perdita o furto di chiavi | una chiave di visione rubata rivela retroattivamente tutta la storia; la chiave di spesa persa = fondi persi | A-DEVICE, A-STATE | no | "Chi ruba la tua chiave di lettura vede tutti i tuoi pagamenti passati, anche se non può spenderli." |
| 9 | Riutilizzo di indirizzi | indirizzo di uscita uguale a quello di ingresso o già noto | A-CHAIN | sì (pDestLink) | "Ritirare sullo stesso indirizzo da cui hai depositato annulla la privacy." |
| 10 | Fingerprint del wallet | `nVersion`, `nLockTime` (anti-fee-sniping a altezza corrente o 0), `nSequence`/RBF, ordinamento output (BIP 69 o casuale), tipo di indirizzo, precisione del fee rate | A-CHAIN | sì (6 tipi, tipo di indirizzo d'uscita) | "Ogni app lascia una 'calligrafia' nelle transazioni; se la tua app è rara, sei riconoscibile." |
| 11 | Consolidamento | l'utente unisce uscite diverse in un'unica tx dopo il prelievo (CIOH) | A-CHAIN | sì (pDestLink) | "Unire dopo, in un'unica transazione, soldi usciti separatamente li ricollega." |
| 12 | Forma del record | numero di input/output, lunghezza del memo, tipo di prova, versione, campo fee interna in chiaro: se variano, partizionano l'anonymity set | A-CHAIN | no (va testato in seconda ondata: FC-AMT-2) | "Se il tuo pagamento ha una forma diversa dagli altri, si nota." |
| 13 | Prima vista in rete | il primo nodo che annuncia la tx è spesso l'origine (first-spy) | A-NET | no | "Se invii dal tuo nodo di casa senza Tor, il tuo IP può essere associato al pagamento." |
| 14 | Coordinata pubblicata (`KEYREG`) | l'identità ricevente è pubblica; la rotazione crea un legame vecchia→nuova chiave | A-CHAIN | no | "Il tuo 'indirizzo di ricezione' pubblico dice a tutti che usi il sistema, non quanto ricevi." |
| 15 | Asset ai bordi | in un pool multi-asset l'asset è nascosto dentro ma visibile a ingresso/uscita; asset raro = set piccolo | A-CHAIN | no | "Se sei l'unico a usare un certo token, entrare e uscire con quel token ti identifica." |
| 16 | Ricevute e memo | ricevute pubblicate o memo ripetuti creano legami | A-CHAIN, A-CP | no | — |
| 17 | Controparte attiva | dust per marcare, nota con ciphertext illeggibile, ripudio | A-CP | no | "Chi ti paga sa quanto ti ha dato e quando: se esci subito dopo, può riconoscerti." |
| 18 | Ora del giorno e fuso | attività ricorrente in fasce orarie | A-CHAIN | no | — |

Riferimenti empirici sui fattori 1-4 (fonti in `sources.md`):
- Zcash, analisi dei round trip (importo uguale o quasi entra e riesce dal pool schermato): l'autore li ritrova per il 31,5% delle monete inviate a indirizzi schermati `[TEAM]` (Quesnelle, arXiv:1712.01210, abstract consultato 2026-12-16).
- Kappos et al., USENIX Security 2018: euristiche d'uso semplici "shrink its anonymity set considerably" `[TEAM]` (arXiv:1805.03180, abstract).
- Mixer ZKP su Ethereum/BSC: riduzione media dell'anonymity set dichiarato del 27,34% (ETH) e 46,02% (BSC) `[TEAM]` (Wang et al., arXiv:2201.09035, abstract).
- Rete: collegamento IP↔transazione per client Bitcoin `[TEAM]` (Biryukov, Khovratovich, Pustogarov, CCS 2014, arXiv:1405.7418); stimatore first-spy e difese Dandelion/Dandelion++ `[TEAM]` (arXiv:1701.04439, arXiv:1805.11060).
- Fingerprint: `nLockTime` all'altezza più recente in Bitcoin Core, Knots, Electrum, Sparrow, Specter; zero con `createpsbt`/`createrawtransaction` `[TEAM]` (bitcoin-dev, 12 ottobre 2022, mail-archive msg12014); BIP 326 propone `nSequence` al 50% per allargare l'insieme `[CODE]` (bips `bip-0326.mediawiki` righe 24-48).

---

## 4. Domanda discriminante applicata agli avversari

"Se un blocco contiene una tx BTC valida con una prova applicativa falsa": Bitcoin Core la accetta (la prova è dato non eseguito) `[INF]`, quindi:
- A-CHAIN/A-MINER possono pubblicare record invalidi a costo di sole fee (vedi REPORT §Economia, spam);
- la sicurezza del valore interno dipende interamente dal client e dalla sua versione delle regole (G3 respinta per qualunque bene non BTC nativo se non c'è un custode o un vincolo di script che la imponga) `[INF]`;
- se il bene sottostante è BTC o una Rune tenuta da un UTXO controllato da qualcuno, la domanda diventa "chi controlla quell'UTXO": è A-CUS, con tutte le sue capacità attive.

Questa parte è un'ipotesi da verificare con A (Core) e B (ord) in revisione incrociata; i test sono in `acceptance-plan.md` (T01-T08).

---

## 4-bis. Avversario A-FORGE: falsificatore di prove su una curva indebolita

Segnalazione del coordinatore (2026-12-16), verificata da F sulle fonti primarie:
- Ethereum Foundation, post del 2026-12-06 di Justin Drake e Antonio Sanso: "BN254 should now be treated as insecure, including against classical, non-quantum attackers." Il post non dà un livello di sicurezza numerico; raccomanda agli utenti di Tornado Cash di ritirare i fondi e cita RAILGUN e Privacy Pools come dipendenti da BN254 `[TEAM]` (https://blog.ethereum.org/2026/12/06/bn254-security-warning, consultato 2026-12-16).
- Botrel, IACR ePrint 2026/2831, "Twisted Towers: Fully Costed Special Tower NFS Attacks on BLS12-381 and BN254": costo atteso completo ≈ 2^95,4 istruzioni scalari per BN254 e ≈ 2^120,4 per BLS12-381, sotto ipotesi esplicite; nessuna esecuzione a piena scala; l'autore conclude che nessuna delle due curve subisce oggi una rottura pratica `[TEAM]` (https://eprint.iacr.org/2026/2831, abstract consultato 2026-12-16).

Perché su Bitcoin è più grave che su Ethereum `[INF]`:
1. Su Ethereum il verificatore è un contratto: una prova falsa sposta ETH/token reali, ma il saldo del contratto limita il danno e il furto è visibile subito. Su Bitcoin **nessuno script verifica la prova**: il record falso entra nello stato di tutti i client in modo deterministico. Due ricostruzioni indipendenti concordano anche sullo stato falso: **concordanza non è correttezza** (rilevante per la condizione di accettazione "due ricostruzioni indipendenti concordano", mandato §5).
2. Il conio si scopre solo quando valore esce verso il mondo trasparente: (a) per BTC o Rune in riserva (architetture 3, 6, 7, credito riscattabile), quando la riserva non basta per le uscite oneste successive; (b) per un nuovo asset (architettura 2), mai in modo automatico, salvo un controllo pubblico di offerta.
3. Il danno massimo estraibile prima dell'allarme, con il solo "turnstile" (somma pubblica degli ingressi meno somma pubblica delle uscite), è l'intero saldo del pool: chi esce per ultimo perde.

Mitigazioni da pretendere o da valutare (nessuna è verificata qui; i criteri sono in `falsification-criteria.md`, FC-FORGE-1…5):
- **Turnstile pubblico per asset**: ogni client calcola dai record `ENTRY`/`EXIT` l'offerta trasparente entrata e uscita; se le uscite superano gli ingressi (più emissioni esplicite) il client si ferma e segnala. Limita il danno al saldo del pool, non lo previene.
- **Limiti di velocità sulle uscite** (tetto per blocco o per epoca, ritardo di uscita): trasformano un furto istantaneo in un furto lento e osservabile; peggiorano l'esperienza (uscite lente) e vanno dichiarati all'utente.
- **Difesa in profondità sulla solidità**: niente BN254 come unico strato; prove su due sistemi indipendenti (es. una prova a curve + una prova basata su hash) oppure un sistema senza pairing; bilancio dei valori con commitment omomorfici verificati fuori dallo SNARK, purché il legame commitment↔nota non dipenda solo dallo SNARK.
- **Migrazione con uscita pianificata**: versioni del verificatore (G5) che permettano di dichiarare un sistema di prova deprecato da un'altezza in poi e di far migrare le note.
- **Audit dei flussi**: per i beni in riserva, prova di riserva pubblica (UTXO della riserva) confrontata con il turnstile a ogni blocco.

Frase per l'utente: "Se la matematica che protegge il sistema viene indebolita, qualcuno potrebbe stampare soldi falsi indistinguibili da quelli veri; te ne accorgeresti solo quando non riesci più a ritirare."

---

## 4-ter. Aggiornamenti dopo la revisione incrociata (2026-12-16)

- **Split di catena con la stessa genesi** (BIP-110, agosto 2026, riportato da A ed E da bips e stampa): la separazione di dominio non distingue i due rami; lo stato applicativo si duplica. Test T09(b).
- **Campi firmati dall'utente con `SIGHASH_SINGLE|ANYONECANPAY`**: `nVersion` e `nLockTime` sono sempre firmati (A §3), quindi restano un'impronta del wallet anche quando il relayer paga la fee. Test P6.
- **Rune**: per un bene Rune ord non è un osservatore neutrale ma decide il titolare; un runestone difettoso brucia il bene anche con prova valida (B U1). Test T25.
- **Importi nascosti ai bordi contro turnstile**: nascondere gli importi a ingresso e uscita (Tacit, commitment Pedersen) toglie H2 all'avversario ma rende impossibile il controllo pubblico dell'offerta (A-FORGE). È un compromesso da dichiarare, non una scelta neutra.

## 5. Ipotesi non verificate di questo modello

- Che l'osservatore conosca il clustering completo degli utenti (ipotesi pessimistica per l'utente, usata nel simulatore).
- Che le primitive (ECDH, AEAD, sistema di prove) siano sicure: la loro valutazione è di D.
- Che i servizi non abbiano obblighi di conservazione dei log: dipende dalla giurisdizione (REPORT §Normativa).
- Che Bitcoin Core v32.1 propaghi le tx con record: policy e propagazione spettano ad A; qui conta solo che un miner possa includerle.
