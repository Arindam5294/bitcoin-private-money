# Piano di accettazione — F, v0.1 (2026-12-16)

Test che F pretenderà nella seconda ondata (mandato §4 "F, acceptance/" e §5). Ambiente: solo regtest isolato (porte F: rpc 18506, p2p 18516, ord 18526), chiavi effimere, unità sintetiche. Il secondo lettore indipendente di F leggerà gli stessi blocchi senza importare codice del ledger di B.

## 0. Cosa conta come prova

Per ogni test servono, salvati in `research/F-adversary/acceptance/<test>/` (o nella directory del modulo che lo esegue, con link):
1. hex grezzo di ogni tx e hash del blocco che la contiene; `getblockchaininfo` con `"chain": "regtest"`;
2. esito di Core: `testmempoolaccept` (accettazione locale) **e** inclusione in un blocco minato (inclusione); le due cose si riportano separatamente;
3. esito di ord 0.29.2 standard quando il test riguarda inscription o Runes (JSON dell'API o output CLI);
4. hash dello stato applicativo prima e dopo (radice, insieme dei nullifier, offerta per asset) **per entrambi i lettori**;
5. codice di rifiuto del client (enumerato, non testo libero);
6. per i test di privacy: dataset sintetico, seed, script del distinguitore, CSV dei risultati.

Non è prova: un test che passa contro un mock del verificatore quando l'affermazione è "ZK"; un log senza hash dello stato; un'esecuzione non ripetibile da comandi documentati. Un test superato non è un audit.

Legenda esiti: **A** = accetta / include; **R** = rifiuta; **I** = ignora (non è affar suo); **—** = livello assente nell'architettura. "Stato invariato" significa hash dello stato identico prima e dopo il blocco, nei due lettori.

## 1. Matrice dei test

| ID | Caso | Costruzione | Core | ord | Client (2 lettori) | Custode (se esiste) | Criteri |
|---|---|---|---|---|---|---|---|
| T01 | Prova modificata | flip di 1 bit nella prova di un `XFER` valido | A (dato non eseguito) | A come inscription; nessun giudizio | R `PROOF_INVALID`, stato invariato | R uscita collegata | FC-G3-1 |
| T02 | Firma/autorizzazione errata | autorizzazione della nota firmata con chiave sbagliata o messaggio diverso (dominio, rete, versione, output, fee interne) | A | A | R `AUTH_INVALID` | R | FC-G3-1 |
| T03 | Radice sconosciuta | `XFER` che cita una radice mai prodotta o fuori dalla finestra ammessa | A | A | R `UNKNOWN_ROOT` | R | FC-G3-1 |
| T04 | Nullifier duplicato | (a) stesso nullifier in due record di blocchi diversi; (b) nello stesso blocco (attacco A1b: due prove valide, un validatore che confronta tutto il blocco con lo stato precedente le accetta entrambe); (c) due volte nello stesso record (attacco A1: il circuito di D lo permette e la prova verifica; solo V4 lo ferma); (d) stesso nullifier codificato come `nf` e `nf + r` (D U2); (e) due tx non in conflitto nel mempool con lo stesso nullifier e fee diverse (A, revisione di C) | A; in (e) il mempool le accetta entrambe e l'ordine lo sceglie il miner | A | (a) primo A, secondo R `NF_SPENT`; (b) ed (e) vince l'ordine (altezza, posizione tx, posizione record), l'altro R; (c) R `NF_DUP_INTERNAL`; (d) R `NON_CANONICAL` prima di consultare l'insieme | paga una sola volta | FC-G2-1 |
| T05 | Valore fuori intervallo | output con valore ≥ 2^64, negativo modulo p, o somma che va in overflow del campo | A | A | R `RANGE` (deve fallire la prova reale, non un controllo in chiaro) | R | FC-AMT-1 |
| T06 | Asset diverso | input asset X, output asset Y con stesso valore; emissione non dichiarata | A | A | R `ASSET_MISMATCH` | R | FC-ASSET-1 |
| T07 | Output alterato | (a) byte del leaf alterati nella stessa tx dopo la firma; (b) record copiato con output alterati in un nuovo commit/reveal di terzi | (a) **R per consenso** ("Witness program hash mismatch" / firma invalida, misurato da A); (b) A | (a) —; (b) A | (b) R `AUTH_INVALID` o `PROOF_INVALID` | R; non paga la destinazione alterata | FC-G3-1 |
| T08 | Record troncato / malformato | troncato a metà, lunghezze oltre i massimi, versione ignota, campi extra; dati fuori dal leaf (elemento di stack > 80 B, annex); push > 520 B | push > 520 B: **R per consenso**; stack > 80 B o annex: R dal mempool, A in blocco (A §4); altrimenti A | A o I secondo l'envelope; tag pari ignoto → `unbound` (A D4) | R `MALFORMED` / `UNKNOWN_VERSION`, nessuna eccezione, stato invariato | — | FC-DOS-2 |
| T09 | Replay su rete diversa | (a) record valido su regtest-A ripubblicato su regtest-B (genesi/dominio diversi); (b) **split di catena con stessa genesi** (come BIP-110, agosto 2026): due nodi regtest partizionati che minano rami diversi contenenti lo stesso record | A | A | (a) R `DOMAIN_MISMATCH`; (b) il dominio non distingue i rami: il client segue la catena con più lavoro e lo dichiara; lo stato del ramo di minoranza è un duplicato atteso, non un errore | R | FC-G3-1 |
| T10 | Replay in un'altra tx sulla stessa rete | terzo che copia un record valido dal mempool in una propria tx con fee più alta | A (entrambe se non in conflitto) | A (due inscription) | la prima inclusa applica, la seconda R `NF_SPENT`; la fee al relayer non va a chi copia | — | FC-PAY-3 |
| T11 | Reorg | record applicato a h, reorg di 1 e 3 blocchi con storia alternativa senza il record o con un conflitto | A segue la catena più lavorata | ord re-indicizza | entrambi i lettori tornano indietro e convergono sulla nuova storia; nota ricevuta torna "non confermata"; nessun nullifier fantasma | non paga prima della profondità dichiarata | FC-G2-1 |
| T12 | Riavvio | kill -9 del client durante l'applicazione di un blocco | — | — | al riavvio stato coerente (atomico), nessuna doppia applicazione | idem | FC-G2-1 |
| T13 | Ripristino da zero | cancellare solo la cache del wallet di prova; ripristino da backup dichiarato + blocchi | — | — | recupera tutte le note spendibili, i percorsi Merkle e il saldo atteso; se fallisce: elenco dei byte mancanti | — | FC-G1-1, FC-G2-2 |
| T14 | Relayer indisponibile | relayer spento o che rifiuta; poi relayer che ritarda 144 blocchi | — | — | il wallet pubblica da sé e **avvisa** che la fee rivela il pagatore; tempo e costo misurati | — | FC-G4-1, FC-FEE-1 |
| T15 | Perdita di privacy via fee | stesso scenario Alice→Bob→Carla con (a) autopubblicazione, (b) relayer | A | A | — | — | FC-FEE-1, FC-PAY-1: tabella dei collegamenti che A-CHAIN ricava in (a) e (b) |
| T16 | Ciphertext illeggibile | mittente ostile pubblica un `XFER` con prova valida e nota cifrata non decifrabile dal destinatario | A | A | il destinatario non vede la nota; il protocollo deve o impedirlo (coerenza nota↔commitment provata) o dichiarare la perdita | — | FC-G2-2 |
| T17 | Uscita senza operatore | custode/sequencer offline da h; il titolare esce | A | — | uscita completata entro T e costo C dichiarati, oppure verdetto "G4 respinta" con controesempio | — (è il punto) | FC-G4-1/2/3 |
| T18 | Falsificatore di prove | verificatore volutamente reso non solido nel test (accetta una specifica prova invalida); il falsificatore conia ed esce | A | A | il turnstile pubblico segnala Σuscite > Σingressi + emissioni; i due lettori concordano sullo stato falso (atteso: concordanza ≠ correttezza) | rifiuta le uscite oltre la riserva? misurare la perdita estratta | FC-FORGE-2/3/4 |
| T19 | Spam di record invalidi | blocco pieno di record con radice valida, nullifier freschi e prova invalida | A | A | R tutti; tempo di elaborazione per blocco misurato | — | FC-DOS-1/3 |
| T20 | Aggiornamento di versione | manifest v2 inscritto da chiave non autorizzata; poi da quella autorizzata | A | A | v2 non autorizzato ignorato; v2 autorizzato adottato solo secondo la regola fissata in v1 | — | FC-G5-2 |
| T21 | Ricostruzione da manifest | macchina pulita con solo gli ID del manifest | — | — | ricostruisce verificatore e parametri dai blocchi e riproduce i vettori | — | FC-G5-1 |
| T22 | Confronto con ord (Runes) | trasferimento di Rune in riserva con edict, pointer, resto; caso cenotaph | A | assegna i saldi secondo le sue regole | lo stato privato non contraddice il titolare che ord mostra, oppure la divergenza è documentata | custode controlla l'output che ord indica | FC-G3-2 |
| T23 | Nodo pruned | ripristino con `-prune=550` | — | — | riesce, oppure la dipendenza da un archivio è dichiarata | — | FC-G2-3 |
| T25 | Rune in riserva con runestone difettoso | vettori S04-S10 e S08b di B (tag pari, interi in coda, push extra, opcode, edict o pointer verso l'OP_RETURN della nota) con prova applicativa **valida** | A | cenotaph o burn: le Rune bruciano o si spostano secondo ord, qualunque cosa dica la prova | il client deve seguire ord sul titolare (la Rune è di ord) e rifiutare di firmare questi runestone (linter) | non può rimediare | FC-G3-2 |
| T26 | Byte OP_SUCCESS nell'envelope | encoder che lascia un byte 0x50 o 0x7e fuori da una push | R dal mempool, **A in blocco**: commit spendibile senza firma (A, B, E) | nessuna inscription | l'encoder deve rifiutare di finanziare il commit | — | — |
| T27 | Mutazione del circuito (revisione di D) | togliere i range check C2/C6/C9 (mutante, `attack-D/`) e rieseguire la suite | — | — | la suite deve **fallire** sul mutante: serve un vettore a livello di testimone "uscite 200 e r−100 da 100" (oggi i test di D passano anche sul mutante) | — | FC-FORGE-2 |
| T28 | Emissione non autorizzata | record con `v_pub_in = 2^64−1` per un asset inventato (prova valida, A2d in `attack-D/`) | A | A | R da V5: emissione solo con firma dell'emittente o deposito impegnato in M per outpoint della stessa tx | R | FC-FORGE-2 |
| T29 | Record valido a valore zero | due input dummy, uscite 0/0 (prova valida, A2e) | A | A | politica dichiarata: accettato (crescita dello stato) o rifiutato da una regola "almeno un input reale o `v_pub_in > 0`" | — | FC-DOS-1 |
| T24 | Scenario di riferimento | tre wallet isolati, 100 → 37/63 → 12/25; ripetuto senza servizi opzionali | A | A | saldi 63, 25, 12; due lettori concordano su radice, nullifier, offerta | — | mandato §5 |

Nota della revisione (2026-12-16, dopo i report di A, B, E): la colonna ord **non è neutrale per le Rune**. Per un bene Rune lo stato di ord è la verità sul titolare: T01-T08 restano validi per inscription e dati generici, ma per le Rune va aggiunto T25. A (§7, casi D1-D6) ha confermato in regtest gli esiti previsti per T01, T04(a) e T08 (tag pari): Core accetta e mina, ord indicizza come inscription senza charm, solo il validatore rifiuta.

## 2. Test di privacy (dati sintetici)

| ID | Esperimento | Soglia (da `falsification-criteria.md`) |
|---|---|---|
| P1 | Indistinguibilità dell'importo: 5 000 record con valore 1 e 5 000 con 2^50 generati dal prototipo; distinguitore su byte, lunghezze, fee rate, tempi | vantaggio ≤ 0,02 |
| P2 | Indistinguibilità dell'asset: come P1 con due asset | vantaggio ≤ 0,02 |
| P3 | Distinguitore di destinatario fra due coordinate pubbliche | vantaggio ≤ 0,02 |
| P4 | Simulatore di F con i parametri reali del prototipo (dimensioni, fee, ritardi del wallet, politica del relayer) | riportare top-1, P/R, AS_eff vs AS_ideale; confronto con FC-PAY-1 e FC-LINK-2 |
| P5 | Fingerprint: confronto di `nVersion`, `nLockTime`, `nSequence`, ordine output, tipo di resto fra tx del prototipo e tx di Bitcoin Core v32.1 | differenze elencate; ognuna è un partizionamento dell'insieme |
| P6 | Reveal firmato dall'utente con `SIGHASH_SINGLE\|ANYONECANPAY` e fee aggiunta dal relayer: `nVersion` e `nLockTime` sono firmati dall'utente (A §3), quindi li sceglie il suo wallet | il protocollo fissa valori unici (es. versione 3, locktime 0) oppure il relayer pubblica il record nel proprio reveal (A §3.4d); un distinguitore del wallet ha vantaggio ≤ 0,02 |

## 3. Cosa F non accetterà come sostituto

- "Il client rifiuta" senza hash dello stato dei due lettori.
- "Privacy ZK" con un verificatore che restituisce sempre vero o con prove non verificate dopo alterazione (T01 è obbligatorio).
- "Riscattabile" senza T17 eseguito.
- "Compatibile Runes" senza T22 su ord standard.
- Throughput o costi estrapolati da un mock della prova.
