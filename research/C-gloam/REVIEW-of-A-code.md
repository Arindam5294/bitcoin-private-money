# Revisione indipendente del codice di A: `pbit-btc` e `pbit-relayer` (C, 2026-12-17)

**Perimetro:** `crates/pbit-btc/src/{envelope,block,publish,rpc,lib}.rs` e `crates/pbit-relayer/src/{lib,main}.rs`, letti come si trovavano nel workspace il 2026-12-17. Il confronto è con la spec DRAFT 0.5, §7 e §8.2. Nessun file di A è stato modificato.

**Come ho fatto gli attacchi:**
- su una copia dello scratchpad con nome univoco (`ws-reviewA-1797506517`), con target e lock propri;
- con uno strumento di attacco che usa solo le funzioni pubbliche di `pbit-btc` (`CommitInfo::for_leaf`, `fund_outputs`, `build_signed_reveal`, `submit_pair`) e una build del wallet con anchor a 1 conferma;
- su un nodo regtest mio (rpc 18503, `-listen=0 -connect=0`, chain verificata, fermato all'altezza 157);
- contro i binari reali `pbit-relayer` e `pbit-ledger`.

Log in `logs/review-A-code/`.

## Risultati degli attacchi pratici

| # | Attacco | Atteso | Osservato `[REPL]` | Esito |
|---|---|---|---|---|
| 1a–d | Record **valido** pubblicato in foglie non canoniche: (a) `OP_0` come versione invece di `OP_PUSHBYTES_1 0x00`; (b) chunk da 50 B con `OP_PUSHDATA1`; (c) chunk da 100 B con `OP_PUSHDATA2`; (d) `OP_NOP` dopo `OP_ENDIF` | Core le accetta, il lettore le ignora | Tutte e 4 inoltrate come package standard e minate (3 conferme). Ledger invariato: 14 nullifier prima e dopo; il pagamento resta in attesa | **OK** |
| 1-controllo | Stesso record in foglia canonica | Applicato | Nullifier da 14 a 16; Carla da 10 a 12 | **OK** |
| 2a | Nota di fee intestata a un altro "relayer" | Rifiuto | `record refused: FeeNoteUnreadable` | **OK** |
| 2b | Nota di fee al relayer giusto, ma sotto `min_fee` | Rifiuto | `FeeTooLow { got: 0, min: 1 }` | **OK** |
| 2c | Record con nullifier già spesi on-chain | Rifiuto | `Ledger(NullifierSpent)` | **OK** |
| 2d | Stesso record reinviato mentre la prima pubblicazione è ancora nel mempool | Rifiuto, o almeno nessuna doppia spesa BTC | **Accettato e ripubblicato.** Due carrier minati nel blocco 157: un record accettato, l'altro `NullifierSpent`. Il relayer paga due volte le fee BTC | **Difetto R-2** |
| 3 | Record "M" con anchor sul blocco in testa (1 conferma), nello stesso batch di un record onesto "H" (anchor a 3 conferme); reorg del blocco di anchor **dopo** la pubblicazione | H deve restare valido | Batch minato a 153; il ledger rifiuta **entrambi**, `BatchProof` su `:0:0` (H) e `:0:1` (M). Dopo il reorg il controllo del relayer rifiuta M (`BadProof`); H ripubblicato da solo viene applicato | **Difetto R-1** |

## Difetti e correzioni

| ID | Gravità | Dove | Difetto | Correzione proposta |
|---|---|---|---|---|
| **R-1** | **Media** (vivacità: nessun furto, ma pagamenti altrui annullati) | `pbit-relayer` `select_batch`/`check_record`, combinato con spec §8.2 punto 3 (batch "tutto o niente") | Un record ancorato a un blocco poco profondo che viene riorganizzato **dopo** la trasmissione fallisce V7 (`ext_hash` contiene `anchor_block_hash`). V0–V6 non lo vedono, quindi l'intero batch è nullo e i record degli altri utenti vanno ripubblicati. Il relayer accetta anchor a 1 conferma (`precheck` a `tip+1`). Riprodotto (attacco 3) | Relayer: mettere in un batch condiviso solo record con anchor profondo almeno 6 blocchi (gli altri da soli); dichiarare il rischio nella risposta di `submit`. Spec, per B e coordinatore: se il batch fallisce, verificare i record **singolarmente** e annullare solo quelli che falliscono. Il costo resta sotto il criterio D di ≤ 10 µs/vB: 1,39 ms per un record di ~166 vB di witness ≈ 8,4 µs/vB `[INF]` |
| **R-2** | Bassa-media (DoS sul BTC del relayer) | `pbit-relayer` `Submit`/`Publish` | Il ledger del relayer vede solo i blocchi. Un record già pubblicato ma non confermato supera di nuovo `precheck` e viene ripubblicato a ogni reinvio: chiunque possa inviare può far pagare al relayer più fee BTC per la stessa nota di fee | Tenere l'insieme dei nullifier pubblicati e non ancora confermati (oggi `published.jsonl` salva solo `nf0`: salvarli entrambi) e rifiutare finché non sono confermati o il record non scade. In più, controllare il mempool |
| **R-3** | Bassa (CPU) | `pbit-relayer` `check_record` | La prova Groth16 (~1,4 ms) è verificata **prima** della nota di fee (ECDH + AEAD, ~50 µs). Così un record non indirizzato a questo relayer costa la verifica completa | Ordine: decodifica → nota di fee e `min_fee` → `precheck` → prova |
| **R-4** | Bassa (operativa) | `pbit-relayer` `Ctx::open` | Dopo il cambio di formato dello stato del ledger (Δ5, campo `nf_acc`), il relayer non si avvia più: `missing field nf_acc`. Non c'è un ripiego che risincronizzi da `activation_height`. L'ho aggirato ricostruendo solo `ledger.json` con `pbit-ledger sync` | Se `Ledger::load` fallisce, ricostruire dal manifest e dalle VK salvate nella directory di stato (già presenti: `vk/<i>.bin`, ma manca il manifest: salvarlo in `init`) |
| **R-5** | Bassa (operativa) | `pbit-relayer` `Publish`, `pbit-btc` `submit_pair` | In modalità sequenziale, se il commit è trasmesso e il reveal fallisce, `publish_with` restituisce errore e **non registra** l'outpoint del commit. Per `recover_commit` servono outpoint, payload e indice di chiave, e non c'è un comando di recupero nel relayer | Scrivere in `published.jsonl` (o in `pending.jsonl`) commit txid, vout, indice di chiave e hash del payload **prima** di inviare il reveal; aggiungere `pbit-relayer recover` |
| **A-1** | Bassa | `pbit-btc` `publish` (firma del piano) | Il pavimento V-1 è fisso a `V0_MIN_CARRIER_FEERATE = 1.0`, non letto dal manifest. Un manifest con `min_carrier_feerate` > 1 renderebbe `publish` permissivo: record minati e ignorati, fee persa. Il relayer usa correttamente `publish_with` con il valore del manifest; il wallet C controlla per conto suo | Rendere il pavimento un parametro obbligatorio di `publish`, oppure deprecare `publish` a favore di `publish_with` |
| **A-2** | Informativa | `pbit-btc` `extract_envelopes` | Il lettore prende il penultimo elemento del witness di **qualsiasi** input, anche non taproot. Su P2WSH quell'elemento non è coperto da alcun impegno, ma il consenso limita ogni elemento a 520 B, e un record ne occupa almeno 664: non sfruttabile oggi `[INF]` | Per chiarezza, nella spec e nel codice: richiedere prevout P2TR e foglia di versione `0xc0` (i prevout sono già in `CarrierTx`) |
| **A-3** | Informativa | `pbit-btc` `btc_value_to_sat` | Conversione da `f64`: esatta fino a 21 M BTC (errore < 0,5 sat), e comunque confrontata con il `fee` del nodo | Nessuna |

## Conformità a spec 0.5 §7 (lettura del codice `[CODE]`, più gli attacchi sopra)

| Requisito | Esito |
|---|---|
| Foglia esatta `<32> OP_CHECKSIG OP_0 OP_IF "PBIT" 0x00 <push>* OP_ENDIF`, niente dopo | conforme (`parse_envelope_leaf`; attacco 1d) |
| Un envelope per input, in ordine di input | conforme (`extract_envelopes`) |
| Push canonici per lunghezza; niente `OP_0`/`OP_n` per i dati; niente push vuoti; `OP_PUSHDATA4` mai | conforme (`canonical_push_op`; attacchi 1a–c) |
| Annex: input saltato | conforme |
| Chiave interna = chiave di firma (Δ3) | conforme (`CommitInfo::for_payload`); `recover_commit` per key path con tweak e radice della foglia |
| Controllo OP_SUCCESS nell'encoder | conforme (`leaf_is_safe` + `assert!`; tabella BIP342 testata) |
| `fetch_block`: fee = Σprevout − Σoutput confrontata con il `fee` del nodo; vsize = ceil(weight/4) confrontata con il nodo | conforme. La V-1 del ledger usa `fee < min × vsize` in interi; la fee del reveal è `ceil(vsize × feerate)` con firma fittizia di dimensione esatta, quindi rispetta sempre il pavimento |
| Relayer: verifica individuale prima del batch, nota di fee legata a owner/asset/valore, pavimento dal manifest, record già speso rifiutato, nullifier disgiunti e ordine della coda nel batch | conforme, tranne R-1, R-2 e R-3 |

## Giudizio

`pbit-btc` è **solido** per lettore, encoder e calcolo di fee e vsize: nessun difetto con conseguenze, solo A-1 e A-2. `pbit-relayer` fa correttamente i controlli richiesti, ma ha due difetti economici e di vivacità dimostrati su regtest:
- R-1: un batch può essere annullato da un record ancorato a un blocco poco profondo, se c'è un reorg dopo la trasmissione;
- R-2: il relayer ripubblica (e ripaga) un record ancora nel mempool.

Prima dell'accettazione finale servono R-1 e R-2. R-1 tocca anche la spec (§8.2 punto 3).
