# Revisione indipendente di E2 (cifratura verificata nel circuito), revisore B

Data: 2026-12-19 UTC.

Oggetto:
- `research/D-crypto/e2/src/{lib,tests,main}.rs`;
- `research/D-crypto/relation-draft.md` §12 (proposta v0.2).

Metodo:
- lettura riga per riga di `lib.rs` e `tests.rs`;
- lettura della allocazione `EdwardsVar` in `ark-r1cs-std 0.6.0` (`groups/curves/twisted_edwards/mod.rs`, righe 566–640);
- cinque attacchi pratici su una copia con nome univoco (`scratchpad/B-review-E2-1797698226`), con test aggiunti **solo alla copia**: codice in `logs/review-E2/review_b_tests.rs`, esito in `logs/review-E2/e2-tests-with-review_b.log`;
- suite completa nella copia: **10/10**, cioè i 5 test di D e i miei 5. File di D non modificati.

## 1. Risposte alle domande

**1. Vincolo di D su C1' (`PK_own = [ivk]·B` per gli input).**

È corretto ed è necessario. Se `PK_own` fosse un testimone libero, una nota `owner = H_ADDR(auth_Bob, PK_Eve)` sarebbe spendibile da Bob con l'apertura data fuori catena: si tornerebbe al caso E0, che E2 vuole eliminare. D lo dimostra con `mismatched_auth_and_key_is_unspendable` (eseguito, verde).

**Ma l'attacco non è chiuso del tutto** (E2-1, RB1). Il circuito ammette `ivk_own = 0` e `PK_j = identità`. Una nota `owner = H_ADDR(auth_Bob, O)`:
- è dimostrabile;
- è spendibile da Bob da solo, con `ivk_own = 0`;
- è decifrabile da **chiunque**, perché `S = [esk]·O = O` è pubblico;
- non viene trovata dalla scansione standard di Bob (§12.3, `S = [ivk_Bob]·epk`).

Il vincolo non introduce altri attacchi: `ivk_own` ha 251 bit con booleanità imposta, quindi il testimone è unico per `PK_own`.

**2. Testimoni unici e controlli di curva.**
- `esk` e `ivk` sono a 251 bit con booleanità imposta, < 2^251 < l: rappresentazione unica.
- `epk = [esk]·B` a base fissa, vincolato agli input pubblici `x[10]` e `x[11]`.
- `PK_j` passa per `EdwardsVar::new_witness`. arkworks **non rifiuta** un punto fuori dal sottogruppo: lo **proietta** sulla parte di ordine primo (moltiplica nativamente per l'inverso del cofattore, poi nel circuito per il cofattore). Ne segue:
  - un `PK_j` di ordine piccolo diventa l'identità: owner e ciphertext calcolati sul punto originale non coincidono e la prova è insoddisfacibile (RB2);
  - **l'identità invece è ammessa** (E2-1).
- `epk ≠ identità` è controllato solo in V2, non nel circuito: `esk = 0` è dimostrabile (RB3, E2-2).

**3. Cifratura (PRF Poseidon in modalità contatore, senza MAC).**
- Cosa garantisce [INF]: segretezza IND-CPA dei pad, se Poseidon con chiave `k_j = H_KDF(S_j, j)` è una PRF e vale DDH su Jubjub con esponenti a 251 bit (come `ivk` in Sapling [MEM-non verificato]).
- Integrità: non serve un MAC. `ct` è un input pubblico vincolato dalla prova, e il destinatario ricontrolla `cm`. Un ciphertext alterato rende la prova invalida; uno valido si apre solo per l'`owner` di quel cm.
- Due ciphertext di valori diversi, senza la chiave, **non sono distinguibili**: `ct_{j,0} = v + pad` con pad uniforme in F.
- Il pad dipende da j, quindi due output allo stesso destinatario nello stesso record hanno pad diversi (RB4).
- Se lo stesso `esk` è riusato per lo stesso destinatario e lo stesso j, il pad si ripete e la differenza dei valori diventa pubblica (RB5, E2-3).
- Mancano un argomento formale e la revisione di un crittografo (già dichiarato da D).

**4. Tag, ordine degli input pubblici, M.**
- I tag 9 (ADDR, arità 3), 10 (KDF, arità 3) e 11 (ENC, arità 2) sono disgiunti da 1–8. Il test di D conferma che i tag 1–8 coincidono con pbit-core.
- Ordine dei 18 input pubblici: i 10 della v0.1, poi `epk.x, epk.y, ct00, ct01, ct10, ct11, ct20, ct21`. È identico fra `CircuitE2` (`x[10..17]`) e `public_inputs()`; D verifica che ciascuno dei 18, alterato, venga rifiutato.
- Togliere `epk` e `ct` da M è corretto: sono input pubblici, quindi Groth16 li vincola.
- Va scritto esplicitamente che nel record v1 i 6 elementi di `ct` devono avere codifica canonica (< r) in V2 (E2-5).

## 2. Attacchi pratici [REPL]

| Id | Attacco | Esito |
|---|---|---|
| RB1 | output con `auth_Bob` e `PK_j = O` (identità) | **prova valida**. Bob non la trova con la scansione standard. Chiunque decifra 37 con `S = O`. Bob la spende con `ivk_own = 0` (circuito soddisfatto) |
| RB2 | `PK_j = (0, −1)`, ordine 2 | insoddisfacibile: la proiezione arkworks dà O, e l'owner nativo non coincide |
| RB3 | `esk = 0`, quindi `epk = O` | **circuito soddisfatto**. `epk_from_bytes` lo rifiuta (V2); chiunque decifra |
| RB4 | ciphertext dell'output 0 scambiato con quello dell'output 1 | insoddisfacibile, `verify` = false; i pad per j = 1 e j = 2 differiscono |
| RB5 | stesso `esk` in due record verso lo stesso destinatario, stesso j | `ct_A − ct_B = v_A − v_B = 25`: two-time pad |

## 3. Rilievi

| Id | Gravità | Rilievo | Correzione |
|---|---|---|---|
| E2-1 | **media** | Recipient key = identità ammessa (RB1). Smentisce in pratica l'enunciato §12.4 contro mittenti ostili. Bob riceve una nota che può spendere ma che il suo wallet non trova, e il cui importo è pubblico: è il caso "spendibile ma non trovabile" che E2 doveva eliminare | Nel circuito: `PK_j.x · inv_j = 1` per ogni output e `PK_own.x · inv = 1` per gli input (in Edwards l'identità è (0, 1); dopo la proiezione nel sottogruppo, x = 0 ⇔ identità). Costo: 4 vincoli. Aggiungere RB1 come test di regressione |
| E2-2 | bassa | `esk = 0` dimostrabile (RB3); lo ferma solo V2 | `epk.x · inv = 1` nel circuito (1 vincolo), come difesa in profondità |
| E2-3 | bassa | Il riuso di `esk` è un two-time pad (RB5). La regola §8.5.9 dice MUST NOT, ma dipende dalla RNG del wallet | Derivare `esk` in modo deterministico e unico, per esempio `esk = int_LE(HMAC(KDF("esk"), nf_0 ‖ nf_1)) mod 2^251` (≠ 0): i nullifier sono unici per record, quindi `esk` non si ripete mai |
| E2-4 | informativa | `EdwardsVar::new_witness` proietta sul sottogruppo invece di rifiutare (RB2). È sicuro qui, ma va saputo | Documentarlo in §12.2. Il decoder dell'indirizzo (§3.4) rifiuta già `PK` fuori dal sottogruppo |
| E2-5 | informativa | Canonicità dei 6 elementi di `ct` nel record v1 | Scriverla in V2 |
| E2-6 | informativa | Argomento di sicurezza informale (IND-CPA con DDH a esponenti corti e PRF Poseidon) | Revisione crittografica prima del freeze |
| E2-7 | compromesso | +73,6% vincoli; prova ×1,7; proving key 11,3 MB; scansione ×20 (332 µs per record: ~5,5 min per 10^6 record su un core); −19 vB per pagamento | Decisione di prodotto: G2 contro mittenti ostili, in cambio di prova e scansione più lente |

## 4. Giudizio

**Adottabile con modifiche.** La costruzione è corretta nell'impianto: legame ciphertext–commitment nel circuito, vincolo di D sugli input, ordine degli input pubblici, tag disgiunti. Prima della v0.2 servono tre cose:
- E2-1: vietare l'identità per `PK_j` e `PK_own` nel circuito;
- E2-2: `epk ≠ identità` nel circuito;
- E2-3: `esk` deterministico.

Tutte e tre sono vincoli o regole a costo trascurabile, da accompagnare con RB1 e RB3 come test di regressione. E2-7 resta una scelta del coordinatore.

## 5. Seconda verifica (2026-12-19)

Versione nuova di `research/D-crypto/e2/`, copiata in `scratchpad/B-review-E2v2-1797698831`. RB1–RB5 riscritti per la nuova API (`derive_esk`) e rieseguiti: codice in `logs/review-E2/review_b2_tests.rs`, esito in `logs/review-E2/e2v2-tests-with-review_b2.log`. Suite completa nella copia: **13/13**, cioè gli 8 test di D e i miei 5. I doctest falliscono solo perché `rustdoc` non è nel PATH, non per il codice.

| Id | Prima | Ora | Esito |
|---|---|---|---|
| RB1 | `PK_j = O` dimostrabile; spesa con `ivk_own = 0` riuscita | output con `PK_j = O`: insoddisfacibile, `prove` fallisce. Nota `(auth_Bob, O)` messa direttamente nell'albero: non spendibile con `ivk_own = 0` | **chiuso** (E2-1) |
| RB2 | insoddisfacibile | insoddisfacibile | invariato |
| RB3 | `esk = 0` dimostrabile | insoddisfacibile nel circuito | **chiuso** (E2-2) |
| RB4 | rifiutato | rifiutato | invariato |
| RB5 | two-time pad con riuso manuale | con `derive_esk` due record diversi hanno `esk` diversi (nessuna differenza di valori visibile). Lo stesso trasferimento, ridimostrato, ottiene lo stesso `esk` e gli stessi ciphertext. Il riuso manuale resta un two-time pad, come è inevitabile | **chiuso per i wallet conformi** (E2-3) |

Lettura del codice nuovo [CODE]:
- `nonzero(x)`, cioè `x·inv = 1`, è applicato a `PK_own.x`, ai tre `PK_j.x` e a `epk.x`.
- Dopo la proiezione di `EdwardsVar` sul sottogruppo, x = 0 equivale all'identità.
- Il suggerimento (hint) per l'inverso usa la x nativa del punto fornito. Per un punto fuori dal sottogruppo può differire dalla x proiettata, ma questo fa solo fallire la prova del prover disonesto: nessun effetto sulla soundness.

**`esk` fuori dal circuito: scelta corretta.**
- Un mittente ostile conosce già i plaintext e può pubblicarli quando vuole. Imporre la derivazione nel circuito non toglie quindi a un mittente ostile nessuna capacità di far trapelare dati.
- La regola protegge i mittenti onesti da una RNG difettosa, ed è quello che serve.
- La derivazione con HMAC-SHA512 nel circuito sarebbe molto costosa. Una variante Poseidon verificabile (`esk = H(nsk, nf, cm)` troncato a 251 bit, circa 255 vincoli più una permutazione) è possibile, ma non porterebbe guadagni di sicurezza.
- Includere i `cm` nella formula è corretto: due trasferimenti diversi con gli stessi input non condividono `esk`.
- La chiave HMAC è `nsk`, con dominio separato `"PBIT/v0/esk"`: va bene.

**Verdetto finale: adottabile per la v0.2.**
- Le correzioni E2-1, E2-2 ed E2-3 sono applicate e i test di regressione sono verdi.
- E2-4 ed E2-5 sono documentati.
- Restano aperti, già dichiarati:
  - l'argomento IND-CPA formale (E2-6), da far rivedere a un crittografo prima del freeze;
  - il compromesso di costo (E2-7), che è una scelta del coordinatore.
