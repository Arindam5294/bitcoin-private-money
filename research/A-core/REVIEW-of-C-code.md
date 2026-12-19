# Revisione A → C: codice del wallet

Data: 2026-12-17. Revisore: A, non autore. Oggetto:
- `crates/pbit-core/src/{encryption,address}.rs`;
- `crates/pbit-wallet/src/*`, letti alla versione del 2026-12-17; la copia per gli attacchi è identica a parte i test aggiunti.

Riferimento: spec DRAFT 0.5–0.7, §3, §6.4, §7.2, §9 e §10.

**Metodo:**
- lettura integrale del codice;
- tre attacchi eseguiti su una copia nello scratchpad (`A-core-review-C-wallet/`), senza toccare i file di C:
  - log: `logs/review-C-code-attacks.log`;
  - codice dei test aggiunti: `logs/review-C-code-attack-tests.rs.txt`, modulo `a_core_attacks`;
- un confronto su regtest fra una tx di autopubblicazione e un `send` normale di Core.

## Esito degli attacchi

| # | Attacco | Esito | Evidenza |
|---|---|---|---|
| A1 | Un mittente malevolo impegna l'output 2 come nota a valore 0 verso sé, ma cifra `ct_2` verso la vittima con v = 999. La prova copre il ciphertext falso, quindi la catena accetta il record | **Difeso.** L'AEAD della vittima si apre (v = 999), ma `own_outputs` scarta la nota perché `cm` non corrisponde (§6.4). Saldi 90/10/0 corretti | [REPL] test `a1_forged_output2_ciphertext_to_victim_is_not_credited` |
| A2 | Ripristino del wallet, con qualsiasi altezza di nascita | **Vulnerabile (privacy).** `cmd_restore` azzera `next_commit_index`, quindi la prima autopubblicazione dopo il ripristino riusa `commit_key_0`. Dalla spec 0.3 la chiave interna del commit compare nel control block del reveal: le due reveal portano la stessa chiave di 32 B e sono collegabili pubblicamente. Inoltre un'altezza di nascita `u32::MAX` viene accettata senza avviso | [REPL] test `a2_restore_reuses_commit_key_and_accepts_any_birth` |
| A3 | Manifest locale falsificato, con altra chiave dell'emittente e altro `supply_cap`, in JSON non canonico | **Vulnerabile.** `Deployment::manifest()` lo accetta, e `Ledger::try_new` pure: controlla solo le firme di Poseidon e della VK. Il wallet seguirebbe un registro in cui conia un altro emittente | [REPL] test `a3_forged_manifest_is_accepted` |

## Rilievi

| # | Gravità | Rilievo | Correzione proposta |
|---|---|---|---|
| C1 | **Media** | Il manifest non è vincolato al suo SHA256 (spec §9: il client si configura con id **e** SHA256 del manifest). `Deployment` ha `manifest_id` ma non `manifest_sha256`; il manifest si legge con `serde_json`, non con `Manifest::from_canonical_json`. Collegato a §9 Δ2 ("no automatic adoption"): modificare il file basta a cambiare le regole seguite (A3) | Aggiungere `manifest_sha256` alla deployment. Rifiutare se `SHA256(byte canonici) ≠ pin`; analizzare con `from_canonical_json`. Il relayer di A ora lo fa (`--manifest-sha256`) |
| C2 | **Media** (privacy) | Dopo un ripristino l'indice delle chiavi di commit riparte da 0 e la chiave interna nel control block si ripete (A2). Lo stesso succede con due installazioni dello stesso seed | Due opzioni. (a) Al `sync`, cercare nei control block delle reveal le chiavi interne `x(commit_key(seed, i))` con un gap limit e portare `next_commit_index` oltre l'ultimo usato. (b) Cambiare la spec §3.2: `commit_key` derivata da `KDF("commit/" ‖ nf_0)`, unica per record e ricostruibile dal record stesso. Preferisco (b): niente contatore, nessun riuso possibile. Serve una decisione del coordinatore |
| C3 | **Media** (fondi) | Manca un comando per annullare un commit rimasto senza reveal. Se `publish` fallisce dopo l'invio del commit (fallback sequenziale), l'outbox resta `ready` con `commit_index`, e un nuovo `pbit publish` usa un indice nuovo, lasciando bloccato il primo commit. Alla scadenza (`tip > expiry_height`) la voce esce dall'outbox insieme ai byte del record, che servono per spendere il commit via key path: i sat restano bloccati | Tenere la voce finché l'output di commit non è speso (`gettxout`). Aggiungere `pbit cancel --id` con `pbit_btc::recover_commit`: key path, nessun envelope pubblicato. Correggere anche §3.2 Δ5: "fino a quando il commit è speso", non "fino alla scadenza" |
| C4 | Bassa | L'altezza di nascita non viene controllata: se supera il tip, o è successiva a ricezioni già avvenute, i fondi spariscono senza avviso. Il caso del saldo 0 è già nel test di C | Al `restore` con deployment, rifiutare `birth > tip`. Avvisare se `birth > activation_height`. Offrire `pbit rescan --birth h` |
| C5 | Bassa | `restore --words …` passa il mnemonico come argomento della riga di comando, visibile in `ps` e nella history della shell | Leggere le parole da stdin o da prompt TTY |
| C6 | Bassa | `export-record` scrive con i permessi di default (umask, di solito 0644). Prima della pubblicazione il file lega l'utente al pagamento | Usare `store::write_private` (0600) |
| C7 | Info | Il passphrase BIP-39 non è supportato. La spec dice "vuoto salvo scelta dell'utente": è un MAY, ma va dichiarato | Opzione `--passphrase`, oppure dichiararlo nel README |
| C8 | Info, lato A | Impronte delle tx di autopubblicazione, prodotte da `pbit-btc` (codice di A, non di C), misurate su regtest: <br>• commit e reveal con `nLockTime = 0`, mentre un `send` di Core usa `nLockTime ≈ tip` (742 con tip 745) per l'anti-fee-sniping; <br>• la reveal restituisce un P2TR da 546 sat allo **stesso** wallet Core, e `fundrawtransaction` poi lo usa come input di commit successivi (osservato un commit con 3 input). Così tutte le autopubblicazioni dello stesso wallet, e tutti i batch del relayer, si concatenano on-chain | A corregge in `pbit-btc`: reveal con un solo output `OP_RETURN` (niente UTXO di ritorno, −28 vB) e `nLockTime = tip` su commit e reveal. Vedi URGENT di A |

## Conforme alla spec (verificato nel codice)
- **§6.4** (`encryption.rs`):
  - `S` = x della ECDH;
  - `k = HMAC-SHA512(key="PBIT/v0/note", S ‖ epk ‖ j)[0..32]`;
  - ChaCha20-Poly1305 con nonce zero e AAD `"PBIT/v0"`;
  - plaintext di 73 B con versione 0x00 e asset canonico;
  - `try_decrypt` rifiuta versione ignota e asset non canonico;
  - controllo del destinatario su `cm` in `scan::own_outputs` (A1).
  - Il nonce costante è sicuro solo se `esk` è nuova per ogni record. Il wallet la genera ogni volta con `thread_rng`; conviene scriverlo come invariante nel commento di `encrypt_outputs`.
- **§3.4** (`address.rs`): decodifica stretta. Controlla HRP `pbrt`, padding, lunghezza 66, versione 0x00, `a_pk` canonico e punto valido.
- **§3.1–3.2:** derivazione delle chiavi; file `wallet.json` 0600 con directory 0700 e scrittura atomica; cache e ledger ricostruibili; outbox persistente (§3.2 Δ5, salvo C3).
- **§10:**
  - anchor a ≥ 3 conferme; note spendibili solo sotto l'anchor;
  - scansione completa dall'altezza di nascita, senza query mirate;
  - avvisi su autopubblicazione, BURN, importo uguale a una ricezione o a un MINT, e indicatore dell'insieme di anonimato;
  - ritardo log-uniforme fra 2 e 48 h.
- **Soglia di fee (§8.2 V-1):** `plan::check_feerate` sul `min_carrier_feerate` del manifest, sia per `publish` sia per `mint`.
- **Scelta delle note:** una nota se ne basta una (la più piccola che copre), altrimenti la coppia minima; l'input 0 è sempre reale (C14). Le note impegnate in un record restano riservate finché è finale (6 conferme) o scaduto: una reorg superficiale non porta a spendere due volte.

## Giudizio
Il wallet è solido sulle regole crittografiche e di validazione: A1 è difeso, cifratura e indirizzi seguono la spec byte per byte. Prima dello scenario finale vanno corretti tre punti di gestione:
- il vincolo SHA256 sul manifest (C1);
- il riuso delle chiavi di commit dopo un ripristino (C2);
- l'annullamento di un commit senza reveal (C3).

C2 e C3 nascono anche dal cambio W4 (la chiave interna = `commit_key`) e dalla formulazione di §3.2 Δ5: richiedono una decisione del coordinatore sulla spec.
