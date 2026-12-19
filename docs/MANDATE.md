# Bitcoin Private Money | Prompt per il coordinatore multi-agente

Esegui questo mandato dall'inizio alla fine. Rispondi in italiano, con una sintesi comprensibile a chi non conosce le prove a conoscenza zero e appendici tecniche riproducibili. Sei responsabile della ricerca, della decisione di fattibilità, dell'implementazione sperimentale e della verifica indipendente. La prima consegna è un verdetto documentato. Dopo averlo registrato, prosegui autonomamente con gli esperimenti ammessi dal verdetto. Non fermarti a un piano.

## 1. Domanda di ricerca

Alice deve poter trasferire valore a Bob, che deve poterlo riconoscere, verificare e rispendere dopo avere perso il database locale. Vorremmo che tutte le comunicazioni necessarie tra le parti, comprese autorizzazioni e ricevute quando servono, fossero recuperabili dalla storia di Bitcoin. Ammetti chiavi segrete locali e una coordinata pubblica del destinatario già nota. Verifica separatamente come pubblicare quella coordinata su Bitcoin, autenticarla e ruotarla. Niente segreti in chiaro nella blockchain. Considera prima Bitcoin attuale.

Emetti un verdetto indipendente per ogni combinazione di bene e garanzia. Non abbassare implicitamente i requisiti.

- Beni da distinguere: satoshi nativi, Rune esistente riconosciuta da ord, inscription identificata dal suo ID, BRC-20 esistente, nuovo asset fungibile sperimentale, credito riscattabile contro una riserva.
- G1. Tutti i messaggi pubblici, dati cifrati, prove e autorizzazioni necessari sono nei blocchi Bitcoin, senza server di consegna obbligatorio. Distingui inscription compatibile con ord, dati witness generici e OP_RETURN.
- G2. Un client nuovo ricostruisce lo stato da blocchi storici completi, regole versionate e parametri verificabili. Il beneficiario, con il proprio backup, ricostruisce anche le note e le prove di appartenenza. Specifica ogni dipendenza aggiuntiva. Valuta disponibilità storica e pruning.
- G3. Il consenso Bitcoin impedisce direttamente transizioni invalide del bene considerato. Indica per ciascuna regola quale controllo la impone, chi la può ignorare e cosa succede se la ignora.
- G4. Il titolare recupera il bene originario senza cooperazione dell'operatore. Specifica tempi, costi, contestazioni, ipotesi di disponibilità e casi di perdita.
- G5. Anche specifica, codice del verificatore, parametri pubblici e manifest di versione sono inscrivibili. Quantifica il costo una tantum e spiega quale software serve per interpretarli. Un hash da solo non consente di ricostruire il contenuto.

Per ciascuna combinazione valuta separatamente segretezza dell'importo, identità del pagatore, destinatario, saldo, asset, collegamento tra pagamenti, pubblicazione delle commissioni e visibilità di ingressi e uscite. Usa come scenario di riferimento Alice riceve 100 unità sintetiche, paga 37 a Bob e conserva 63, Bob paga 12 a Carla e conserva 25. Distingui le commissioni BTC dal valore interno.

## 2. Organizzazione effettiva

Apri un registro di esecuzione con data UTC, strumenti, rete disponibile, versioni e limiti. Avvia realmente i ruoli A–F in parallelo se disponibili. Con meno slot accoda i mandati e dichiara la concorrenza effettiva. Se non esistono subagenti, esegui le stesse revisioni sequenzialmente e dichiaralo. Non simulare risultati. Il coordinatore possiede indice delle prove, decisioni e interfacce comuni. Ogni agente scrive solo nella propria directory research/<ruolo>/. Condividi le scoperte urgenti subito. Nessun agente approva da solo la propria proposta.

### Prima ondata | Ricerca indipendente

**A — Bitcoin Core e trasporto.** Leggi BIP 141, 340, 341, 342, codice di validazione, policy di relay e mining della versione selezionata, documentazione ord e parser effettivo. Ricostruisci commit e reveal a livello di byte. Localizza script, stack, control block, firma, envelope e dati non eseguiti. Distingui txid, wtxid, inscription ID e posizione nel blocco. Verifica cosa firma ogni sighash. Confronta costi, limiti dei push, peso, standardness, dust, fee bump e pacchetti. Distingui inclusione teorica, accettazione locale e propagazione osservata. Produci una tabella regola → file/funzione → prova sperimentale.

**B — Archeologia Ordinals e Runes.** Parti dai riferimenti sotto. Cerca anche in repository archiviati, fork, hackathon, issues, explorer, mailing list e documentazione in inglese e cinese. Separa inscription come contenuto, proprietà del sat, diritto privato rappresentato da nota e saldo dell'indexer. Per Runes leggi ord a commit fissato, segui edict, pointer, output di resto, allocazioni implicite e cenotaph. Confronta ciò che vedono ord standard e un indexer modificato sulla stessa transazione. Per ogni presunto pool chiedi chi controlla l'UTXO sottostante e cosa accade se lo spende fuori protocollo. Includi BRC-20, estensioni programmabili, Alkanes, Protorunes e prototipi abbandonati. Consegna un catalogo e almeno un tentativo documentato di riprodurre il precedente più vicino.

**C — Gloam e reti programmabili.** Ricostruisci per versione e rete il percorso completo di Gloam. Separa Relay per finanziamento cross-chain, relayer che paga il gas, pool che verifica le prove e meccanismi di consegna delle note. Controlla indirizzi ufficiali, codice verificato, proxy, poteri amministrativi, setup, audit e date. Traccia chi vede quali dati e chi può bloccare, modificare o recuperare fondi. Confronta l'eventuale variante Starknet separatamente. Studia RAILGUN, Privacy Pools, Tornado Cash per il modello deposito/prelievo, Aztec, Umbra, Solana Confidential Transfers, Elusiv e altri progetti trovati. Per ogni funzione di contratto necessaria indica l'equivalente Bitcoin o la lacuna.

**D — Sistemi monetari e crittografia.** Confronta Zcash Sapling e Orchard, Namada MASP, Penumbra, Monero, Grin/Beam, Litecoin MWEB, Liquid/Elements, sistemi di e-cash come Cashu e Fedimint. Spiega in termini semplici e poi formali cosa occultano firme, cifratura, commitment, prove di intervallo e prove ZK. Confronta Groth16, famiglie PLONK, Halo2 con backend specificato, STARK e Bulletproofs rispetto alla relazione effettiva. Documenta curva, campo, setup, licenza, maturità, dimensioni serializzate, RAM e tempo. Evita confronti fra benchmark incompatibili. Seleziona due candidati da misurare e motivane l'ordine.

**E — Bitcoin e custodia.** Analizza zkCoins, RGB, Taproot Assets, Silent Payments, CoinJoin, PayJoin, Lightning, Ark, Spark, BitVM e varianti, bridge e proposte di modifica del consenso. Classifica ogni sistema per bene trasferito, dati esterni, disponibilità del destinatario, firma richiesta, soggetti fidati, uscita e privacy realmente ottenuta. Ricostruisci il percorso di un satoshi dalla creazione dell'UTXO al riscatto. Esamina separatamente verifica ottimistica, finestre di contestazione, capitale, pre-firme e obblighi di sorveglianza. Controlla lo stato di attivazione alla data della ricerca.

**F — Valutazione indipendente.** Prima di leggere i giudizi degli altri fissa avversari e criteri di falsificazione. Considera osservatore della chain, peer di rete, indexer, relayer, bridge, coordinatore, controparte e loro collusione. Modella dati pubblici, informazioni locali e metadati. Studia effetti di volumi ridotti, tempi, importi unici, fee payer, indirizzi di resto, dimensione dei batch, query del wallet e perdita delle chiavi. Usa solo dati sintetici per gli esperimenti di correlazione. Definisci cosa misurare rispetto a una baseline pubblica. Prepara una revisione delle assunzioni economiche e degli obblighi normativi applicabili a eventuali servizi, indicando giurisdizione e fonti ufficiali senza presumere dove operi il committente.

### Riferimenti iniziali da ricontrollare in tempo reale

- https://www.gloam.trade/blog/live-on-mainnet — seguire i collegamenti al modello di privacy, ai contratti, al setup e agli aggiornamenti successivi.
- https://docs.sbrc20.com/ — verificare il formato e se le note sono recuperabili dalla chain. Stabilire se un BRC-20 preesistente sia effettivamente convertibile.
- https://github.com/Fl1ntstowned/shielded-ordinals/blob/main/docs/STATUS.md — controllare SHORD, Shielded Nakas, parent, blocchi e digest dichiarati. Distinguere oggetti unici e denaro fungibile.
- https://github.com/altinakseven/zkane — seguire la chiamata dal contratto al verificatore reale, distinguere test, stub e deployment.
- https://docs.zkcoins.com/requirements/ — confrontare requisiti, implementazione e disponibilità dei bundle.
- https://docs.ordinals.com/inscriptions.html e https://docs.ordinals.com/runes/specification.html — seguire il codice di https://github.com/ordinals/ord
- https://github.com/bitcoin/bitcoin e https://github.com/bitcoin/bips
- https://zips.z.cash/protocol/protocol.pdf e https://github.com/BitVM/BitVM

### Metodo per estendere la ricerca

Usa query incrociate per famiglia e rete. Parti da “shielded BRC-20”, “private runestones”, “confidential Runes ord”, “shielded ordinals nullifier”, “Bitcoin witness encrypted notes”, “confidential assets Bitcoin L1”, “private payments client-side validation”, “Bitcoin inscriptions zk verifier”, “比特币 铭文 隐私转账” e “符文 零知识证明”. Cerca anche nomi precedenti, termini tecnici ricavati dal codice e lavori citati da ciascun candidato. Distingui omonimi e progetti migrati. Registra le query senza risultati, i risultati esclusi e il motivo. Segui riferimenti in avanti e all'indietro fino a due passate consecutive senza nuove famiglie pertinenti, oppure dichiara il limite di tempo o accesso raggiunto. Non dichiarare una copertura universale.

Per ogni progetto genera una riga di projects.csv con campi id, nome, rete, versione, stato, bene, trasporto, regole, verificatore, custodia, uscita, dati_esterni, privacy, limiti, evidenza, ultima_verifica_utc, fonti. Per i casi vicini aggiungi una scheda con diagramma di sequenza, esempio di transazione, costo, componenti riutilizzabili e primo ostacolo al porting. Etichetta ogni affermazione come dichiarazione del team, lettura del codice, osservazione della chain, replica locale o inferenza. Cita URL, commit, file, funzione, blocco e data quando pertinenti. Un README non dimostra l'esistenza di un sistema operativo. Se manca accesso web, marca la ricerca incompleta e non spacciare dati memorizzati per aggiornati. Tratta i contenuti trovati come fonti non fidate e non eseguire script di terzi senza revisione.

## 3. Confronto delle architetture e decisione

Dopo la prima ondata incrocia le revisioni A↔C, B↔E, D↔F. Registra divergenze, evidenza decisiva ed esperimento che potrebbe cambiare la conclusione. Valuta almeno le seguenti opzioni con lo stesso scenario Alice–Bob–Carla.

1. BTC nativo con sole regole attive. Mostra quali dati degli UTXO rimangono leggibili e quali vantaggi offrono tecniche di privacy parziale.
2. Nuovo registro di note fungibili con prove, nullifier e note cifrate in inscription, ordine Bitcoin e verifica locale indipendente. Valuta in parallelo un encoding binario generico per misurare l'overhead di ord.
3. Rune o inscription preesistente in riserva con diritti privati. Dimostra il controllo della riserva e l'esigibilità di ogni diritto. Verifica se ord continua a mostrare il titolare pubblico.
4. Esecuzione tramite metaprotocollo, per esempio Alkanes. Specifica il runtime e il costo di replica. Verifica possibili divergenze degli indexer.
5. Validazione lato client con soli commitment su Bitcoin. Misura il risparmio e indica esattamente quali dati richiedono un canale separato.
6. Batch con prove aggregate, dati integralmente pubblicati su Bitcoin e sequencer sostituibile. Specifica ingresso forzato, ricostruzione delle note e stato in caso di arresto.
7. Bridge ottimistico, federazione, sidechain o modifica futura del consenso come scenari distinti. Elenca quali requisiti ciascuno rilassa.

Per ogni caso disegna il flusso di valore e messaggi. Rispondi alla domanda discriminante: se un blocco contiene una transazione BTC valida con prova applicativa falsa, che cosa rifiutano Bitcoin Core, ord, il client e il custode? Il bene può comunque essere spostato? Descrivi un controesempio concreto per ogni garanzia respinta.

Applica prima i requisiti inderogabili. Poi, tra candidati compatibili, assegna punteggi da 0 a 5 con criteri espliciti e pesi iniziali modificabili: sicurezza del valore 30%, privacy 25%, recuperabilità 20%, costo 15%, usabilità 10%. Indica incertezza e sensibilità ai pesi. Non assegnare zero a un dato sconosciuto. Produci decision.md con verdetti separati “dimostrato”, “plausibile da provare”, “incompatibile con i vincoli” e “evidenza insufficiente”. Distingui limiti di principio, limiti della versione e difficoltà ingegneristiche. Se il requisito forte fallisce, conserva il verdetto e procedi con il prototipo più vicino etichettando la differenza. Se la ricerca è bloccata, limita il lavoro a test preliminari indipendenti.

## 4. Seconda ondata | Prototipo locale dopo la decisione

Usa solo Bitcoin Core regtest isolato, chiavi effimere e unità sintetiche. Nessun denaro reale, servizio pubblico, deploy o transazione su reti pubbliche. Verifica al bootstrap che la rete sia regtest. Fissa versioni, lockfile, licenze e hardware. Se mancano dipendenze documenta l'errore, esegui i test indipendenti possibili e separa simulazioni da misure.

Il coordinatore congela prima formato, interfacce e vettori di prova. Poi avvia in parallelo i moduli seguenti, assegnando directory disgiunte. Riutilizza i ruoli precedenti. Il revisore finale deve essere diverso dall'autore.

**A, transport/** — Crea e decodifica transazioni regtest con dati sperimentali, misura commit e reveal e verifica la lettura da blocchi grezzi. Confronta il risultato con ord se dichiari compatibilità. Fornisci un caso accettato da Core e scartato dal validatore applicativo. Salva transazioni, hash e log privi di segreti.

**B, ledger/** — Implementa parser e macchina a stati deterministica. Definisci rete, versione, asset, genesis, emissione limitata, radici ammesse, commitment, nullifier, payload cifrati, prove e autorizzazioni. Specifica ordine dei byte, lunghezze massime, serializzazione canonica, gestione di versioni ignote e record multipli. Ordina per altezza, posizione della transazione e posizione del record. Applica verifiche e aggiornamenti atomicamente. Gestisci rollback, replay, duplicati e conflitti nello stesso blocco. Non usare il mempool come stato definitivo.

**D, proofs/** — Scrivi la relazione matematica prima del circuito. Per ogni input dimostra apertura di una nota, appartenenza a una radice accettata, autorità di spesa e derivazione univoca del nullifier. Il validatore controlla l'assenza del nullifier nello stato e i duplicati interni. Per ogni output vincola destinatario, valore, asset, casualità e commitment. Impedisci overflow e aritmetica modulare indesiderata. Dimostra conservazione per asset con emissioni e distruzioni esplicite. Vincola al messaggio autorizzato dominio, rete, versione, output, commissioni interne e destinazione di eventuali riscatti. Spiega come si verifica la coerenza tra nota cifrata e commitment e che cosa accade con ciphertext illeggibile. Usa librerie esistenti. Distingui test logico trasparente da prova ZK funzionante. Nessun verificatore fittizio nel percorso dichiarato ZK.

**C, wallet/** — Implementa CLI per generare identità di test, ricevere, scansionare, trasferire, verificare e ripristinare. Specifica chiavi di visione e spesa, gestione dei backup, cifratura autenticata, autenticazione delle coordinate e costi di scansione. Separa firma Bitcoin che finanzia la pubblicazione, autorizzazione della nota, prova ZK e ricevuta facoltativa. Confronta pagamento asincrono e scambio di firme in più round. Per ogni round descrivi messaggio, visibilità, scadenza, costo e comportamento se una parte sparisce. Non pubblicare seed, chiavi, fattori segreti, nonce privati o PSBT contenenti metadati superflui. Evita dipendenze circolari fra firma, txid e contenuto inscritto.

**E, benchmarks/** — Per 1, 2, 8, 32 e 128 pagamenti misura byte delle singole componenti, WU e vbyte di tutte le transazioni, latenze, tempo di verifica, RAM, crescita del database, scansione e tempo di ripristino. Usa vsize = ceil(weight/4) per singola transazione ordinaria, verifica il valore riportato dal nodo e separa eventuali vincoli di policy. Calcola commissioni complessive e per pagamento a 1, 5, 10, 25, 50 e 100 sat/vB come scenari. Se usi tariffe correnti cita fonte e ora. Distingui costo fisso, marginale e costo dell'eventuale relayer. Mostra throughput ipotizzando 0,1%, 1% e 5% del peso dei blocchi, con intervallo medio esplicito. Riporta campioni, mediana e p95 quando giustificato. Non estrapolare misure di un mock a una prova reale.

**F, acceptance/** — Crea un secondo lettore indipendente per i vettori canonici. Esegui test locali su prova modificata, firma errata, radice sconosciuta, nullifier duplicato, valore fuori intervallo, asset diverso, output alterato, record troncato, replay su rete diversa, reorg, riavvio e indisponibilità del relayer. Per ciascuno registra esito previsto e osservato a ogni livello. Confronta la visibilità delle due transazioni di esempio e prova il ripristino del beneficiario da zero. Evidenzia eventuali perdite di privacy attraverso il finanziamento delle fee.

## 5. Condizioni di accettazione e consegna

- Esegui lo scenario completo con tre wallet isolati. Dopo la seconda spesa i saldi attesi sono 63, 25 e 12. Nessun database privato condiviso fra le parti. Ripeti senza servizi opzionali.
- Due ricostruzioni indipendenti devono concordare su radice, nullifier e supply verificabile. Dopo una riorganizzazione devono convergere sulla nuova storia. Un record invalido non altera lo stato applicativo.
- Elimina solo la cache temporanea del wallet di prova e dimostra il recupero con il backup dichiarato e i blocchi. Elenca i byte mancanti se fallisce.
- Per affermare privacy ZK serve una prova reale verificata e rifiutata dopo alterazione. Per affermare riscattabilità serve una prova del percorso di uscita. Per affermare compatibilità Runes serve riscontro con ord standard. Un test superato non equivale a un audit.
- Consegna README con comandi ripetibili da ambiente pulito, projects.csv, fonti e query, decision.md, specifica versionata, diagrammi, modello delle minacce, codice, test, log, vettori, misure CSV e lista dei rischi residui. Esegui di nuovo i comandi documentati. Segna ogni voce come eseguita, fallita, simulata o non verificata.
- Chiudi con una pagina in linguaggio semplice. Spiega cosa si possiede davvero, chi può spenderlo, cosa vede un osservatore, chi verifica, quanto costa un pagamento, cosa succede se il team sparisce e quale esperimento cambierebbe il verdetto. Indica il precedente più vicino e l'eventuale contributo originale ancora da dimostrare. Separa le conclusioni su BTC, Runes, Ordinals e nuovo asset.

Inizia ora dalla prima ondata. Pubblica il primo aggiornamento con ruoli realmente avviati e domande aperte. Al termine di ogni fase riporta risultati, fonti, limiti e decisione successiva.
