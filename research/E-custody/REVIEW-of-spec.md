# Revisione indipendente di `spec/PBIT-v0.md` (DRAFT 0.2) — agente E

2026-12-17 UTC. Letti: spec, `decision.md` R1, `relation-draft.md` (D), `REVIEW-of-D.md` (F), `REVIEW-of-F.md` (D), A §3, §6, §11. Gravità: **A** = due implementazioni divergono, oppure perdita o furto; **M** = griefing, regola mancante, incoerenza; **B** = chiarimento. Le modifiche le applica il coordinatore.

| # | Sezione | Problema | Grav. | Correzione proposta |
|---|---|---|---|---|
| 1 | §3.2 `commit_key_i`, §7.2 | La spec afferma che derivare `commit_key_i` dal seed rende recuperabile un commit confermato senza reveal. Con `internal = NUMS` l'unica spesa è lo script-path, che richiede il leaf, cioè il record (prova e `rseed` casuali). Il record non si ricostruisce dal seed. Anche con internal key = `commit_key_i` il tweak dipende dalla radice Merkle, quindi serve sempre il leaf. L'affermazione è falsa. | A | Togliere "always recoverable from the seed". Il wallet MUST salvare il record (o il leaf) prima di trasmettere il commit. La perdita massima dichiarata è il valore del commit. |
| 2 | §7.1 dove leggono i lettori | "Penultimo elemento del witness" vale anche per input P2WSH (e P2SH-P2WSH), dove quell'elemento è un argomento dello stack, malleabile da terzi (A §3.2). Due lettori possono vedere envelope diversi, e un terzo può iniettare un record. | A | Leggere solo se il prevout è P2TR v1, l'ultimo elemento è un control block valido (33+32k B, leaf version 0xc0) e nessun annex. Il template del leaf è stretto: `0x20 <32> 0xac 0x00 0x63 … 0x68`, nulla dopo `OP_ENDIF`. |
| 3 | §7.1 push | (i) Il push della versione `0x00` è ambiguo: `OP_0` mette sullo stack un vettore vuoto, mentre `01 00` è un byte. (ii) Nel ramo non eseguito i push non minimali sono validi per consenso e per policy, ma il decoder non sa che farne. (iii) Non è chiaro se `OP_1…OP_16`, `OP_1NEGATE` e `OP_0` come chunk contino come push. | A | Versione = `01 00`. Il decoder MUST ignorare l'envelope se un push non è minimale o è un opcode numerico. Un chunk vuoto è vietato. |
| 4 | §7.1, §8.1 | §8.1 ordina per "envelope order within the input", ma §7.1 ammette un solo envelope per leaf e l'ID del record non contiene l'indice dell'envelope, quindi gli ID collidono. | M | Un envelope per input (vedi riga 2), oppure aggiungere `envelope_index` all'ID. |
| 5 | §7.1 payload | Non è definito cosa succede con: byte avanzati dopo l'ultimo record, `n_records = 0`, una `varbytes` più lunga del resto, un massimo di record. | A | Errore di framing → si ignora l'intero envelope; `n_records ≥ 1`; si consuma esattamente il payload; dentro il record, si consuma esattamente la lunghezza dichiarata (V1). |
| 6 | §8.2 tutto-o-niente | La regola è giusta contro lo spam: è la S2 di D, 605 contro 1.086 s/BTC. Ma ha due vie di griefing. (a) Se una firma di envelope usa `ANYONECANPAY`/`NONE`/`SINGLE`, un terzo aggiunge un input con una prova falsa e annulla tutti i record della tx. (b) Dentro la tx, un record spazzatura R1 che porta prima il nullifier di un record onesto R2 fa scartare R2 al passo V4; poi il batch {R1} fallisce e nessuno dei due si applica. | M | Considerare un envelope solo se la sua firma è di 64 B (DEFAULT) o di 65 B con `0x01` (ALL). Così solo chi costruisce la tx può combinare i record; (b) si riduce a censura del relayer, già ammessa. Dichiararlo e testarlo (T34 bis). |
| 7 | §8.2 batch | Con coefficienti casuali, batch e verifica singola concordano solo con alta probabilità. Con coefficienti prevedibili (fissi o derivati da dati che l'attaccante sceglie prima) una prova falsa può passare. | A | Semantica normativa: "il record è valido se la sua prova è valida da sola"; il batch è un'ottimizzazione. Coefficienti ≥ 128 bit da CSPRNG locale, oppure Fiat–Shamir su tutte le prove e gli input pubblici del batch. |
| 8 | §8.2 V-1 | (a) "vsize" non è definito: Core usa la vsize corretta per i sigops. (b) Il rapporto è in virgola mobile. (c) Una tx portante a fee 0 pagata da un figlio CPFP/P2A (A §3.4 variante b, 1p1c) annulla tutti i suoi record. (d) Contro un miner V-1 non serve: la fee la incassa lui. | M | `vsize = ceil(weight/4)` senza sigops. Confronto intero `fee_sat ≥ ceil(min_sat_per_kvB · vsize / 1000)`, con l'unità `sat/kvB` nel manifest. Il wallet MUST pagare il floor sulla tx portante stessa. Dichiarare (d). |
| 9 | §8.2 V5, §8.4 | `minted + v_pub_in` può superare u64 e l'overflow non è definito; per `S` lo stesso. | A | Aritmetica in u128 o controllata: un overflow rende il record invalido. |
| 10 | §8.4 digest | "SHA256(sorted nullifiers)": ordine, codifica di `root` e insieme vuoto non definiti. | M | Nullifier 32 B LE ordinati per byte; `root` 32 B LE; vuoto = SHA256(""). |
| 11 | §6.2, §6.3 | La codifica arkworks "compressed" (LE, flag nei bit alti dell'ultimo byte) non è descritta, e non lo è la serializzazione della VK usata per `vk_id`. Il lettore Python di F non può essere indipendente senza questi dettagli. | A | Specificare byte per byte prova, punti G1/G2 e VK (incluso il prefisso u64 di `gamma_abc`), con vettori in `vectors/`. |
| 12 | §2.1 Poseidon | JSON e procedura Grain sono entrambi fonti; mancano l'ordine ARK/S-box/MDS e l'elemento della S-box nei round parziali. | A | JSON normativo; struttura del round scritta; un vettore per ogni `t`. |
| 13 | §7.3, §9, §10 | §10 dice che il proving key (6,1 MB) è "published as an artifact with its SHA256 in the manifest", ma §7.3 non lo elenca e il manifest non ha il campo. | M | Aggiungere `pk_sha256` e un formato a pezzi (6,1 MB superano i 400 kWU di una tx), oppure dichiarare G5 non soddisfatto per la spesa. |
| 14 | §8 lettura dei blocchi | Non è detto cosa fa un lettore quando mancano il blocco o i prevout (nodo pruned, verbosity 3 senza undo). | A | Il lettore MUST fermarsi e MUST NOT scartare record (come Tacit §3.10: "missing data halts"). |
| 15 | §4 albero | Mancano la regola per l'albero pieno (2^32) e `root(h)` prima dell'attivazione. | B | Foglie oltre 2^32 → record invalido; radice prima dell'attivazione = radice vuota. |
| 16 | §9 | Nessuna rotazione o revoca di `issuer_xonly`: chi compromette la chiave diluisce fino al tetto. | M | Catena di seal "un record per spesa", oppure limite dichiarato. |
| 17 | §6.4 | "One esk per record" non è normativo; con nonce zero il riuso è catastrofico. | M | MUST NOT riusare `esk`; derivarlo come `KDF("esk" ‖ nf_0 ‖ nf_1)`. |
| 18 | Coerenza | `decision.md` §6.12 mantiene SINGLE\|ACP; §6.20 usa 1,4 ms invece di 10 µs/vB. | B | Allineare `decision.md` alla spec. |

## G4: l'utente può uscire da solo?

**Sì, ma solo in autopubblicazione**, se valgono tutte queste condizioni, che la spec deve elencare:
- un UTXO BTC per le fee (collega il pagatore);
- un nodo archivio;
- il proving key (riga 13);
- il record salvato prima del commit (riga 1);
- il floor pagato sulla tx portante (riga 8);
- un envelope non censurato e non vietato: un soft fork come BIP-110 (agosto 2026) bloccherebbe i nuovi reveal;
- anchor ≤ 2016 blocchi ed expiry rispettati.

Con un relayer l'utente non esce da solo: il relayer può censurare o annullare il batch. Il rimedio è ripubblicare, perché i nullifier non sono consumati. Il BURN non è un riscatto in BTC.
