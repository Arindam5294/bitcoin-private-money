<!-- Trascritto dal coordinatore il 2026-12-16 dall'appendice del messaggio finale dell'agente B: il harness impedisce ai sottoagenti di scrivere REPORT.md. Testo non modificato, salvo questa nota. Eventuali risposte successive di B sono in fondo, sezione "Addendum". -->

# Agente B — Archeologia Ordinals e Runes

Data: 2026-12-16 UTC. Rete: regtest isolato (rpc 18502, p2p 18512, ord 18522), `-listen=0 -connect=0`, `"chain": "regtest"` verificato all'avvio e dopo il riavvio. Strumenti: bitcoind/bitcoin-cli v32.1.0, ord 0.29.2 (`5df8612`), Python 3.9.6 (stdlib + `bips/bip-0340/reference.py`), Rust 1.100.1, Node v24.15.0. Web: sì. Mainnet solo in lettura (mempool.space, API pubbliche dei progetti). Chiavi effimere solo nello scratchpad.

Etichette: [TEAM] [CODE] [CHAIN] [REPL] [INF] [MEM-non verificato].

## 1. Modello concettuale

| Oggetto | Dove sta | Chi lo impone | Se lo si ignora |
|---|---|---|---|
| A. Inscription come contenuto | witness tapscript `OP_FALSE OP_IF "ord" … OP_ENDIF` | nessuno: Core valida solo lo script [CODE] `src/inscriptions/envelope.rs` | resta nei blocchi; non cambia nulla per Bitcoin |
| B. Proprietà del sat | UTXO che contiene il sat | **consenso Bitcoin** (firma). L'attribuzione sat→inscription è di ord (`inscription_updater.rs`, FIFO/Flotsam) | un wallet non-ord sposta il sat secondo il FIFO, eventualmente alle fee |
| C. Diritto privato (nota) | commitment/nullifier/ciphertext/prova in OP_RETURN o witness | solo l'indexer del progetto; Core accetta qualsiasi byte [REPL] (§2.3: tutti `allowed: true`) | chi non usa l'indexer non vede il diritto; se la nota rappresenta un UTXO di riserva, la chiave della riserva lo spende comunque (§6) |
| D. Saldo dell'indexer (BRC-20, Runes, Alkanes) | stato derivato | ord (Runes, legato agli UTXO), OPI/UniSat (BRC-20, per pkscript), metashrew + alkanes.wasm | wallet ignari bruciano (cenotaph, edict verso OP_RETURN) o non vedono il saldo |

[INF] G3 vale solo per B. Una nota privata (C) su una Rune (D) in riserva (B) aggiunge la fiducia nella chiave della riserva.

## 2. Runes in ord 0.29.2

### 2.1 Decodifica [CODE] `crates/ordinals/src/runestone.rs`

1. `payload`: è il **primo** output `OP_RETURN OP_13`. Gli OP_RETURN senza OP_13 vengono saltati. I push vengono concatenati. Opcode non-push → `Opcode`; script invalido → `InvalidScript`. I runestone successivi non sono mai letti.
2. Interi LEB128 u128; oltre 18 byte, overflow o troncato → `Varint`.
3. `Message::from_integers`: coppie tag/valore. Dal tag 0 in poi gli edict sono a gruppi di 4 (Δblock, Δtx, amount, output). Gruppo incompleto → `TrailingIntegers`; id invalido → `EdictRuneId`; output oltre il numero di output → `EdictOutput`; tag senza valore → `TruncatedField`.
4. Tag: Flags 2, Rune 4, Premine 6, Cap 8, Amount 10, HeightStart/End 12/14, OffsetStart/End 16/18, Mint 20, Pointer 22, Divisibility 1, Spacers 3, Symbol 5, Cenotaph 126, Nop 127. Flag: Etching bit0, Terms bit1, Turbo bit2, Cenotaph bit127.
5. Flag residui → `UnrecognizedFlag`; tag pari residui → `UnrecognizedEvenTag`; overflow della supply → `SupplyOverflow`; tag dispari residui ignorati.

**Non scritto nella spec** [CODE]: `Tag::take` lascia il campo nella mappa se la validazione fallisce. Quindi Pointer fuori range o Mint invalido (tag pari) danno un cenotaph etichettato `unrecognized-even-tag`. Divisibility oltre 38, spacers e symbol invalidi (tag dispari) sono ignorati. Un edict con `output == n_output` distribuisce fra tutti gli output non-OP_RETURN.

Elenco completo dei flaw (`flaw.rs`): EdictOutput, EdictRuneId, InvalidScript, Opcode, SupplyOverflow, TrailingIntegers, TruncatedField, UnrecognizedEvenTag, UnrecognizedFlag, Varint. Coincide con la spec live (WebFetch 2026-12-16).

### 2.2 Esecuzione [CODE] `rune_updater.rs::index_runes`

- **Input:** i saldi degli input finiscono in `unallocated`.
- **Mint:** anche dentro un cenotaph incrementa `mints`; nel cenotaph l'importo è bruciato.
- **Etching:** richiede nome valido, non riservato e non usato, più un commitment nel tapscript di un input che spende un output P2TR con almeno 6 conferme.
- **Edict:** importo 0 significa tutto; l'id 0:0 indica la rune appena incisa.
- **Cenotaph:** tutto `unallocated` viene bruciato.
- **Resto:** va al `pointer` o al primo output non-OP_RETURN; se non esiste, è bruciato. Gli output OP_RETURN bruciano ciò che ricevono.

### 2.3 Esperimento regtest [REPL]

Rune `PRIVATE•BIT•RUNE` (128:1, divisibility 0, premine 1000, cap 10×100). Etch con `ord wallet batch`: commit `56df9b1d…4723`, reveal `1329874a…12cc`, 776 sat a 2 sat/vB, reveal 234 vB. `ord wallet send` di 1500 unità (tx `1d6800fc…8531`) avviene **senza runestone**.

Le tx sono costruite a mano (`scripts/btx.py`: BIP340/341 sopra `bips/bip-0340/reference.py`), con 100 unità in input ciascuna; `testmempoolaccept` su Core v32.1, mining, rilettura con ord. Comandi: `python3 -I scripts/runes_experiments.py` poi `… verify`. Log in `logs/runes-exp/`.

| Scen. | Dati aggiunti | Core | ord | Bob/Alice | Bruciate | vB |
|---|---|---|---|---|---|---|
| S01a | edict 37→Bob, pointer=change | ok | runestone | 37/63 | 0 | 232 |
| S01b | senza pointer | ok | runestone | **100**/0 | 0 | 230 |
| S02 | OP_RETURN PBIT+64 B senza OP_13 (vout0) | ok | runestone (vout3) | 37/63 | 0 | 311 |
| S03 | commitment sotto tag dispari 33 | ok | runestone | 37/63 | 0 | 272 |
| S04 | tag pari 32 | ok | cenotaph unrecognized-even-tag | 0/0 | 100 | 272 |
| S05 | interi dopo l'edict | ok | cenotaph trailing-integers | 0/0 | 100 | 270 |
| S06 | push di 64 B dentro l'OP_RETURN OP_13 | ok | cenotaph edict-output | 0/0 | 100 | 297 |
| S07 | OP_1 dopo il payload | ok | cenotaph opcode | 0/0 | 100 | 233 |
| S08a | runestone valido, poi un secondo invalido | ok | runestone | 37/63 | 0 | 264 |
| S08b | invalido per primo | ok | cenotaph | 0/0 | 100 | 264 |
| S09 | edict 37 → OP_RETURN della nota | ok | runestone | —/63 | 37 | 236 |
| S10 | pointer → OP_RETURN della nota | ok | runestone | 37/0 | 63 | 279 |
| S12 | solo output OP_RETURN | ok | nessuno | — | 100 | 205 |
| S13a | mint + tag dispari | ok | mint | +100 | 0 | 191 |
| S13b | mint + tag pari | ok | cenotaph con mint | — | 100 (mint contato nel cap) | 191 |
| S11a | reveal: envelope (metaprotocol privatebit-test) + input runico + edict | ok | runestone + inscription | 37+ins/63 | 0 | 279 (+154 commit) |
| S11b | come S11a senza runestone | ok | inscription | 100+ins/0 | 0 | 259 (+154) |
| S14a | deposito a "pool" K3 + nota | ok | — | K3=100 | 0 | 259 |
| S14b | K3 sposta a Bob senza prova | ok | — | Bob=100 | 0 | 212 |

- **Contabilità:** `burned` = 800, `mints` = 7. Gli output spesi mostrano 0 nella seconda lettura; i loro valori sono confermati dalla prima lettura e dagli output a valle.
- **Esempio:** S04 (`S04-unknown-even-tag.rawtx.hex`, txid `3d354919…1e13`) → `{"Cenotaph":{"flaw":"unrecognized-even-tag"}}`.
- **Vista di un indexer di progetto** (`scripts/app_view.py`, `logs/runes-exp/app_view.md`):
  - legge la nota PBIT in S02, S09, S10, S12 e S14a;
  - legge il tag 33 in S03 e S13a;
  - legge l'inscription con metaprotocol in S11a/b.
  - In S09, S10 e S12 registrerebbe la nota mentre ord registra un burn. In S14b ord sposta i 100 a Bob, mentre la nota "in pool" resta senza copertura.
- **Regole per chi progetta:**
  - niente dati nel runestone, salvo tag dispari;
  - mai edict o pointer verso un OP_RETURN applicativo;
  - pointer sempre esplicito;
  - note in un OP_RETURN senza OP_13 o nel witness: costano +79 vB per 68 B (S02 contro S01a).
- **Policy di Core:** v32.1 ammette più OP_RETURN con un budget aggregato `MAX_STANDARD_TX_WEIGHT/4` (`policy.h:84`, `policy.cpp:137-151`).

## 3. Inscription in ord 0.29.2 [CODE] [REPL]

L'envelope è letto da ogni input con `witness.tapscript()` (API deprecata, non verifica il control block: `src/lib.rs:257`).

| Tag | Campo | Note |
|---|---|---|
| 1 | content type | |
| 2 | pointer | |
| 3 | parent | il parent deve essere speso nella stessa tx |
| 5 | metadata CBOR | |
| 7 | metaprotocol | non indicizzato |
| 9 | content encoding | |
| 11 | delegate | |
| 13 | rune | commitment del nome |
| 15 | note | riservato |
| 17 / 19 | properties / property encoding | gallery, title, traits |
| 66 | unbound | riservato |
| 255 | nop | |

- **Curse:** campo pari sconosciuto, duplicato, incompleto, non nel primo input, offset diverso da 0, pointer, pushnum, stutter, reinscription.
- **Jubilee:** mainnet 824544, regtest 110. Dopo la jubilee le inscription cursed diventano `vindicated`, ma quelle con campo pari sconosciuto o input da 0 sat restano `unbound`.

Esperimenti (`scripts/inscription_experiments.py`, `logs/inscr-exp/results.json`):
- **I1:** parent dichiarato senza spenderlo → `parents: []`.
- **I2:** reveal che spende l'UTXO del parent (firma di Bob) → `parents: [c83c47…i0]`.
- **I3:** tag pari 22 → `charms: [unbound, vindicated]`, satpoint `0000…:0:0`, `address: null`.

Come un protocollo ritrova i propri record (`index.rs`, rotte `/r/*`):

| Metodo | Indice in ord | Costo per un nuovo client | Vincolo |
|---|---|---|---|
| Parent comune | `SEQUENCE_NUMBER_TO_CHILDREN`, `/r/children` | lookup diretto | ogni record richiede di spendere il parent, quindi un solo titolare pubblica |
| Metaprotocol o content type | nessuno | scansione completa | nessuno |
| Magic nel witness o in OP_RETURN | n/a | scansione di ogni blocco (SHORD dichiara ~1,1 MB/blocco di cache) | nessuno |

La recursion (`/r/*`) legge lo stato da un server ord: un verificatore inscritto non diventa indipendente da ord.

## 4. Catalogo

Righe complete in `projects.csv` (26).

| Famiglia | Privacy reale | Bene | Verificatore | Stato |
|---|---|---|---|---|
| Ordinals, Runes, BRC-20, CBRC-20, SRC-20, Atomicals | nessuna | vari | indexer | attivi |
| Swap module BRC-20 (bp02) | nessuna | BRC-20 nel modulo | indexer + sequencer | dichiarato |
| BRC2.0 | nessuna (precompile bn254 presenti) | BRC-20 depositati | revm negli indexer | dichiarato mainnet |
| Alkanes, Protorunes, METASHREW, OP_NET | nessuna | token e contratti | WASM negli indexer | attivi |
| **SHORD v1** | proprietario e storia nascosti | NFT + crediti | Groth16 nell'indexer | mainnet; parent verificato; test eseguiti |
| **Tacit pool 0x6C/0x6D** | importo, mittente, destinatario | asset Tacit fungibili | Halo2-KZG nell'indexer | mainnet; prova verificata in locale |
| Tacit, trasferimenti confidenziali | importi | asset Tacit | Pedersen + BP+ + kernel | dichiarato |
| sBRC-20 | dichiarata | nuovo token | nessuno | solo spec |
| ZKane (+2 fork) | nessuna | alkane | stub | abbandonato |
| Shielded Bitcoin (alloc init) | dichiarata | BTC | PIPEs v2 | paper (→ E) |
| AMM Runes (RichSwap/REE, radFi, Bound) | nessuna | Rune/BTC | soglia, 2-di-2, FROST | dichiarato |

Cosa serve all'utente e cosa succede se il team sparisce:

| Progetto | Cosa serve all'utente | Se il team sparisce |
|---|---|---|
| Runes (ord) | wallet che decodifica i runestone come ord | nulla cambia |
| SHORD | vault e seed; mint e buy richiedono la firma della piattaforma [TEAM] | si può tenere, inviare, listare e recuperare il pezzo (escape dopo 1008 blocchi). Mint e buy si fermano nelle collezioni a chiave singola. Il builder di transazioni non è nel repo [CODE] |
| Tacit pool | dapp, seed, prova sul dispositivo, relayer opzionale | indexer e relayer eseguibili da chiunque; record ospitati (A9) per input con storia AMM/cross-out; cBTC dipende da Ethereum e oracoli |
| sBRC-20 | nulla di eseguibile | n/a |
| ZKane | nulla di funzionante | depositi non prelevabili [INF] |
| BRC-20, swap module, BRC2.0 | servizio che inscrive; sequencer per il modulo swap | i saldi restano negli indexer; senza sequencer il modulo swap si ferma (solo liveness) |
| AMM Runes | wallet PSBT | senza i firmatari il pool è fermo [INF] |

## 5. Schede dei casi vicini

### 5.1 Tacit, pool schermato nativo (precedente più vicino)

```mermaid
sequenceDiagram
  participant A as Alice
  participant R as Relayer (opz.)
  participant BTC as Bitcoin
  participant IX as Indexer pool
  participant B as Bob
  A->>BTC: commit P2TR(NUMS, <pk> CHECKSIG OP_FALSE OP_IF "TACIT" 01 ... ENDIF)
  A->>BTC: reveal T_BTC_SHIELD (vin0 envelope, vin1 nota trasparente 100) + kernel + boundary + prova (root=0)
  BTC->>IX: blocco; verifica boundary, kernel, prova; appende leaf
  A->>A: prova join-split: 37 a Bob, 63 a sé; anchor H-144..H-1
  A->>R: payload T_BTC_SPEND firmato EdDSA
  R->>BTC: carrier che spende il suo UTXO bind e paga la fee
  BTC->>IX: anchor, nullifier, prova; 2 leaf
  B->>B: scansiona leaf+pk_eph+ct_note, ECDH con view key, ricostruisce leaf e cammino
  B->>R: spend 12 a Carla, 25 a sé
```

**Esempio di transazione** [CHAIN]: `2556426c6dd2a320794e57824954ca399d512ab894937e38e0567d6fc0c9cfe3`, blocco 969148, 3862 WU (966 vB), fee 1166 sat.
- vin0: P2TR script-path, witness [64, 3158, 33]; payload 3095 B, opcode 0x6C.
- vin1: P2WPKH 546 sat (la nota trasparente).
- vout0: P2WPKH 546 sat.
- `ord decode` locale: nessuna inscription, nessun runestone.

**Riproduzione** [REPL] (`src/tacit-shield-check/`, che usa in sola lettura `btc-pool-halo2` e `btc-pool-zk-core`):
- vk digest uguale al pin;
- sha256 di `vk.bin` (81ec8357…) e `params-k13.bin` (24807dc2…) uguali a `pin.json`;
- boundary valido;
- prova valida in 2,2 ms;
- un bit alterato nella prova o nel body → invalida;
- leaf uguale a `0x18e948f3…` dell'API.
- Controlli prima di eseguire: nessun `build.rs`; dipendenze da crates.io più halo2 PSE v0.3.0.
- Non verificati: kernel e antenato trasparente, derivazione dei params dal ptau, una spend.

**Stato** [TEAM, API]: 794 leaf, tip 980413, start 969026.

**Costi:**
- shield: 966 vB;
- G5 [INF]: vk (26.823 B) + params (524.420 B) ≈ 551 KB, circa 138k vB.

**Fiducia:**
- setup: solo il ptau Hermez pot18;
- revisioni: solo modelli AI;
- assunzione A9 per input con storia AMM/cross-out;
- un'operazione fallita distrugge gli input;
- cBTC è garantito solo economicamente.

**Domanda discriminante:** con una prova falsa Core accetta, ord non vede nulla, l'indexer rifiuta l'envelope, e in uno shield le note trasparenti in ingresso sono distrutte.

**Componenti riutilizzabili:** `spend.circom`, `btc-pool-halo2`, `btc-pool-zk-core`, chiavi a livelli, finestra di anchor, relayer con `bind`, indexer con undo log e controllo della PoW.

**Primo ostacolo al porting:** il pool accetta solo note Tacit. Portarlo a una Rune richiede una riserva UTXO con una chiave, cioè fiducia senza covenant. Per un nuovo asset il porting è diretto.

### 5.2 SHORD v1

```mermaid
sequenceDiagram
  participant U as Acquirente
  participant P as Piattaforma (gateKey/lockKey)
  participant BTC as Bitcoin
  participant IX as Indexer SHORD
  participant S as Venditore
  U->>P: richiesta mint
  P-->>U: co-firma gate coin
  U->>BTC: OP_RETURN MINT 173 B + pagamenti
  S->>BTC: OP_RETURN TRANSFER 462 B (nf, cmOut, ct 88 B, Groth16)
  BTC->>IX: anchor [H-100,H-1], nf, verify
  S->>BTC: LIST + lock P2TR(lockKey, 1008 CSV <returnKey>)
  P-->>U: co-firma del lock se il pagamento è corretto
  U->>BTC: BUY che spende il lock
```

- **On-chain** [CHAIN]: parent `896803ff…` al blocco 969343, JSON con `gateKey`/`lockKey` e senza `spendVkeyHash`.
- **API** [TEAM]: 16.332 note a 980414, 6 collezioni.
- **Riproduzione** [REPL]: `npm ci --ignore-scripts` (174 pacchetti; script di installazione di blake-hash ed esbuild non eseguiti), poi `npm test`: 10 file passati. Ma `test/lib/synth.mjs:75` imposta `ix._verify = async () => true`; la produzione usa `snarkjs.groth16.verify` (`src/v1/indexer.mjs:152`).
- **Costo** [INF]: l'OP_RETURN di una TRANSFER pesa circa 477 vB.
- **Natura del bene:** pezzi unici a NUMS; i tickets non sono moneta.
- **Primo ostacolo al porting:** non c'è join-split di valore.

### 5.3 sBRC-20

- Spec v0.1 con le operazioni deploy, mint, transfer, shield, xfer, unshield. Sistema di prova non ancora scelto; nessun codice.
- Incoerenza nella pagina: l'esempio di `xfer` mostra `tick`, `to` e `amt` in chiaro, mentre il testo dice che non compaiono on-chain.
- BRC-20 esistenti: "being evaluated", cioè non convertibili oggi.

### 5.4 ZKane

- Witness fittizio (`proof: vec![1,2,3]`): "skip proof verification in this demo".
- La root è un contatore dei depositi e Poseidon è un placeholder (somma e quadrato).
- Il circuito Noir non è collegato al contratto; i due fork sono identici.

### 5.5 Piattaforme ospiti (non private)

- **Alkanes:**
  - protostone sotto il tag 16383 (dispari, ignorato da ord); contratti WASM con fuel;
  - versioni non allineate producono stato divergente (README);
  - protoburn solo in `#[cfg(test)]`.
- **BRC2.0:**
  - revm negli indexer; deposito tramite `OP_RETURN "BRC20PROG"`;
  - precompile bn254 disponibili.
- **OP_NET:** contratti WASM su L1, solo fonti secondarie.

## 6. Pool e riserve

| Sistema | UTXO | Controllo | Fuori protocollo | ord vede | Indexer del progetto vede |
|---|---|---|---|---|---|
| Pool a chiave singola (S14) | P2TR(K3) | 1 chiave | sì (S14b) | K3, poi Bob | nota scoperta |
| Arte SHORD | NUMS | nessuno | impossibile | ferma | proprietario privato |
| Gate coin SHORD | P2TR(gateKey) | piattaforma o 2-di-3 | rifiuto di firmare | — | mint valido solo con la gate coin |
| Lock SHORD | P2TR(lockKey, 1008 CSV) | piattaforma + escape del venditore | spendere il lock chiude la listing | output | stato della listing |
| Pool Tacit | nessuno | — | n/a | nulla | leaf/nullifier |
| Lock cBTC Tacit | chiave del locker | locker | possibile, coperto da collaterale wstETH | output | lock |
| Swap module BRC-20 | nessuna riserva | sequencer | può censurare | inscription | saldi |
| BRC2.0 | nessuna riserva | indexer | n/a | inscription | EVM |
| Alkanes / fr-BTC | contratti senza UTXO; fr-BTC presso firmatari SUBFROST [TEAM] | firmatari | fr-BTC: sì | tag dispari | stato |
| RichSwap/REE | 1 UTXO per pool | soglia ICP [TEAM] | dipende da ICP | Rune | AMM |
| radFi | 2-di-2 con scadenza | utente + protocollo | dopo la scadenza, l'utente | Rune | — |
| Bound | FROST | validatori | dipende dalla soglia | Rune | — |

## 7. Matrice del mandato (vista B)

| Bene | G1 | G2 | G3 | G4 | Note |
|---|---|---|---|---|---|
| Rune esistente | sì (fuori dal runestone) | sì | no | no senza covenant | nessun precedente |
| Inscription per ID | sì | sì | no | no (NUMS) | SHORD |
| BRC-20 esistente | sì | sì | no | dipende dagli indexer | BRC2.0 possibile; sBRC-20 non converte |
| Nuovo asset | sì | sì (A9 per Tacit) | no | nessun custode | Tacit |
| Credito contro riserva | sì | sì | no | no | cBTC: garanzia economica |

## Opportunità

1. **Note Tacit in un envelope compatibile con ord** (metaprotocol), per avere G1 in forma "inscription ord".
   - Primo ostacolo: il parent non può fare da indice (I1/I2), quindi serve la scansione completa; inoltre il titolare pubblico dell'inscription non ha significato e confonde i wallet.
   - Esperimento: misurare byte, vB e tempo di scansione per envelope TACIT, envelope ord e OP_RETURN su un blocco regtest pieno.
   - Effetto utente: wallet dedicato che nasconde queste inscription.
2. **Burn-to-shield a senso unico per una Rune esistente** (edict verso OP_RETURN, nota 1:1).
   - Primo ostacolo: senza riserva non c'è ritorno, quindi il bene non è più "Rune riconosciuta da ord" (va dichiarato).
   - Esperimento: lato ord già fatto (S09); manca il lato indexer.
   - Effetto utente: uscita solo verso il nuovo asset; i mercati Runes non lo riconoscono.
3. **Pool privato BRC-20 in BRC2.0** (deposito OP_RETURN BRC20PROG + verificatore Groth16 su precompile bn254 + relayer).
   - Primo ostacolo: gas e dimensioni delle inscription non misurati; senza relayer il pkscript del chiamante è visibile.
   - Esperimento: `brc20_prog` in locale, misura di gas e byte.
   - Effetto utente: nessuna custodia, ma wallet compatibili BRC2.0.
4. **Linter di runestone** con i 20 vettori di regtest come test di accettazione e guardia prima della firma.
   - Primo ostacolo: nessuno tecnico.
   - Effetto utente: evita burn accidentali.

## 8. Limiti

- Tre passate di ricerca, la seconda con nuove famiglie: nessuna copertura completa.
- Non verificati: TRANSFER SHORD, spend Tacit, protoburn su mainnet, custodia degli AMM Runes.
- ordinals.com bloccato da Cloudflare.
- I numeri presi dalle API (Tacit, SHORD) sono dichiarazioni dei team.

## Addendum

Risposta di B alle domande del coordinatore (seconda consegna, trascritta dal coordinatore; prevale sul testo sopra dove diverge).

## Agente B: risposta al coordinatore (aggiunta al report precedente)

In breve: Tacit usa BN254, quindi eredita il rischio segnalato dall'EF. È a rischio la soundness (si possono contraffare note), non la privacy. Una contraffazione nel pool non sarebbe rilevabile on-chain. Le tre osservazioni di A sono integrate nelle regole di formato. Ho aggiunto U7–U9 in `URGENT.md`. bitcoind e ord restano fermi.

### 1. Tacit: curva, SRS, recupero delle note, fee, uscita verso BTC, BN254

**Curva.** BN254. `dapp/btc-pool/pin.json`: `"system": "halo2-kzg-bn254"`. `btc-pool-halo2/src/srs.rs` usa `halo2curves::bn256` e verifica che il modulo del ptau sia quello di BN254. Il loro documento di sicurezza (assunzione A3a) assume la knowledge soundness "in the algebraic group model under q-DLOG" su BN254 [CODE].
- Sono in BN254 anche il mixer legacy e l'AMM batch (Groth16) e il wrap SP1 Groth16 del lato Ethereum.
- SHORD usa Groth16 `"curve": "bn128"` (`zk/spend_vkey.json`) [CODE].

**SRS.**
- Origine: Hermez `powersOfTau28_hez_final_18.ptau`. BLAKE2b pinnato in `srs.rs` (`7e6a9c2e…`); CID IPFS in `docs/CEREMONY.md` (`bafybeigb43f…sizri`). Nessuna cerimonia specifica per il circuito [CODE].
- Cosa verificano: `srs.rs` controlla con pairing che i punti siano potenze di un unico τ e deriva `params-k13` in modo deterministico. Non può dimostrare che τ sia ignoto: quello si regge su "1 contributore onesto" della cerimonia Hermez.
- Scaricabilità oggi [REPL]:
  - URL Google usato nel loro `dapp/circuits/build.sh`: **403 AccessDenied**, anche per pot14;
  - gateway IPFS (ipfs.io, dweb.link): 429.
  - Quindi oggi non ho potuto rifare la derivazione dei params. Ho verificato solo che `params-k13.bin` e `vk.bin` coincidono con i pin.

**Note recuperabili dal solo destinatario?** Sì per progetto [CODE]. Ogni output on-chain è `leaf ‖ pk_eph(33) ‖ ct_note(24)`. Il destinatario fa ECDH `s = v·E` (secp256k1), deriva le chiavi, decifra l'importo (AEAD keccak con tag di 16 B) e ricontrolla la leaf. Il cammino Merkle si ottiene dal replay dei blocchi dal 969026.
- Unica dipendenza esterna: l'assunzione A9. Se uno shield spende note con storia AMM o cross-out, il replay accetta quello shield in base a record ospitati dal worker Tacit; quindi anche l'albero (e le radici) dipende da quei record.
- Non l'ho provato: serve un wallet con chiavi.

**Chi paga le fee e cosa rivela.**
- Se l'utente pubblica da sé, paga lui e il suo wallet BTC è visibile. Se usa un relayer, paga il relayer, rimborsato con una nota dentro il pool; il relayer vede l'orario e l'origine del payload, e i suoi carrier sono collegabili tra loro [TEAM, §4 della loro analisi di sicurezza].
- Osservato su mainnet [CHAIN] (`logs/tacit-chain-linkage.txt`):
  - lo stesso indirizzo `bc1qcatf4qjqmyxr54phznwsr7r79l47uxena4yt20` finanzia lo shield `d5faeb81…` (blocco 979887);
  - lo stesso indirizzo finanzia il commit della spend `2b45f19a…` (blocco 980180);
  - e riceve l'exit di quella spend (`dest_spk_hash` verificato).
  - Shield ed exit sono quindi collegati in chiaro.
  - I carrier del relayer sono concatenati dall'UTXO `bind` (`8f02fc18…:0` → `755ff85e…`).
  - Età degli anchor osservata: 12–14 blocchi.

**Uscita verso BTC e chi la controlla.** Non esiste un'uscita senza fiducia.
- L'exit dal pool crea una nota Tacit trasparente, non BTC.
- "Exit to sats" è uno scambio atomico con un maker che paga in BTC: niente custodia, ma serve una controparte [CODE, SPEC §3.10].
- cBTC: il lock BTC resta nella custodia del locker, che può spenderlo fuori protocollo. La garanzia è economica (escrow wstETH ≥1,5× con slashing su Ethereum) [TEAM].
- Peg BitVM2 (pBTC): solo design, "Nothing here is enabled" (`DESIGN-btc-pool-native-peg.md`) [CODE].

**BN254 (post EF del 2026-12-06).**
- Il post esiste, firmato Drake e Sanso; copia in `logs/web/ef-bn254-warning.html`. Dice di trattare BN254 come insicura anche contro attaccanti classici, ma non indica attacco, bit di sicurezza o primitive colpite.
- Fonti secondarie: ~60 bit secondo Buterin (contestato); 2^97,1 byte di memoria per un attacco proposto. ePrint 2026/1776 non c'entra: tratta torsioni nei gadget dei circuiti.
- Esposizione di Tacit [INF]:
  - **soundness:** da e(G1, τ·G2) = e(G1, G2)^τ, chi risolve il logaritmo discreto in GT (o nei gruppi della curva) ricava τ e può forgiare prove, cioè note contraffatte;
  - **privacy:** non dipende da BN254. La ZK viene dal blinding (A3a), le note sono cifrate con secp256k1, BabyJubJub è un'assunzione separata (A5a).
- Aggravante [INF]: gli importi sono nascosti anche agli ingressi e alle uscite del pool, e le note trasparenti sono commitment Pedersen. Non c'è un contatore pubblico dell'offerta per asset come in Zcash: note contraffatte uscirebbero come note trasparenti indistinguibili e non rilevabili.
- Nel repo è in corso una cerimonia BLS12-381 (`ceremony-phase1`, `ceremony-bls-phase2`) per le prossime chiavi SP1 e per il pool EVM v2. Nessun documento la collega al pool Bitcoin 0x6C/0x6D [CODE].
- SHORD ha già un setup a contributo singolo; BN254 aggiunge una seconda strada per forgiare. Una contraffazione emergerebbe come pezzo listato due volte, perché i pezzi diventano pubblici al LIST [TEAM].

### 2. Osservazioni di A integrate nelle conclusioni sul formato (U9)

1. **ord non convalida il contenuto applicativo.** Coerente con il modello §1 e con I1–I3. Regola: l'identità di una nota è nullifier/commitment, mai inscription ID o numero (anche Tacit lo assume: "nothing here treats a proof's bytes as an identity").
2. **OP_RETURN che inizia con OP_13 = runestone.** Ord legge solo il primo (S08b). Un OP_RETURN applicativo con OP_13 messo prima del runestone vero lo sostituisce e produce un cenotaph, che brucia anche le Rune di un input runico usato per sbaglio come fee. Senza runestone quelle Rune vanno al primo output non-OP_RETURN (S01b/S11b), che può essere del relayer [INF]. Regola: mai OP_13 in un OP_RETURN applicativo; escludere gli UTXO runici dalla selezione delle fee.
3. **OP_SUCCESS nell'envelope.**
   - Core [CODE]: pre-scansione in `interpreter.cpp:1847-1861`, quindi la leaf riesce senza firma. Per consenso è valida; `policy.h:130` (DISCOURAGE_OP_SUCCESS) la rende non standard. Chi può prenderla è chi arriva a un miner, appena lo script è visibile.
   - ord [CODE]: `envelope.rs` (`Some(_) => return Ok((false, None))`) abbandona l'envelope, quindi nessuna inscription.
   - Regola: l'encoder usa solo push canoniche (come `btx.envelope_script`) e controlla l'assenza di OP_SUCCESS prima di finanziare il commit.

### 3. Regola del harness

Rispettata: non ho aggirato il blocco su REPORT.md. Il testo completo era nel messaggio precedente. Da integrare nell'appendice:
- **§2.3 e §3:** aggiungere le tre regole di U9.
- **§5.1, "Fiducia":** curva BN254 e SRS Hermez pot18 non scaricabile oggi dall'URL usato dal loro build script; contraffazione non rilevabile; collegamento shield–exit osservato on-chain (U8); nessuna uscita verso BTC senza fiducia (cBTC economico, peg BitVM2 solo design).
- **§7, riga "Nuovo asset":** "soundness dipendente da BN254 se si riusa il verificatore Tacit".
- **Opportunità 1:** riusare la relazione, non il backend: portare `spend.circom` su un sistema non BN254.
- **Opportunità 3:** usare i precompile BLS12-381 di BRC2.0 (0x0b–0x11 da PRAGUE, mainnet h 923.369 [CODE]) invece di bn254.
- **§8 Limiti:** parametri dal ptau non rifatti (URL Google 403, IPFS 429); attacco BN254 non quantificato dalla fonte primaria.

### File aggiornati

Tutti in `research/B-ordinals/`:
- `URGENT.md` (U7–U9)
- `logs/tacit-chain-linkage.txt`
- `logs/web/ef-bn254-warning.html`
- `logs/web/eprint-2026-1776.html`
- `logs/web/tacit-tx-*.json`, `logs/web/tacit-commit-*.json`

