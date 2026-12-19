<!-- Trascritto dal coordinatore il 2026-12-16 dal messaggio finale dell'agente A (seconda consegna, con §5.4): il harness impedisce ai sottoagenti di scrivere REPORT.md. Testo non modificato. -->

# REPORT — Ruolo A: Bitcoin Core e trasporto dei dati

Data: 2026-12-16 (UTC). Software: Bitcoin Core v32.1 (`f0de87f`), ord 0.29.2 (`5df8612`), bips@`c383715`. Tutte le misure vengono da regtest isolato. Etichette di evidenza come da CHARTER §3. Log in `logs/`, script in `scripts/`.

## 0. Sintesi in linguaggio semplice

- I dati di un pagamento privato (prova, note cifrate, nullifier) si possono pubblicare oggi in tre modi:
  - due transazioni con i dati nel witness (commit, poi reveal), come le inscription;
  - una sola transazione con un output `OP_RETURN`;
  - alcune tecniche marginali, in parte non inoltrate dai nodi.
- Sopra circa 220 byte il witness costa meno. A 1 KB costa circa metà dell'OP_RETURN (543 contro 1.150 vB), a 16 KB circa un quarto (4.405 contro 16.510 vB). Sotto 218 byte costa meno l'OP_RETURN [REPL].
- Bitcoin garantisce solo che la transazione sia valida e ordinata. Non controlla la prova. Una prova casuale viene accettata e minata da Core e indicizzata da ord come una normale inscription. Solo il validatore applicativo la scarta [REPL].
- Se il commit è confermato ma il reveal no, i fondi restano in un output. Si recuperano con una chiave di backup, che ord salva nel wallet Core. Se quella chiave si perde e non esiste un percorso alternativo, i fondi sono persi [CODE][REPL].
- Un nodo pruned perde i dati storici, e i filtri BIP158 non li indicizzano. Per ricostruire note e prove servono blocchi completi da un nodo archivio [REPL].
- Con le dimensioni di prova oggi realistiche, un pagamento singolo costa 434 vB (Groth16 BLS12-381), 909 vB (Halo2-KZG, 2080 B) e circa 15–39 kvB (prove hash-based), sempre più un'ipotesi di 400 B per nullifier, commitment e note. Solo i primi due entrano in un reveal TRUC (§5.4).

## 1. Ambiente, metodo e scostamenti

| Voce | Valore |
|---|---|
| Nodo 1 | `bitcoind -regtest`, datadir `research/A-core/regtest`, rpc 18501, p2p 127.0.0.1:18511, `txindex=1`, `acceptnonstdtxn=0`, `connect=0` |
| Nodo 2 (propagazione) | datadir `regtest2`, rpc 18541, `listen=0`, `connect=127.0.0.1:18511`; seconda fase con `-datacarriersize=83` |
| Nodo 3 (pruning) | datadir `regtest3`, rpc 18541 (dopo l'arresto del nodo 2), `prune=1 fastprune=1 blockfilterindex=1` |
| ord | server 127.0.0.1:18521, datadir `ord-data`, wallet `ord` nel nodo 1 |
| Libreria | `scripts/btclib.py`: solo stdlib, derivata da `bips/bip-0340/reference.py`. Test vector BIP340 27/27, BIP341 33/33 (`logs/01_btclib_test_vectors.log`) |
| Controllo regtest | `getblockchaininfo.chain == "regtest"` su ogni nodo (`logs/00_bootstrap_node1.json`, `transport.assert_regtest`) |

**Scostamenti dichiarati:**
- Il nodo 1 usa `listen=1` legato solo a 127.0.0.1, invece di `-listen=0`, per collegare il nodo 2 locale. Non ha connessioni in uscita.
- Ho usato le porte 18541/18551, che non sono assegnate a nessun ruolo.
- Le chiavi di test stanno solo in memoria, nello scratchpad di sessione e nei wallet dei datadir regtest. Non compaiono nei log.

**Tre livelli distinti in tutto il report:**
- **C** = valido per consenso, verificato con `generateblock`, che esegue `TestBlockValidity`.
- **M** = accettato dal mempool locale (`testmempoolaccept`/`sendrawtransaction`).
- **P** = propagato al mio secondo nodo. Vale solo per la rete locale, non per mainnet.

## 2. Commit e reveal a livello di byte

### 2.1 Inscription creata con ord
Comando: `ord wallet inscribe --fee-rate 2 --file payloads/ord_demo.bin` (615 B) [REPL]. File: `logs/10_ord_inscribe_demo.json`, `logs/11_ord_*` (hex e decodifiche), mappa completa in `logs/12_ord_reveal_bytemap.txt`.

| Oggetto | Valore |
|---|---|
| commit txid | `d2e96425f4fe26476d9dabf5cf2d5ef87327a12c6cebb37d01af24d5d84f576d`: 1 input → output 0 P2TR di commit + resto; 616 WU, 154 vB |
| reveal txid | `da8cb61a98e482b17ab0fa043a625f43b4be787de75d6ac85c62bc4616b041c4` = doppio SHA256 della serializzazione **senza** marker, flag e witness |
| reveal wtxid | `4ceab312df5fbd0e05093b9b816fe5c5e7fef1a07b5674da562e3d300314720c` = doppio SHA256 della serializzazione completa |
| inscription ID | `da8cb61a…41c4i0` = `<txid del reveal>i<n>`. n conta gli envelope dell'intera tx in ordine di input (`inscription_updater.rs:144-147`) [CODE] |
| posizione | blocco 212: indice 0 coinbase, 1 commit, 2 reveal; inscription number 0; satpoint `da8cb6…:0:0` |
| peso del reveal | 94 B di base × 4 = 376 WU, più 794 B di witness (marker/flag inclusi) = 1.170 WU. vsize = ceil(1170/4) = 293, uguale a `vsize_bip141` riportata dal nodo [REPL] |

Mappa del reveal (888 B; offset sulla serializzazione completa) [REPL]:

| Offset | Campo |
|---|---|
| [0,4) | version 2 |
| [4,6) | marker/flag `00 01` (escluso dal txid) |
| [6] | numero di input = 1 |
| [7,48) | prevout = commit:0, scriptSig vuoto, sequence `0xfffffffd` (`ENABLE_RBF_NO_LOCKTIME`, `plan.rs:730`) |
| [48], [49,92) | 1 output: 10.000 sat (postage di default di ord), spk `5120…` |
| [92] | 3 elementi witness |
| [93,158) | firma Schnorr di 64 B (SIGHASH_DEFAULT, senza byte di tipo) |
| [158,850) | varint `fd b1 02` + tapleaf script di 689 B |
| [850,884) | control block di 33 B = `c1` (leaf 0xc0, parità 1) + chiave interna `232e0440…71f3` |
| [884,888) | locktime 0 |

Tapleaf script (689 B):

| Offset | Contenuto | Eseguito |
|---|---|---|
| 0–32 | push di 32 B: chiave `232e…`, uguale alla chiave interna (`plan.rs:368-376`) | sì |
| 33 | `OP_CHECKSIG` | sì: lascia 1 sullo stack |
| 34–35 | `OP_FALSE OP_IF` | sì: il ramo non viene eseguito |
| 36–39 | "ord" | no |
| 40–66 | tag `01` + "application/octet-stream" | no |
| 67 | `OP_0` (tag del body) | no |
| 68–590 | `OP_PUSHDATA2` da 520 B | no |
| 591–687 | `OP_PUSHDATA1` da 95 B | no |
| 688 | `OP_ENDIF` | sì |

**Verifiche indipendenti** [REPL]:
- tapleaf hash = merkle root = `78fcfa91…`;
- Q = `12d25f2f…` coincide con lo spk del commit;
- la firma è valida sul sighash BIP342 calcolato da me;
- ord ha importato `rawtr(12d25f2f…)` con etichetta "commit tx recovery key" (`logs/14_ord_recovery_key_label.json`, `plan.rs:676-704`).

**Dati mai eseguiti** [CODE `interpreter.cpp:456-490`]:
- 655 dei 689 B non vengono eseguiti;
- il limite di 520 B per push si controlla prima di `fExec`, quindi è consenso anche nel ramo falso;
- MINIMALDATA si applica solo se `fExec`;
- il pre-scan OP_SUCCESS di `ExecuteWitnessScript` (:1846-1862) legge l'intero script.

### 2.2 Ricostruzione propria
- `scripts/transport.py` costruisce commit e reveal con un envelope byte-identico a `append_reveal_script_to_builder` (content-type + body).
- Su 36 tx peso e vsize calcolati coincidono con quelli del nodo (`logs/20_sizes_measurements.csv`) [REPL].
- `scripts/rawreader.py` legge blocchi grezzi (`getblock … 0`) senza ord e ottiene gli stessi inscription ID di ord (`logs/60_discriminant.json`) [REPL].

## 3. Sighash: cosa firma e conseguenze

Fonte: `SignatureHashSchnorr`, `src/script/interpreter.cpp:1493-1567` [CODE]; BIP341/342.

| Campo firmato | DEFAULT/ALL | NONE | SINGLE | con ANYONECANPAY |
|---|---|---|---|---|
| epoch, hash_type, nVersion, nLockTime | sì | sì | sì | sì |
| outpoint, importo, spk e sequence di **tutti** gli input | sì | sì | sì | solo quelli del proprio input |
| output | tutti | nessuno | solo quello con lo stesso indice (indice ≥ numero di output → firma invalida, :1561) | come sopra |
| spend_type (script path, bit dell'annex) | sì | sì | sì | sì |
| sha256 dell'annex | sì | sì | sì | sì |
| **tapleaf_hash**, key_version, codesep_pos | sì | sì | sì | sì |
| argomenti dello stack witness | **no** | no | no | no |

Conseguenze, tutte [REPL] salvo dove indicato (`logs/30_policy_results.jsonl`, `40_packages.jsonl`, `70_recovery.jsonl`):

1. **L'envelope nel leaf è impegnato due volte**: dalla firma, tramite il tapleaf hash, e dalla chiave del commit, tramite il tweak.
   - Se un terzo cambia 1 byte del leaf: "Witness program hash mismatch".
   - Se un terzo trasforma la firma da 64 B in 65 B con `0x01`: "Invalid Schnorr signature".
   - Entrambe sono rifiutate anche da `generateblock`.
2. **Gli argomenti dello stack sono malleabili.**
   - Con il leaf `<pk> OP_CHECKSIGVERIFY OP_2DROP OP_1` e 2×80 B nello stack, un terzo può sostituire i dati.
   - Il txid resta `de1004a2…`, il wtxid passa da `0be7a9d2…` a `e99edcac…`, ed entrambe le versioni sono accettate.
   - Core rifiuta la seconda solo se la prima è già nel suo mempool ("txn-same-nonwitness-data-in-mempool", `validation.cpp:820-826`) [CODE].
3. **L'annex è firmato**: un annex alterato invalida la firma per consenso. Però l'annex non è standard.
4. **Relayer.** Varianti:
   - (a) L'utente firma `SINGLE|ANYONECANPAY`. Il relayer aggiunge un input di fee e un resto dopo la firma: la tx è accettata, la firma resta valida, il txid passa da `0e8de28e…` a `9ad1ac8d…`.
   - (b) Reveal a fee 0 con un output P2A da 0 sat, più un figlio del relayer: `submitpackage` riuscito, entrambi minati nello stesso blocco (K5).
   - (c) Leaf senza firma `OP_FALSE OP_IF <PBM1> <dati> OP_ENDIF OP_1`: chiunque può rivelare senza chiavi, ma chiunque può anche dirottare gli output (R2).
   - (d) Il relayer pubblica il record dell'utente nel proprio commit/reveal: chi finanzia la tx è irrilevante per il validatore [REPL+INF].
5. **Front-running della prova.** Il payload diventa pubblico quando il reveal entra nel mempool, e chiunque può ricopiarlo.
   - Se la prova vincola destinatari, fee interna e destinatario della fee del relayer, la copia ha lo stesso effetto e il nullifier ne impedisce il riuso.
   - Altrimenti chi copia dirotta la parte non vincolata [INF].
   - Con `NONE|ANYONECANPAY` un terzo ha reindirizzato l'output. È da evitare.
6. **Dipendenza circolare** [CODE+INF]: payload → tapleaf → Q → txid del commit → prevout del reveal → txid del reveal. Un dato nel leaf non può contenere quei txid.

| Tecnica | Può riferirsi a | Standard | Nota |
|---|---|---|---|
| leaf vincolato agli outpoint che finanziano il commit, più dominio, rete e versione | input del commit | sì | il legame si rompe solo con un RBF del commit su altri input |
| annex | txid del reveal (firmato, fuori dal txid) | **no** (`policy.cpp:327`) | serve un miner diretto |
| elemento di stack ≤ 80 B con firma applicativa | txid del reveal | sì | rimovibile da terzi: griefing, non falsificazione |
| ricevuta in un record successivo | txid precedenti | sì | +1 tx |
| nessun legame al txid: autorizzazione su output interni + nullifier | — | sì | **consigliato** [INF] |

## 4. Consenso, policy e propagazione in v32.1

**Legenda:** C = consenso, P = policy. **Prove in:** `logs/30_policy_results.jsonl` (43 righe), `logs/31_postageless_reveal.log`, `logs/40_packages.jsonl`, `logs/41_chain.csv`, `logs/81_g5_400k_two_parts.json`, `logs/90_propagation_*.jsonl`.

| Regola | File / funzione (v32.1) | C/P | Valore | Prova |
|---|---|---|---|---|
| Push in tapscript ≤ 520 B, anche nel ramo non eseguito | `script/interpreter.cpp` `EvalScript` :456-458 | C | 520 | 521 B: M rifiuta "Push value size limit exceeded" e `generateblock` fallisce; 520 B accettata |
| Elementi iniziali dello stack ≤ 520 B | `ExecuteWitnessScript` :1868-1870 | C | 520 | 1×521 B: blocco rifiutato |
| Stack iniziale tapscript ≤ 1000 elementi | `ExecuteWitnessScript` :1865 | C | 1000 | [CODE] |
| Nessun limite di 10.000 B allo script né di 201 opcode in tapscript | `EvalScript` :438, :460 | C | vale solo il peso | leaf di ~397 KB accettato e minato |
| Elementi dello stack tapscript > 80 B (esclusi script e control block) | `policy/policy.cpp` `IsWitnessStandard` :321-341; `policy.h:58` | P | 80 (presente già in v22.0) | 4×80 B accettata; 4×81 e 2×520: "bad-witness-nonstandard", C valide |
| Annex | `IsWitnessStandard` :327; `VerifyWitnessProgram` :1961-1969 | P (C: ammesso e firmato) | non standard | annex da 1, 200 e 4000 B: M no, C sì; annex alterato → firma invalida |
| OP_SUCCESSx | `ExecuteWitnessScript` :1846-1862 | C: successo incondizionato; P: `DISCOURAGE_OP_SUCCESS` | — | byte 0x50 fuori push: commit speso senza firma, minato |
| MINIMALIF in tapscript | `interpreter.cpp` :628 | C | — | [CODE] |
| Peso della tx | `IsStandardTx` :111-114; `MAX_STANDARD_TX_WEIGHT` | P | 400.000 WU | 400.000 WU accettata (payload 397.183 B); 400.004 WU: "tx-size", C minata |
| Peso del blocco | `consensus/consensus.h:15` | C | 4.000.000 WU | [CODE] |
| Parte non-witness minima | `PreChecks` (`validation.cpp` ~808), `MIN_STANDARD_TX_NONWITNESS_SIZE` | P | 65 B | 61 B: "tx-size-small"; 66 B accettata |
| OP_RETURN: numero e dimensione | `IsStandardTx` :137-151; `node/mempool_args.cpp:95-96`; `MAX_OP_RETURN_RELAY` | P | `-datacarrier=1`; somma degli spk NULL_DATA ≤ 100.000 B; più output ammessi | `maxdatacarriersize` 100000; 99.800 B accettato; 99.900 B "tx-size"; 205 output da 80 B accettati |
| NULL_DATA solo push dopo OP_RETURN | `script/solver.cpp:185` | P | — | [CODE] |
| Dust | `GetDustThreshold` :27-64; `DUST_RELAY_TX_FEE` 3000 sat/kvB | P | P2TR/P2WSH 330, P2WPKH 294, P2PKH 546, P2SH 540, P2A 240, multisig nudo 1-di-3 786, OP_RETURN 0 | valore soglia − 1: "dust"; soglia: accettata |
| ≤ 1 output dust, solo in tx a fee 0 | `IsStandardTx` :159; `PreCheckEphemeralTx` | P | `MAX_DUST_OUTPUTS_PER_TX` = 1 | "dust, tx with dust output must be 0-fee"; K5 riuscito |
| Multisig nudo | `IsStandard` :87-95; `DEFAULT_PERMIT_BAREMULTISIG` | P | fino a x-di-3 | 17 output 1-di-3 con chiavi false: accettata |
| minrelaytxfee | `policy.h` `DEFAULT_MIN_RELAY_TX_FEE` = 100 sat/kvB; `feerate.cpp:21-28` (arrotondamento per eccesso); `CheckFeeRate` `validation.cpp:704-711` | P | 0,1 sat/vB | 111 vB: 11 sat "11 < 12", 12 sat accettata |
| RBF e incremental | `DEFAULT_INCREMENTAL_RELAY_FEE` = 100; `ReplacementChecks`; full-RBF senza opt-in | P | aumento ≥ ceil(0,1 × vsize) | reveal da 260 vB: +1 e +25 rifiutati, +26 accettato e sostituisce (K1) |
| Candidati RBF | `policy/rbf.h:26` | P | 100 | [CODE] |
| Cluster mempool | `policy.h` `DEFAULT_CLUSTER_LIMIT`, `DEFAULT_CLUSTER_SIZE_LIMIT_KVB`; `validation.cpp:1019` "too-large-cluster" | P | ≤ 64 tx, ≤ 101.000 vB; i limiti antenati/discendenti (25) non sono applicati dal mempool | catena di 64 accettata, la 65ª rifiutata (K6); due reveal da 51.634 vB sullo stesso commit non confermato: il secondo rifiutato |
| CPFP | ordinamento per chunk (cluster mempool) | P | — | reveal a 0,1 sat/vB + figlio: chunk unico da 1.482 WU, minati insieme (K2) |
| Package | `policy/packages.h:19,24`, `packages.cpp:79-148` | P | ≤ 25 tx, ≤ 404.000 WU, figlio con genitori senza dipendenze reciproche | [CODE] |
| 1p1c con genitore sotto minrelay (anche non-TRUC da v31) | `CheckFeeRate`; release notes 31.0 | P | — | commit a fee 0 da solo: "0 < 16"; `submitpackage` riuscito (K3) e arrivato al nodo 2 |
| TRUC (v3) | `policy/truc_policy.h:20-34` | P | tx ≤ 10.000 vB; figlio ≤ 1.000 vB; ≤ 2 antenati e discendenti | reveal v3 da 389 vB accettato; da 1.036 e 1.161 vB: "TRUC-violation … too big" (K4) |
| Spesa P2A con witness vuoto | `IsWitnessStandard` :283 | P | — | K5 |
| Versione della tx | `policy.h` `TX_MIN/MAX_STANDARD_VERSION` | P | 1..3 | [CODE] |
| Sigops legacy (BIP54) | `CheckSigopsBIP54` :170-194 | P | ≤ 2.500 | [CODE] |
| Filtri BIP158 | `blockfilter.cpp` `BasicFilterElements` :187-209 | indice | esclusi witness e OP_RETURN | [CODE]; §9 |

**Propagazione locale** (nodo 1 → nodo 2) [REPL]:

| Tx | Nodo 2 default | Nodo 2 `-datacarriersize=83` |
|---|---|---|
| inscription ord da 1024 B (commit + reveal) | arrivata in 3,1 s | arrivata in 12,4 s |
| OP_RETURN da 80 B | arrivata | arrivata |
| OP_RETURN da 1024 B | arrivata | **non arrivata** in 40 s ("datacarrier") |
| package 1p1c | arrivato | arrivato |
| blocco che contiene l'OP_RETURN da 1024 B | accettato | **accettato** (altezza 271) |

## 5. Confronto dei trasporti e costi

**Condizioni delle misure:** 1 input key-path P2TR; postage o resto P2TR (546 sat); payload casuale; SIGHASH_DEFAULT. vsize riportata dal nodo = ceil(weight/4) calcolato, 36/36 (`logs/20_sizes_measurements.csv`) [REPL].

### 5.1 vB totali

| payload B | (a) ord C+R | (b) generico C+R | (c1) 1×OP_RETURN | (c2) OP_RETURN da 80 B | catena generica, 1 tx/record |
|---|---|---|---|---|---|
| 128 | 324 (154+170) | 317 | **251** | 262 | 163 |
| 256 | 357 | **350** | 382 | 414 | 196 (misurato, K6) |
| 512 | 421 | **414** | 638 | 706 | 260 |
| 1024 | 549 | **543** | 1.150 | 1.290 | 389 |
| 4096 | 1.322 | **1.315** | 4.222 | 4.830 | 1.161 |
| 16384 | 4.412 | **4.405** | 16.510 | 18.954 | 4.251 |

**Modello:**
- commit = 616 WU (154 vB);
- reveal = 376 WU di base + witness (2 marker/flag, 1, 65 firma, varint, 34 pk+CHECKSIG, envelope, n, 3 B per chunk da 520, 34 control block);
- envelope ord con `application/octet-stream`: 35 B fissi; envelope generico con magic da 4 B: 8 B; differenza ≈ 7 vB per tx;
- OP_RETURN: n + 126 vB tra 256 B e 64 KB (n + 123 a 128 B).

**Pareggio** rispetto a una tx con un singolo OP_RETURN (`logs/22_breakeven.txt`, modello controllato su tutte le taglie misurate):
- commit+reveal generico conviene da **218 B**;
- ord da **227 B**;
- catena da **13 B**.

### 5.2 Fee (sat; solo fee, senza postage; scenari)

| payload | trasporto | vB | 1 | 5 | 10 | 25 | 50 | 100 sat/vB |
|---|---|---|---|---|---|---|---|---|
| 128 | ord / gen / OP_RETURN | 324/317/251 | 324/317/251 | 1.620/1.585/1.255 | 3.240/3.170/2.510 | 8.100/7.925/6.275 | 16.200/15.850/12.550 | 32.400/31.700/25.100 |
| 256 | ord / gen / OP_RETURN | 357/350/382 | 357/350/382 | 1.785/1.750/1.910 | 3.570/3.500/3.820 | 8.925/8.750/9.550 | 17.850/17.500/19.100 | 35.700/35.000/38.200 |
| 512 | ord / gen / OP_RETURN | 421/414/638 | 421/414/638 | 2.105/2.070/3.190 | 4.210/4.140/6.380 | 10.525/10.350/15.950 | 21.050/20.700/31.900 | 42.100/41.400/63.800 |
| 1024 | ord / gen / OP_RETURN | 549/543/1.150 | 549/543/1.150 | 2.745/2.715/5.750 | 5.490/5.430/11.500 | 13.725/13.575/28.750 | 27.450/27.150/57.500 | 54.900/54.300/115.000 |
| 4096 | ord / gen / OP_RETURN | 1.322/1.315/4.222 | 1.322/1.315/4.222 | 6.610/6.575/21.110 | 13.220/13.150/42.220 | 33.050/32.875/105.550 | 66.100/65.750/211.100 | 132.200/131.500/422.200 |
| 16384 | ord / gen / OP_RETURN | 4.412/4.405/16.510 | 4.412/4.405/16.510 | 22.060/22.025/82.550 | 44.120/44.050/165.100 | 110.300/110.125/412.750 | 220.600/220.250/825.500 | 441.200/440.500/1.651.000 |

La tabella completa, colonna (c2) inclusa, è in `logs/21_costs.md`.

**Reveal senza postage**, con un solo `OP_RETURN` da 4 B (`logs/31_postageless_reveal.log`): con 1 KB di payload passa da 395 a 367 vB e risparmia la postage. ord marca l'inscription come `lost`. Senza la push di 4 B la parte non-witness scende a 61 B e la tx viene rifiutata ("tx-size-small").

### 5.3 Altre tecniche (d)

| Tecnica | Costo per 1024 B | M (v32.1) | Note |
|---|---|---|---|
| annex (key path, 1 tx) | ~1 WU/B (4.000 B di annex → 4.447 WU) | **no** | C sì; firmato; serve un miner diretto |
| argomenti dello stack ≤ 80 B | ~1,03 WU/B + commit | sì | non firmati, malleabili; ≤ 1000 elementi |
| P2WSH falsi (stile OLGA/Stamps) | 1.530 vB, 33 output, 10.890 sat bruciati | sì | 5,4 WU/B; bloat dell'UTXO set |
| multisig nudo 1-di-3 | 2.049 vB, 17 output da ≥ 786 sat | sì | ~8 WU/B |

**Cosa vede ord** [REPL]:
- (a) un'inscription;
- (b) nulla: "ord" non c'è come protocol id (`envelope.rs:160-163`);
- (c) nulla, ma un OP_RETURN che comincia con `OP_13` viene trattato come runestone [CODE, da verificare con B];
- annex, argomenti dello stack, output falsi: nulla.

### 5.4 Costo per pagamento con i candidati di prova attuali

**Ipotesi.** Il coordinatore dichiara che l'EF il 2026-12-06 ha giudicato BN254 insicura. **Io non l'ho verificato** [dichiarazione del coordinatore]. Candidati e dimensioni come forniti dal coordinatore: Groth16 BLS12-381 ≈ 192 B; Halo2-KZG 2080 B (Tacit); Halo2-IPA Pasta "alcuni KB", per cui uso due scenari, 4 e 8 KB; hash-based 59–152 KB.

**Payload = prova + F**, con F = 400 B. È un'ipotesi [INF], non un formato congelato: radice 32, 2 nullifier 64, 2 commitment 64, 2 note cifrate da 120 B, header. Ogni 100 B in più di F aggiungono 25 vB nel witness.

**Modello.** Envelope generico; quello compatibile ord costa +7 vB. Costo in batch = un solo commit + un reveal con un unico envelope e K record a lunghezza prefissata, diviso per K.

**TRUC.** Il payload massimo in un reveal TRUC (≤ 1.000 vB) è **3.456 B** con envelope generico e **3.429 B** con envelope ord (calcolato col modello; misurato: 3.600 B → 1.036 vB, rifiutato).

| Candidato | Prova B | Payload B | Pagamento singolo C+R, vB (ord) | vB del reveal | TRUC? | Batch K=32, vB/pag. | Max record per reveal standard |
|---|---|---|---|---|---|---|---|
| Groth16 BLS12-381 | 192 | 592 | **434** (441) | 280 | **sì** | 158,3 | 668 |
| Halo2-KZG (Tacit) | 2.080 | 2.480 | **909** (916) | 755 | **sì** | 633,0 | 160 |
| Halo2-IPA, scenario 4 KB | 4.096 | 4.496 | **1.416** (1.423) | 1.262 | no | 1.139,9 | 88 |
| Halo2-IPA, scenario 8 KB | 8.192 | 8.592 | **2.446** (2.453) | 2.292 | no | 2.169,8 | 46 |
| hash-based 59 KB | 59.000 | 59.400 | **15.221** (15.228) | 15.067 | no | 14.983,8 (K=6, massimo) | 6 |
| hash-based 152 KB | 152.000 | 152.400 | **38.606** (38.612) | 38.452 | no | 38.464 (K=2, massimo; prefisso di 4 B) | 2 |

Fee in sat a 1 / 5 / 10 / 25 / 50 / 100 sat/vB:

| Candidato | Singolo C+R | In batch, per pagamento |
|---|---|---|
| Groth16 BLS12-381 | 434 / 2.170 / 4.340 / 10.850 / 21.700 / 43.400 | 158 / 792 / 1.583 / 3.958 / 7.915 / 15.830 |
| Halo2-KZG 2080 B | 909 / 4.545 / 9.090 / 22.725 / 45.450 / 90.900 | 633 / 3.165 / 6.330 / 15.825 / 31.650 / 63.300 |
| Halo2-IPA 4 KB | 1.416 / 7.080 / 14.160 / 35.400 / 70.800 / 141.600 | 1.140 / 5.700 / 11.399 / 28.498 / 56.995 / 113.990 |
| Halo2-IPA 8 KB | 2.446 / 12.230 / 24.460 / 61.150 / 122.300 / 244.600 | 2.170 / 10.849 / 21.698 / 54.245 / 108.490 / 216.980 |
| hash-based 59 KB | 15.221 / 76.105 / 152.210 / 380.525 / 761.050 / 1.522.100 | 14.984 / 74.919 / 149.838 / 374.596 / 749.192 / 1.498.383 |
| hash-based 152 KB | 38.606 / 193.030 / 386.060 / 965.150 / 1.930.300 / 3.860.600 | 38.464 / 192.320 / 384.640 / 961.600 / 1.923.200 / 3.846.400 |

**Senza la parte F** (solo la prova), pagamento singolo C+R: 333 / 808 / 1.315 / 2.345 / 15.120 / 38.505 vB.

**Confronto OP_RETURN** (n + 126 vB) [INF dal modello misurato]:
- 592 B → circa 718 vB, contro 434 con envelope;
- 2.480 B → circa 2.606 vB, contro 909;
- 59,4 KB → circa 59.526 vB;
- 152 KB oltre il limite di 100 KB per tx: impossibile con OP_RETURN.

**Vincoli pratici:**
- i reveal batch sopra 1.000 vB devono essere non-TRUC;
- un reveal da 152 KB (38,5 kvB) può avere al massimo 2 reveal fratelli non confermati sullo stesso commit prima di superare il cluster di 101 kvB;
- le prove hash-based costano 35–90 volte Groth16 per pagamento [INF].

## 6. Più record per transazione

Record da 256 B; vB totali (commit + reveal) [REPL, `logs/50_batch_R256.csv`]:

| K | ord: K envelope in un leaf | generico: 1 envelope, K record | K input di reveal | K output OP_RETURN |
|---|---|---|---|---|
| 1 | 357 | 350 | 350 | 382 |
| 2 | 430 (215,0/rec) | 415 (207,5) | 535 (267,5) | 653 (326,5) |
| 8 | 871 (108,9) | 804 (100,5) | 1.645 (205,6) | 2.279 (284,9) |
| 32 | 2.635 (**82,3**) | 2.361 (**73,8**) | 6.085 (190,2) | 8.783 (274,5) |

**Costo di ogni record aggiunto**, oltre ai 64 vB del dato:
- un envelope ord in più: +9,5 vB (38 B);
- un record nello stesso envelope generico: +0,9 vB;
- un input in più: ~+121 vB;
- un OP_RETURN in più: ~+7 vB, con il dato pagato a 4 WU/B.

**Come lo vede ord:** i K envelope diventano `i0…i(K−1)` sullo stesso sat, con charm `reinscription` e `vindicated` (in regtest siamo dopo il jubilee a 110, `chain.rs`). Il comando nativo `ord wallet batch` (4×256 B, separate-outputs) usa il tag pointer: 2.225 WU (`logs/51_ord_batch_cli.json`).

**Catena** (K6, `logs/41_chain.csv`):
- ogni tx rivela il record i e ha come output 0 il commit del record i+1;
- 196 vB per record da 256 B, contro 350 vB con commit e reveal separati;
- la 65ª tx non confermata viene rifiutata ("too-large-cluster");
- il record i+1 deve essere noto quando si firma la tx i: il metodo funziona per un sequencer, non per un utente occasionale [INF].

**Fee bump:** RBF (K1), CPFP (K2), 1p1c con commit a fee 0 (K3), P2A (K5). Per cambiare il payload bisogna rifare il commit; un RBF del solo reveal non basta [CODE].

## 7. Caso discriminante

Tutti i casi stanno nel blocco 257, creato con `generateblock` e ordine fisso [REPL, `logs/60_discriminant.json`]. Il formato e la verifica sono **giocattolo**: proof = SHA256("toy" ‖ statement), non è ZK.

| Caso | txid (indice) | Core | ord 0.29.2 | validatore (`rawreader.py`) |
|---|---|---|---|---|
| D1 ord, prova corretta | `a7f13347…` (1) | valida, minata | #54, nessun charm | ACCEPT |
| D2 ord, prova casuale | `c5f3f4a0…` (2) | valida, minata | #55, **nessun charm** | REJECT invalid-proof |
| D3 generico, prova casuale | `42e3929d…` (3) | valida, minata | nessuna inscription | REJECT invalid-proof |
| D4 ord con tag pari 0x04 | `65a12de3…` (4) | valida, minata | #56 `unbound`, `vindicated` | REJECT invalid-proof |
| D5 replay del corpo di D1 | `b01d5d81…` (5) | valida, minata | #57, nessun charm | REJECT duplicate-nullifier |
| D6 OP_RETURN, prova casuale | `dd5f1917…` (6) | valida, minata | nulla | REJECT invalid-proof |

**Risposta alla domanda discriminante:**
- Core non rifiuta nulla: il contenuto non viene mai eseguito.
- ord non rifiuta nulla: indicizza D2, D4 e D5 come inscription.
- Solo il client applicativo scarta i record invalidi.
- I BTC e la postage si muovono comunque. Il bene applicativo resta fermo solo se il validatore applica ogni record in modo atomico [INF].

## 8. G5 e recursion

| Artefatto (sintetico) | vB | fee a 1/5/10/25/50/100 sat/vB |
|---|---|---|
| testo da 10 KB (ord) | 2.867 | 2.867 / 14.335 / 28.670 / 71.675 / 143.350 / 286.700 |
| JS da 100 KB | 26.038 | 26.038 / 130.190 / 260.380 / 650.950 / 1.301.900 / 2.603.800 |
| JS da 100 KB, brotli (8,3× su un JS sintetico e ripetitivo: non rappresentativo) | 3.393 | 3.393 / 16.965 / 33.930 / 84.825 / 169.650 / 339.300 |
| 100 KB casuali (al posto di un wasm, `.bin`) | 26.040 | uguale al JS non compresso |
| 400 KiB casuali in 2 parti (1 commit + 2 reveal da 51.634 vB) | 103.465 | 103.465 / 517.325 / 1.034.650 / 2.586.625 / 5.173.250 / 10.346.500 |

**Limiti** [REPL+CODE]:
- payload massimo in un reveal standard: **397.183 B**;
- su 400 KiB `ord` si ferma con "reveal transaction weight greater than 400000 … 412516", salvo `--no-limit` (non standard, va minata direttamente);
- due reveal grandi sullo stesso commit non confermato superano il limite di cluster di 101 kvB;
- ord 0.29.2 rifiuta l'estensione `.wasm`: in `media.rs` manca `application/wasm`;
- un envelope costruito a mano viene servito con il content-type dichiarato (`r.rs` `content_response`);
- il contenuto brotli viene servito solo con `Accept-Encoding: br`, altrimenti 406.

**Endpoint di recursion in ord 0.29.2** (`subcommand/server.rs:293-345`) [CODE]:
- contenuti e metadati: `/content/{id}`, `/r/undelegated-content/{id}`, `/r/inscription/{id}`, `/r/metadata/{id}`;
- genealogia: `/r/children/{id}[/{page}]`, `/r/children/{id}/inscriptions[/{page}]`, `/r/parents/{id}[/{page}]`, `/r/parents/{id}/inscriptions[/{page}]`;
- sat: `/r/sat/{n}[/{page}]`, `/r/sat/{n}/at/{i}[/content]`;
- blocchi e tx: `/r/block/{height|hash}` (**blocco grezzo in hex**), `/r/blockinfo/{q}`, `/r/blockhash[/{h}]`, `/r/blockheight`, `/r/blocktime`, `/r/tx/{txid}` (tx grezza da bitcoind; per tx confermate serve `-txindex`), `/r/utxo/{outpoint}`;
- alias senza prefisso: `/blockhash[/{h}]`, `/blockheight`, `/blocktime`;
- CSP di `/content` (`r.rs:287-310`): solo stessa origine, solo `/content/`, `/blockheight`, `/blockhash`, `/blocktime` e `/r/`, con `unsafe-eval` e `unsafe-inline`.

**Esperimento** (`payloads/recursive_verifier.html`, inscription `cf721859…i0`, browser locale) [REPL, `logs/86_recursive_verifier_browser.txt`]. La pagina ha:
- letto `/r/blockheight`;
- verificato D1 (ACCEPT) e D2 (REJECT) con `crypto.subtle`;
- letto il blocco 257 via `/r/block` (6 header PBM trovati, anche negli envelope generici e nell'OP_RETURN);
- letto la tx generica via `/r/tx`.

La fetch verso bitcoind è stata bloccata dalla CSP; POST `/r/sendrawtransaction` → 404.

**Cosa può fare un'inscription:**
- può fare da verificatore o scanner in sola lettura;
- non può trasmettere tx;
- non vede il mempool;
- si fida del server che la serve.

**Primo ostacolo per un wallet:** tutte le pagine `/content/<id>` condividono un'unica origine browser. Un'altra inscription ha letto un valore di `localStorage` scritto dalla prima (`logs/88_shared_origin_storage.txt`) [REPL]. Una chiave salvata da un'inscription-wallet è quindi esposta a ogni altra inscription.

## 9. Pruning e G2

Test sul nodo 3 [REPL, `logs/95_pruning.log`]:
- **dopo `pruneblockchain 380`**, `getblock` del blocco 214 (101.048 B, 37 tx) restituisce "Block not available (pruned data)";
- **`getrawtransaction` fallisce**: `txindex` è incompatibile con il prune (`init.cpp:1033`);
- **l'output del reveal resta nell'UTXO set** (546 sat, P2TR), ma il witness con i dati è perso;
- **il filtro BIP158 del blocco 214 resta**: 38 B. Contiene solo gli spk degli output non-OP_RETURN e gli spk spesi (`blockfilter.cpp:187-209`; BIP158 righe 269-282). **Non contiene witness, envelope né OP_RETURN.** Gli spk dei commit dipendono dal payload, quindi il destinatario non li può prevedere e i filtri non lo aiutano a trovarli;
- **il nodo pruned annuncia `NETWORK_LIMITED`** e serve solo gli ultimi 288 blocchi (`net_processing.cpp:157`); il nodo archivio annuncia `NETWORK`;
- **assumeutxo** fornisce solo l'UTXO set. I dati dei reveal arrivano solo dalla validazione in background, e un nodo pruned li scarta [CODE `doc/assumeutxo.md` + INF].

**Conseguenza per G2:**
- per ricostruire note e prove servono i blocchi completi, witness incluso, da peer `NETWORK`+`WITNESS`, scansionando dall'altezza di genesi del protocollo [INF];
- i P2WSH falsi sopravvivono al pruning perché stanno nell'UTXO set, ma bruciano 10.890 sat per KB e lasciano bloat permanente.

## 10. Bitcoin attuale e futuro (solo nota; lo stato di attivazione è compito di E)

| Proposta (stato del BIP in bips@c383715) | Effetto sul trasporto e su G3 |
|---|---|
| OP_CAT, BIP347 (Complete) | introspezione e covenant via trucchi Schnorr; verificare una prova ZK in script resterebbe molto costoso [INF] |
| CSFS, BIP348 (Draft) | lo script potrebbe autenticare dati fuori dal leaf: risolve la malleabilità (§3.2) e la circolarità del txid |
| CTV, BIP119 / TEMPLATEHASH, BIP446 (Draft) | il leaf "pubblicabile da chiunque" potrebbe fissare gli output: niente più dirottamento (§3.4c) |
| CCV, BIP443 (Draft) | stato trasportato fra output, senza verifica della prova |
| 349, 346, 442, 118 (Draft) | introspezione o firme senza vincolo sul prevout; nessuno impone da solo la validità di una prova |
| BIP54 (Complete) | v32.1 applica già il limite di 2.500 sigops legacy come policy |
| BIP-110 (**Closed**; changelog 2026-08-09: "chain split with stalled mining") | invaliderebbe i tapscript che eseguono OP_IF (cioè tutti gli envelope), le push > 256 B, gli OP_RETURN > 83 B e l'annex. Secondo la stampa (theblock.co, 2026-08-08) lo split è al blocco 961.632 e la catena minoritaria è ferma a 961.633 [stampa, non verificato on-chain] |

Nessuna di queste proposte, da sola, fa verificare al consenso la prova applicativa a costo pratico. Con le regole attive G3 resta fuori portata [INF].

## 11. Utilità per l'utente finale

| | 1×OP_RETURN | envelope | catena (sequencer) | relayer nel proprio reveal | commit "pubblicabile da chiunque" |
|---|---|---|---|---|---|
| tx per record | 1 | 2 | 1 (+1 iniziale) | 0 dell'utente | 2 |
| firme BTC dell'utente | 1 | 2: wallet + chiave effimera firmata dal software; con un HW wallet una sola conferma | 1 | 0 (solo autorizzazione nel payload) | 1 |
| conferme | 1 blocco | 1 blocco: il reveal può spendere il commit non confermato; package 1p1c | 1 | 1 | 1 |
| pubblicazione da terzi | sì, chiunque può copiare | sì, con `SINGLE\|ACP` oppure P2A + CPFP | — | sì | sì, ma gli output vanno a chi rivela |
| commit confermato senza reveal | n/a | si recupera via key path con la chiave tweakata. ord la importa come `rawtr`: R1, sweep da 111 vB. Con `--no-backup` e un crash la chiave esisteva solo in memoria e i fondi sono persi (`plan.rs:124,368`) | uguale | n/a | sweep dell'utente, oppure reveal di chiunque |
| rischio di inoltro | i nodi con `datacarriersize=83` non inoltrano oltre 80 B | basso in v32.1; regole BIP-110 | cluster ≤ 64 | dipende dal relayer; resta la pubblicazione propria | output dirottabili: commit = fee |

## 12. Implicazioni per il formato e raccomandazione

**Limiti duri:**
1. Dati solo in push ≤ 520 B dentro il tapleaf. Nessun byte di dati fuori da una push.
2. Niente dati sopra 80 B, e niente dati autentici, negli argomenti dello stack. Niente annex.
3. Reveal ≤ 400.000 WU (≤ ~397 KB). Package ≤ 404.000 WU e ≤ 25 tx. Cluster ≤ 64 tx e ≤ 101 kvB. Reveal TRUC ≤ 1.000 vB, cioè ≤ 3.456 B di payload generico.
4. Parte non-witness ≥ 65 B. P2TR ≥ 330 sat. Fee ≥ ceil(0,1 × vsize). RBF ≥ +0,1 sat/vB × vsize.
5. ID dei record = (txid, indice dell'envelope) o inscription ID, mai il wtxid. Ordine = (altezza, indice tx, input, envelope).
6. La prova vincola rete, versione, dominio, output interni, fee interna e destinatario della fee del relayer. Non il txid del proprio commit o reveal.

**Raccomandazione:**
- **Record:** un solo envelope tapscript per tx, con body binario versionato contenente uno o più record.
  - A 1 KB costa 2,1 volte meno dell'OP_RETURN, a 4 KB 3,2 volte, a 16 KB 3,7 volte.
  - In batch costa 64,9 vB marginali per un record da 256 B.
  - È firmato e non malleabile, e i nodi v32.1 lo inoltrano.
- **Compatibilità ord:** costa +7 vB per tx (+1,1% a 1 KB; +1,6% per un pagamento Groth16 da 434 vB). Dà ID stabili, `/content` e recursion, gli stessi strumenti di G5. Ha senso solo con un envelope per tx: content-type fisso, nessun tag pari, pointer o parent. Il validatore resta indipendente da ord, perché ord indicizza anche i record invalidi. La decisione va presa con B e C.
- **OP_RETURN:** solo per record ≤ ~200 B con una sola tx e una sola firma, per esempio la rotazione della coordinata pubblica.
- **Prove (con i candidati del §5.4):**
  - Groth16 BLS12-381 e Halo2-KZG stanno in un reveal TRUC anche da soli, quindi funzionano package 1p1c, TRUC e sibling eviction.
  - Halo2-IPA sopra ~3,4 KB e le prove hash-based richiedono reveal non-TRUC.
  - Le prove hash-based da 152 KB costano ~38,6 kvB per pagamento e ne stanno al massimo 2 per tx.
- **Pubblicazione:** separare chi paga i BTC da chi autorizza la nota (§3.4).

## Opportunità

1. **Pagamento senza impronta Bitcoin dell'utente.**
   - Idea: record con sola autorizzazione applicativa, pubblicato da qualunque relayer nel proprio reveal; la fee del relayer è valore interno vincolato nella prova.
   - Primo ostacolo: pagare il relayer senza collegarlo all'utente e impedire che chi copia il record incassi la fee.
   - Esperimento: due relayer pubblicano lo stesso record con destinatari della fee diversi. Va accettato solo quello vincolato nella prova; l'altro va rifiutato come nullifier duplicato.
   - Effetto per l'utente: non deve possedere BTC e il suo wallet BTC non è collegato ai pagamenti. Se il relayer censura, si pubblica da solo.
2. **Firma una volta e vai offline.**
   - Idea: leaf senza firma + P2A sul reveal (R2, K5). Un watchtower qualsiasi completa la pubblicazione.
   - Primo ostacolo: senza CTV gli output sono dirottabili. Si limita con commit = fee (verificato); CTV o TEMPLATEHASH non sono attivi.
   - Esperimento: due relayer concorrenti in un mempool locale.
   - Effetto: un solo passaggio di firma per l'utente.
3. **Sequencer sostituibile a costo minimo.**
   - Idea: catena commit/reveal con un envelope di batch per tx. Costa ~74 vB per record da 256 B; per Groth16, 158 vB a pagamento.
   - Primo ostacolo: cluster di 64 tx e 101 kvB, e l'ingresso forzato.
   - Esperimento: catena interrotta da un record auto-pubblicato concorrente; due lettori devono convergere.
   - Effetto: fee vicina al costo del dato, uscita indipendente dal sequencer.
4. **Verificatore in sola lettura inscritto.**
   - Idea: inscrivere il verificatore reale del ruolo D come wasm in un `.bin`.
   - Primo ostacolo: origine condivisa e fiducia nel server.
   - Esperimento: misurare tempo e costo di una verifica su un ord locale.
   - Effetto: verifica G5 senza installare il software del team.
5. **Reveal senza postage:** −28 vB e −546 sat per record. Nessun ostacolo di policy; ord lo marca come `lost`. Esperimento già eseguito.

## 13. Limiti e domande aperte

- La propagazione è osservata solo fra due nodi locali. Non conosco la diffusione delle policy restrittive né i filtri dei pool sulla rete pubblica.
- Reorg, riavvii e convergenza fra lettori non sono testati (ruoli B ed F).
- Le prove sono giocattolo. Le dimensioni del §5.4 vengono dal coordinatore. F = 400 B è un'ipotesi.
- Il dato su BN254 non l'ho verificato.
- L'appartenenza ai filtri GCS non l'ho calcolata: la conclusione viene dal codice.
- Atomicals: solo documentazione [TEAM]. Stamps: l'indexer non è verificato; c'è un conflitto sull'altezza di OLGA (833000 contro 865000).
- BIP-110: le fonti sono bips e stampa, senza verifica on-chain.
- La compressione brotli è misurata su JS sintetico e non è rappresentativa.

## Appendice A — Riprodurre
```sh
A=research/A-core
bitcoind -datadir=$A/regtest -daemon && $A/scripts/bc1 getblockchaininfo   # "chain": "regtest"
$A/scripts/bc1 createwallet funder && $A/scripts/bc1 -rpcwallet=funder -generate 210
$A/scripts/ord1 server --address 127.0.0.1 --http-port 18521 &
$A/scripts/ordw create; $A/scripts/ordw receive    # finanzia, poi: ordw inscribe --fee-rate 2 --file <f>
cd /tmp
python3 -I $A/scripts/test_btclib.py
python3 -I $A/scripts/bytemap.py <commit.hex> <reveal.hex>
python3 -I $A/scripts/exp_sizes.py
python3 -I $A/scripts/exp_policy.py      # push stack annex opsuccess weight opreturn dust minrelay sighash mall
python3 -I $A/scripts/exp_fakeouts.py
python3 -I $A/scripts/exp_packages.py    # k1..k6
python3 -I $A/scripts/exp_batch.py 256
python3 -I $A/scripts/exp_discriminant.py
python3 -I $A/scripts/exp_recovery.py
python3 -I $A/scripts/analyze.py; python3 -I $A/scripts/analyze.py g5
bitcoind -datadir=$A/regtest2 -daemon; python3 -I $A/scripts/exp_propagation.py default
# nodo 3: bitcoind -datadir=$A/regtest3 -daemon; minare >288 blocchi sul nodo 1; $A/scripts/bc3 pruneblockchain 380
```

## Appendice B — Log
- `00` bootstrap
- `01` test vector
- `10-14` inscription ord e mappa byte per byte
- `20-22` taglie, costi, pareggio
- `30` consenso e policy
- `31` reveal senza postage
- `40-41` package e catena
- `50-51` batch
- `60` caso discriminante
- `70` recupero del commit
- `80-81` G5
- `85-88` recursion e origine condivisa
- `90` propagazione
- `95` pruning
- `tx/*.hex` + `*.decoded.json`
