# URGENT — agente C (Gloam e reti programmabili)

Le voci sono in ordine di scoperta. Data UTC in testa a ciascuna. Etichetta aggiuntiva usata da C: `[TERZI]` = fonte terza indipendente dal progetto (EF, L2BEAT, stampa, revisori), letta ma non verificata su codice o catena.

## U1 — 2026-12-16 12:58 UTC — BN254 dichiarata insicura dall'Ethereum Foundation (anche contro attaccanti classici)

- Fonte: https://blog.ethereum.org/2026/12/06/bn254-security-warning (accesso 2026-12-16; copia in `logs/web/ef_bn254-security-warning.html`, testo in `logs/web/ef_bn254.txt`). Autori indicati: Justin Drake, Antonio Sanso. Data del post: 2026-12-06. `[TERZI]` (dichiarazione EF, non verificata tecnicamente da me)
- Frase chiave del post: "BN254 should now be treated as insecure, including against classical, non-quantum attackers." Il post **non descrive l'attacco** e non dà un livello di sicurezza residuo. Cita esplicitamente Tornado Cash, RAILGUN e Privacy Pools come dipendenti da BN254 e raccomanda agli utenti Tornado di prelevare "nelle prossime settimane".
- Effetto osservato su Gloam `[TEAM]` + `[CODE]`: Gloam ha migrato tutti i vault EVM mainnet da Groth16/BN254 a prove hash-based (Spartan + commitment Reed-Solomon, Keccak, campo scalare BN254) il 2026-12-09; nuovi vault in `contracts/deployments/pq-plan.json` (gloamtrade/gloam@fe67a83). Prova ~152 KB, verifica on-chain 5.6–11.8 M gas (`DEPLOY-PQ.md`).

**Chi deve leggerlo**
- **D (crittografia)**: qualsiasi candidato Groth16 o PLONK/KZG su BN254 (circom/snarkjs, gnark BN254, halo2-KZG su bn256) va trattato come non accettabile o almeno marcato "a rischio dichiarato" finché non si conosce l'attacco. Restano fuori dal perimetro del warning (secondo il testo) BLS12-381? **Non lo dice**: il post parla solo di BN254. Verificare in modo indipendente se esiste un preprint/attacco pubblico.
- **A/B/E**: qualsiasi precedente Bitcoin (zkCoins, zkane/Alkanes, shielded ordinals, BitVM Groth16 verifier) che usa Groth16 su BN254 eredita lo stesso problema. BitVM2 storicamente verifica Groth16 su BN254 `[MEM-non verificato]`: da controllare (E).
- **F**: nuovo avversario "falsificatore di prove BN254" capace di coniare note dal nulla in ogni pool BN254; per un sistema su Bitcoin dove nessuno script verifica la prova, l'effetto è la falsificazione dello stato dell'indexer.
- **Coordinatore**: la scelta del sistema di prova per il prototipo non deve dare per scontato BN254.

**Aggiornamento U1 (13:00 UTC)** — reazioni pubbliche raccolte da Cointelegraph, 2026-12-07 (https://cointelegraph.com/news/bn254-explained-what-ethereums-warning-means-for-crypto, copia `logs/web/ct_bn254.txt`) `[TERZI]` (stampa):
- Vitalik Buterin citato: sicurezza effettiva di BN254 "around 78 bits", con "undisclosed mathematical breakthroughs" che potrebbero ridurla. Il dettaglio dell'attacco resta non pubblico; la stampa cita eprint 2026/2831 (stima ~2^97.1 byte di memoria per un attacco) — **non letto da me** (eprint.iacr.org risponde 403 al fetch).
- RAILGUN (K. Mesquita): nessun exploit noto; un break imminente attiverebbe un percorso di upgrade verso un altro sistema di prova (possibile perché RAILGUN è dietro proxy governato).
- Privacy Pools: "no rush to withdraw"; aggiornamento crittografico di V2 in corso; invita a migrare dalla V1 immutabile.
- Aztec Labs: i fondi del portale zk.money su Ethereum hanno un secondo controllo "Oxide" in ambienti TEE.
- "Umbra" citata qui è il protocollo **Solana** (Groth16/BN254), omonimo distinto da Umbra/ScopeLift (stealth address su Ethereum).
- Conseguenza per il programma: un pool immutabile su BN254 (Tornado, Privacy Pools V1, vecchi vault Gloam) può solo invitare all'uscita; un pool aggiornabile può cambiare verificatore. Su Bitcoin, dove nessuno script verifica la prova, "cambiare verificatore" è una nuova versione delle regole dell'indexer: va previsto nel manifest versionato (G5) come evento di consenso sociale.

## U2 — 2026-12-16 13:22 UTC — Le prove trasparenti "in produzione" pesano 59–152 KB per operazione

- Gloam ha messo in produzione (2026-12-09) un sistema hash-based senza setup: Spartan + commitment Ligero/Reed-Solomon, Keccak, ~100 bit dichiarati (80 da query + 20 di grinding). Dimensioni misurate dal team: shield 59.488 B, transfer 152.192 B, unshield 150.144 B. `[CODE]` gloamtrade/gloam@fe67a83 `packages/pq-prover/DESIGN.md` §Gas e §Soundness.
- Progettato il 7 dic ("decided 7 Dec 2026, 00:46 WAT"), live due giorni dopo, verificatori **senza revisione esterna** (`https://www.gloam.trade/security`). `[CODE]` + `[TEAM]`
- Per Bitcoin `[INF]`: 150 KB nel witness ≈ 150.000 WU ≈ 37.500 vB per operazione, prima dell'involucro ord. Se BN254 è esclusa (U1), **D** deve confrontare questo ordine di grandezza con alternative a prove piccole non-BN254 (es. Groth16 su BLS12-381, ricorsione STARK→SNARK). **A** deve verificare se un payload da 150 KB entra in una reveal standard della v32.1.

## U3 — 2026-12-16 13:22 UTC — Le note di Gloam sono al portatore: Bob deve essere online per rendere definitivo un pagamento

- `commitment = Poseidon(secret, amount, asset)`, `nullifier = Poseidon(secret, commitment)`: nessuna chiave del destinatario nella nota. Il pagatore conosce `secret` e può rispendere finché il destinatario non sposta la nota in una nuova ("secure"), con una seconda transazione e una seconda prova. `[CODE]` `contracts/ARCHITECTURE.md` §Note scheme; `[TEAM]` docs/private-pay e threat model.
- Chi copia lo schema Gloam su Bitcoin non soddisfa il mandato (Bob riceve, riconosce e rispende; ricezione asincrona). RAILGUN mette la chiave del destinatario nella nota (`npk`) `[CODE]`: è il modello da preferire. Interessa **B** (formato del ledger), **D** (relazione del circuito), **C/wallet**, **F** (avversario "pagatore che riprende").

## U4 — 2026-12-16 13:22 UTC — Su Ethereum il vault PQ di Gloam mostra collegamenti per importo esatto

- Vault PQ `0x0754…e51d`: 3 depositi e 2 prelievi in totale al 2026-12-16. Due prelievi verso l'EOA del team `0x76b7…D4D8` per esattamente gli importi depositati (0,0152 ETH; 0,00406955 ETH). `[CHAIN]` `logs/chain/eth_pqvault_logs.json`. Caso reale per **F** (baseline: insieme di anonimato quasi vuoto, importi unici).

## U5 — puntatore per D (non letto)

- Titolo visto nei risultati di ricerca, articolo **non letto**: The Block, 2026-11-26, "The time to prepare for a cryptographic breakthrough is before it happens: Zcash team urges faster deprecation of legacy shielded pool". D dovrebbe verificare quale pool e perché.

## U1-bis — 2026-12-16 13:35 UTC — Stima pubblica sui costi d'attacco a BN254 e BLS12-381 (eprint 2026/2831)

- Fonte: https://eprint.iacr.org/2026/2831 (HTTP 200 al secondo tentativo; copia in `logs/web/eprint_2026_2831.html` e `.txt`). Abstract letto da me e verificato in modo indipendente dal coordinatore. `[TERZI]`
- Articolo: G. Botrel, "Twisted Towers: Fully Costed Special Tower NFS Attacks on BLS12-381 and BN254".
- Stime di un'esecuzione completa:
  - BN254: ≈ 2^95.4 istruzioni scalari, sotto gli 80 bit con la normalizzazione 0,39 dell'autore; RAM aggregata 2^97.1 byte;
  - BLS12-381: ≈ 2^120.4 istruzioni (stima standard ≈ 126 bit).
- Conclusione dell'autore: "neither curve faces a practical break today", ma i margini sono più stretti di quanto si assuma comunemente.
- Il post EF non cita questo lavoro: il legame tra i due è un'inferenza della stampa.
- **Correzione a U2**: avevo suggerito Groth16 su BLS12-381 come alternativa "non-BN254". Lo stesso lavoro abbassa anche il margine di BLS12-381 (resta sopra i 120 bit). D deve valutarlo con queste stime, non come scelta ovvia.

## U6 — 2026-12-16 13:35 UTC — Fee payer su Bitcoin dopo le misure di A, e una mia correzione

Dati di A trasmessi dal coordinatore `[REPL]` (non misurati da C):
1. Il gas di un reveal si può pagare senza contratti in due modi:
   - reveal firmato `SIGHASH_SINGLE|ANYONECANPAY`, a cui terzi aggiungono input di fee;
   - reveal a fee 0 con output P2A, più un figlio CPFP del relayer (package 1p1c).
2. La firma del percorso script copre l'intero envelope.
3. La prova non può impegnare il txid del commit né quello del reveal: è una dipendenza circolare.

Conseguenze per il lavoro di C `[INF]`:
- **Correzione del REPORT, §4 punto 4**: avevo scritto che CPFP/anchor "non risolve" perché la transazione genitore ha bisogno di input. È impreciso.
  - Il relayer può finanziare il commit verso un indirizzo taproot il cui leaf contiene l'envelope e la chiave effimera dell'utente.
  - L'utente firma il reveal con `SIGHASH_SINGLE|ANYONECANPAY`, oppure lo lascia a fee 0 con P2A.
  - Il relayer aggiunge la fee. Nessun UTXO dell'utente compare.
  - Il relayer non può cambiare l'envelope senza invalidare la firma dell'utente: questa parte è imposta dal consenso.
  - La validità applicativa e il compenso del relayer restano solo regole del client.
- **Correzione del REPORT, §4 punto 1 e Opportunità 1**: avevo scritto di mettere "l'hash dell'intero payload" tra gli input pubblici della prova. È circolare, perché il payload contiene la prova stessa. Il messaggio autorizzato deve impegnare dominio, rete, versione, output applicativi, hash dei ciphertext e nota di fee al relayer. Non deve impegnare né il payload che contiene la prova né i txid di commit o reveal.
- Per chi scrive il formato (B) e il circuito (D): l'autenticità dell'envelope si può legare in consenso alla chiave effimera del leaf. Il legame tra quella chiave e la prova è solo del client, salvo che la chiave sia derivata da valori impegnati nella prova.

## W2-1 — 2026-12-17 11:05 UTC — Cargo.lock non allineato: tutte le build `--locked` falliscono

- `crates/pbit-ledger/Cargo.toml` è stato modificato alle 11:00:49 UTC (rimossi `ark-ec`, `ark-groth16`, `base64`, `ureq`), dopo l'ultimo aggiornamento di `Cargo.lock` (10:58:47 UTC, sha256 `ab59b501…6d3`). Da allora `cargo build --locked` fallisce su tutto il workspace con "cannot update the lock file".
- **Errore mio, già corretto.** Un `cargo tree --offline` senza `--locked` ha riscritto `Cargo.lock`, togliendo quelle 4 voci da `pbit-ledger`. L'ho ripristinato subito, byte per byte, dalla copia fatta un istante prima (stesso sha256 `ab59b501…6d3`). Non l'ho più toccato.
- **Risolto alle 11:02 UTC**: `Cargo.lock` rigenerato (sha256 `77559933…f760`), le build `--locked` passano di nuovo. Prima serviva: rigenerare `Cargo.lock`, o fare ripristinare a B le dipendenze. Nel frattempo C compila una copia del workspace nello scratchpad, con un lock separato, e non scrive nel `target/` condiviso.

## W2-2 — 2026-12-17 11:05 UTC — Recupero del commit "dal seed" (spec §3.2) non vale con chiave interna NUMS

- La spec §3.2 dice che derivare `commit_key_i` dal seed rende un commit confermato senza reveal "always recoverable from the seed".
- Con `P2TR(internal = NUMS, leaf = envelope)` (§7.2) servono la foglia, quindi il payload. A lo documenta in `pbit-btc::recover_commit`: l'unico recupero è pubblicare il reveal.
- Il wallet di C tiene il record in `wallet.json` (outbox persistente, non nella cache) finché i nullifier non compaiono on-chain o il record scade.
- La frase della spec va corretta in: "recuperabile da seed **più il record conservato dal wallet**".
- **Aggiornamento 11:20 UTC (spec DRAFT 0.4, Δ3).** La chiave interna del commit è ora `commit_key_i`, quindi un commit non rivelato si può annullare tramite key path senza pubblicare l'envelope. Il tweak della chiave di output dipende però dalla radice della foglia, quindi dal payload. Per localizzare e spendere quell'output servono ancora il seed **e** il record. La frase di §3.2 ("always recoverable from the seed") resta da correggere. Il wallet tiene il record in `wallet.json` (outbox) fino a 6 conferme o alla scadenza.

## W2-3 — 2026-12-19 16:15 UTC — Il workspace non compila: `pbit-ledger` chiama ancora `extract_envelopes` con 1 argomento

- `crates/pbit-btc/src/envelope.rs` (A, 11:37 UTC del 17/12) ora ha `extract_envelopes(tx, prevouts)` (filtro P2TR, spec 0.7 §7.1).
- `crates/pbit-ledger/src/lib.rs:317` (B) chiama ancora `extract_envelopes(&ctx.tx)`: errore E0061. Tutte le crate che dipendono da `pbit-ledger` (wallet, relayer) non compilano.
- Il mio E0063 in `examples/regtest_deployment.rs` è risolto (usa `pbit_circuit::pk_sha256`).
- Non tocco il file di B. I test del wallet li eseguo su una copia nello scratchpad, con la sola correzione `extract_envelopes(&ctx.tx, &ctx.prevouts)`.

## W2-4 — 2026-12-19 16:25 UTC — `Cargo.lock` di nuovo non allineato

- W2-3 risolto da B: `pbit-ledger/src/lib.rs:317` ora passa i prevout.
- `crates/pbit-btc/Cargo.toml` è cambiato alle 16:20:56 UTC del 19/12 (rimosso `thiserror`, la dipendenza inutilizzata segnalata dal compilatore), dopo l'ultimo `Cargo.lock` (11:20:46 UTC del 17/12). Ora `cargo … --locked` fallisce su tutto il workspace. Il diff calcolato su una copia nello scratchpad è la sola riga `"thiserror"` sotto `pbit-btc`.
- Serve che il coordinatore rigeneri `Cargo.lock`. C non lo tocca e verifica le proprie modifiche su una copia nello scratchpad.
