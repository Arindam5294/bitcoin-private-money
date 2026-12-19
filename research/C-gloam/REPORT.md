<!-- Trascritto dal coordinatore il 2026-12-16 dall allegato del messaggio finale dell agente C: il harness impedisce ai sottoagenti di scrivere REPORT.md. Testo non modificato. -->

# Agente C — Gloam e reti programmabili

Data di riferimento: 2026-12-16 (UTC). Sessione del 2026-12-16 dalle 12:55 alle ~13:25 UTC.

Rete:
- Accesso web disponibile (curl, WebSearch, WebFetch).
- Explorer usati in sola lettura: `eth.blockscout.com` (API v2, nessuna chiave).
- `base.blockscout.com` risponde con una sfida Cloudflare e non è stato usato.
- L'endpoint `eth-rpc` di Blockscout risponde "Too many requests" alle chiamate anonime. Lo stato dei contratti su Ethereum è stato quindi letto **dagli eventi** (log decodificati), non da `eth_call`.
- Nessuna transazione inviata, nessun account creato.

Questo file è stato consegnato come testo al coordinatore perché l'ambiente impediva al subagente di scrivere `REPORT.md`.

Convenzioni: etichette della carta (`[TEAM]`, `[CODE]`, `[CHAIN]`, `[REPL]`, `[INF]`, `[MEM-non verificato]`). Aggiungo un'etichetta: **`[TERZI]`** = analisi di terzi indipendenti dal progetto (EF, L2BEAT Privacy, revisori, stampa), letta da me in questa sessione ma non verificata sul codice o sulla catena. I repository letti sono in `src/` con il commit nel nome della cartella; le pagine web scaricate in `logs/web/`; le risposte degli explorer in `logs/chain/`.

Repository letti (clone `--depth 1`, nessuno script di terzi eseguito):

| Cartella | Repository | Commit (HEAD) | Data commit |
|---|---|---|---|
| `src/gloam@fe67a83` | github.com/gloamtrade/gloam | fe67a8312259035af1760e6577632041bac4761f | 2026-12-16 |
| `src/railgun-contract@36bcf5e` | github.com/Railgun-Privacy/contract | 36bcf5e | 2026-08-15 |
| `src/privacy-pools-core@6f82c0b` | github.com/0xbow-io/privacy-pools-core | 6f82c0b | 2026-12-13 |
| `src/tornado-core@1ef6a26` | github.com/tornadocash/tornado-core | 1ef6a26 | 2022-03-24 |
| `src/umbra-protocol@8def54a` | github.com/ScopeLift/umbra-protocol | 8def54a | 2026-11-23 |
| `src/starknet-privacy@11664fb` | github.com/starkware-libs/starknet-privacy | 11664fbc19c92457b8b08219a2c0276fa8c187d6 | 2026-11-30 |

## 0. In breve, per chi non conosce le prove a conoscenza zero

Gloam esiste, è attivo e cambia ogni settimana. Funziona come un salvadanaio comune (vault) su sei catene EVM. Su Starknet e Solana non ha un vault proprio: usa quello di altri.

Chi deposita riceve un biglietto segreto, la nota. Per spendere mostra una prova matematica che possiede un biglietto valido e non ancora usato, senza dire quale. Il contratto controlla la prova e tiene l'elenco dei biglietti già usati.

**Su Ethereum è il contratto, cioè il consenso della catena, a rifiutare una prova falsa o una doppia spesa. Su Bitcoin oggi nessuno script può farlo.** Bitcoin conserva e ordina i dati; a controllare la prova resta solo il programma del destinatario (client o indexer). È la differenza che attraversa tutto il rapporto.

Tre fatti su Gloam cambiano il lavoro degli altri ruoli (dettagli in `URGENT.md`):
1. Il 2026-12-06 l'Ethereum Foundation ha dichiarato BN254 insicura anche contro attaccanti classici. Gloam ha sostituito Groth16 con una prova hash-based scritta in pochi giorni, che pesa 59–152 KB per operazione.
2. Le note di Gloam sono al portatore. Chi paga conosce il segreto finché chi riceve non sposta la nota in una nuova con una seconda transazione, quindi Bob deve essere online.
3. Il relayer di Gloam non è pagato dentro la prova: il team lo sovvenziona. RAILGUN, Tornado e Privacy Pools vincolano la commissione del relayer nella prova. Questo meccanismo si può portare su Bitcoin, ma con garanzia solo a livello di client.

---

## 1. Gloam

### 1.1 Identità, versioni e cronologia

Nessun cambio di nome trovato. Dominio `gloam.trade`, repository `gloamtrade/gloam` (licenza MIT), autore dei post "Duke" (`x.com/dukedotsol`). `[TEAM]`

| Data (2026) | Evento | Evidenza |
|---|---|---|
| 14 lug | Fase 1: `ShieldPool` con albero keccak ed `emergencyWithdraw` del proprietario; "Not a formal third-party audit" | `[CODE]` `contracts/AUDIT.md` |
| 29 set | `emergencyWithdraw` rimossa; pool testnet ridistribuiti con timelock | `[CODE]` `contracts/AUDIT.md`, `contracts/ARCHITECTURE.md` |
| 16–17 ott | Cerimonia Groth16 fase 2: 13 contributi in un giorno, beacon drand round 6561386 | `[CODE]` `contracts/ceremony/TRANSCRIPT.md` |
| 20 ott | Revisione interna pre-mainnet chiusa senza Critical/High aperti | `[TEAM]` |
| 21 ott 13:00 UTC | Live su Robinhood Chain (4663) e Tempo (4217), vault `0x39e2…0194` | `[TEAM]` https://www.gloam.trade/blog/live-on-mainnet |
| 23 ott | `GloamPayMemo` (bacheca delle note cifrate) su RH e Tempo | `[CODE]` `ARCHITECTURE.md` |
| 26 ott | Live su Base ed Ethereum; sorgente verificato su Blockscout il 2026-10-26 10:18 UTC | `[CODE]` + `[CHAIN]` `logs/chain/eth_sc_vault_old.json` |
| 26–30 ott | Revisione Kann Audits (report del 1 nov): commit `aac9e18`, 668 nSLOC in 10 file, solo vault | `[TEAM]` https://www.gloam.trade/security |
| 3 nov | Fee di prelievo da 0,25% a 0,5% tramite timelock | `[TEAM]` |
| 9 nov | Elysium (99901), con guard dal deploy e controller EOA | `[CODE]` |
| 12 nov | `VaultOwnerGuard 0x183e…ECEAB` diventa proprietario dei vault originali RH/Tempo/Base/Ethereum | `[CODE]`; Ethereum `[CHAIN]` blocchi 26398569–26399108 |
| 23 nov | Gloam su Solana tramite Helius Privacy Rings | `[TEAM]` |
| 1 dic | Gloam su Starknet tramite il pool STRK20 di StarkWare | `[TEAM]` |
| 3 dic | Note cifrate ibride ML-KEM-768 + P-256 | `[TEAM]`; `[CODE]` `packages/sdk/src/receiveTag.ts` |
| 6 dic | Avviso EF su BN254 | `[TERZI]` https://blog.ethereum.org/2026/12/06/bn254-security-warning |
| 7 dic 00:46 WAT | Scelta di "gloam-pq v1": Spartan + commitment Ligero/Reed-Solomon, Keccak | `[CODE]` `packages/pq-prover/DESIGN.md` |
| 9 dic | Vault post-quantum su tutte le mainnet EVM; i vecchi restano aperti per uscire o migrare | `[TEAM]` + `[CODE]` `contracts/deployments/pq-plan.json`; Ethereum `[CHAIN]` primo evento al blocco 26589844 |
| 16 dic | HEAD `fe67a83` | `[CODE]` |

Arc (chainId 5042) compare nel piano come "nato post-quantum" ma senza indirizzo del vault: non verificato. `[CODE]`

### 1.2 Reti e indirizzi ufficiali

Fonti: `contracts/ARCHITECTURE.md` e `contracts/deployments/pq-plan.json` a `fe67a83` `[CODE]`; pagina https://www.gloam.trade/verify `[TEAM]`.

Tutti i vault sono `ShieldPoolPayments` e **non sono proxy**. Secondo il team (`DEPLOY-PQ.md`, test `PQMigrateFork.t.sol`) il codice di runtime dei vault post-quantum coincide con quello del vault originale sulla stessa rete. Non l'ho verificato byte per byte.

| Rete | Vault originale (Groth16, BN254) | Vault post-quantum (dal 9 dic) | Guard del vault post-quantum | Controller | Bacheca delle note |
|---|---|---|---|---|---|
| Robinhood Chain 4663 | `0x39e28cde55cab798874746ac52cb4b5cc99a0194` (blocco 94194599) | `0xc62c2485f9cd4485f506be5f8a897645e7cf387e` (133321069) | `0x8b429454795b9c51f8b7d19babeb8d3429fe950e` | Safe 2/3 `0x8E74…7507` | `0x01B3172d9900Cb26d57E986429b9b23854c74598` |
| Tempo 4217 | `0x39e2…0194` (45172561) | `0x9d32c9412d7766d303f33f8188b786d0ab2d1a09` (52937341) | `0x311e44ef219ec6bab3d0fd30bd01c472fb992874` | Safe 2/3 | `0x342E3745967FDB4223902E196Ceb792c15d8C1c4` |
| Base 8453 | `0x39E2…0194` (53109632) | `0xecba273cbece6b3b26d8f5c95c52a9685fab45c6` (67978015) | `0x6a382147d9d347b59ff91dcbb7efee9388c6ea8b` | Safe 2/3 | `0xfCa1887e77f738ef9C5751974b3f3873d029F2DC` |
| Ethereum 1 | `0x39E2…0194` (26276183) | `0x0754b84232f18f6718cf4b7fc6463863a7dae51d` (26589843) | `0xae5ea0242ae0a483d185fd0ed700dc43ab04bd47` | Safe 2/3 | `0x8699D015087dE6D25d55d5ceB63b34b9d773f135` |
| Elysium 99901 | `0x89d3042390204f57b8b4F8949D3c2203E4002164` (3248495) | `0x10c4b04c78c9d4713877f36f0ded13ac61f487e1` (20559329) | `0xc476553ed6d41ceff5c298aa70a66573077ddac3` | **EOA** `0x76b7…D4D8` | nessuna |
| BNB Chain 56 | `0x89d3…2164` | `0x0fc0f7748907300c7f518ae6d5da4d501b5888a2` (138264905) | `0xbcef900ea7fac0487a64fde4fc256a5b134ca45c` | Safe 2/3 | non verificata |
| Starknet | nessun vault Gloam: pool STRK20 di StarkWare `0x040337b1af3c663e86e333bab5a4b28da8d4652a15a69beee2b677776ffe812a`, USDC | — | — | StarkWare (§1.11) | servizio di discovery StarkWare |
| Solana | nessun programma Gloam: Helius Privacy Rings (Default Ring) | — | — | Helius | — |

Altri indirizzi `[CODE]` `[TEAM]`:
- Relayer EOA `0xb1E994586E62994648a0b866BF33F2EDd942512e`, lo stesso su tutte le EVM.
- Tesoreria `0xB3900ac9350903218e4c7597bAb0f008F01B30B8`.
- `GloamProofStage` `0x2c00706190Ea23f8c56Fe6f8706e83b5F9D177d2`, stesso indirizzo ovunque secondo `/verify`.
- Router di migrazione su Ethereum `0xbb7ff785e5250b8df98d26ec6d6de687eb8bc2e3`.

### 1.3 I quattro componenti, separati

**(a) Relay per il finanziamento cross-chain.** `[TEAM]` https://www.gloam.trade/docs/bridge

Gloam non instrada nulla da sé. Usa Relay (`api.relay.link` compare nella CSP del sito), con indirizzi di deposito e solver in concorrenza.
- **Da wallet EVM o Solana**: un solo passaggio. Relay esegue anche il deposito nel vault ("Land in private balance"). Se il deposito fallisce, i fondi arrivano al wallet sulla catena di destinazione.
- **Da Bitcoin, Tron o exchange**: due passaggi. L'utente invia a un indirizzo monouso, riceve stablecoin nel proprio wallet su RH/Tempo/Base/Ethereum/BNB, poi deposita nel vault. Il team indica 10–30 minuti di conferme Bitcoin e un indirizzo di rimborso da dichiarare prima.
- **Commissioni**: quella di Relay, più un'eventuale commissione Gloam fino all'1%. L'app avvisa sopra il 3%.
- **Prelievo verso altre catene**: il vault paga un indirizzo Relay monouso per l'importo netto.
- **Cosa è pubblico**: tutto. Il lato sorgente mostra wallet e importo, il vault mostra il deposito. Relay vede entrambe le estremità dell'ordine, per costruzione `[INF]`.

**(b) Relayer che paga il gas.** `[CODE]` `app/src/lib/relay/server.ts`

- Invia solo chiamate fisse: `transfer`/`unshield` del vault attivo, `postMemo`, `stage()` di `GloamProofStage` e poche altre ("a request never names a target").
- Prima di inviare controlla:
  - che il nullifier non sia speso e la radice sia nota;
  - un dry run della chiamata;
  - un blocco per nullifier tenuto in Redis;
  - lo screening sanzioni dei destinatari pubblici (lista OFAC e oracolo Chainalysis);
  - tetti di gas e di spesa per ora, rate limit per IP e per mittente.
- **Non è pagato nella prova**: "A relay fee would need its own public output inside the circuit, which the mainnet pools do not have, so at launch the Gloam team pays mainnet gas from the relay account."
- Se il relayer non è disponibile, l'utente invia dal proprio wallet, che diventa visibile come mittente. `[TEAM]`
- Prelievi differiti ("Later", "In pieces"): il relay conserva prova e input pubblici fino all'ora scelta. Può sostituire la prova con una più recente solo per stesso saldo, destinatario, importo e asset. `[TEAM]`

**(c) Pool che verifica le prove.** `[CODE]` `ShieldPoolCore.sol`, `ShieldPoolPayments.sol`

- **Nota**: `commitment = Poseidon(secret, amount, asset)`, `nullifier = Poseidon(secret, commitment)`. Albero Poseidon di profondità 20, circa 1.048.576 foglie.
- **La nota non contiene chiavi del proprietario**: chi conosce `secret` può spendere.
- **Input pubblici delle prove**:
  - deposito (shield): `[commitment, amount, asset]`;
  - prelievo (unshield): `[root, nullifier, asset, amount, to]`;
  - trasferimento (transfer): `[root, nullifier, newC0, newC1]`, cioè un ingresso e due uscite.
- Né `chainId` né l'indirizzo del vault entrano negli input. Contro il replay tra catene protegge solo il fatto che ogni albero ha radici proprie. `[INF]`
- **Radici**: ogni radice prodotta resta valida per sempre (`knownRoots`). Il buffer da 100 voci serve solo all'osservazione. `IncrementalMerkleTreePoseidon.sol::isKnownRoot`
- **Nullifier e commitment**: `mapping spent` per i nullifier; i commitment duplicati sono rifiutati (`commitmentSeen`).
- **Fee di prelievo**: `withdrawFeeBps` con tetto di 100 bps, trattenuta nel pool; chiunque può inviarla a `feeRecipient` con `collectFees`.
- **Prove post-quantum**:
  - verificatori `PQShieldVerifier`/`PQUnshieldVerifier`/`PQTransferVerifier`, ciascuno dietro un `PQInputCheck`; dati dei circuiti in 13 contratti (~258 KB);
  - dimensioni misurate dal team: deposito 59.488 B, trasferimento 152.192 B, prelievo 150.144 B;
  - costo: verifica 3,7–6,0 M gas, transazione 4,7–8,5 M gas;
  - le operazioni troppo grandi per una transazione passano a pezzi da `GloamProofStage`. `DESIGN.md` §Gas, `DEPLOY-PQ.md`

**(d) Consegna delle note.** `[CODE]` `GloamPayMemo.sol` (36 righe)

- `postMemo(bytes32 paymentCommitment, bytes memo)` emette `PaymentMemo(paymentCommitment indexed, memo)`, con memo fino a 8192 B. Il contratto non ha proprietario né fondi.
- **La memo non è vincolata alla prova**: chiunque può scrivere sotto qualsiasi commitment. Il client la conta solo se il biglietto apre il commitment indicato e la nota risulta nel vault e non spesa, letti allo stesso blocco. `packages/sdk/src/incoming.ts::scanIncomingPayments`
- **Formato del biglietto post-quantum**: `0xff 0x02 | P-256 effimera (65) | ciphertext ML-KEM-768 (1088) | iv (12) | AES-256-GCM`. La chiave è HKDF-SHA256 sul segreto ML-KEM concatenato al segreto ECDH. `receiveTag.ts`
- **Nessun view tag**: il destinatario deve provare ad aprire ogni memo.
- **Indirizzi**: un indirizzo di ricezione `gloamr2.…` è lungo ~1.700 caratteri. La forma breve `gloamr3.…` punta a un contratto-dati scritto su **Base**. `[TEAM]` + `[CODE]`
- Su Elysium la bacheca non c'è: il codice sigillato va consegnato fuori banda.
- Nei link di riscatto il segreto sta nel frammento `#` dell'URL.

### 1.4 Diagramma di sequenza (Alice 100 → Bob 37 → Carla 12, vault EVM post-quantum)

```mermaid
sequenceDiagram
    autonumber
    participant A as Alice (browser)
    participant R as Relayer Gloam (EOA 0xb1E9…)
    participant V as Vault ShieldPoolPayments
    participant M as GloamPayMemo
    participant B as Bob (browser)
    participant C as Carla
    A->>V: shieldBound(asset, 100, cm_A, proof_shield) [dal wallet di Alice: indirizzo e 100 pubblici]
    V-->>V: verifica, transferFrom 100, inserisce cm_A, evento Shielded(cm_A, asset, 100, idx, Alice)
    A->>A: prova transfer: cm_A -> cm_B(37, segreto scelto da Alice) + cm_A2(63)
    A->>R: prova + input pubblici + biglietto sigillato per Bob
    R->>V: transfer(proof, root, nf_A, [cm_B, cm_A2]) [mittente: relayer]
    R->>M: postMemo(cm_B, gloam2t…) [mittente: relayer]
    B->>M: legge tutti i PaymentMemo (eth_getLogs), prova ad aprire ciascuno
    B->>V: commitmentSeen(cm_B) e isSpent(nf_B) allo stesso blocco
    Note over A,B: finché Bob non fa "secure", Alice conosce il segreto di cm_B e può rispenderlo
    B->>R: prova transfer: cm_B -> cm_B2(37, segreto solo di Bob) + cm_0(0)
    R->>V: transfer(...) ["secure"]
    B->>R: prova transfer: cm_B2 -> cm_C(12) + cm_B3(25), biglietto per Carla
    R->>V: transfer(...)
    R->>M: postMemo(cm_C, …)
    C->>R: (dopo il proprio "secure") prova unshield(root, nf_C2, asset, 12, to=Carla_pub)
    R->>V: unshield(...) [12 e destinatario pubblici, 0,5% trattenuto]
```

Note `[TEAM]` docs/private-pay e threat model:
- Il passo "secure" è descritto dal team; l'app lo fa in automatico mentre è aperta.
- Una spesa che usa più note richiede più transazioni: ogni transfer spende una sola nota.
- Sul vault post-quantum un transfer costa ~10,2 M gas su Ethereum (misura del team su fork, `DEPLOY-PQ.md`) e viene inviato a pezzi tramite `GloamProofStage`.

### 1.5 Poteri amministrativi (vault EVM mainnet)

| Potere | Chi | Ritardo | Tocca fondi delle note? | Evidenza |
|---|---|---|---|---|
| Prelievo amministrativo | nessuno | — | no: non esiste. `sweepStrayNative` prende solo l'ETH oltre `deposited + feesOwed` | `[CODE]` |
| Cambio del verificatore | nessuno sui vault tenuti dal guard: il guard non inoltra `setVerifier`/`setShieldVerifier`/`transferOwnership` | — | — | `[CODE]` `VaultOwnerGuard.sol::isAllowedChange` |
| Alzare limiti, aggiungere asset, alzare la fee (max 1%), cambiare destinatario della fee | controller del guard (Safe 2/3; EOA su Elysium) | 3 giorni pubblici, poi finestra di 14 giorni | no, ma una fee più alta si applica ai prelievi successivi | `[CODE]` `ChangeTimelock.sol` |
| Abbassare i limiti fino a 0 (chiudere i depositi), abbassare la fee | controller | immediato | no; un limite pieno blocca anche i rimborsi degli swap | `[CODE]`; `[TEAM]` L-01 |
| Pausa dei prelievi | nessuno | — | — | `[CODE]` (la funzione non esiste) |
| Upgrade del vault | nessuno (non proxy) | — | — | `[CHAIN]` `proxy_type: null` per entrambi i vault Ethereum |
| Composizione del Safe | owner `0x76b7…D4D8` (l'EOA che possedeva i vault al lancio), `0x0b82…C4df`, `0xf9B7…D3d7`; soglia 2 | — | — | `[CHAIN]` `SafeSetup`, blocco 26395663 |
| Router degli swap | owner = Safe: aggiunge pool con 3 giorni di preavviso, li rimuove subito | 3 giorni | solo la nota in swap, entro il margine di prezzo | `[TEAM]` |
| Blacklist o congelamento | emittente della stablecoin (USDC/USDT, policy TIP-403 su Tempo) | immediato | sì, di fatto: nessuno può più prelevare quel token | `[TEAM]` |
| Screening sanzioni | app e relay Gloam, off-chain | immediato | no; chi invia direttamente al contratto non è filtrato | `[TEAM]` + `[CODE]` |
| Web app | team: può cambiare il codice servito, che legge le note | immediato | sì, per chi carica una build malevola | `[TEAM]` |

Il trade-off è dichiarato dal team e confermato dal codice: un bug nel verificatore non si può correggere sul posto. Si possono solo chiudere i depositi e migrare. Se il bug permette prove false, nulla on-chain impedisce lo svuotamento.

### 1.6 Setup delle prove

**Vault originali (Groth16 su BN254).** `[CODE]` `contracts/ceremony/README.md`, `TRANSCRIPT.md`; non ho rieseguito `verify.mjs`.
- Fase 1: Hermez `powersOfTau28_hez_final_16.ptau` (54 contributi, dato riportato dal team).
- Fase 2: 13 contributi il 17 ottobre 2026, quasi tutti pseudonimi; tra questi "Duke (@dukedotsol)".
- Beacon: drand round 6561386, annunciato dopo tre beacon ritirati.
- Vincoli per circuito: shield 390, unshield 5.491, transfer 6.270, solvency 22.244, receipt 5.510, payroll_total 37.278.

**Testnet RH/Tempo.** Chiavi con un solo contributore. `[CODE]`

**Vault post-quantum.** `[CODE]` `DESIGN.md`
- Nessun setup fidato. Spartan con sumcheck mascherati e commitment Ligero su codici Reed-Solomon, hash Keccak; il campo di BN254 è usato solo come campo primo.
- Sicurezza dichiarata ~100,6–100,9 bit: ~80,6–80,9 dalle query più 20 bit di proof-of-work.
- **Scritto e messo in produzione in circa 2 giorni**, senza revisione esterna dei verificatori. Il documento scarta il porting di ZK-WHIR "in one night" perché "a verifier bug is worse than BN254".

**Prove condivisibili** (fondi, pagamento, payroll). Restano Groth16 su BN254, verificate off-chain. `[TEAM]`

### 1.7 Audit

| Chi | Quando | Ambito | Esito | Ancora aperti nei vault post-quantum (stato al 10 dic, secondo il team) |
|---|---|---|---|---|
| Kann Audits (5 persone, "manual review plus Kann's AI model") | 26–30 ott 2026, report 1 nov | commit `aac9e18`: ShieldPoolCore, ShieldPoolPayments, ChangeTimelock, IncrementalMerkleTreePoseidon, NoteLibPoseidon, DualProofVerifier, 4 interfacce | 0 Critical/High/Medium; 3 Low, 8 Info | 9 su 11, tra cui L-01 (limite pieno), L-02 (la prova di prelievo non fissa fee né minimo ricevuto), L-03 (albero pieno), I-03 (prelievo verso il vault stesso). I-02 e I-04 non si applicano più grazie al guard |
| Revisioni interne | luglio–dicembre | contratti, circuiti, router | "no Critical/High open" al 20 ott | i router degli swap hanno solo revisione interna |
| Nessuna revisione esterna | — | circuiti, verificatori generati, `VaultOwnerGuard`, `GloamPayMemo`, verificatori post-quantum, `GloamVaultMigrate`, `GloamProofStage`, app, relay, SDK, MCP | — | — |

Fonte: https://www.gloam.trade/security `[TEAM]`. Le correzioni per L-02, I-03, I-05, I-07 e I-08 esistono in `ShieldPoolCore2.sol`, marcato "NEXT VAULT. NOT DEPLOYED. NOT AUDITED". `[CODE]` Non ho letto il PDF di Kann.

### 1.8 Chi vede quali dati (vault EVM)

**Chiunque legga la catena** `[CODE]` eventi; `[CHAIN]` §1.10
- Vede:
  - del deposito: wallet, asset, importo e commitment (`Shielded` indicizza `from`);
  - del prelievo: asset, importo, destinatario, nullifier, fee;
  - del trasferimento: nullifier, due commitment, il relayer come mittente;
  - delle memo: commitment e testo cifrato;
  - la radice usata, quindi quando la prova è stata calcolata;
  - i totali del pool.
- Non vede quale nota viene spesa né gli importi dei trasferimenti.

**Relayer Gloam** `[CODE]` + `[TEAM]`
- Vede: IP, tempi, prova e input pubblici, memo cifrate, destinatari dei prelievi; per i prelievi differiti, anche l'ora d'invio.
- Non vede i segreti delle note.

**Provider RPC** `[TEAM]`
- Vede: IP, la lettura `eth_getLogs` di bacheca e vault (identica per tutti), le transazioni proprie dell'utente.
- Non vede quali note sono dell'utente: la sincronizzazione avviene in locale.

**Server Gloam** `[TEAM]`
- Vede: wallet di deposito e indirizzi di prelievo (per lo screening); un HMAC dell'indirizzo connesso in un HyperLogLog (conteggio utenti); per i backup cifrati, id, hash del token e dimensione.
- Non vede il contenuto dei backup.

**Chi paga Bob**: conosce il segreto della nota di Bob fino al "secure". `[CODE]` + `[TEAM]`

**Chi ha un link di riscatto**: ne possiede tutto il valore. `[TEAM]`

**Emittente della stablecoin**: vede il vault e i totali, non chi c'è dentro. `[TEAM]`

### 1.9 Chi può bloccare, modificare o recuperare fondi

- **Bloccare i depositi**: il controller del guard (subito), l'emittente del token, lo screening di app e relay (aggirabile inviando direttamente al contratto).
- **Bloccare i prelievi**: solo l'emittente, congelando il vault. Il relayer può rifiutare, ma l'utente può inviare da sé. Se il verificatore smettesse di accettare prove valide, i prelievi sarebbero bloccati per sempre.
- **Modificare le regole**: solo fee e limiti, con i ritardi di §1.5.
- **Recuperare fondi persi dall'utente**: nessuno. Il segreto perso equivale alla nota persa, salvo backup o "wallet notes" (§5.1). Le wallet notes nel codice sono disattivate di default: se `NEXT_PUBLIC_WALLET_NOTES` non è impostata, sono spente. Il valore in produzione non è verificabile. `[CODE]` `app/src/lib/walletNotesFlag.ts`
- **Rubare** `[INF]`:
  - chi falsifica una prova: per i vault originali con una rottura di BN254 o con il segreto di tutti i 13 contributori; per i vault post-quantum con un bug di soundness nei verificatori non revisionati;
  - chi controlla la build web;
  - chi ha pagato, prima che il destinatario faccia "secure";
  - chi possiede un link di riscatto.

### 1.10 Osservazioni sulla catena (Ethereum, eth.blockscout.com, 2026-12-16)

- **Contratti verificati**: entrambi i vault hanno `is_verified: true`, nome `ShieldPoolPayments`, nessun proxy, compilatore `0.8.24+commit.e11b9ed9`. Creatori: `0x891E…F411` per l'originale, `0x76b7…D4D8` per il post-quantum. `[CHAIN]`
- **Passaggi di proprietà del guard `0x183e…`** `[CHAIN]`:
  - `ControllerTransferred(0→0x76b7…)` al blocco 26398569;
  - accettazione della proprietà del vault al blocco 26398638;
  - controllo passato al Safe ai blocchi 26398669 e 26399108.
- **Vault post-quantum su Ethereum** `[CHAIN]`:
  - `ShieldVerifierSet(0x7255F411…)` al blocco 26589845. L'indirizzo è diverso da `pqVerifiers.shield` del piano (`0x4d9d…b866`); è compatibile con un `PQInputCheck` posto davanti al verificatore `[INF]`, non verificato.
  - Seguono `WithdrawFeeSet(50 bps)`, `SetupEnded` e `OwnershipTransferred` verso il guard `0xae5e…bD47` (blocco 26589857).
- **Attività del vault post-quantum al 16 dicembre** `[CHAIN]`:
  - in tutto 3 depositi e 2 prelievi, nessun trasferimento;
  - due depositi arrivano dal router di migrazione;
  - uno arriva dall'EOA del team `0x76b7…` per 0,0152 ETH;
  - i due prelievi vanno a `0x76b7…` per esattamente 0,0152 e 0,00406955 ETH, gli stessi importi entrati: collegamento per importo esatto.
- **Vault originale**: attività reale di depositi, trasferimenti e prelievi (50 eventi nella prima pagina, altre pagine non scaricate). Transazioni campione `[CHAIN]`:
  - trasferimento `0xc27612d9…` (2 dic), inviato dal relayer: 1.777.005 gas, 452 B di calldata;
  - migrazione `0x2675d3a1…` (13 dic): 6.058.002 gas, 61.444 B;
  - deposito `0x1386ea94…` dal wallet dell'utente: 1.075.306 gas.
- **Bacheca su Ethereum** `[CHAIN]`: 8 memo in tutto, tutte inviate dal relayer, ciascuna con `data` di 928 B e 57.370 gas. Nei 3 casi controllati la memo arriva nel blocco successivo al trasferimento.

Le altre reti non sono state osservate.

### 1.11 Variante Starknet (confronto separato)

Fonti: `[TEAM]` https://www.gloam.trade/docs/starknet; `[CODE]` `starknet-privacy@11664fb`; `[TERZI]` L2BEAT.

**Architettura**
- Il codice on-chain non è di Gloam: è il pool STRK20 di StarkWare (`starkware-libs/starknet-privacy`).
- Gloam aggiunge un account privato derivato dalla firma del wallet, un relay che paga le fee in STRK, payroll e link di riscatto.
- Le prove le genera il **prover di Starkscan**, tramite il server di Gloam, che "sees what the transaction does". C'è una quota giornaliera di prove. Ogni operazione aspetta ~10 blocchi, più il tempo della prova.
- La commissione del relay (0,25 USDC) è **dentro la prova**.

**Cosa vede chi**
- Le note si ritrovano tramite un servizio di discovery di StarkWare che usa la chiave di visione; Gloam ci passa davanti con OHTTP.
- Il primo pagamento a un contatto apre un canale che scrive in chiaro l'account del destinatario.
- Alla registrazione la chiave di visione viene cifrata verso una chiave auditor obbligatoria.

**Poteri**
- Nel codice, `set_auditor_public_key` e `set_screener_public_key` richiedono solo il ruolo `only_security_governor()`, senza ritardo nel contratto (`packages/privacy/src/privacy.cairo` righe 1151–1158).
- Secondo L2BEAT `[TERZI]`:
  - un multisig di governance 7/12 aggiorna subito pool e anonymizer;
  - un multisig app 2/4 aggiorna con un giorno di ritardo;
  - la pausa richiede un ruolo che nessuno ha ma che la governance può assegnare.
- Gloam scrive che il proprietario del pool "can change its code without a delay".

**Stato secondo L2BEAT** `[TERZI]`: TVL 1,35 M$, insieme di anonimato 23 (≥200 USDC), setup trasparente, finestra di uscita "None".

**Audit**: OpenZeppelin, 18–31 marzo 2026. Visto solo nei risultati di ricerca; anche `docs/audit/Privacy V1.pdf` non è stato letto. `[TERZI]`

**Confronto con il vault EVM**: qui la fee è vincolata nella prova e la prova è STARK. In cambio prover, servizio di discovery e auditor vedono i dati, e l'amministrazione può cambiare il codice subito.

### 1.12 Variante Solana

Fonti: `[TEAM]` https://www.helius.dev/docs/privacy/concepts e https://www.gloam.trade/docs/compare.

- Base: Helius Privacy Rings, in mainnet dal 2026-11-10.
- Nel Default Ring asset e importo sono nascosti; **mittente e destinatario sono pubblici**.
- Le prove le genera il provider RPC lato server, opzionalmente in locale. Gloam scrive "in an attested enclave".
- Gloam paga le fee di rete. Non c'è codice Gloam on-chain.
- Gloam stesso dichiara che il server di Helius "receives the full secret inputs, amounts included".

### 1.13 Domanda discriminante applicata a Gloam (EVM)

Cosa succede se arriva una transazione con una prova falsa:
- `verify()` restituisce false e la transazione fa revert. Lo stato non cambia, il mittente perde il gas, il bene non si muove. `[CODE]`
- La bacheca delle memo accetta qualsiasi memo, anche falsa. Il client la scarta.

Su Bitcoin il comportamento "accetta tutto, decide il client" vale per tutto il sistema, non solo per le memo.

### 1.14 Esperienza utente (Gloam EVM)

| Domanda | Risposta | Evidenza |
|---|---|---|
| Passaggi per pagare | deposito con firma del wallet; pagamento senza firma se il relay è attivo; il destinatario deve fare "secure" (in automatico ad app aperta) | `[TEAM]` |
| Attese | conferme di blocco; da Bitcoin 10–30 minuti più un secondo passaggio; prelievo "Later" fino a un giorno | `[TEAM]` |
| Chi deve essere online | chi paga; **chi riceve, per il secure**; il relay oppure il wallet dell'utente con gas | `[TEAM]` + `[CODE]` |
| Se la web app sparisce | SDK e codice MIT bastano, il contratto è permissionless; servono i segreti delle note o le wallet notes; senza bacheca (Elysium) i biglietti vanno consegnati a mano | `[CODE]` |
| Uscita da solo | sì, con `unshield` dal proprio wallet, salvo congelamento dell'emittente | `[CODE]` |

---

## 2. Sistemi di confronto

Le righe complete sono in `projects.csv`. La crittografia profonda resta al ruolo D.

### 2.1 RAILGUN (contratto v2 "RailgunSmartWallet")

**Contratti** `[CODE]` `Railgun-Privacy/contract@36bcf5e`
- `transact(Transaction[])` spende N nullifier e crea M commitment.
- `BoundParams` (albero, `minGasPrice`, tipo di unshield, `chainID`, `adaptContract`, `adaptParams`, `commitmentCiphertext[]`) entra nella prova come `boundParamsHash = keccak(abi.encode(·)) mod p` (`Verifier.sol::hashBoundParams`).
- Il contratto controlla `tx.gasprice >= minGasPrice`, `chainID == block.chainid` e `adaptContract ∈ {0, msg.sender}` (`RailgunLogic.sol::validateTransaction`).
- Le radici restano in `rootHistory[tree][root]` e non vengono mai cancellate. Alberi di profondità 16 (65.536 foglie), poi si apre un albero nuovo.
- `npk = Poseidon(Poseidon(spending pk, nullifying key), random)`: **la nota è legata alla chiave del destinatario**, quindi chi paga non può rispenderla.
- Il ciphertext di ogni commitment sta nell'evento `Transact`.

**Poteri** `[CODE]`
- `PausableUpgradableProxy` (EIP-1967), con `ProxyAdmin.upgrade` e `ProxyAdmin.pause`.
- La governance può:
  - cambiare le fee con `changeFee` (limite del 50%, controllo visto per lo shield);
  - cambiare la tesoreria (`changeTreasury`) e le chiavi di verifica (`setVerificationKey`);
  - mettere token in blocklist, che vale solo per lo shield: "still unshieldable".
- La governance è a token RAIL: voto da +2 a +6 giorni, esecuzione da +7 a +14 giorni, quorum 2 M RAIL (`Voting.sol`).
- `[CHAIN]` Il proxy Ethereum `0xFA7093CDD9EE6932B4eb2c9e1cde7CE00B1FA4b9` punta all'implementazione `RailgunSmartWallet` `0xD662C4B1F22AcEb0BEaCdf3A493De6f478686A0C`.
- L2BEAT segnala la proposta n. 33, un upgrade verso un drainer, non sponsorizzata. `[TERZI]`

**Fee payer.** Un broadcaster raggiunto su Waku invia la transazione. La fee è "an additional note addressed to the selected Broadcaster" nella stessa transazione, e il broadcaster non può alterare nulla. `[TEAM]` docs.railgun.org. In alternativa l'utente invia da un account pubblico; su Ethereum anche senza ETH, pagando il builder dal saldo privato. `[TERZI]` L2BEAT

**Compliance.** Private Proofs of Innocence (PPoI), calcolate dal wallet su liste locali. `[TERZI]`

**Stato e BN254** `[TERZI]`
- TVL 77,98 M$, insieme di anonimato 1,35 K (≥200 USDT), setup con 54 contributi, finestra di uscita 7 giorni (L2BEAT).
- Dopo l'avviso BN254 un contributore dice che non serve alcuna azione; in caso di rottura c'è un percorso di upgrade (Cointelegraph).

### 2.2 Privacy Pools (0xbow) v1 e v2

**v1, contratti** `[CODE]` `privacy-pools-core@6f82c0b`
- `Entrypoint` UUPS con due ruoli: `OWNER_ROLE` e `ASP_POSTMAN`.
- `withdraw` richiede `context == keccak(Withdrawal{processooor,data}, SCOPE)`: destinatario, `feeRecipient` e `relayFeeBPS` sono vincolati nella prova, con un tetto `maxRelayFeeBPS`.
- La radice ASP deve essere esattamente l'ultima pubblicata. Le radici di stato restano valide per 64 aggiornamenti.
- `ragequit` permette al depositante originale di uscire pubblicamente senza approvazione ASP.
- `windDown` ferma solo i depositi.
- Non ci sono ciphertext: i segreti derivano dal mnemonico (`account.service.ts`). Non ci sono trasferimenti interni.

**v1, poteri e stato** `[TERZI]` L2BEAT
- Un multisig 2/4 aggiorna l'Entrypoint senza ritardo. Pool e verificatori sono immutabili e il ragequit aggira l'Entrypoint.
- TVL 7,63 M$, insieme di anonimato 35.
- Dati incoerenti sul setup: 61 contributi in tabella, 514 nella pagina di dettaglio (circuito Withdraw).

**v2** `[TERZI]` L2BEAT, codice non letto
- Note cifrate verso chiavi di visione registrate in un Keystore; trasferimenti interni.
- Il relayer prende la fee come prelievo pubblico.
- Un multisig 2/4, senza ritardo, controlla upgrade, pausa (il ragequit resta aperto), verificatori e capacità dell'albero. Abbassare la capacità ferma anche il ragequit.
- Il ruolo postman è un EOA. TVL 691 K$.
- Dopo l'avviso BN254: "no rush to withdraw"; aggiornamento crittografico di v2 in corso (Cointelegraph).

### 2.3 Tornado Cash (solo tecnica)

- **Contratti** `[CODE]` `tornado-core@1ef6a26`: tagli fissi; `withdraw` con input pubblici esattamente `[root, nullifierHash, recipient, relayer, fee, refund]`. Il circuito li vincola con quadrati fittizi. Le radici restano valide per 30 aggiornamenti.
- Niente note on-chain e niente trasferimenti interni.
- **Poteri e stato** `[TERZI]` L2BEAT: contratti immutabili e non pausabili; TVL 362,58 M$.
- **BN254**: chi rompe la curva può svuotare i pool e nessuno può fermarlo. `[TERZI]` L2BEAT ed EF

### 2.4 Aztec (rete) e zk.money v6

**Rete** `[TERZI]` stampa; pagine ufficiali non lette
- Catena Ignition a novembre 2025, Alpha in mainnet ad aprile 2026, V5 a luglio 2026.
- Il 27 luglio 2026 è stata trovata una vulnerabilità critica nel sistema di prova di V5, con "internal AI-assisted auditing".
- Tierra (v6.0.0) il 3 novembre 2026, con migrazione da V5.

**Note e discovery** `[TEAM]` docs.aztec.network
- Log cifrati con tag `poseidon2(secret, index)`, separati per contratto.
- Il nodo vede quali tag vengono chiesti e da quale IP.
- Il client cerca fino a 20 indici oltre l'ultimo noto. Per i mittenti sconosciuti ci sono handshake.

**Fee** `[TEAM]` docs.aztec.network: Fee Juice non trasferibile. Paga l'account stesso o un Fee Payment Contract (un paymaster). Il FPC di riferimento non funziona su mainnet alpha.

**zk.money v6** `[TERZI]` L2BEAT
- App DAI/sUSDS di Aztec Labs, con un portale su Ethereum.
- Un enclave AWS Nitro co-firma i prelievi; chiunque può congelare il portale, con rimborso contro uno snapshot.
- Insieme di anonimato 163; TVL 114 K$; setup con 176 partecipanti.

### 2.5 Umbra (ScopeLift, stealth address)

**Contratti** `[CODE]` `umbra-protocol@8def54a`
- Ogni invio emette `Announcement(receiver, amount, token, pkx, ciphertext)`: **importo e token sono pubblici**, si nasconde solo il destinatario.
- Gli ETH vanno direttamente all'indirizzo stealth; gli ERC-20 restano nel contratto.
- `withdrawTokenOnBehalf` permette a uno sponsor di inviare il prelievo su firma della chiave stealth.
- Il proprietario può solo impostare il pedaggio (`toll`).
- La scansione prova ogni annuncio ("CPU intensive").

**Stato** `[TERZI]` L2BEAT: 12.023 destinatari registrati.

**Omonimo**: esiste un Umbra su Solana (Groth16 su BN254), protocollo diverso.

### 2.6 Solana Confidential Transfers (Token-2022)

- Disattivate l'11 e il 19 giugno 2025 per un difetto Fiat-Shamir che permetteva prove false. `[TERZI]` estratto del post-mortem della Solana Foundation, pagina non scaricata.
- Riattivate il 17 giugno 2026, con fix in Agave v2.1.21. `[TERZI]` Solana Compass
- Modello: account token pubblici con saldi cifrati ElGamal. Non serve discovery. `[MEM-non verificato]`

### 2.7 Helius Privacy Rings, Elusiv, Arcium

- **Helius Privacy Rings**: vedi §1.12.
- **Elusiv**: chiusura annunciata il 29 febbraio 2024; il team è confluito in Arcium (calcolo MPC, Mainnet Alpha a febbraio 2026). `[TERZI]`

### 2.8 Altri sistemi

| Progetto | Stato al 2026-12 | Punto rilevante | Evidenza |
|---|---|---|---|
| Hinkal | attivo, TVL 48 K$ | relayer in whitelist; note cifrate anche verso un enclave di Hinkal; multisig 2/3 con 6 ore di ritardo | `[TERZI]` L2BEAT |
| Panther | Polygon dal 7 maggio 2026, poi Base | "Zones" con KYC | `[TERZI]` comunicati |
| Nocturne | chiuso; prelievi via CLI | uscita possibile senza frontend | `[TERZI]` |
| zkBob | nessuna informazione 2025–2026 | — | query senza esito |
| Ztarknet | in sviluppo | richiede una **nuova estensione di consenso di Zcash (TZE)** per verificare STARK | `[TERZI]` |
| strkBTC | 12 maggio 2026 | BTC con ponte, schermato su L2 | `[TERZI]` |
| Cloaked, Fluidkey | attivi | il provider tiene la chiave di visione | `[TERZI]` L2BEAT |
| Zama Confidential Tokens | 67,67 M$ | 5 operatori KMS su 13 bastano a decifrare | `[TERZI]` L2BEAT |
| Penumbra, Namada | catene proprie | fuori perimetro C (ruolo D) | — |

---

## 3. Funzione di contratto → equivalente su Bitcoin L1 attuale

Legenda dell'ultima colonna:
- **CONS**: imposto dal consenso Bitcoin.
- **POL**: solo policy di relay.
- **CLI**: solo regola del client; chiunque può pubblicare dati che la violano e il client li ignora.
- **LAC**: lacuna, non realizzabile oggi senza una terza parte fidata o un cambio di consenso.

| Funzione | Gloam | RAILGUN | Tornado | Aztec | Chi la impone su EVM/L2 | Bitcoin L1 attuale |
|---|---|---|---|---|---|---|
| Deposito | `shieldBound`, con prova che lega commitment, importo e asset | `shield`, preimage pubblico, fee 0,25% `[TERZI]` | `deposit` a taglio fisso | portale L1 → L2 | consenso EVM | Nuovo asset: CLI. Sats nativi: il consenso può bloccare i BTC in uno script ma non rilasciarli solo su prova ZK ⇒ LAC senza custode |
| Trasferimento interno | `transfer` 1→2 | `transact` N→M | assente | funzioni private + prova di rollup | consenso EVM o verificatore L1 | CLI: Bitcoin Core e ord accettano i dati, solo il client rifiuta la prova falsa |
| Prelievo | `unshield` con `to`, importo e asset vincolati | unshield; REDIRECT solo dal destinatario originale | `withdraw` | messaggio L2→L1 | consenso EVM | Nuovo asset: CLI (bruciatura). Sats da riserva: LAC (custode, federazione o BitVM, ruolo E) |
| Storia delle radici | tutte valide per sempre | tutte, per albero | ultime 30 | radici storiche | stato del contratto | CLI deterministica (ordine per altezza, transazione, record); in caso di reorg il client torna indietro |
| Set dei nullifier | `spent` | `nullifiers` | `nullifierHashes` | albero del rollup | consenso EVM | CLI: vince il primo nell'ordine dei blocchi. Variante CONS: single-use seal su un UTXO, che però è pubblico |
| Unicità dei commitment | `commitmentSeen` | — | `commitments` | protocollo | consenso EVM | CLI |
| Verificatore | Groth16 (`ecPairing`) o Solidity post-quantum (6 M gas) | Groth16 | Groth16 | prova su L1 | consenso EVM | LAC nel consenso; CLI; BitVM ottimistico (ruolo E) |
| Fee al relayer nella prova | **assente** | nota al broadcaster + `minGasPrice` nell'hash dei parametri | `relayer`, `fee` come input | Fee Juice / FPC | consenso EVM + prova | CLI se pagata in unità interne; LAC se pagata in BTC da una riserva. La fee BTC la paga chi fornisce gli input (CONS) |
| Emissione delle note cifrate | `PaymentMemo`, non vincolata | `commitmentCiphertext`, vincolata | assente | log con tag | disponibilità garantita dal consenso EVM | Disponibilità CONS se nei blocchi (byte e standardness: POL, ruolo A); legame alla prova CLI |
| Chiavi di visione | nessuna; prove selettive off-chain | viewing key per tutta la storia | nessuna | per account | client | CLI, trasportabile così com'è |
| Association set e compliance | screening off-chain; policy TIP-403 dell'emittente | PPoI nel wallet | — | — (zk.money: enclave) | Privacy Pools: consenso EVM sulla radice ASP | CLI (radice ASP inscritta e firmata). Un ragequit verso sats nativi è LAC |
| Upgrade | nessuno; il guard impedisce di cambiare verificatore | proxy + DAO in ~7 giorni | nessuno | migrazioni per versione | contratto o governance | Nessun upgrade del consenso; una nuova versione delle regole è un hard fork applicativo (G5) |
| Pausa | nessuna sui prelievi; depositi chiudibili subito | `pause` | nessuna | — | contratto | Non esiste; un custode può solo rifiutare di firmare (LAC per G4) |
| Prelievo di emergenza | rimosso il 29 settembre | nessuno (l'upgrade può tutto) | nessuno | portale zk.money: congelamento + rimborso `[TERZI]` | contratto | Nuovo asset: non serve. Sats in custodia: transazioni pre-firmate o timelock (ruolo E) |
| Limiti di deposito | per asset | blocklist dei token | — | — | contratto | CLI |
| Vincolo a rete o dominio | **assente** | `chainID` vincolato | — | protocollo | prova | CLI: includere rete, versione, asset e manifest negli input pubblici |

**Domanda discriminante su Bitcoin** (nuovo asset, prove nei blocchi):
- Bitcoin Core accetta la transazione.
- ord registra l'inscription.
- Il client rifiuta la transizione.
- Il custode, se c'è una riserva, decide da sé.

Il bene applicativo non si muove nello stato dei client onesti, mentre gli UTXO BTC usati come veicolo si muovono comunque. Un client modificato che accetta la prova falsa diverge dagli altri: la sicurezza è quella del software, non del consenso. `[INF]`

---

## 4. Il problema del fee payer

| Sistema | Chi paga | Come è compensato | Cosa vede | Cosa può fare di male | Vincolo nella prova | Evidenza |
|---|---|---|---|---|---|---|
| Gloam EVM | relayer unico del team | **non compensato** | IP, tempi, prova, memo, destinatari dei prelievi | censurare, ritardare, osservare i tempi; non può cambiare destinatario né importo | solo `to` e importo | `[CODE]` |
| Gloam Starknet | relay Gloam | 0,25 USDC nella prova | idem, più l'account | idem | sì | `[TEAM]` |
| RAILGUN | broadcaster su Waku | nota privata nella stessa transazione | solo la propria fee | rifiutare (si usa un altro broadcaster) | sì, nel `boundParamsHash` | `[CODE]` + `[TEAM]` |
| Tornado | relayer o utente | `fee` pagata dal contratto | destinatario, IP | rifiutare | `relayer`, `fee`, `refund`, `recipient` | `[CODE]` |
| Privacy Pools v1 | relayer 0xbow o chiunque | `relayFeeBPS` | destinatario, IP | rifiutare | `context` | `[CODE]` |
| Aztec | account o FPC | pagamento privato al FPC | richiesta di quotazione | rifiutare; trattenere l'eccedenza | il kernel | `[TEAM]` |
| Umbra | sponsor o indirizzo stealth | `sponsorFee` firmata | indirizzo stealth, destinazione | rifiutare | firma ECDSA | `[CODE]` |
| Hinkal | relayer in whitelist | fee | note spese | collegare depositi e prelievi | sì | `[TERZI]` |

**Traduzione su Bitcoin:**

1. **Relayer pagato in unità interne** (modello RAILGUN/Tornado): fattibile, garanzia CLI.
   - Il relayer finanzia commit e reveal con i propri UTXO.
   - La prova vincola la nota-fee del relayer e l'hash dell'intero payload.
   - Chiunque può copiare il payload in un'altra transazione: vince la prima in ordine. L'utente non perde nulla; il relayer copiato paga BTC per niente (griefing).
   - Gli input BTC sono del relayer, non dell'utente. `[INF]`
2. **Fee in BTC prelevata da una riserva comune**: LAC.
3. **Pagare da sé**: l'utente si identifica, a meno di usare un UTXO senza legami con lui.
4. **CPFP o anchor**: è policy (ruolo A). Non risolve il problema, perché la transazione genitore ha comunque bisogno di input.
5. **Batch**: più payload nella stessa reveal; il vincolo resta CLI.

Lezione da Gloam: senza un output di fee nel circuito fin dall'inizio, il relayer resta un servizio sovvenzionato e centralizzato. `[CODE]`

---

## 5. Consegna delle note

### 5.1 Come il destinatario trova e apre i pagamenti

| Sistema | Dove sta la nota cifrata | Come si trova | Costo per il destinatario | Cosa rivela | Evidenza |
|---|---|---|---|---|---|
| Gloam EVM | `PaymentMemo`, non vincolato alla prova | `eth_getLogs` di tutta la bacheca, tentativo di apertura su ogni memo (nessun view tag), poi controllo on-chain | ≈50 µs per memo post-quantum su un core M4 (ECDH 32 µs + ML-KEM 15 µs + AES 2 µs); 1.167 B di intestazione per memo | l'RPC vede IP e la lettura di stato di un commitment preciso | `[CODE]` `incoming.ts`; `[REPL]` |
| Gloam "wallet notes" | segreti derivati da una radice (firma RFC 6979 o PRF di una passkey) | ricostruzione dalla catena con gap limit; **importo del resto nascosto nell'IV del biglietto** | come sopra | come sopra | `[CODE]` `walletNotes.ts`, `walletScan.ts` |
| RAILGUN | `commitmentCiphertext` in `Transact`, vincolato alla prova | tentativo su ogni commitment | O(numero di commitment) | dipende dal nodo usato | `[CODE]` + `[TERZI]` |
| Tornado | nessuna | stringa conservata dall'utente | — | — | `[CODE]` |
| Privacy Pools v1 | nessuna | rigenerazione dal mnemonico | O(depositi) | il sito scarica tutto il pool | `[CODE]` + `[TERZI]` |
| Aztec | log con tag | query per tag | O(contatti × finestra) | il nodo vede tag e IP | `[TEAM]` |
| Umbra | `Announcement` | ECDH su ogni annuncio, via indexer | O(annunci) | indexer e RPC di ScopeLift | `[CODE]` + `[TERZI]` |
| STRK20 / Gloam Starknet | nel pool, per canale | servizio di discovery con la chiave di visione | delegato | il servizio vede la chiave; l'auditor vede tutto | `[TEAM]` + `[TERZI]` |

### 5.2 Conseguenze per Bitcoin

- **G1** è soddisfacibile se il testo cifrato sta nei blocchi.
- **Byte** `[INF]` dai formati: l'intestazione post-quantum di Gloam è di 1.167 B (2+65+1088+12), cioè almeno ~292 vB nel witness per pagamento. Una variante X25519 con view tag ne richiede ~45 più il testo cifrato: ~26 volte meno. La scelta post-quantum è quindi una decisione per D e F, non un dettaglio.
- **Scansione** `[REPL]` + `[INF]`: 1 milione di record costa ~50 s di CPU su un core M4 e ~1,2 GB di intestazioni da scaricare. Le misure usano OpenSSL nativo, non il percorso browser di Gloam.
- **Server di scansione**: senza, il destinatario deve scaricare tutto da un nodo proprio. Con un indexer pubblico si ricade nel modello Aztec/Umbra, dove il servizio vede IP e interessi.
- **Il passo "secure" di Gloam** costa una seconda prova pubblicata e richiede Bob online. Con la chiave del destinatario nella nota, come in RAILGUN o Zcash, il passo scompare.

---

## 6. Esperienza utente comparata

| Sistema | Passaggi per pagare | Attese | Chi deve essere online | Se il frontend sparisce | Uscita da solo |
|---|---|---|---|---|---|
| Gloam EVM | deposito + invio, più il secure di Bob | blocchi | chi paga, relay o wallet, **Bob** | SDK open source, servono segreti o backup | sì `[CODE]` |
| Gloam Starknet | come EVM, con prover esterno (quota) | ~10 blocchi più minuti | relay, prover, discovery | dipende da terzi | dipende da StarkWare `[TERZI]` |
| Gloam Solana | come EVM | secondi | Helius | dipende da Helius | non verificato |
| RAILGUN | shield + transact | blocchi | chi paga + un broadcaster | wallet open source | sì `[TERZI]` |
| Tornado | deposito + prelievo | a scelta | relayer o utente | contratti immutabili | sì |
| Privacy Pools v1 | deposito + attesa ASP + prelievo | approvazione ASP | relayer o utente | ragequit | sì, ma solo verso l'indirizzo di deposito |
| Aztec / zk.money | portale + L2 | ~1 s di prova dichiarato | sequencer, enclave | congelamento + rimborso | condizionata all'enclave `[TERZI]` |
| Umbra | un invio | blocchi | nessuno per ricevere | contratti immutabili | sì |

---

## Opportunità

Per ciascuna: combinazione, primo ostacolo, esperimento, effetto sull'utente.

**1. Relayer Bitcoin pagato con una nota vincolata alla prova, in batch.**
- *Combinazione*: la nota-fee di RAILGUN più l'hash del payload; il relayer finanzia commit e reveal.
- *Primo ostacolo*: la garanzia è solo CLI, e chiunque può copiare il payload.
- *Esperimento* (regtest, porte 18503/18513): due payload nella stessa reveal, più una transazione concorrente che ne copia uno. Due client devono applicare il primo per (altezza, transazione, record) e accreditare la fee al relayer vincolato.
- *Utente*: non servono BTC.

**2. Ripristino dal solo seme, incluso il resto.**
- *Combinazione*: le wallet notes di Gloam, ma con radice dal seme anziché dalla firma.
- *Primo ostacolo*: l'IV di AES-GCM che trasporta un importo va analizzato (ruolo D).
- *Esperimento*: cancellare la cache di Bob e ripristinare dai blocchi regtest, elencando i byte mancanti.
- *Utente*: nessun file di backup.

**3. Note legate alla chiave del destinatario.**
- *Combinazione*: `npk` nel commitment, come RAILGUN o Zcash.
- *Primo ostacolo*: autorizzazione di spesa nel circuito, senza usare BN254 (ruolo D).
- *Esperimento*: confrontare byte e transazioni sullo scenario di riferimento; le note al portatore richiedono 2 pubblicazioni in più.
- *Utente*: Bob può ricevere offline.

**4. Biglietto compatto con view tag, post-quantum opzionale.**
- *Primo ostacolo*: il compromesso harvest-now-decrypt-later (ruoli F e D) contro ~1.120 B in più per pagamento.
- *Esperimento*: WU per record (con A) e tempi di scansione da `logs/repl_scan_bench.txt`.
- *Utente*: commissioni più basse, ripristino più rapido.

**5. Verificatore fissato nel manifest (analogo di `VaultOwnerGuard`), con migrazione esplicita.**
- *Primo ostacolo*: la scelta tra manifest concorrenti senza un'autorità.
- *Esperimento*: due manifest su regtest; un client che rifiuta il digest sbagliato; un record di migrazione.
- *Utente*: regole visibili e non modificabili in silenzio.

**Primo ostacolo comune: il costo delle prove.** Quelle trasparenti in produzione su Gloam pesano 59–152 KB `[CODE]`, cioè ~15–38 k vB per operazione `[INF]`. Groth16 è piccolo: i 452 B di calldata del trasferimento osservato lo confermano `[INF]` + `[CHAIN]`. Ma oggi gira su BN254, oggetto dell'avviso.

---

## Limiti e cose non verificate

- **Catena**: osservata solo Ethereum, tramite eventi. Niente `eth_call` (rate limit); Base è dietro Cloudflare.
- **Report non letti**: PDF di Kann, OpenZeppelin su STRK20, `Privacy V1.pdf`, eprint 2026/2831.
- **Codice non letto**: verificatori Solidity post-quantum e circuiti di Gloam, Privacy Pools v2, wallet e PPoI di RAILGUN, Aztec.
- **Aztec, Solana CT, Panther, Nocturne, Elusiv**: solo stampa e documentazione.
- **Cerimonia**: non rieseguita. Il flag delle wallet notes in produzione non è osservabile.
- **Benchmark**: OpenSSL nativo, non il browser.
- **Query in cinese**: non fatte per C.

## Divergenze attese con A (incrocio A↔C)

- **Disponibilità contro validità**: la stessa transazione regtest con prova alterata deve risultare accettata da `bitcoind`/ord e rifiutata dal validatore.
- **Costi**: A deve convertire 1.167 B e 150 KB in WU/vB reali con l'involucro ord, e dire se una prova da 150 KB entra in una reveal standard della v32.1.
- **Fee payer**: TRUC, P2A e CPFP sono policy; A deve verificare la propagazione reale.
---

## Errata dell'agente C (2026-12-16, seconda consegna) — prevalgono sul testo sopra

Trascritto dal coordinatore dal secondo messaggio di C.

1. **BN254 ed eprint 2026/2831** (letto da C, copia in `logs/web/eprint_2026_2831.*`, verificato anche dal coordinatore): Botrel, "Twisted Towers": BN254 ≈ 2^95.4 istruzioni scalari (sotto 80 bit con la normalizzazione 0,39 dell'autore, RAM aggregata 2^97.1 byte), BLS12-381 ≈ 2^120.4; "neither curve faces a practical break today" `[TERZI]`. **Correzione a U2**: Groth16 su BLS12-381 non è un'alternativa "ovvia" non-BN254: lo stesso lavoro stringe anche quel margine; va pesato da D.
2. **§3, riga "Fee al relayer vincolata nella prova", colonna Bitcoin** → "CLI se la fee al relayer è in unità interne (nota vincolata al messaggio autorizzato); LAC se pagata in BTC da una riserva. La fee BTC di rete: CONS/POL, la paga chi aggiunge input (`SIGHASH_SINGLE|ANYONECANPAY`) o il figlio CPFP via P2A (package 1p1c, policy). Misure di A `[REPL]`."
3. **§4 punto 1** → "**Relayer pagato in unità interne**: fattibile, compenso CLI. Il relayer finanzia il commit verso un leaf che contiene l'envelope e la chiave effimera dell'utente. L'utente firma il reveal, che copre l'intero envelope; il relayer aggiunge la fee BTC. La prova vincola la nota di fee del relayer e il messaggio applicativo: dominio, rete, versione, output, hash dei ciphertext. Non vincola il payload né i txid, perché sarebbe circolare (A). Chi copia l'envelope in un'altra transazione ottiene lo stesso esito per l'utente: è griefing a spese del relayer, non furto `[INF]`."
4. **§4 punto 4** → "**Fee aggiunta da terzi**: `SIGHASH_SINGLE|ANYONECANPAY` oppure P2A + CPFP 1p1c (policy; misurato da A `[REPL]`). Con il commit finanziato dal relayer, l'utente non usa propri UTXO." (Corregge l'affermazione precedente che CPFP/anchor non risolvono il problema.)
5. **Opportunità 1**: "più l'hash del payload" → "più il messaggio applicativo vincolato (senza payload né txid)"; nell'esperimento aggiungere le varianti `SIGHASH_SINGLE|ANYONECANPAY` e P2A di A.
6. **§0 punto 1**, aggiunta: "Un'analisi pubblica (eprint 2026/2831, Botrel) stima ≈2^95.4 operazioni per BN254 e ≈2^120.4 per BLS12-381, senza rottura pratica oggi `[TERZI]`."
