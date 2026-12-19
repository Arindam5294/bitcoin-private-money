# Revisione incrociata B → E

Data: 2026-12-16 UTC. Nodo B: regtest, rpc 18502, p2p 18512, `-listen=0 -connect=0`, `chain=regtest` verificato. Nodo e ord server fermati alla fine. File di E non modificati. Log: `logs/review-E/`.

## 1. Verifiche indipendenti

| # | Affermazione di E | Esito | Prova |
|---|---|---|---|
| a | E1: una foglia con OP_SUCCESS viene rifiutata dal mempool e accettata da `generateblock` | **Confermata ed estesa** [REPL] | Rieseguita due volte: con lo script di E e con il mio `scripts/review_e.py` (`review_e.json`, Ra1). Estensione (Ra2): basta un byte `0x50` lasciato fuori da una push dentro un envelope `OP_FALSE OP_IF "ord" … OP_ENDIF` perché la foglia sia spendibile **senza firma**. `testmempoolaccept` la rifiuta (`OP_SUCCESSx reserved…`), `generateblock` la include, ord vede 0 inscription. Controllo (Ra3): lo stesso envelope corretto, senza firma, è rifiutato sia dal mempool sia da `generateblock`. **Correzione a U4 di E:** la forma `OP_FALSE OP_IF` da sola non protegge; protegge solo un encoder che usa push canoniche |
| b | Misure di HTLC e federazione | **Confermate** [REPL] | Copia dello script con porta e datadir miei, più un fix di finanziamento (diff in `regtest_custody_exp_B.log`). Risultati identici: claim HTLC 143 vB (preimage visibile), rimborso 125 vB, rimborso anticipato `non-BIP68-final`; `multi_a(11,15)` 408 vB (17 elementi di witness); ramo d'emergenza 160 vB dopo 4032 blocchi; VTXO 126 vB. **Riserva:** i 154 vB del key-path P2TR 1-in-2-out non vengono dallo script (la sua riga E2b misura un P2WPKH da 110 vB). Il valore è coerente con l'aritmetica 10,5 + 57,5 + 2×43 [INF] e con il mio key-path 1-in-1-out da 111 vB |
| c | zkCoins: envelope non-ord, txid "minato" 0x4242, CoinProof fuori catena | **Confermata con una correzione** [CODE] | `publisher.rs:211-224`: envelope senza `ord`, quindi ord non lo vede. `publisher.rs:346-375`: il nonce è l'`nSequence`, si accetta quando `txid.as_byte_array().starts_with([0x42,0x42])`; idem `scanner.rs:57`. **Correzione:** `as_byte_array` è l'ordine interno e rust-bitcoin mostra il txid invertito, quindi su explorer e RPC il txid **finisce** con `4242` [INF dal codice]. Serve a F per cercare l'impronta. Reveal `Version(1)`: BIP68 non vincola l'`nSequence` usato come nonce. On-chain c'è solo `Commitment{public_key, signature, message}`; `CoinProof` compare solo nel nodo |
| d | v32.1: solo TESTDUMMY; bit 5–28 ignorati (BIP 323) | **Confermata con precisazione** [CODE] [CHAIN] | `params.h:38-43` contiene solo `DEPLOYMENT_TESTDUMMY` (bit 28, NEVER_ACTIVE). "Ignorati" vale per gli **avvisi** sui deployment sconosciuti (`versionbits.h:25` `VERSIONBITS_NUM_BITS = 5`, `versionbits.cpp:337`; release notes nella sezione "Logging"). BIP 323 riserva i bit 0x1fffffe0 al nonce dei miner. Ricontrollati i blocchi 980204–980413: 0/210 con il bit 5, ma 200/210 con almeno un bit fra 5 e 28 (rolling). Una segnalazione sul bit 5 sarebbe quindi poco affidabile se i miner estendono il rolling |
| e | Coordinata del destinatario come lineage di seal UTXO | **Compatibile con ord, con un difetto** [REPL] | Mappatura su parent/child: la genesi è un'inscription; una rotazione è un figlio creato spendendo il parent. ord impone che solo chi spende il seal aggiunge record (I1/I2) e li elenca in `/r/children` (lookup diretto). Costi misurati con un record di ~150 B: genesi 154 + 215 vB; rotazione 154 + 324 vB (≈4.780 sat a 10 sat/vB). **Difetto:** una sola spesa ha creato **due** figli validi (Re3: `i0` e `i1` `reinscription, vindicated`, entrambi con il parent). L'equivoco è quindi possibile dentro una stessa tx; serve una regola "un record per spesa, altrimenti nessuno". Rischi: parent perso alle fee = identità congelata; l'UTXO del seal rende pubblico e collegabile l'indirizzo d'identità |

## 2. Cosa manca in E dal punto di vista Ordinals/Runes

- **Tacit** (0 occorrenze), che è anche nel dominio di E:
  - cBTC = credito contro una riserva BTC a garanzia economica (escrow wstETH ≥1,5×);
  - il design del peg BitVM2 nativo (`DESIGN-btc-pool-native-peg.md`, non attivo);
  - l'"exit to sats" via maker, già in produzione (SPEC §3.10).
  - L'opportunità 3 di E (scambio atomico nota↔BTC) ha quindi un precedente attivo.
- **Shielded Bitcoin** (ePrint 2026/2749, [alloc] init, PIPEs v2): proposta per BTC, assente.
- **Runes/Alkanes:** fr-BTC di Alkanes custodito da firmatari SUBFROST; pool AMM Runes con custodia a soglia ICP (RichSwap/REE), FROST (Bound), 2-di-2 con scadenza (radFi). Sono "presunti pool" non classificati.
- **Domanda discriminante:** se il bene è una Rune, un runestone malformato nella stessa tx **brucia** le Rune anche quando la prova è corretta (U1 di B). E non lo considera.
- **SHORD e BRC2.0:** fuori dal suo perimetro custodiale; ok che manchino.
- **Taproot Assets/RGB:** manca il confronto con Runes, che è un asset legato agli UTXO ma con i dati on-chain e un indexer pubblico. È il termine di paragone per G1/G2.

## 3. Divergenze

| Divergenza | Evidenza decisiva | Esperimento che può cambiare la conclusione |
|---|---|---|
| Precedente più vicino: E indica zkCoins (opzione 5), B indica Tacit (pool con dati on-chain) | Riguardano opzioni diverse: zkCoins fallisce G1 (prove fuori catena); il pool Tacit ha tutto nei blocchi, prova verificata da B | Replay Tacit dal 969026 con verifica di una spend; per zkCoins, una tx mainnet con suffisso `4242` |
| Novità dell'"atomic swap nota↔BTC" (E, opportunità 3) | Tacit `has_want` / "exit to sats" [CODE] | Trovare una T_BTC_SPEND mainnet con `has_want = 1` |
| Envelope ord "immune" a OP_SUCCESS (E, U4) | Ra2 [REPL] | — (chiusa: dipende dall'encoder) |
| "Assenza di equivoco" nella lineage dei seal | Re3 [REPL]: due figli in una spesa | Specificare e testare la regola "un solo record per spesa" con due indexer |
| BN254 (E: "non verificato") | Il post EF esiste ma non dà dettagli tecnici (U7 di B) | Parametri dell'attacco pubblicati; misura con D del costo di forgiare in GT |

## 4. Giudizio sulle conclusioni principali di E

| Conclusione | Giudizio |
|---|---|
| Nessun insieme privato di BTC nativi con uscita unilaterale oggi | **Solida** (coerente con S14 di B e con la dichiarazione di Tacit) |
| La causa è l'assenza di covenant, stato e verifica ZK nello script | **Solida** [CODE] |
| Nessuna modifica del consenso attiva; 0/210 bit 5 | **Solida** (codice e catena ricontrollati); serve la precisazione su BIP 323 |
| Misure E1–E4 | **Solide** (rieseguite); 154 vB **plausibile**, da aggiungere allo script |
| zkCoins: trasporto non-ord, prove fuori catena, impronta del txid | **Solida**, con l'orientamento del marcatore da correggere |
| Casi Liquid, Botanix, council di Clementine | **Plausibile**: Clementine da codice letto da E; Liquid e Botanix da stampa e canali; non ricontrollati da B |
| Opportunità 1 (bridge BitVM2 sul registro) | **Plausibile**; da rifare dopo la scelta di D (dipendenza da BN254) |
| Opportunità 3 (swap atomici) | **Plausibile**, ma non nuova (Tacit) |
| Opportunità 4 (lineage dei seal) | **Plausibile**: compatibile con ord e misurata; manca la regola anti-equivoco |
| Opportunità 5 (federazione con doppio verificatore) | **Plausibile**, non testata |
