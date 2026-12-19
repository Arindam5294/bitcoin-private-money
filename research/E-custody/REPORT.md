# Agente E — Bitcoin e custodia · REPORT

Data di riferimento: 2026-12-16 (UTC). Ricerca web dalle 12:55 alle ~14:40 UTC. Etichette: `[TEAM]` dichiarazione del progetto o della sua documentazione · `[CODE]` lettura del codice (repo@commit, file) · `[CHAIN]` osservazione mainnet in sola lettura · `[REPL]` replica locale su regtest · `[INF]` mia inferenza · `[MEM-non verificato]` ricordo non verificato in questa sessione.

Repository letti (commit in `logs/clones.txt`): bitcoin v32.1 `f0de87f`, bips `c383715`, zk-coins/node `166d2b6` (+ branch `staging` `c0f429e`), zk-coins/app `d4647d1`, ZeroSync/ZKCoins `a91939f`, chainwayxyz/clementine `a35129b`, BitVM/BitVM `c620dbf`, arkade-os/arkd `1a52d06`, RGB-Tools/rgb-lib `ada5e56`, lightning/bolts `1914628`.

Limiti: eprint.iacr.org serve i PDF dietro una verifica Cloudflare, quindi il testo integrale di Shielded CSV (2025/068) non è stato letto (solo abstract). L'API di GitHub era in rate limit: le versioni vengono da `git ls-remote --tags` (`logs/git_tags_2026-12-16.txt`). Molte date di lancio vengono da stampa specializzata e sono marcate come tali.

---

## 0. In breve, per chi non conosce le prove a conoscenza zero

1. **Oggi non esiste un modo di tenere BTC nativi in un insieme privato da cui il titolare esca da solo.** Tutti i sistemi in produzione che custodiscono BTC per molti utenti richiedono la collaborazione di qualcuno al prelievo: una federazione (Liquid, Fedimint, sBTC, Rootstock), un operatore che anticipa i fondi (bridge BitVM2 come Clementine), oppure un server che resta onesto finché l'utente rinnova (Ark, Spark). Ark e Spark permettono un'uscita unilaterale, ma solo verso la **propria** quota già assegnata da transazioni pre-firmate, non da un fondo comune privato. §6.
2. **Il motivo è preciso**: lo script di Bitcoin non legge gli output della transazione che lo spende (niente covenant), non porta uno stato (radice delle note, nullifier) all'output successivo e non verifica una prova ZK. Le transazioni pre-firmate emulano un covenant solo per percorsi fissati prima; un fondo comune in cui chiunque possieda una nota ritira qualunque importo verso qualunque indirizzo non è enumerabile. §5–6.
3. **Nessuna modifica del consenso è attiva o in attivazione su mainnet** al 2026-12-16. Il client di attivazione CTV non è segnalato da nessuno dei 210 blocchi osservati. §1.
4. **I casi reali del 2026 mostrano il prezzo della fiducia**: Liquid ha pagato ~3.996 BTC contro token non coperti per un bug di verifica (settembre); Botanix ha chiuso e la federazione ha spazzato i fondi non ritirati (luglio); il bridge BitVM2 in produzione (Clementine) include un consiglio di sicurezza che può spendere ogni vault. §3, `URGENT.md`.
5. **Per il nostro progetto**: una nota privata su Bitcoin può essere scambiata con BTC senza custode tramite scambi atomici (serve una controparte con BTC; non è un ancoraggio). Un ancoraggio 1:1 richiede oggi una federazione o un bridge BitVM2 con operatori; con un covenant futuro (CCV, oppure OP_CAT) diventerebbe possibile un'uscita senza operatore. §6.

---

## 1. Stato delle modifiche al consenso al 2026-12-16

| Proposta | Stato BIP (`[CODE]` bips@c383715) | Implementazione / test | Segnalazione mainnet | Fonte |
|---|---|---|---|---|
| Bitcoin Core v32.1 | — | Unico deployment versionbits `DEPLOYMENT_TESTDUMMY` (`src/kernel/chainparams.cpp`); OP_CAT (0x7e) è OP_SUCCESS in tapscript (`src/script/script.cpp:365 IsOpSuccess`) e disabilitato nello script legacy (`src/script/interpreter.cpp:467`). La 32.0 è stata taggata ma "never fully announced or released" (`doc/release-notes.md`). | — | `[CODE]` |
| BIP 119 CTV | Draft | Attivo su Inquisition signet dal blocco 106704 (2022-09-06) | Client di terzi (Delving, 2026-02-09): bit 5, start 2026-03-30, timeout 2027-03-30, `min_activation_height` 1001952, soglia 1815/2016 `[TEAM]`. **0 su 210** blocchi (980204–980413) segnalano il bit 5 `[CHAIN]` mempool.space, `logs/mainnet_block_versions_2026-12-16.txt`. Core v32.1 ignora i bit 5–28 per la segnalazione (BIP 323, Draft) `[CODE]`. Risposte su Delving (2026-08-05, 2026-10-27) scettiche sulla prontezza `[TEAM]`. | https://delvingbitcoin.org/t/bip-119-ctv-activation-client/2242 |
| BIP 348 CSFS | Draft | Inquisition signet dal blocco 272592 (2025-10-06) | nessuna | https://delvingbitcoin.org/t/bitcoin-inquisition-29-4/2739 |
| BIP 347 OP_CAT | Complete (spec) | Inquisition signet dal blocco 193536 (2024-04-30) | nessuna | idem |
| BIP 349 INTERNALKEY | Draft | Inquisition signet dal 272592 | nessuna | idem |
| BIP 446 TEMPLATEHASH / BIP 448 | Draft (2026-02-06 / 2026-03-11) | TEMPLATEHASH attivo su Inquisition signet al blocco 314928 (~2026-07-26); canale LN-Symmetry giocattolo su signet (Optech #434) | nessuna | Delving 29.4; Optech 2026-12-04 |
| BIP 442 PAIRCOMMIT (LNHANCE = CTV+CSFS+INTERNALKEY+PAIRCOMMIT) | Draft | — | nessuna | bips |
| BIP 443 OP_CHECKCONTRACTVERIFY | Draft (2025-05-08) | non presente nell'elenco Inquisition 29.4 | nessuna | bips; Delving 29.4 |
| BIP 345 OP_VAULT | **Closed**, sostituito da 443 | — | — | bips |
| BIP 440/441 varops + tapleaf 0xc2 ("Great Script Restoration") | Draft (2026-03-25) | 5 documenti proposti come un unico soft fork; ripristina 15 opcode disabilitati, numeri a lunghezza arbitraria, CSFS, OP_TWEAKADD (Optech #434) | nessuna | bips; Optech 2026-12-04 |
| BIP 54 Consensus Cleanup | Complete | Inquisition signet dal 291168 (2026-02-12); PR Core #35793 solo regtest (da ricerca, PR non letto) | nessun meccanismo mainnet trovato | Delving 29.4 |
| BIP 110 Reduced Data | **Closed** | separazione della minoranza al blocco 961,632 il 2026-08-08; 51/2016 blocchi segnalanti nell'ultimo periodo | fallito | The Block 2026-08-08 |
| BIP 360 P2MR e post-quantum | Draft | 9 sviluppatori: proposte PQ entro fine gennaio 2027; progetto Poinsot con foglie SHRINCS/P-521 (Optech #434, #435) | nessuna | Optech |
| Verifica ZK nativa | **nessun BIP** | solo pagina di progetto Lightec "OP_ZKP" (sistema "Tea/Horse"); nessun thread bitcoindev trovato | — | https://lightec.gitbook.io/lightecxyz/op_zkp-opcode-upgrade-proposal |

Conclusione `[INF]`: nessun covenant e nessun verificatore ZK sarà disponibile su mainnet prima del 2027; il primo blocco possibile per il client CTV è 1001952 e oggi non c'è segnalazione. Il progetto deve partire dalle regole di v32.1.

---

## 2. Tabella di classificazione

Legenda: **bene** = cosa si trasferisce; **dati est.** = dati necessari fuori dai blocchi; **uscita** = come il titolare torna a BTC L1. Dettagli e fonti in `projects.csv` e §3.

| Sistema (stato 2026-12) | Bene | Dati esterni / fuori banda | Destinatario online | Firme richieste | Soggetti fidati | Uscita verso L1 | Privacy reale: chain / controparte / operatore |
|---|---|---|---|---|---|---|---|
| zkCoins (PRD dichiarato su mainnet; "research-stage, must not carry real value") | nuovo asset, non BTC | `CoinProof` cifrato via Nostr/blob; nullifier 64 B on-chain | "eventually reachable" (nodo store-and-forward) | spender (wallet) | prover/nodo ospitato vede tutto; publisher vede la linkage | nessuna: serve un bridge esterno | alta / il mittente vede ciò che invia / il nodo ospitato vede in chiaro |
| Shielded CSV (paper 2025/068) | moneta CSV | prova della moneta inviata al destinatario | sì per ricevere la prova | spender | nessuno per la validità; bridge per BTC | "adequate bridging mechanism" | alta |
| RGB v0.12 (rc) e linea rgb-lib 0.11 | asset su seal UTXO | consignment (storia dalla genesi) via proxy | no se c'è un proxy | titolare dell'UTXO seal | proxy (disponibilità), emittente | il seal è un UTXO BTC normale (polvere); l'asset non si riscatta in BTC | buona con tapret / il ricevente vede la storia / il proxy vede metadati |
| Taproot Assets v0.8.x | asset su P2TR | proof file; universe / mailbox | no (mailbox) | titolare | universe/mailbox, emittente | come RGB | buona / il ricevente vede la provenienza / universe |
| Silent Payments (BIP 352 v1.1.3) | BTC | nessuno (indirizzo statico dato una volta) | no | mittente | nessuno; server di indice per client leggeri | è BTC | elimina il riuso; input e importi visibili |
| CoinJoin Wasabi 2.x (v2.8.5) | BTC | — | il partecipante durante i round | ogni partecipante | coordinatore (kruw.io = 99% degli input) | è BTC | anonimato fra output di pari valore |
| JoinMarket (Org archiviato 2026-11-04; joinmarket-ng 0.44.1) | BTC | — | maker online | ogni partecipante | maker | è BTC | set piccoli |
| PayJoin BIP 78 / BIP 77 | BTC | v2: directory OHTTP | v1 sì; v2 no | entrambe le parti | directory (disponibilità) | è BTC | rompe l'euristica degli input comuni |
| Lightning | BTC in canale | onion, invoice/offer | sì (o LSP) | entrambe le parti del canale | nessuno per la sicurezza; watchtower | chiusura unilaterale + `to_self_delay` | aperture/chiusure visibili; route blinding protegge il destinatario |
| Ark – Arkade (arkd v0.9.29) | BTC (VTXO) | tx dell'albero pre-firmate | rinnovo prima della scadenza (default 7 giorni) | utente + server | server: può spazzare i VTXO scaduti; collusione mittente+server sui pagamenti non ancora in batch | unilaterale: catena pre-firmata + CSV 24 h | chain vede il batch output; server vede tutto |
| Ark – Bark/Second (server 0.9.1) | BTC (VTXO) | idem; hArk | rinnovo entro soglia 216 blocchi | utente + server | idem; il server può bloccare indirizzi (0.2.4) | idem | idem |
| Spark | BTC (foglie statechain) | pacchetto di recupero dagli operatori | no, ma timelock decrescenti | utente + soglia operatori (FROST) | operatori: cancellazione delle chiavi | unilaterale pre-firmata; cara sulle foglie piccole | operatori vedono tutto |
| BitVM2 – Clementine/Citrea (mainnet 2026-01-27) | cBTC su rollup | grafo pre-firmato per deposito; prove SP1→Groth16 BN254 | – | N-of-N firmatari al deposito; utente al prelievo | 1 firmatario onesto, 1 operatore vivo, 1 sfidante; **security council** che può spendere i vault | solo tramite operatore che anticipa | deposito a taglio fisso e payout visibili |
| BitVM varianti (BitVMX/Union, Glock/Alpen, BitVM3, Bitlayer) | wrapped BTC | idem / garbled circuits | – | idem | idem | operatore | non in produzione salvo Bitlayer (stampa) |
| Liquid | L-BTC (CT) | — | no | 11-di-15 funzionarie; peg-out solo membri PAK | federazione; Blockstream (chiavi d'emergenza dopo 4.032 blocchi) | solo tramite membro; sospeso dopo il 2026-09-06, poi "enhanced controls" in attesa di audit (ultimo stato visto) | importi e asset nascosti; grafo visibile |
| Fedimint (v0.13.1) | ecash (BTC in custodia) | note bearer | no | t-di-n guardiani | guardiani | solo con la soglia | ottima verso la federazione (firme cieche) |
| sBTC (Stacks, v1.5.0) | sBTC | — | – | ~70% firmatari | firmatari | firmatari, ~6 blocchi | nessuna |
| Rootstock PowPeg / Union (BitVMX, testnet) | RBTC | — | – | 5-di-9 HSM (stampa) | federazione | federazione | nessuna |
| Botanix | BTC su EVM | — | – | federazione | federazione | chiuso; fondi spazzati dopo 2026-07-09 | nessuna |

### Utilità per l'utente finale

| Sistema | Quanto deve restare online | Telefono perso | Esce da solo? | Tempo e sat per uscire |
|---|---|---|---|---|
| zkCoins | nodo raggiungibile "eventually" | seed + nodo bootstrap + almeno un detentore vivo di ogni bundle; altrimenti moneta persa `[TEAM]` | non c'è BTC da cui uscire | n/a |
| RGB / Taproot Assets | no se c'è proxy/mailbox | backup dello stash/proof (tapd v0.8: raw/compact/optimistic) + seed LND `[TEAM]` | l'asset non diventa BTC | una tx Bitcoin per trasferimento |
| Silent Payments | no | seed + riscansione dalla data di nascita | sì, è BTC | tx normale; costo di scansione per il ricevente |
| CoinJoin / PayJoin | durante i round / v2 no | seed | sì | commissioni di mining |
| Lightning | sì per ricevere (salvo LSP); watchtower | backup statico → chiusura forzata | sì | chiusura + `to_self_delay` `[MEM-non verificato]` |
| Ark (Arkade) | almeno una volta per scadenza (7 giorni default) o delega a un executor `[CODE]`/`[TEAM]` | Bark ≥ 0.5.0 ripristina da mnemonic `[TEAM]` | sì finché il VTXO non è scaduto | log(n) tx dell'albero + CPFP + CSV 24 h; la sola foglia d'uscita misura 126 vB `[REPL]` |
| Spark | no, ma conviene consolidare la polvere | pacchetto di recupero da aggiornare mentre gli operatori sono online `[TEAM]` | sì, a caro prezzo | caso reale: 22 foglie, 78.573 sat per uscire da tutte a 1 sat/vB; ~24 blocchi in sequenza `[TEAM]` |
| Clementine | no | n/a (cBTC sul rollup) | **no**, serve un operatore | payout rapido se un operatore collabora |
| Liquid / Fedimint / sBTC | no | Liquid: seed; Fedimint: backup presso i guardiani | **no** | dipende dalla federazione; peg-out Liquid sospesi da settembre 2026, poi ripresi solo sotto controlli rafforzati (ultimo stato visto) |

---

## 3. Schede per sistema

### 3.1 zkCoins e Shielded CSV

- Shielded CSV (Nick, Eagen, Linus; eprint 2025/068, ricevuto 2025-01-16): 64 byte per transazione on-chain (nullifier); prova della moneta di dimensione indipendente dalla storia; l'uso con BTC è condizionato a "an adequate bridging mechanism" `[TEAM]` (abstract letto; PDF non accessibile).
- zkCoins implementa Shielded CSV con Plonky2 + Poseidon-Goldilocks (ricorsione ciclica), SMT + MMR `[CODE]` zk-coins/node@166d2b6 `README.md`. Plonky2 è basato su hash/FRI e non dipende da BN254 `[INF]`.
- Trasporto `[CODE]` `node/src/publisher.rs`: commit P2TR con foglia `<pk_publisher> OP_CHECKSIG OP_FALSE OP_IF <chunks> OP_ENDIF`; nessun tag `ord`; il txid del reveal viene "minato" finché inizia con `4242` (`INSCRIPTION_MARKER_PREFIX`). Le fee le paga la chiave del publisher, non l'utente. Stesso schema nel branch `staging`@c0f429e (2026-08-21).
- Rete: il README dichiara PRD su mainnet (`api.zkcoins.app`) e DEV su Mutinynet `[TEAM]`; la pagina rischi dice "research-stage and must not carry real value" `[TEAM]`. Una GET a `/api/info` il 2026-12-16 ha restituito corpo vuoto (`logs/zkcoins_api_info_2026-12-16.txt`).
- Disponibilità: `CoinProof` su relay Nostr (NIP-44/59) e blob store; "Losing your coin data means losing the coins"; requisito 12 "Nodes never delete" `[TEAM]`. Il codice di consegna Nostr non è nel branch di produzione `main`@4a73832 (2026-06-09) ma compare in `staging` (`node/src/kernel/jobs/delivery_credential.rs`, `node/src/bin/gen_bootstrap_manifest.rs`) `[CODE]`: la documentazione descrive un sistema più avanti del codice in produzione.
- Fiducia nel nodo: il prover gira nel nodo e vede mittente, destinatario, importo `[CODE]` README `node/src/account_node.rs`; la deviazione D-17 ammette che un prover scelto dal titolare può dirottare o distruggere output `[TEAM]`.
- Finalità: 6 conferme; "a reorg of ≥6 blocks MAY break zkCoins and has no recovery path" `[TEAM]`.
- BTC: "A coin in the system is not itself on-chain BTC"; federazione al lancio, bridge BitVM 1-di-n come obiettivo `[TEAM]`.
- Rispetto al mandato `[INF]`: G1 fallisce (nota e prova fuori dai blocchi). È il precedente più vicino all'opzione 5.

### 3.2 RGB

- v0.12 annunciata come "consensus production release" il 2025-07-10 (Delving, dr-orlovsky): zk-AluVM, seal tapret/opret unificati, consignment in streaming; rimossi Pedersen e Bulletproofs `[TEAM]`. In RGB-WG/rgb il tag più recente è `v0.12.0-rc.3`; nessun tag stabile 0.12 `[CODE]` (`logs/git_tags_2026-12-16.txt`).
- La libreria wallet RGB-Tools/rgb-lib@ada5e56 (2026-12-15) dipende da `rgb-ops`/`rgb-consensus` **0.11.2-rc.3** (crates.io) e cita l'organizzazione "rgb-protocol" `[CODE]` `Cargo.toml`, `Cargo.lock`. Due linee non compatibili sono in uso `[INF]`.
- Consegna: consignment tramite "RGB proxy" `[CODE]` README rgb-lib.
- Privacy: senza Pedersen gli importi sono in chiaro per chi riceve la storia; on-chain resta un commitment (tapret invisibile, opret visibile) `[TEAM]`.
- BTC: il seal è un UTXO normale; l'asset non dà diritto a BTC.

### 3.3 Taproot Assets

- v0.8 (2026-06-23) + SDK; tag fino a `v0.8.9`. Backup raw / compact / optimistic (le prove si riscaricano da un universe); serve comunque il wallet LND `[TEAM]` https://lightning.engineering/posts/2026-06-23-tapd-0.8-launch/.
- v0.7 (2025-12-16): `AddressV2` statici riusabili, mailbox autenticata con ECIES per i frammenti di prova, supply commitment on-chain dell'emittente `[TEAM]`.
- Privacy: nessuna dichiarazione di importi nascosti; le prove portano la provenienza `[INF]`.

### 3.4 Silent Payments (BIP 352)

- Spec v1.1.3 (2026-10-28); dal v1.1.0 (2026-03-02) limite `K_max` = 2323 per gruppo per evitare scansione quadratica `[CODE]` bips `bip-0352.mediawiki`.
- Nasconde il legame fra indirizzo statico e output ricevuti. Non nasconde input, importi, resto; il mittente conosce l'output che ha creato `[INF]`.
- Scansione: una moltiplicazione EC per transazione idonea; per client leggeri 33 byte per transazione idonea, 7–12 kB per blocco con dati 2023–2024 `[TEAM]` BIP 352 Appendice A.
- Supporto: Bitcoin Core v32.1 contiene il modulo `silentpayments` di libsecp256k1 ma nessun codice wallet lo usa `[CODE]`. Sparrow 2.5.x riceve via server Frigate (stampa); Sparrow 2.5.7 aggiunge controlli PSBT per output SP (Optech #435) `[TEAM]`.

### 3.5 CoinJoin

- PoPETs 2026 (Svenda et al.): coordinatori centralizzati hanno mescolato >391.000 BTC dal 2018; dopo giugno 2024 kruw.io gestisce il 99% degli input Wasabi 2.x; >46.000 BTC in 18 mesi; 70+ utenti simultanei in media `[TEAM]` abstract.
- Wasabi: tag `v2.8.5`. JoinMarket-Org/joinmarket-clientserver archiviato il 2026-11-04 (pagina GitHub osservata il 2026-12-16); prosegue `joinmarket-ng` (tag 0.44.1).
- Privacy reale `[INF]`: anonimato fra output di pari valore del round; il coordinatore conosce l'insieme di input e output, ma WabiSabi usa credenziali anonime per separarli `[MEM-non verificato]`.

### 3.6 PayJoin

- BIP 78 Deployed; BIP 77 Draft v0.2.0 con "directory" store-and-forward raggiunta via OHTTP `[CODE]` bips.
- BTCPay Server 2.5.0 ha **rimosso** BIP 78 (rischio di doppio pagamento nel fallback); BIP #2383 lo toglie dall'elenco delle implementazioni (Optech #435, 2026-12-11) `[TEAM]`.
- Wallet BIP 77 (Bull Bitcoin, Cake Wallet) solo da fonti secondarie.

### 3.7 Lightning

- Route blinding in BOLT 4 (`blinded_path`, introduction node, `encrypted_recipient_data`) `[CODE]` lightning/bolts@1914628 `04-onion-routing.md`.
- LND #11713: le release ricevono offerte BOLT 12 con percorsi ciechi di default; non possono ancora pagarle (Optech #435). Eclair 0.14.7 corregge un bug con percorsi ciechi a commissione negativa (Optech #434) `[TEAM]`.
- Privacy reale `[INF]`: il primo hop e l'LSP vedono molto; canali e capacità sono on-chain; chi controlla più nodi del percorso correla tempi e importi.

### 3.8 Ark

- **Arkade** (arkd@1a52d06, tag v0.9.29). Default `[CODE]` `internal/config/config.go`: `VtxoTreeExpiry` 604672 s (7 giorni), `UnilateralExitDelay` 86400 s, `CheckpointExitDelay` 86400 s, `BoardingExitDelay` 7776000 s (90 giorni), massimo 128 partecipanti per round. Script del VTXO `[CODE]` `pkg/ark-lib/script/vtxo_script.go::NewDefaultVtxoScript`: foglia 1 `CSVMultisig(owner, exitDelay)`, foglia 2 `Multisig(owner, signer)`.
- Scadenza: "The operator can sweep a virtual output that you have not renewed before its batch expires"; dopo la scadenza il valore si recupera solo con un nuovo batch `[TEAM]` docs Arkade. Il rinnovo si può delegare a un "executor" senza custodia `[TEAM]`.
- **Bark/Second**: mainnet a giugno 2026 (Optech 2026-06-19; stampa 2026-06-09). Server 0.9.1 (2026-12-09): soglia di refresh 216 blocchi su mainnet, refresh gratuiti negli ultimi 2 giorni; 0.9.0: le board scadono dopo 432 blocchi e il client rifiuta server con vita del VTXO ≤ 2× soglia; 0.2.4: "Operators can block bitcoin moving to or from listed addresses"; hArk (gennaio 2026) evita che tutti firmino l'albero insieme ma il ricevente deve tornare online per reclamare `[TEAM]` changelog.
- Fiducia: chi riceve un pagamento fuori round si fida che mittente e server non colludano per una doppia spesa finché non entra in un batch (Optech topic Ark) `[TEAM]`.
- Privacy `[INF]`: on-chain si vede il batch output; il server vede proprietari e importi.

### 3.9 Spark

- Statechain con chiave dell'operatore a soglia (FROST); sicurezza se "at least one (or a configurable threshold)" degli operatori cancella la chiave dopo il trasferimento `[TEAM]` docs.spark.money/learn/trust-model; gli operatori fanno da watchtower `[TEAM]` /learn/limitations.
- Uscita reale (Blink, 2026-07-08) `[TEAM]`: 100.000 sat in 22 foglie, 253 pacchetti; uscire da tutte = 78.573 sat a 1 sat/vB; uscita economica da 4 foglie: 8.388 sat CPFP + 444 sat sweep, 89.668 sat arrivati; timelock 2.000 blocchi per foglie fresche, 1.400 dopo rinnovi; ~24 blocchi in sequenza (~7 con fan-out); tx v3 (TRUC) a fee zero con ancore.

### 3.10 BitVM2 e bridge

- **BitVM2 (USENIX Security '26, Robin Linus Woll et al.)** `[TEAM]` PDF letto: il 2025-06-03 il percorso infelice (Claim → Challenge → Assert → Disprove) eseguito su mainnet in 42 blocchi (7 h 36 min), 14,9 M sat di commissioni (Assert 3,89 M, Disprove 10,99 M). Percorso felice (PegOut, Claim, PayoutOptimistic) < 16,75 kvB (~50k sat). Assert e Disprove superano 400 kWU e vanno consegnati direttamente ai miner. Con n Assert paralleli il comitato deve pre-firmare O(2^n) Payout. Depositi a importo fisso. "Future additions to Bitcoin's consensus could allow for a design in which the identity of the spender of the PegOut transaction does not need to be determined at the time of setup, removing the need for operators altogether."
- **BitVM repo** `[CODE]` c620dbf: "DO NOT USE IN PRODUCTION"; verificatore Groth16 su BN254, script "around 1 GB" in chunk; 1 + 14 + 363 valori impegnati con Winternitz (`bitvm/src/chunk/api.rs`).
- **Clementine (Citrea)**, mainnet 2026-01-27 `[TEAM]` https://www.blog.citrea.xyz/citrea-mainnet-is-live. `[CODE]` a35129b:
  - vault = `tr([CheckSig(N-of-N), Multisig(security_council)])` (`core/src/builder/transaction/mod.rs::create_move_to_vault_txhandler`, estratto in `logs/clementine_vault_script.txt`); il council può spendere ogni vault; `EmergencyStop` sposta il deposito al council (`THREAT_MODEL.md`).
  - "Deposited BTC cannot be stolen while at least one verifier is honest"; prelievi pagati finché aggregatore, titolare della chiave di verifica dei prelievi e almeno un operatore sono onesti; fidati anche owner e proxy admin del contratto `Bridge` e il council (`THREAT_MODEL.md`).
  - Parametri mainnet non nel repo ("Mainnet and testnet4 paramsets have much higher timelocks (at least 144 blocks)"); i commenti indicano timeout della sfida 1 settimana, NACK 3 settimane, assert 4, disprove 5, sfida watchtower 2, reimburse 2 giorni (`core/src/config/protocol.rs`). Docs Citrea: finestra ~1,5 giorni nel caso felice, rimborso del deposito dopo 200 blocchi, bond operatore ~2 BTC, deposito d'esempio 10 BTC `[TEAM]`. I set di test usano `bridge_amount` = 10 BTC `[CODE]`.
  - Su mainnet i verificatori "only log the signed `Challenge`… A person funds and sends it" (`THREAT_MODEL.md`): la sfida non è automatica.
  - Prove "Groth16 … because they are checked on Bitcoin" (`docs/sp1.md`), dipendenza `ark-bn254`.
  - Clementine v2 (garbled circuits + TOOP): "still in the research phase" al 2025-06-04 `[TEAM]`.
- Altri (stampa): Bitlayer BitVM bridge live da luglio 2025; BOB non in mainnet al 2026-11; Alpen Testnet III su signet dal 2026-07-28, Glock/Mosaic in audit; Rootstock Union (BitVMX) su testnet con mainnet nel 2027, PowPeg 5-di-9 in produzione; BitVM3 in ricerca (eprint 2026/933).

### 3.11 Federazioni

- **Liquid**: 11-di-15 funzionarie in HSM; timelock 4.032 blocchi (28 giorni) per UTXO di peg-in, 2.016 per il resto dei peg-out, rinnovo automatico entro 1.008; "emergency backup keys are held by Blockstream" `[TEAM]` help center aggiornato 2026-08-06. Peg-out solo per membri con indirizzi in lista PAK `[TEAM]`. Incidente 2026-09-06 in `URGENT.md` U1. Post successivi del canale ufficiale (senza data visibile nella pagina): swap BTC↔L-BTC 1:1 riattivati tramite AQUA, Bull Bitcoin e SideSwap; riserve "fully restored"; peg-out normali della federazione "under enhanced controls" in attesa di un audit indipendente `[TEAM]`. Confidential Transactions nascondono importo e tipo di asset; precisione di accecamento 52 bit `[TEAM]` elementsproject.org.
- **Fedimint**: firme cieche a soglia su BLS12-381; l'importo è fissato dalla chiave per taglio; i nonce spesi sono marcati `[TEAM]` docs.fedimint.org/crypto/tbs.html. Tag v0.13.1.
- **sBTC**: soglia 70% mantenuta nella rotazione con Ankr, The Tie, HashKey (blog Stacks 2026-09-04, via ricerca); prelievi in ~6 blocchi; tag v1.5.0.
- **Botanix**: chiusura annunciata il 2026-06-10; prelievi entro il 2026-07-09, poi la federazione spazza i fondi `[TEAM]` via The Block.

---

## 4. Percorso di un satoshi

### 4.1 Ark (Arkade, senza covenant)

Script e timelock da `[CODE]` arkd@1a52d06; struttura dell'albero `[TEAM]` docs Arkade; dettagli dei connettori di forfeit `[MEM-non verificato]`.

```mermaid
sequenceDiagram
    participant A as Alice
    participant S as Server Ark
    participant B as Bob
    participant L1 as Bitcoin L1
    A->>L1: tx di boarding → P2TR {A+S} | {A dopo CSV 90 giorni}
    A->>S: richiede ingresso nel batch
    S->>A: albero di tx virtuali (radice = batch output)
    Note over A,S: batch output = MuSig2(cofirmatari, S) | {S dopo 7 giorni (sweep)}
    A->>S: firme MuSig2 sull'albero + firma sull'input di boarding
    S->>L1: commitment tx con il batch output (unico output visibile)
    Note over A: VTXO_A = {A dopo CSV 24h} | {A+S}
    A->>S: pagamento fuori round: VTXO_A → VTXO_B (firme A e S, checkpoint 24h)
    S->>B: VTXO_B (Bob si fida che A e S non colludano finché non entra in un batch)
    B->>S: rinnovo prima della scadenza: forfeit del vecchio VTXO, nuovo VTXO nel batch successivo
    alt il server sparisce
        B->>L1: catena pre-firmata dalla radice alla foglia (log n tx + CPFP con ancore)
        B->>L1: dopo CSV 24h spende la foglia {B dopo CSV} con la sola chiave B
    else Bob non rinnova entro 7 giorni
        S->>L1: sweep del batch output (foglia S dopo 7 giorni)
    end
```

`[REPL]` E4: spesa della foglia `and_v(v:pk(owner),older(144))` = 126 vB (1 input, 1 output P2WPKH); prima della maturazione `non-BIP68-final`. Il costo totale di uscita aggiunge le tx dell'albero e il CPFP (non misurati).

### 4.2 Bridge BitVM2 (Clementine, mainnet)

`[CODE]` clementine@a35129b (`builder/address.rs`, `builder/transaction/mod.rs`, `THREAT_MODEL.md`, `docs/design.md`); `[TEAM]` docs Citrea; sequenza dal paper BitVM2.

```mermaid
sequenceDiagram
    participant U as Utente
    participant V as Firmatari/verificatori (N-of-N MuSig2)
    participant O as Operatore
    participant W as Watchtower/sfidante
    participant SC as Security council
    participant L1 as Bitcoin L1
    participant C as Citrea
    U->>L1: deposito 10 BTC → tr({N-of-N + commit indirizzo EVM}, {U dopo CSV 200})
    V->>V: pre-firmano il grafo per ogni operatore (round, kickoff, challenge, assert, disprove, reimburse, emergency stop)
    V->>L1: MoveToVault → vault tr({N-of-N}, {multisig security council})
    L1-->>C: il light client vede il deposito; conio di 10 cBTC
    U->>C: burn 10 cBTC + indirizzo BTC (firma SINGLE|ANYONECANPAY)
    O->>L1: Payout all'utente con liquidità propria
    O->>L1: KickOff nel proprio round (impegni Winternitz)
    alt nessuna sfida entro la finestra
        O->>L1: Reimburse dal vault (pre-firmato N-of-N)
    else sfida
        W->>L1: Challenge (paga operator_challenge_amount) + WatchtowerChallenge (catena con più lavoro)
        O->>L1: Assert (prova Groth16 BN254 in chunk, impegni Winternitz)
        W->>L1: Disprove se un chunk è falso → collaterale bruciato, nessun rimborso
    end
    SC-->>L1: in ogni momento: spesa diretta del vault o EmergencyStop
```

`[INF]`: l'utente non preleva dal vault da solo; il prelievo esiste solo se un operatore paga. Il vault ha una seconda via (council) che non dipende da prove.

### 4.3 Liquid e Fedimint

```mermaid
sequenceDiagram
    participant U as Utente
    participant F as Federazione Liquid (11-di-15 HSM)
    participant M as Membro PAK (es. SideSwap)
    participant BS as Blockstream (chiavi d'emergenza)
    participant L1 as Bitcoin L1
    participant LQ as Liquid
    U->>L1: BTC all'indirizzo di peg-in (multisig federazione + ramo d'emergenza dopo 4032 blocchi)
    U->>LQ: claim di L-BTC con prova del peg-in (poi importi nascosti da CT)
    F->>L1: rinnovo periodico dei timelock (entro 1008 blocchi)
    U->>M: consegna L-BTC al membro
    M->>LQ: burn di L-BTC verso indirizzo in lista PAK
    F->>L1: 11 firme → BTC all'indirizzo PAK del membro
    M->>U: BTC (fuori protocollo)
    alt federazione ferma > 4032 blocchi
        BS->>L1: spesa con le chiavi d'emergenza
    end
```

```mermaid
sequenceDiagram
    participant U as Utente
    participant G as Guardiani Fedimint (t-di-n)
    participant R as Ricevente
    participant L1 as Bitcoin L1
    U->>L1: BTC all'indirizzo multisig della federazione
    G->>G: consenso sul deposito
    U->>G: messaggi accecati per taglio
    G->>U: firme cieche a soglia (BLS12-381) = note ecash
    U->>R: stringa di note (fuori banda)
    R->>G: reissue (i nonce spesi vengono marcati)
    R->>G: peg-out: note + indirizzo BTC
    G->>L1: t firme → BTC a R
```

`[REPL]` E3: spesa della foglia `multi_a(11, 15 chiavi)` = 408 vB (17 elementi di witness, script 512 byte); ramo d'emergenza `multi_a(2,3)` con `older(4032)` = 160 vB; prima dei 4032 blocchi `non-BIP68-final`. Una spesa key-path FROST/MuSig2 costerebbe ~57,5 vB per input `[INF]` e sarebbe indistinguibile da un P2TR singolo.

### 4.4 RGB / Taproot Assets (asset ancorati a UTXO)

```mermaid
sequenceDiagram
    participant I as Emittente
    participant A as Alice
    participant B as Bob
    participant P as Proxy / universe / mailbox
    participant L1 as Bitcoin L1
    I->>L1: UTXO seal S0 (polvere BTC); la genesi fuori catena assegna N unità a S0
    I->>A: consignment/proof (storia dalla genesi)
    B->>A: invoice con seal accecato o indirizzo (TAP AddressV2 statico)
    A->>L1: tx che spende il seal di A e impegna la transizione (tapret/opret o albero Taproot Assets)
    A->>P: consignment / frammento di prova cifrato
    P->>B: consegna asincrona
    B->>B: valida la storia contro i blocchi e accetta
    Note over B,L1: il "riscatto" in BTC non esiste: si spende la polvere del seal; spendere il seal senza transizione brucia l'asset
```

---

## 5. Verifica ottimistica

| Grandezza | BitVM2 (paper) | Clementine (mainnet) | Ark | Spark | Liquid (confronto) |
|---|---|---|---|---|---|
| Finestra di contestazione | Δ_B fra Claim e PayoutOptimistic (parametro) | ~1,5 giorni nel caso felice `[TEAM]`; commenti del codice: 1 settimana per il timeout della sfida, fino a 5 settimane per il disprove `[CODE]` | nessuna prova: CSV 24 h sulla foglia, vita 7 giorni | timelock decrescenti, ~2.000 blocchi alla nascita della foglia `[TEAM]` | nessuna |
| Capitale dell'operatore | anticipa ogni prelievo; deposito d | bond ~2 BTC riusato per round + liquidità per i payout (10 BTC per prelievo nei test) | liquidità di ogni batch bloccata fino a 7 giorni | n/a | riserva in custodia |
| Pre-firme | comitato n-of-n pre-firma Assert, Payout, PayoutOptimistic, Challenge per operatore; O(2^n) con n Assert paralleli | N-of-N MuSig2 per ogni deposito e operatore | tutti i cofirmatari del round firmano l'albero (hArk lo attenua) | operatori firmano le exit tx di ogni foglia | nessuna |
| Se un firmatario sparisce | prima del setup il deposito non procede; dopo è irrilevante (chiave cancellata) | idem; rimborso del deposito dopo 200 blocchi; un M-di-N può cambiare l'insieme N-of-N per i depositi futuri e il council sostituisce i depositi correnti | dopo la firma irrilevante | servono le soglie per i nuovi trasferimenti | < 11 attive: peg-out fermi |
| Sorveglianza | almeno 1 sfidante online | ≥ 1 verificatore onesto online con fondi per fee e `operator_challenge_amount`; su mainnet la sfida è inviata a mano | utente o executor rinnova prima della scadenza | operatori come watchtower | n/a |
| Assunzione | 1-di-n firmatari, 1-di-m operatori, 1 sfidante | come a sinistra + council, owner del Bridge, aggregatore per la vivezza, solidità di BN254 | server non ruba; collusione mittente+server sui pagamenti fuori batch | 1-di-n cancellazione delle chiavi (non verificabile) | 11-di-15 + Blockstream |
| Costo di una contestazione | 14,9 M sat nel caso peggiore misurato su mainnet | non pubblicato; lo sfidante perde l'importo se la sfida è infondata | n/a | uscita fino a 78,6k sat per 22 foglie a 1 sat/vB | n/a |
| Latenza di uscita | immediata per l'utente (operatore anticipa); rimborso all'operatore dopo la finestra | idem | log(n) blocchi + 24 h | ~24 blocchi in sequenza (caso Blink) | sospeso da settembre 2026; poi "enhanced controls" |

**Che cosa resta impossibile senza modifiche al consenso** (`[INF]` fondato su `[CODE]` v32.1):
1. Decidere dopo il setup **chi** riceve un prelievo: le pre-firme coprono output fissati (SIGHASH_ALL) oppure lasciano liberi gli output (ANYONECANPAY/SINGLE) senza vincolarli a una regola. Per questo BitVM2 ha bisogno di un operatore che paga e poi si rimborsa.
2. Portare uno stato da un UTXO al successivo (radice delle note, nullifier): nessun opcode legge gli output della transazione che spende (CTV, TXHASH, TEMPLATEHASH, CCV non attivi; OP_CAT è OP_SUCCESS).
3. Verificare una prova nello script: elementi ≤ 520 byte (`MAX_SCRIPT_ELEMENT_SIZE`), ≤ 1000 elementi (`MAX_STACK_SIZE`), OP_CAT/OP_MUL disabilitati, 4 M WU per blocco (`logs/core_v32.1_limits.txt`). Il verificatore Groth16 di BitVM è ~1 GB di script e può solo essere **contestato** a pezzi.
4. Contestare senza un comitato che pre-firmi: le sfide permissionless stile MATT (bisezione) richiedono CCV o equivalenti.

---

## 6. Domanda chiave: una nota privata può essere ritirata in BTC senza un custode che collabori?

Contesto: note con nullifier e prove ZK pubblicate su Bitcoin e verificate dai client (opzione 2 del mandato). Bitcoin Core non verifica la prova applicativa; ogni legame con BTC nativi richiede che chi controlla gli UTXO in BTC applichi la regola "chi ha una nota valida ritira".

**Risposta: con le regole di Bitcoin v32.1 non è possibile un ritiro 1:1 da una riserva comune senza almeno un soggetto che collabori.** Allo script manca un **covenant**: un'istruzione che vincoli gli output della transazione che spende (destinatario e importo scelti dal titolare della nota, resto riportato allo stesso script con lo stato aggiornato), insieme a un modo di verificare (direttamente o con contestazione permissionless) che la nota sia valida e il nullifier nuovo. Oggi lo script controlla solo firme sull'intera transazione, hash e timelock; chi possiede la chiave che firma è, per definizione, il custode. Le pre-firme trasformano il custode in un comitato che firma una volta e cancella la chiave, ma solo per percorsi elencati prima: per questo serve un operatore che anticipi il prelievo.

### (a) Federazione / multisig
- Assunzioni: t-di-n firmatari vivi e onesti; la federazione deve verificare la prova del pool prima di firmare, cioè diventa un validatore del registro privato. L'incidente Liquid (U1) mostra che un difetto di solidità nella verifica di importi nascosti diventa BTC pagati a vuoto.
- Capitale: solo la riserva. Tempi: un round di firma + conferme. Un'uscita d'emergenza può andare solo verso altre chiavi a tempo (un altro custode, come Blockstream per Liquid): il titolare di una nota non può essere il destinatario pre-firmato perché non è noto al deposito.
- Visibile: depositi e prelievi dall'indirizzo della federazione (importi, tempi). Con MuSig2/FROST in key-path il prelievo sembra un P2TR singolo (~57,5 vB per input) invece di 408 vB con `multi_a(11,15)` `[REPL]` E3.
- Primo ostacolo: G4 fallisce per definizione. Esperimento: federazione FROST 3-di-5 su regtest che firma solo se due verificatori indipendenti accettano la prova; misurare l'esito con una prova falsa accettata da uno solo.

### (b) Bridge BitVM2 con verificatore della prova del pool
- Struttura `[INF]`: il "sistema laterale" sarebbe il nostro registro, i cui dati sono già nei blocchi; il circuito del bridge verificherebbe (i) catena di header con lavoro sufficiente (Clementine ha già il circuito header-chain), (ii) inclusione del record di prelievo, (iii) validità della transizione del pool e unicità del nullifier, (iv) corrispondenza fra Payout dell'operatore e record.
- Assunzioni: 1-di-n firmatari onesti al setup, 1-di-m operatori vivi, ≥ 1 sfidante online con capitale, solidità del sistema di prova (oggi Groth16/BN254, vedi U2), e niente "council" se si vuole davvero 1-di-n.
- Capitale: l'operatore anticipa l'intero taglio (es. 10 BTC) e immobilizza un bond; lo sfidante deve poter pagare una contestazione (caso peggiore BitVM2 14,9 M sat).
- Tempi: BTC all'utente subito se un operatore paga; rimborso all'operatore dopo la finestra (giorni–settimane).
- Visibile: tagli fissi di deposito, Payout verso l'indirizzo di prelievo, grafo pre-firmato riconoscibile; il pool rompe il legame deposito→prelievo solo se l'insieme è grande.
- Primo ostacolo: l'utente non ritira da solo; se tutti gli operatori rifiutano una nota, i BTC restano bloccati (non rubati). Serve anche una prova ricorsiva dell'intero registro dalla genesi. Esperimento: misurare il circuito (ii)+(iii) per 1, 8, 32 prelievi per blocco con il sistema scelto da D e stimare Assert/Disprove.

### (c) Scambio atomico / HTLC fra nota privata e BTC
- Fattibile oggi senza custode: lato BTC un HTLC o, meglio, una firma adattatore su P2TR key-path; lato nota il circuito del pool deve supportare note bloccate da hash/adattatore con timeout in altezza Bitcoin (possibile perché il registro è ordinato dai blocchi) `[INF]`.
- Misure `[REPL]` E2: claim con preimage = 143 vB (witness 32+64+73+65 byte, **preimage visibile**), rimborso dopo CSV = 125 vB, rimborso anticipato rifiutato `non-BIP68-final`; key-path P2TR 1-in-2-out = 154 vB con un solo elemento di witness. Con firme adattatore il lato BTC non mostra né hash né preimage.
- Assunzioni: esiste una controparte con BTC; entrambi online entro i timeout; problema dell'opzione gratuita durante il timeout.
- Capitale: la controparte blocca BTC per il timeout. Tempi: ~2 conferme + margine (es. 144 blocchi per il rimborso).
- Visibile: la tx BTC; con HTLC a script la preimage collega le due gambe per chi vede entrambe (sul lato nota può restare nella prova).
- Primo ostacolo: non è un ancoraggio; il valore in BTC è quello che una controparte paga. Non serve per un "credito riscattabile contro una riserva".

### (d) Covenant futuri

| Opcode | Cosa sblocca per un pool | Cosa manca ancora |
|---|---|---|
| CTV (BIP 119) | uscite verso alberi di output fissati prima (Ark non interattivo, congestion control) | non verifica prove, non adatta destinatari futuri |
| CTV+CSFS / LNHANCE / TEMPLATEHASH+CSFS+INTERNALKEY | firme ricollegabili, autorizzazioni firmate fuori catena | idem |
| OP_CAT (+CSFS) | introspezione col "trucco Schnorr", prove di Merkle, stato trasportato | verificatore ZK in script molto costoso (solo fonti secondarie lo dicono "quasi praticabile" su signet) |
| CCV (BIP 443) | UTXO con stato (radice) e gestione degli importi; contestazioni permissionless stile MATT; uscita del titolare con bond e finestra, **senza operatore né comitato** `[INF]` | latenza della finestra, costo della bisezione |
| BIP 440/441 (varops + 0xc2) | aritmetica e stack più grandi per verificatori hash-based | serve comunque introspezione |
| Opcode ZK nativo | verifica diretta | nessun BIP |

Nessuno è attivo (§1). Primo ostacolo: consenso sociale; nel caso più ottimistico il client CTV non attiva prima del blocco 1001952 e oggi non è segnalato.

### Domanda discriminante del mandato
*Un blocco contiene una tx BTC valida con prova applicativa falsa.*
- Pool solo-client (opzione 2): Core accetta; ord indicizza l'inscription se il formato è ord; i client rifiutano la transizione; **nessun BTC si muove** perché il pool non custodisce BTC. Con una federazione (a): la federazione rifiuta se il suo verificatore è corretto, paga se è bacato (Liquid).
- Bridge BitVM2 (b): un Assert con prova falsa è una tx Bitcoin valida; chiunque può pubblicare il Disprove; il collaterale si brucia e il rimborso non avviene; il deposito resta nel vault. Se il sistema di prova è falsificabile (BN254), il Disprove non si costruisce e l'operatore incassa.
- Ark/Spark: non c'è prova applicativa; un server che firma un'operazione scorretta può bloccare o, colludendo con il mittente, doppiare pagamenti non ancora in batch.
- RGB/Taproot Assets: Core accetta; il ricevente rifiuta il consignment; l'UTXO seal resta spendibile da chi ha la chiave e l'asset risulta bruciato.

---

## 7. Pubblicare, autenticare e ruotare la coordinata del destinatario

| Schema | Dove sta | Cosa garantisce | Cosa non garantisce | Rotazione / revoca |
|---|---|---|---|---|
| BIP 353 (DNS) | TXT firmato DNSSEC, `₿user@domain` | legame nome ↔ istruzioni di pagamento, verificabile offline con prova RFC 9102; campo PSBT `PSBT_OUT_DNSSEC_PROOF` 0x35; vietato fidarsi di un resolver remoto `[CODE]` bips | fiducia nella catena DNS (root, registrar, gestore della zona); il resolver vede l'IP del pagante | TTL; ruotare gli indirizzi riusati a ogni conferma; con `sp=` (BIP 321) non serve ruotare |
| BIP 47 | tx di notifica on-chain con OP_RETURN | il destinatario trova i pagamenti | la tx di notifica verso l'indirizzo pubblico di notifica collega mittente e destinatario `[CODE]` bips | nuovo payment code |
| Nomi su inscription (.sats, "first is first") | inscription | disponibilità e ordine; proprietario = detentore dell'UTXO dell'inscription (spec BNRP) `[TEAM]` | nulla su chi sia "Bob"; indexer diversi | trasferimento dell'UTXO |
| zkCoins | NIP-05 + chiavi dal seed | nome sostituibile, senza autorità di pagamento `[TEAM]` | autenticità del nome | – |
| Silent Payments da solo | `sp1…` condiviso fuori banda | nessun legame on-chain fra pagamenti | autenticità | scansione del vecchio indirizzo per un periodo |

Che cosa risolve Bitcoin `[INF]`: **disponibilità** (chiunque ricostruisce la coordinata dai blocchi), **ordine** (prima pubblicazione) e, se la coordinata è legata a un UTXO "seal", **assenza di equivoco**: un UTXO si spende una volta, quindi non esistono due rotazioni concorrenti valide. Che cosa non risolve: **chi è Bob**. Il primo legame identità→chiave resta fuori catena (incontro, DNS/BIP 353, firma da una chiave già nota).

Rotazione e revoca proposte `[INF]`:
- Ancora d'identità = UTXO seal controllato da una chiave fredda; il record (inscription o witness generico) contiene `scan_pk`, `spend_pk` o chiave di visione, versione, altezza di validità ed è firmato dalla chiave fredda; spendere il seal con un nuovo record = rotazione; verso un record "revoke" = revoca.
- Chiave di scansione compromessa: perdita di privacy sui pagamenti in arrivo, non dei fondi. Chiave di spesa compromessa: ruotare subito con la chiave fredda; i mittenti con la coordinata in cache pagano la vecchia finché non rileggono la catena, quindi il wallet del mittente deve controllare l'ultimo seal prima di pagare.
- La tx che pubblica non deve spendere UTXO di Bob collegati ai suoi pagamenti.

---

## 8. Esperimenti su regtest

Nodo `bitcoind` v32.1.0, `-regtest -listen=0 -connect=0 -txindex=1`, rpc 18505, p2p 18515, verificato `chain=regtest`, fermato alla fine. Script: `exp/regtest_custody_exp.py`; log: `logs/regtest_exp_2026-12-16.log`. Chiavi effimere dei wallet di prova, mai scritte nei log; l'unico segreto stampato è la preimage dell'HTLC, pubblica per costruzione dopo il claim.

| Id | Cosa | Esito `[REPL]` |
|---|---|---|
| E1 | foglia con il solo byte `0x7e` (OP_CAT) | `testmempoolaccept` rifiuta (`OP_SUCCESSx reserved for soft-fork upgrades`); `generateblock` la include: per il consenso è spendibile da chiunque |
| E2 | HTLC `tr(NUMS,{and_v(v:pk(B),sha256(H)),and_v(v:pk(A),older(10))})` | claim 143 vB con preimage nel witness; rimborso prima di 10 blocchi `non-BIP68-final`; rimborso dopo 125 vB |
| E2b | P2TR key-path | 1-in-2-out 154 vB, witness = una firma da 64 byte (la riga "E2b keypath(Alice)" del log è una spesa P2WPKH, corretta in nota nel log) |
| E3 | `multi_a(11,15)` + `and_v(v:multi_a(2,3),older(4032))` | ramo federazione 408 vB (11 firme + 4 vuoti + script 512 B); ramo d'emergenza dopo 4032 blocchi 160 vB; prima `non-BIP68-final` |
| E4 | VTXO `{owner dopo CSV 144}` | prima del CSV rifiutata; dopo 126 vB |

Salvo E2b, tutte le misure sono di tx con 1 input e 1 output P2WPKH (31 byte). Commissioni del ramo federazione a 1/10/50 sat/vB: 408 / 4.080 / 20.400 sat.

---

## Opportunità

Ogni voce ha primo ostacolo, esperimento ed effetto per l'utente (carta §7).

1. **Bridge BitVM2 il cui sistema laterale è il registro privato già pubblicato su Bitcoin.** Non serve una seconda catena né un sequencer: il circuito del bridge legge header, inscription del pool e prova del pool; riusa il circuito header-chain di Clementine.
   - Primo ostacolo: prova ricorsiva dell'intera storia del pool più verificatore contestabile, oggi Groth16/BN254 (U2); liquidità degli operatori a tagli fissi.
   - Esperimento: con D, misurare la relazione "record di prelievo incluso + nullifier nuovo + transizione valida" per 1/8/32 prelievi; poi grafo minimo Claim/Challenge/Assert su regtest con verificatore reale.
   - Effetto per l'utente: ritiro in BTC in minuti da un operatore, senza federazione; solo a tagli (es. 0,1 o 1 BTC) e nessuna uscita se tutti gli operatori rifiutano.
2. **Ritiri a taglio fisso verso indirizzi Silent Payments.** L'operatore o la federazione paga un output derivato dal `sp1…` del titolare: output uniformi, nessun indirizzo pubblicato collegabile.
   - Primo ostacolo: l'operatore deve derivare con le chiavi dei propri input; Core v32.1 non ha wallet SP; costo di scansione per il ricevente.
   - Esperimento: su regtest, payout con `bip-0352/reference.py` del repo bips (da leggere prima) e misura del tempo di scansione su N blocchi sintetici.
   - Effetto per l'utente: un solo indirizzo statico, nessun riuso visibile.
3. **Rampa senza custode con scambi atomici nota↔BTC e firme adattatore.** Il lato BTC sembra un P2TR normale (E2b); il lato nota è un blocco con timeout in altezza Bitcoin nel circuito.
   - Primo ostacolo: il circuito deve supportare note condizionate; serve una controparte con BTC.
   - Esperimento: prototipo prima con HTLC (E2 misurato) poi con adattatore; verificare che la preimage pubblicata sul lato BTC non compaia sul lato nota.
   - Effetto per l'utente: entrare e uscire senza account, al prezzo della controparte e con due conferme d'attesa.
4. **Coordinata del destinatario come lineage di seal UTXO** (§7): il consenso Bitcoin impedisce rotazioni concorrenti.
   - Primo ostacolo: il primo legame con l'identità resta fuori catena; compatibilità con ord da verificare con B.
   - Esperimento: su regtest genesi + 3 rotazioni + revoca, misura in vB, lettura da un client nuovo e con ord.
   - Effetto per l'utente: "il mio indirizzo privato" ricostruibile dai blocchi e sostituibile con la chiave fredda se il telefono è compromesso.
5. **Federazione con doppio verificatore e limite per epoca** come ponte di transizione (lezione Liquid).
   - Primo ostacolo: vivezza (più verificatori, più rifiuti); il limite rallenta i prelievi grandi.
   - Esperimento: con F, iniettare prove false accettate da un solo verificatore e misurare quanto valore esce prima del blocco.
   - Effetto per l'utente: prelievi grandi più lenti, perdita massima limitata per epoca.

---

## 9. Divergenze attese e domande aperte

- Con **B**: B mostra che in un "pool a chiave singola" ord segue l'UTXO e non la nota (U4 di B). Concordo e aggiungo che anche federazioni e Clementine hanno una via di spesa che non passa dalla prova. Esperimento risolutivo: per ogni presunto pool, elencare le foglie dello script dell'UTXO custodito.
- Con **C**: l'avviso EF su BN254 cambia la valutazione di BitVM2; non l'ho verificato tecnicamente.
- Con **D**: anche se il prototipo non usa Groth16, un futuro bridge BitVM richiede un involucro verificabile on-chain, oggi Groth16/BN254 nel codice BitVM.
- Non verificato: parametri mainnet di Clementine (non nel repo), elenco dei firmatari, stato dei peg-out Liquid dopo ottobre 2026, testo integrale di Shielded CSV, profondità reale degli alberi Ark, `to_self_delay` tipici di Lightning, implementazioni BIP 77 dichiarate dalla stampa.
