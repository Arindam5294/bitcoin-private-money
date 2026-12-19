# acceptance/ — secondo lettore indipendente, test T01–T36, scenario (F)

Owner: F (decisions/02-wave2-plan.md). Spec di riferimento: `spec/PBIT-v0.md` DRAFT 0.8 (lettore allineato alla 0.7; la 0.8 cambia solo la politica di wallet e relayer). Tutto in **Python 3.9 stdlib**, più due eccezioni:
- **snarkjs 0.8.0 via Node** per verificare le prove (eccezione concessa dal coordinatore). Uso in sola lettura l'installazione di D: `research/D-crypto/bench/circom/node_modules/snarkjs`; si può cambiare con `SNARKJS_MAIN`.
- **Due strumenti Rust in `tools/`** che usano in sola lettura i crate di D. `f-d-poseidon-export` esporta parametri e vettori di D per il confronto. `f-deploy` genera le chiavi Groth16 insicure dello scenario. Nessuna nuova dipendenza: hanno un `[workspace]` proprio e sono compilati `--offline` con un target separato.

Il lettore è scritto dalla spec, non dal codice Rust. Verifica le prove con snarkjs, mai con arkworks.

## Struttura

| Percorso | Contenuto |
|---|---|
| `reader/field.py` | campo scalare BLS12-381, codifica canonica |
| `reader/grain.py` | Grain LFSR, costanti, MDS, algoritmi 1–3 e numero di round dello script di riferimento (`params/generate_params_poseidon.reference.sage`, SHA256 `a451c8b8…8577`) |
| `reader/regen_params.py` | rigenerazione dei parametri e rapporto `results/poseidon-regen-report.json` |
| `reader/poseidon.py` | `H_tag` |
| `reader/bls.py` | decodifica BLS12-381: curva, sottogruppo, nessun punto all'infinito; conversione per snarkjs |
| `reader/secp.py` | secp256k1, BIP340 |
| `reader/record.py` | envelope §7.1 (0.7: solo input taproot script-path), payload, record §6.2, M ed `ext_hash` §6.3 |
| `reader/ledger.py` | V-1…V8, staging, batch tutto-o-niente **per envelope** (0.7), interi esatti, arresto sui dati mancanti (§8.5.7), undo per reorg, digest §8.4 |
| `reader/main.py` | CLI: `sync`; stampa `<altezza> <digest>` (§8.5.5); esce con codice 3 e `HALT` se manca un blocco |
| `reader/snarkjs_verify.cjs`, `reader/verifier.py` | ponte verso snarkjs |
| `tools/btc.py` | bech32m, taproot, sighash BIP341, commit/reveal per iniettare record (solo test) |
| `tools/fakevk.py` | VK **di test** con trapdoor nota e prove simulate (solo test: non provano nulla sul circuito) |
| `tools/ordenv.py` | parser indipendente degli envelope ord (T21) |
| `tools/f-spam-bench/` | T19: costo CPU di `verify` e `batch_verify` di D su prove invalide |
| `tools/ws07/`, `tools/ws08/` (ignorati da git) | copie del workspace compilate in target separati: `ws08` = codice del 19-12 17:28 senza modifiche; `ws07` = codice del 17-12 con una riga corretta da F (chiamata a `extract_envelopes`, A U-A1) |
| `tests/test_unit.py` | test unitari: vettori BIP340 e BIP341, BLS, record, envelope, Merkle, Poseidon contro D |
| `tests/test_vectors.py` | il lettore contro `vectors/crypto` (D) e `vectors/records` (B) |
| `tests/run_live.py` | 33 casi live su regtest F (L01–L28 più reorg) |
| `tests/run_t19_t34.py` | T19 (spam, CPU per vB) e T34 (anchor più vecchio di W) |
| `tests/run_cross.py` | lettore F contro `pbit-ledger` di B sulla stessa catena, reorg inclusa |
| `tests/PLAN.md` | matrice T01–T36 con esiti attesi e osservati per livello |
| `scenario/run_scenario.py` | scenario di accettazione a tre wallet |
| `scenario/run_extra.py` | `ext`: T21 (manifest inscritto con ord), T14, T15 con wallet Bitcoin separati; `t23`: nodo pruned |
| `results/` | rapporti, digest e log degli esiti |

## Comandi (da `.`)

```sh
# 1. Poseidon: rigenerazione indipendente, test MDS, confronto con il file pinnato di D
python3 -m acceptance.reader.regen_params --compare params/poseidon-bls12-381-v0.json

# 2. Test unitari e vettori di D e B (snarkjs via Node)
python3 -m unittest acceptance.tests.test_unit acceptance.tests.test_vectors

# 3. Test live (nodo F: rpc 18506, p2p 18516)
RPCPORT=18506 P2PPORT=18516 DATADIR=$PWD/acceptance/.regtest-F infra/regtest.sh start F
bitcoin-cli -regtest -datadir=$PWD/acceptance/.regtest-F -rpcport=18506 createwallet f   # or loadwallet f
bitcoin-cli -regtest -datadir=$PWD/acceptance/.regtest-F -rpcport=18506 -rpcwallet=f -generate 110
python3 -m acceptance.tests.run_live
python3 -m acceptance.tests.run_cross        # needs target/release/pbit-ledger
RPCPORT=18506 DATADIR=$PWD/acceptance/.regtest-F infra/regtest.sh stop F

# 4. Scenario and extra runs (need pbit, pbit-relayer, pbit-ledger, tools/f-deploy; ord 0.29.2 for ext)
(cd acceptance/tools/f-deploy && CARGO_TARGET_DIR=../target cargo build --release --offline)
export PBIT_BIN_DIR=$PWD/acceptance/tools/target-ws08/release PBIT_CONF=7   # default: target/release, CONF 4
python3 -m acceptance.scenario.run_scenario --mode both --rpcport 18536 --p2pport 18546
python3 -m acceptance.scenario.run_extra ext --mode both      # rpc 18536, p2p 18546, ord 18526
python3 -m acceptance.scenario.run_extra t23
python3 -m acceptance.tests.run_t19_t34 --n 100 --reps 5      # node F on 18506

# Reader on any chain
python3 -m acceptance.reader.main sync --rpcport 18506 --datadir <datadir> --manifest <manifest.json> \
   --manifest-id <72 hex | txid-display>i<n> --vk 0=<vk.bin> --params params/poseidon-bls12-381-v0.json
```

## Stato (2026-12-19)

Binari sotto test: `ws08` (workspace del 19-12 alle 17:28, compilato da F senza modifiche, `--locked`) salvo dove indicato.

| Voce | Esito | Prova |
|---|---|---|
| Rigenerazione Grain LFSR, MDS, numero di round | **eseguito** (invariato): identica al file di D | `results/poseidon-regen-report.json` |
| Lettore allineato alla spec 0.7 (filtro degli input, batch per envelope, interi esatti, arresto, `pk_sha256`, formato del digest) | **eseguito**. L'ordine del round Poseidon (§8.5.8) coincide con il mio | `reader/` |
| Test unitari e vettori di A, B, D | **eseguito**: 20/20. I vettori `input_vectors` di A danno 9/9. Fra i `decoder_vectors`, 18/19 sono identici; resta 1 differenza (foglia senza chunk, URGENT 15) che non cambia lo stato | `tests/test_vectors.py` |
| Test live L01–L28 più reorg | **eseguito**: 33/33. Nuovi casi: L25 (input P2WSH mai letto), L26–L28 (batch per envelope) | `results/live/live-results.json` |
| Lettore F contro `pbit-ledger` di B | **eseguito**: digest uguali su 44/44 altezze (ws08), con reorg di 2 blocchi. Stesso esito con ws07 (38/38) e con il binario del 17-12 alle 12:33 (41/41) | `results/live/cross-results-ws08.json` e simili |
| Scenario completo, entrambe le modalità (ws08, `PBIT_CONF=7`) | **eseguito**: 22/22 passi ok. Esito 63/25/12, ripristino di Bob, record invalidi, reorg; i lettori concordano a ogni passo | `results/scenario/scenario-status.json` |
| **T21** manifest inscritto con ord | **eseguito** in entrambe le esecuzioni `ext`. Vedi il dettaglio sotto | `results/extra/ext-*/t21.json` |
| **T14** relayer indisponibile e ripubblicazione | **eseguito**. Vedi il dettaglio sotto | `results/extra/ext-relayer/t14.json` |
| **T15** privacy via fee, sulle transazioni reali | **eseguito**: misurato su 4 portanti (self) e 8 portanti (relayer). Vedi il dettaglio sotto | `results/extra/ext-*/t15.json` |
| **T23** ripristino da nodo pruned | **eseguito, fallisce come atteso**. Vedi il dettaglio sotto | `results/extra/t23-pruned/t23.json` |
| **T27** mutazione del circuito | **eseguito**: suite di D 22/22 su ws08 (21/21 il 17-12). I mutanti C2/C6/C9, C4, C11, C13 e C14 sono tutti rilevati. Vedi il dettaglio sotto | `logs/T27-cargo-test-pbit-circuit-ws08.log` |
| **T34** anchor più vecchio di W | **eseguito**: età 2016 `ACCEPTED`, età 2017 `V3_ANCHOR_WINDOW`; B concorda su 2023 altezze | `results/T19-T34/t19-t34-results.json` |
| **T19** spam, CPU per vB | **eseguito; soglia superata nel caso peggiore, con misure su macchina carica**. Vedi il dettaglio sotto | `results/T19-T34/`, `results/T19/` |
| T09a replay su un'altra rete | **non applicabile**: la spec definisce un solo magic (`fa bf b5 da`), quindi non esiste una seconda rete PBIT da cui fare il replay | — |

### Dettaglio dei test

**T21.** Inscritti con `ord wallet inscribe` 0.29.2:
- VK: 872 B;
- parametri Poseidon: 137 279 B;
- spec: 28 266 B;
- manifest: 791 B, con `vk_inscription` uguale all'id reale della VK.

Il mio parser (`tools/ordenv.py`) riestrae dalla catena byte identici al file locale e al `/content` del server ord. Tutti i pin corrispondono. Wallet e lettori hanno poi usato soltanto l'id reale (per esempio `64ce35a6…2d3bi0`) e gli artefatti riestratti.

Lacune:
- il manifest non contiene l'id dell'inscription dei parametri né quello della spec. Partendo dal solo id del manifest si ritrova la VK, ma non parametri e spec (URGENT 17);
- la PK non è inscritta: `pk.bin` è di 12,5 MB non compresso, e il manifest la fissa solo con `pk_sha256`.

**T14** (modalità relayer):
- (a) Il relayer 1 accetta il record e poi tace per 3 blocchi: nessun effetto.
- (b) Bob ripubblica lo stesso record con `pbit publish --id`: accettato, 63/25/12.
- (c) Il relayer 1 torna e scarta il record (`NullifierSpent`, `published:0`).
- (d) Un secondo relayer rifiuta il record perché la fee note è intestata al primo (`FeeNoteUnreadable`, anche con fee 0). L'unico ripiego rimasto è l'autopubblicazione.
- (e) Bob e il relayer 1 pubblicano lo stesso record prima del blocco: nel blocco esce un `ACCEPTED` e un `V4_NF_SPENT`.
- (f) Il wallet di Bob ripubblica lo stesso record dopo 1 conferma, senza rifiutarsi (URGENT 18): la portante duplicata viene minata come `V4_NF_SPENT`. I saldi non cambiano, ma Bob paga la fee.
- (g) Un pagamento pubblicato dal relayer 2, a cui il record era intestato, viene accettato.

In ogni caso i due lettori concordano e lo stato resta idempotente.

**T15.** Ogni utente ha un wallet Bitcoin Core separato; i proprietari degli output sono letti con `getaddressinfo` (verità di laboratorio). Il collegamento visibile a un osservatore è l'output di resto del commit.
- Con autopubblicazione:
  - ogni portante è finanziata dal wallet Bitcoin di chi paga: l'emittente per il MINT, Alice per A→B, Bob per B→C;
  - il resto del commit torna allo stesso wallet;
  - le portanti successive di Bob spendono quel resto, quindi un osservatore lega fra loro tutte le sue pubblicazioni.
- Tramite relayer: la portante è finanziata dal wallet del relayer, e il wallet Bitcoin di Bob non compare.
- Il ripiego quando il relayer manca (T14 b, d, e, f) riporta Bob all'autopubblicazione: 3 collegamenti via `bob-btc`.
- Il destinatario (Carla) non compare mai nei dati Bitcoin.
- La reveal ha un solo output `OP_RETURN` da 0 sat (A U-A3). Il valore del commit è uguale alla fee della reveal: 544 sat per un TRANSFER, 580 per un MINT.
- Non misurato: correlazione temporale e rete (IP).

**T23.** Nodo `-prune=1 -fastprune`; dopo 1000 blocchi, `pruneblockchain` porta `pruneheight` a 752.
- I record stavano alle altezze 120 e 127.
- Mancano 633 blocchi dalla nascita del wallet, pari a 159 948 B, di cui 1 506 B di foglie con record.
- `getblock` risponde `Block not available (pruned data)`.

Esiti per cliente:
- **Alice, già sincronizzata:** continua a funzionare (63).
- **Bob ripristinato da 12 parole:** `pbit sync` fallisce con un messaggio fuorviante (`the ledger has no blocks yet (chain below the activation height?)`).
- **`pbit-ledger` da zero:** termina con `chain below the start height`, che maschera l'arresto (URGENT 20).
- **Lettore F:** `HALT at height 111 … Block not available (pruned data)`, codice 3.

Il ripristino richiede un nodo con tutti i blocchi dalla nascita del wallet.

**T27.** Ho riletto i testimoni:
- C4: nota da 1000 mai creata, cammino fittizio;
- C11: MINT con `asset_pub` di un altro manifest;
- C13: stessa nota usata due volte;
- C14: tutto dummy.

In ciascun caso solo il vincolo mutato fallisce: il circuito reale rifiuta, il mutante accetta. Per i range check delle uscite (C2/C6/C9), il mutante produce una vera prova Groth16 "200 + (r−100) da 100", che passa con la VK del mutante e fallisce con quella reale.

Limiti:
- sono mutati 5 vincoli su 14;
- il meccanismo è un flag `cfg(test)` nel circuito di produzione.

**T19.** Record spazzatura che superano V0–V6 e falliscono solo V7. CPU di `pbit-ledger` (user + sys) per un blocco, meno quella di un blocco vuoto, mediana di 3–5 ripetizioni:

| Disposizione | µs per record | µs/vB | Carico medio |
|---|---|---|---|
| 100 record in un envelope (un batch) | 800–900 | 4,7–5,3 | 16–30 |
| 100 portanti da 1 record (288 vB ciascuna; batch da 1) | 8 200–11 300 | 28–39 | 13–30 |

Microbenchmark di `verify` e `batch_verify` di D, in tempo CPU, a thread singolo: 5,5 ms per prova individuale e 1,2–1,9 ms in batch (carico ≈ 28).

La disposizione la sceglie chi fa spam, e con il batch per envelope (0.7) basta 1 record per envelope. Il caso peggiore è quindi la verifica individuale, che supera i 10 µs/vB in queste misure.

La misura di D (1,39 ms per prova) implica 4,8 µs/vB, entro la soglia. La differenza è compatibile con il carico (10 core, carico medio 13–30 durante le misure) [INF]: va ripetuta a macchina scarica prima di un verdetto definitivo. `check()` di D non usa una VK preparata (URGENT 21).

**Limiti:**
- Il lettore Python è lento: circa 20 ms per prova per decomprimere i punti, più l'avvio di Node (T19: 55 s per 100 portanti con un record ciascuna). Non è rappresentativo di un client.
- Il fatto che due lettori concordino dimostra determinismo, non correttezza (FC-FORGE-4).
- Le prove simulate di `tools/fakevk.py` mostrano che chi conosce la trapdoor del setup conia a piacere (T18). Il setup a una parte dello scenario ha la stessa proprietà per chi conosce il seed.
