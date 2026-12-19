# Revisione incrociata E → B

Data: 2026-12-16 UTC (13:25–13:45). Prove in `research/E-custody/logs/review-B/`. Nessun file di B modificato. Mainnet solo in lettura (mempool.space; API del pool Tacit, servizio del team).

## 1. Verifiche indipendenti

**(a) Prova Halo2 di Tacit, tx 2556426c…cfe3 — CONFERMATA.**
- Ho scaricato i byte da mempool.space: sha256 `42931d44…c28b`, identico al file di B. Ho ricalcolato il txid dalla serializzazione senza witness: coincide. Blocco 969148, 3862 WU, fee 1166 sat, witness di vin0 [64, 3158, 33] `[CHAIN]`.
- Ho letto `src/tacit-shield-check/src/main.rs` (120 righe; nessun `build.rs` nei crate `btc-pool-*`). L'ho ricompilato in una copia mia (`exp/tacit-check-E/`, `cargo --offline --locked`, target separato).
- Esito sui miei byte: vk digest = pin, `boundary_verifies: true`, `proof_valid: true` (2,2 ms); prova o body alterati → `false` `[REPL]` `tacit-shield-check-E.log`.
- Limiti:
  - vk e params vengono dallo stesso repo Tacit (sha256 = `pin.json`): si dimostra la coerenza con la chiave del progetto, non la solidità del circuito.
  - Gli input pubblici con `root = 0` corrispondono alla SPEC §3.10 ("A shield proves with `root = 0`"), non al codice dell'indexer, che non ho letto.

**(b) Burn per cenotaph S04 — CONFERMATA.**
- `ord --regtest decode --file` → `Cenotaph {flaw: unrecognized-even-tag}`.
- Il mio parser (scritto dalla spec, non dal codice ord) trova i campi `{32: [2 interi u128], 22: [1]}` e l'edict `[128, 1, 37, 0]`: il tag 32 è pari e sconosciuto.
- L'input `88def08d…:4` riceve 100 unità dall'edict delta di S00 (ricostruito).
- Il burn segue da `rune_updater.rs:132-135` (cenotaph → tutto `unallocated` in `burned`) `[REPL]` `[CODE]`.

**(c) Custodia del cBTC di Tacit — CONFERMATA, con aggiunte.** SPEC §5.7: "Custody is economic: the locker holds the key". Aggiunte:
- `T_CBTC_REDEEM` sblocca il lock: serve la firma del locker. Chi tiene cBTC non può forzare il ritiro dei BTC.
- In caso di inadempienza l'escrow wstETH viene "slashed into the insurance reserve", non trasferito a chi tiene cBTC.
- Il rapporto di escrow (oggi 1,5×, intervallo 1–10×) e l'enforcement sono governati dal multisig ops 2-di-5 (SPEC §7.2).
- La prova di spesa fuori protocollo passa dalla riflessione SP1 e da sp1-helios su Ethereum.
- Tacit stesso dichiara che le posizioni BTC fungibili native richiedono covenant (SPEC §10) `[CODE]`.

**(d) "SHORD: arte parcheggiata a NUMS, G4 fallisce per costruzione" — CONFERMATA per l'arte, IMPRECISA per il parent.**
- Ho seguito il sat del parent `896803ff…i0` con FIFO attraverso 26 tx che lo spendono (blocchi 969350–969490). Contengono **3.327 output P2TR con chiave NUMS senza albero di script**: chiave d'uscita `192c2a30…a9f6`, calcolata da me come tweak di NUMS con radice vuota. Sono non spendibili.
- Il **parent non è a NUMS**: sta in `e8f99351…:0` (`bc1pk4y58jx…`, la stessa chiave della piattaforma fin dal reveal), non speso `[CHAIN]` `shord-nums-trace.E.txt`.
- PROTOCOL-v1 dice che il parent viene parcheggiato "after the last child is inscribed": finché non lo è, la piattaforma può ancora inscrivere figli per i pezzi non ancora piazzati. G4 per "inscription per ID" fallisce comunque: il sat non si muove più e il diritto esiste solo nell'indexer SHORD; non esiste unshield (v2 pianificato).

## 2. Ciò che B non ha visto, dal punto di vista della custodia

1. **`T_BTC_SHIELD` non scherma BTC.** SPEC §3.10: "The pool holds Tacit asset value, not BTC… the pool adds no custody".
   - L'API dà 794/794 leaf con asset `f0bbe868…` = TAC (`dapp/community-ops.js: TAC_ASSET_ID`).
   - Ho verificato on-chain 10 tx campione su 412 (5 shield, 5 spend): il campo `asset` pubblico dell'envelope è TAC in 10/10. Nel pool non c'è cBTC, quindi nessuna esposizione a BTC `[CHAIN]` `tacit-sample-asset-check.E.txt`.
   - I sat che si vedono sono polvere che torna al mittente.
2. **L'asset è pubblico** in ogni shield e in ogni spend: è il campo `asset` dell'envelope. La privacy reale riguarda importo e note, non l'asset.
3. **Collegamenti di indirizzo osservati on-chain.**
   - Ogni shield campionato restituisce la polvere della nota trasparente allo stesso indirizzo P2WPKH (es. `bc1qaw66…` in 2556426c).
   - Lo shield `f4bb21bc…` (blocco 971498, da `bc1q39e7p3jy977l50njxp2mh3cpzr375pgheycxqx`) e lo spend `76be2910…` (blocco 972039) hanno l'exit verso **lo stesso indirizzo**; ho verificato che `sha256(spk)` = `dest_spk_hash`. Deposito e uscita sono collegati per riuso dell'indirizzo.
   - Il relayer usa lo stesso UTXO `bind` di `bc1q7zscdfnead…` in più spend (`ad841a2d…`, `3be74448…`).
4. **BN254.** Il pool Tacit è Halo2-KZG su BN254 (`pin.json`: `halo2-kzg-bn254`, Hermez pot18); SHORD è Groth16 `bn128` (`zk/spend_vkey.json`). Entrambi rientrano nell'avviso EF citato da C (U1). Il REPORT di B non lo segnala nelle schede.
5. **Shielded Bitcoin ([alloc] init, ePrint 2026/2749)** non è un precedente più vicino per i BTC.
   - L'abstract esclude peg-in e peg-out ("fall outside the scope").
   - PIPEs v2 (Delving 2249, febbraio 2026) è un **covenant binario**: rilascia una chiave a chi presenta un testimone e "does not constrain the spending transaction's format, outputs, or fees". Ciphertext stimato ~338 TB; ~50 macchine per ~10 minuti; nessun codice pubblicato `[TEAM]`.
   - Primo ostacolo per un pool `[INF]`: la decrittazione è senza stato. Una stessa nota valida decritterebbe le chiavi di tutti gli UTXO cifrati sotto la stessa relazione, quindi l'unicità "un nullifier, un UTXO" non è imponibile.
6. **Omissione nel mio REPORT**: non ho incluso Tacit. Per l'opzione 2 il precedente più vicino è Tacit (dati on-chain, ct_note + pk_eph nei blocchi); zkCoins resta il più vicino per l'opzione 5.

## 3. Divergenze E↔B

| Tema | B | E | Evidenza decisiva | Esperimento che cambierebbe la conclusione |
|---|---|---|---|---|
| Precedente più vicino | Tacit | zkCoins (opz. 5) e nessuno per BTC | Tacit ha dati on-chain e 0 BTC | Ripristino di una nota Tacit da seed + blocchi senza API (A9) |
| Privacy del pool Tacit | importo, mittente, destinatario | importo; asset pubblico; collegamenti per riuso osservati | §2.2–2.3 sopra | Scansione completa delle 412 tx: quota di exit verso indirizzi di shield |
| Rischio del sistema di prova | non evidenziato | BN254 colpisce Tacit, SHORD, BitVM/Clementine | pin.json, vkey.json, ark-bn254 | Esistenza di un attacco pubblico su BN254 |
| G2 per un nuovo asset | "sì (A9)" | condizionato: i record ospitati di A9 sono un server | SPEC §3.10, `validateOutpoint` | Indexer indipendente che ricostruisce la stessa root senza API |
| G4 credito contro riserva | no (garanzia economica) | no; per chi tiene cBTC il recupero va alla riserva assicurativa, non ai BTC | SPEC §3.6, §5.7, §7.2 | Riscatto di cBTC senza il locker (oggi impossibile) |
| Parent SHORD | "verificato" | non ancora a NUMS | trace FIFO | Nuova lettura dopo l'ultimo figlio |

## 4. Giudizi sulle conclusioni di B

| Conclusione | Giudizio |
|---|---|
| U1 dati nel runestone → cenotaph e burn | **solida** (S04 rieseguito; codice) |
| U2 resto implicito al primo output non-OP_RETURN | **solida** sul codice; non rieseguita da me |
| U3 ord wallet + v32.1 richiede `-deprecatedrpc=bip125` | **plausibile** (release notes v32.1 confermano la rimozione del campo; ord non rieseguito) |
| U4 pool a chiave singola: ord segue l'UTXO | **solida** |
| U5 protoburn solo in `#[cfg(test)]` | **solida** (`crates/protorune/src/lib.rs:1406-1415` letto) |
| U6 / §5.1 prova Tacit valida | **solida** (rieseguita) |
| §5.1 "precedente più vicino" | **plausibile** per l'opzione 2; **da rifare** la riga privacy (asset pubblico, riuso osservato, pool solo TAC) |
| §5.2 SHORD arte a NUMS, G4 fallisce | **solida**; frase sul parent **da rifare** |
| §5.4 ZKane stub | **plausibile** (non verificata) |
| §6 tabella riserve, riga cBTC | **solida**; aggiungere governance 2-di-5 e destinazione dello slashing |
| §7 matrice, G2 "sì" per il nuovo asset | **da rifare**: dipende dai record ospitati A9 |
| Shielded Bitcoin "BTC" | **da rifare**: peg escluso; PIPEs v2 binario, solo ricerca |
