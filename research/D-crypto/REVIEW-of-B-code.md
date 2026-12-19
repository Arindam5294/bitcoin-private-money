# Revisione indipendente del codice di B (D, 2026-12-17)

**Oggetto.** `crates/pbit-core/src/record.rs`, `manifest.rs` e `crates/pbit-ledger/src/{lib,verify,chain,tests}.rs`. Gli SHA-256 dei file revisionati sono in `logs/review-B-sources.sha256`.

**Riferimento.** Spec DRAFT 0.4 (§6, §8, §9).

**Metodo.**
- Lettura riga per riga dei file indicati.
- Cinque attacchi (AT1–AT5) eseguiti su una copia del workspace in `scratchpad/D-reviewB-ws`. I test sono aggiunti **solo alla copia** di `tests.rs`. Log: `logs/review-B-attacks.log` [REPL].
- Non ho modificato i file di B.

## 0. Esito in breve

**Nessuna doppia spesa e nessun conio** trovati.

Il comportamento conforme alla spec è confermato su questi punti:
- **M ed `ext_hash`:** il layout corrisponde a §6.3.
- **Controlli:** V3 (finestra) e V4 (insieme dei nullifier, staging per transazione, nullifier già impegnati da transazioni precedenti dello stesso blocco) sono corretti.
- **Batch:** il controllo per transazione portante è tutto-o-niente.
- **Undo e reorg** sono corretti.
- **Digest (§8.4):** ordine dei byte conforme.

Ho trovato una divergenza **alta** dalla spec 0.4, cioè il punto all'infinito accettato in V2, che **separa lo stato fra lettori conformi**. Ci sono inoltre una questione di prestazioni di gravità media, di livello spec (il digest), e alcuni punti bassi.

**Integrazione D↔B verificata.** Un MINT con prova Groth16 **reale** (pbit-circuit) e con M ed `ext_hash` calcolati dal codice di B viene accettato dal ledger con `Groth16Verifier` (AT3).

## 1. Rilievi

| # | Gravità | Dove | Rilievo | Evidenza | Correzione proposta |
|---|---|---|---|---|---|
| B1 | **Alta** | `record.rs` `check_proof_points` (righe 127–135); usato da `Record::decode` e quindi da `check_cheap` e da `precheck` | V2 della spec 0.4 richiede di rifiutare il punto all'infinito; il decoder lo accetta. Quel record supera V0–V6, entra nel batch e lo fa fallire tutto, perché `pbit_circuit::batch_verify` rifiuta l'infinito. Un lettore conforme scarta invece **solo** quel record in V2 e applica gli altri: **i due lettori divergono** su nullifier, radice e offerta. Chi controlla una transazione portante, ad esempio un relayer o un utente che invia un record a un relayer che si affida a `precheck`, può separare i client B dai client conformi. | AT1: `Record::decode(A = ∞)` → Ok; batch [onesto, ∞] → accettati 0, rifiuti `[BatchProof, BatchProof]` [REPL] | In `check_proof_points` aggiungere `if a.infinity \|\| b.infinity \|\| c.infinity { return Err(CoreError::InvalidPoint) }`; il campo `infinity` è pubblico in arkworks, quindi non serve ark-ec. Aggiungere un test con un batch [onesto, ∞] → 1 accettato, 1 `Decode`. |
| B2 | Media (spec) | `lib.rs` `compute_digest` (righe 219–233), chiamato a ogni blocco | Il digest §8.4 rifà SHA-256 su **tutti** i nullifier a ogni blocco: costo O(N) per blocco, quindi quadratico sul ripristino. Le misure sono in release, su M4, e comprendono solo la funzione hash su un `BTreeSet` di N nullifier. Con crescita lineare fino a 10^6 nullifier in un anno, il ripristino (G2) spende circa 40 min solo per i digest [INF]. | AT4: 7,8 ms per blocco con 10^5 nullifier, 94 ms con 10^6 [REPL] | Spec (coordinatore): sostituire `SHA256(sorted nullifiers)` con un accumulatore incrementale. Opzioni: un hash concatenato dei blocchi di nullifier ordinati per blocco; un multiset hash; la radice di un albero sparso dei nullifier, che servirebbe anche alle prove di non appartenenza per client leggeri. B non può cambiarlo da solo. |
| B3 | Media-bassa | `Ledger::try_new` (righe 142–150) | Il ledger verifica `vk_sha256` ma **non** `poseidon_params_sha256` (né `spec_sha256`) del manifest contro i parametri compilati in pbit-core. Un binario con parametri Poseidon diversi produrrebbe radici diverse senza alcun errore. | lettura del codice | In `try_new`: `SHA256(pbit_core::poseidon::export_params_json() + "\n") == manifest.poseidon_params_sha256`. È lo stesso byte-string di `params/poseidon-bls12-381-v0.json`, SHA256 `91c01eee…e4bb`. |
| B4 | Bassa (prestazioni) | `check_cheap` più `verify.rs` | I punti della prova sono validati due volte, con controllo del sottogruppo: in `Record::decode` (V2) e di nuovo in `pbit_circuit::batch_verify`. Costa circa 0,165 ms in più per record sul percorso dello spam, dove il budget è ≤ 10 µs/vB. | misura D m30 | Accettabile nella v0. In seguito: un'API pbit-circuit che accetti punti già validati (richiede il coordinatore). |
| B5 | Bassa | `apply_block` e `new` | `expect` sulle firme congelate: un blocco non collegato o un manifest invalido mandano il processo in panic. Gli usi interni passano per `try_*`. | lettura | Documentare nel README del modulo; il CLI usa già `try_apply_block`. |
| B6 | Informativa | `manifest.rs` `write_canonical` | Le chiavi sono ordinate per byte UTF-8, mentre JCS ordina per unità UTF-16, e l'escape delle stringhe è quello di serde_json. Per le chiavi e i valori ASCII del manifest v0 il risultato coincide con JCS. | lettura | Limitare il manifest ad ASCII (regola di validazione). |
| B7 | Informativa | `restore` | Il file di stato non è autenticato: digest e record vengono dallo stesso file. È fiducia locale. | lettura | Nessuna correzione nella v0. Dichiararlo. |

## 2. Attacchi eseguiti (copia nello scratchpad)

| ID | Attacco | Atteso dalla spec 0.4 | Osservato in B |
|---|---|---|---|
| AT1 | Batch [record onesto, record con A = ∞] | ∞ scartato in V2, onesto applicato | **entrambi annullati** (B1) |
| AT2 | Batch [onesto, record con `nf_0 + r`] | il non canonico è scartato da solo; il record canonico resta applicabile | conforme: 1 accettato, `Decode("non-canonical…")`; la vittima viene poi accettata in un blocco successivo |
| AT3 | MINT con prova **reale**, ancorato al blocco 1 del ramo A; reorg verso il ramo B, dove 1' è vuoto (**stessa radice, hash diverso**); lo stesso record viene riminato | rifiutato (M contiene `anchor_block_hash`) | conforme: accettato sul ramo A, mint annullato dal rollback, rifiutato con `BatchProof` sul ramo B, e un nuovo MINT ancorato su B viene accettato |
| AT4 | Costo del digest §8.4 | — | 94 ms per blocco con 10^6 nullifier (B2) |
| AT5 | L'attaccante copia un record onesto in una propria transazione portante insieme a un record invalido, minata **prima** della transazione onesta nello stesso blocco | il batch fallito non consuma i nullifier | conforme: solo la transazione onesta applica il record |

## 3. `precheck` contro `apply_block`

`precheck` esegue `check_active` e `check_cheap(record.encode(), Staged::default())`. Per i record accettati `encode(decode(b)) = b`, perché il decoder è stretto. Le differenze sono quindi solo tre:

1. manca V-1, che riguarda la transazione portante (documentato);
2. manca lo staging con gli altri record della stessa transazione (documentato);
3. `height` e `root_at` dipendono dalla vista del chiamante. Se il relayer usa `tip + 1` e il record viene incluso più tardi, la finestra o la scadenza possono cambiare.

**Lacuna condivisa:** B1 vale anche per `precheck`. Un relayer che si affida a `precheck` senza la verifica individuale prescritta (`pbit_circuit::verify` rifiuta ∞) espone il proprio batch.

## 4. Conferme puntuali contro la spec 0.4

| Punto | Esito |
|---|---|
| §6.2 | Layout e lunghezze esatti; varint minimi; memo ≤ 512; dest ≤ 80; codifica canonica di `nf`/`cm`; `epk` validato; proof su curva e sottogruppo. Manca solo il rifiuto dell'infinito (B1). |
| §6.3 | M = magic ‖ version ‖ kind ‖ vk_id ‖ anchor_height ‖ anchor_block_hash ‖ expiry ‖ epk ‖ ct ‖ coda del kind ‖ memo. `ext_hash` = SHA256(DOMAIN_EXT ‖ M) mod 2^253. |
| §6.5 | `mint_sighash` = SHA256("PBIT/v0/mint" ‖ record[0..671]). La firma copre anche la prova, quindi una copia con la prova ri-randomizzata fallisce V5. |
| §8.1 | Transazioni ordinate per `index_in_block`, poi input, poi record. |
| §8.2 | V-1 prima della decodifica dei record; V0; V1–V6 per record su uno stato in staging (minted e burned inclusi per tetto e turnstile); V7 per `vk_index`, tutto-o-niente; V8 impegnato per transazione, così i nullifier valgono per le transazioni successive dello stesso blocco. |
| §8.3 | Undo per blocco (nullifier, foglie, minted/burned, record); `sync_from` trova il punto di fork. |
| §8.4 | Nullifier LE ordinati per byte (`BTreeSet<[u8;32]>`); interi LE. |

## 5. Mutazioni aggiunte in pbit-circuit (FC-FORGE-6)

Nuovi test in `crates/pbit-circuit/src/tests.rs`. Le varianti mutate sono attive solo sotto `cfg(test)`: il circuito di produzione è invariato e i vettori golden passano.

| Mutante | Testimone d'attacco | Circuito reale | Mutante |
|---|---|---|---|
| C4 rimosso | spesa di una nota da 1000 mai creata | insoddisfatto | soddisfatto |
| C11 rimosso | MINT da 100 che dichiara un altro `asset_pub` | insoddisfatto | soddisfatto |
| C13 rimosso | stessa nota da 63 usata due volte → 100 + 26 | insoddisfatto | soddisfatto |
| C14 rimosso | record a valore zero | insoddisfatto | soddisfatto |

Totale `cargo test --release -p pbit-circuit --lib --locked`: **19/19** [REPL `logs/pbit-circuit-mutations.log`].
