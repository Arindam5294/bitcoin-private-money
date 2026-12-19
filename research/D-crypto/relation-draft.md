# Relazione R_transfer v0 — bozza per revisione indipendente

Autore: agente D. Data: 2026-12-16 (UTC). Stato: **bozza**. Deve essere rivista da un agente diverso da D prima di qualsiasi uso.

**Cosa esiste oggi**
- Un prototipo di misura in `bench/ark-bls12-381/src/main.rs`, che usa arkworks 0.6 e Groth16 su BLS12-381.
  - Implementa C1–C12 di questo documento.
  - Prova lo scenario 100 → 37/63 → 12/25.
  - Rifiuta proof e input pubblici alterati [REPL, `logs/ark-bls12-381-all.log`].
- Una seconda codifica in circom, in `bench/circom/circuits/`. Differisce per la separazione di dominio, vedi §10, e gira su BN254, curva esclusa.

**Cosa non esiste**
- Una specifica dei byte del record. Spetta a B (`ledger/`). Questo documento fissa solo ciò che il ledger deve passare al verificatore.
- Un audit.
- Parametri Poseidon congelati. La §1.2 elenca gli obblighi aperti.

---

## 0. Scopo e convenzioni

R_transfer è la relazione NP dimostrata da ogni trasferimento schermato con 2 input e 2 output. Usa un solo asset per transazione e valori interi a 64 bit.

Lo stesso circuito copre i quattro casi d'uso, distinti solo dai valori pubblici:
- **emissione o deposito**: `v_pub_in > 0`;
- **pagamento**: `v_pub_in = v_pub_out = 0`;
- **riscatto o distruzione**: `v_pub_out > 0`;
- **combinazioni** dei tre casi precedenti.

Le commissioni BTC non fanno parte della relazione. Le paga la transazione Bitcoin che pubblica il record.

Notazione:
- `F` è il campo scalare di BLS12-381, con `r = 0x73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000001` e `log2 r ≈ 254,857` [REPL `logs/field-facts.log`].
- Ogni elemento di `F` si serializza in 32 byte. La codifica è **canonica** solo se l'intero è `< r`.
- `[a, b)` indica un intervallo di interi.
- `≡` indica l'uguaglianza in `F`.

## 1. Primitive

### 1.1 Hash con separazione di dominio

`H_tag(x_1, …, x_n)` è la permutazione Poseidon con queste caratteristiche:
- larghezza `t = n + 1` su `F`;
- S-box `x^5`. La scelta è valida perché `gcd(5, r−1) = 1` [REPL `logs/field-facts.log`, calcolo Python];
- `R_F = 8`;
- `R_P` = 56 (t=2), 57 (t=3), 56 (t=4), 60 (t=6), secondo la tabella di circomlib [CODE circomlib@2.0.5 `poseidon.circom` riga 75].

Funzionamento:
- Lo stato iniziale è `(tag, x_1, …, x_n)`: il **tag occupa l'elemento di capacità**.
- Si applica una sola permutazione.
- L'output è l'elemento di stato di indice 1.

Il circuito non spende vincoli per i tag.

| tag | nome | uso |
|---|---|---|
| 1 | `AK` | `ak = H_AK(ask)` |
| 2 | `NK` | `nk = H_NK(nsk)` |
| 3 | `OWN` | `a_pk = H_OWN(ak, nk)` |
| 4 | `CM` | commitment di nota |
| 5 | `NF` | nullifier |
| 6 | `RHO` | `rho` degli output |
| 7 | `MT` | nodo Merkle |
| 8 | `ASSET` | identificatore di asset |

### 1.2 Parametri Poseidon: obblighi aperti per il revisore

- Il prototipo genera costanti e MDS con `find_poseidon_ark_and_mds` di ark-crypto-primitives 0.6.1, che usa la Grain LFSR, con `skip_matrices = 0` [CODE ark-crypto-primitives-0.6.1 `src/sponge/poseidon/traits.rs` righe 105–146].
- Quella funzione **non esegue** i tre test di sicurezza sulla MDS descritti nello script di riferimento. Il commento nel codice li elenca, ma il codice non li applica.
- Prima del congelamento occorre:
  1. generare i parametri con lo script di riferimento `generate_parameters_grain.sage`, o con uno equivalente verificato;
  2. confrontarli byte per byte;
  3. pubblicarli nel manifest (G5).
- Alternativa da valutare: Poseidon2, oppure parametri già pubblicati per BLS12-381, come quelli usati da Filecoin [MEM-non verificato].

### 1.3 Altre primitive (fuori circuito)

- SHA-256, per `ext_hash`, §5.
- ECDH e AEAD per la cifratura delle note, §8.

## 2. Chiavi, indirizzi, note

### Chiavi

Dal seed (BIP-39 o equivalente) si derivano con derivazione hardened:
- `ask ∈ F`, chiave di autorizzazione alla spesa;
- `nsk ∈ F`, chiave del nullifier;
- `ivk_enc`, chiave di cifratura: scalare secp256k1 nella variante base, scalare Jubjub nella variante VE.

`ask` e `nsk` vanno ottenuti riducendo **512 bit** mod `r`, per evitare bias. La derivazione esatta e la compatibilità con BIP-352 sono in REPORT §6.

Chiavi derivate:
```
ak   = H_AK(ask)
nk   = H_NK(nsk)
a_pk = H_OWN(ak, nk)                       (variante base)
a_pk = H_OWN(H_AUTH(ak, nk), PK.x, PK.y)   (variante VE, §8.3)
```

### Capacità per ruolo

| materiale | può |
|---|---|
| `(ask, nsk, ivk_enc)` | spendere |
| `(ak, nk, ivk_enc)` = full viewing key | vedere entrate e uscite (calcola i nullifier), ma non spendere |
| `(a_pk, ivk_enc)` | vedere solo le entrate |

### Indirizzo

`addr = (a_pk, PK_enc)`, con `PK_enc = ivk_enc·G`. Il payload è di 64–65 byte.

### Nota

`n = (owner, v, asset, rho, rcm)`, con:
- `owner ∈ F`, cioè l'`a_pk` del destinatario;
- `v ∈ [0, 2^64)`;
- `asset ∈ F`;
- `rho ∈ F`;
- `rcm ∈ F`, scelto in modo uniforme.

Commitment:
```
cm = H_CM(owner, v, asset, rho, rcm)
```

### Identificatore di asset

`asset = H_ASSET(id)`, dove `id` è l'identificatore canonico dell'asset ridotto in `F`. Il formato di `id` è fissato dal ledger: per esempio l'inscription ID di genesi del nuovo asset, oppure il RuneId.

### Albero

- Binario, profondità 32.
- Le foglie sono i `cm` in ordine di ledger: altezza, poi posizione della transazione, poi posizione del record, poi indice dell'output.
- La foglia vuota è `0`.
- Un nodo è `H_MT(left, right)`.
- `anchor` è la radice dopo un blocco completamente processato.

### Nullifier

```
nf = H_NF(nk, cm)
```

### rho degli output del trasferimento con nullifier `nf_0, nf_1`

```
rho_j = H_RHO(nf_0, nf_1, j)   per j ∈ {0, 1}
```

## 3. Statement

### Input pubblici, in quest'ordine (9 elementi)

```
x = (anchor, nf_0, nf_1, cm_out_0, cm_out_1, v_pub_in, v_pub_out, asset_pub, ext_hash)
```

### Testimone privato

```
w = (ask, nsk, asset,
     per i ∈ {0,1}: v_in_i, rho_in_i, rcm_in_i, pathBits_i[32], siblings_i[32],
     per j ∈ {0,1}: owner_out_j, v_out_j, rcm_out_j)
```

`owner` degli input non è un testimone separato: è `a_pk`, derivato da C1. Due input della stessa transazione hanno quindi lo stesso proprietario. È un limite della v0, vedi §9.

## 4. Vincoli

Ogni vincolo è un'uguaglianza in `F`. Il costo è misurato nel prototipo arkworks, dove il totale è **18.833** vincoli R1CS [REPL]. I costi parziali sono [INF] dalla struttura.

- **C1 — derivazione chiavi.**
  - `ak = H_AK(ask)`, `nk = H_NK(nsk)`, `a_pk = H_OWN(ak, nk)`.
  - Costo: 3 permutazioni.

- **C2 — intervallo degli input** (per i).
  - Esistono 64 bit `b_k` con `b_k·(b_k − 1) = 0` e `v_in_i = Σ b_k 2^k`.
  - Costo: 64 vincoli.

- **C3 — apertura** (per i).
  - `cm_in_i = H_CM(a_pk, v_in_i, asset, rho_in_i, rcm_in_i)`.

- **C4 — appartenenza** (per i).
  - `root_i` si calcola da `cm_in_i`. A ogni livello `k`:
    - il bit `pathBits_i[k]` è booleano;
    - `left = cur + bit·(sib − cur)`;
    - `right = cur + sib − left`;
    - `cur ← H_MT(left, right)`.
  - Poi `(root_i − anchor)·real_i = 0`, con `real_i = 1 − IsZero(v_in_i)`.
  - Un input con `v = 0` è un **dummy**: non serve che sia nell'albero.

- **C5 — nullifier** (per i).
  - `nf_i ≡ H_NF(nk, cm_in_i)`.

- **C6 — intervallo degli output** (per j).
  - Come C2, su `v_out_j`.

- **C7 — rho degli output** (per j).
  - `rho_j = H_RHO(nf_0, nf_1, j)`.

- **C8 — commitment degli output** (per j).
  - `cm_out_j ≡ H_CM(owner_out_j, v_out_j, asset, rho_j, rcm_out_j)`.

- **C9 — intervallo dei valori pubblici.**
  - Come C2, su `v_pub_in` e su `v_pub_out`.

- **C10 — conservazione.**
  - `v_in_0 + v_in_1 + v_pub_in ≡ v_out_0 + v_out_1 + v_pub_out`.

- **C11 — rivelazione dell'asset.**
  - `(asset − asset_pub)·(v_pub_in + v_pub_out) = 0`.

- **C12 — uso di `ext_hash`.**
  - `ext_hash² = e` per una variabile ausiliaria `e`.
  - Groth16 vincola comunque ogni input pubblico tramite `IC_i`. Il vincolo esplicito evita di dipendere da come un backend tratta gli input non usati, che è un problema noto nei backend circom.

**Variante VE** (cifratura verificata, §8.3): aggiunge C13–C15 e sostituisce C1 con C1'.

### Aritmetica e overflow

Ogni addendo di C10 è vincolato a `[0, 2^64)` da C2, C6 e C9. Quindi:
- entrambi i membri sono interi in `[0, 3·2^64)`;
- `3·2^64 < r` [REPL];
- l'uguaglianza in `F` coincide con l'uguaglianza tra interi, e non c'è wrap modulare.

In C11, `v_pub_in + v_pub_out ∈ [0, 2^65)` è un intero non negativo. È zero in `F` se e solo se entrambi i valori sono zero, quindi l'asset resta nascosto se e solo se nessun valore pubblico si muove.

Il conteggio dei bit è esatto: C2 non usa la decomposizione a 255 bit, che richiederebbe un controllo di aliasing. Usa 64 bit con ricomposizione lineare, che è unica perché `2^64 < r`.

## 5. Legame con il messaggio autorizzato

```
ext_hash = int_BE(SHA-256("PBIT/v0/ext" ‖ M)) con i 3 bit alti azzerati   (< 2^253 < r)
```

### Campi di M

`M` è la serializzazione canonica, definita da B, di tutto ciò che il record contiene o implica e che **non** è già un input pubblico:

| # | campo |
|---|---|
| 1 | magic di rete (`regtest`, …) |
| 2 | versione del protocollo |
| 3 | `vk_id`, cioè l'hash della VK, che identifica la versione del circuito |
| 4 | riferimento all'anchor, se il record lo codifica per altezza |
| 5 | `epk` e ciphertext di ciascun output |
| 6 | view tag |
| 7 | commissione interna dichiarata e suo beneficiario, se previsti |
| 8 | destinazione del riscatto se `v_pub_out > 0` (scriptPubKey Bitcoin o identificatore di claim) |
| 9 | memo |

### Regole

- Il **validatore ricalcola** `ext_hash` dal record e dalle proprie costanti di rete. Non lo legge dal record.
- Un record copiato su un'altra rete, o con un ciphertext o una destinazione alterati, produce un `ext_hash` diverso. La prova quindi non verifica.

### Perché basta un input pubblico

Il prototipo **misura** che modificare uno qualsiasi dei 9 input pubblici fa fallire la verifica. Il risultato è 9/9 per ciascuna delle 3 transazioni [REPL].

Groth16 è malleabile solo nella prova: la si può ri-randomizzare per **lo stesso** statement.

**Fonte primaria.** K. Baghery, M. Kohlweiss, J. Siim, M. Volkhov, "Another Look at Extraction and Randomization of Groth's zk-SNARK", IACR ePrint 2020/811 (ultima revisione 2020-10-06). Abstract letto da D il 2026-12-17, copia in `logs/eprint-2020-811.html` [TEAM].
- L'abstract definisce una nozione più debole di simulation-extractability "that allows proof randomization, while guaranteeing statement non-malleability" e afferma "it is already achievable by Groth16".
- **Non verificato da D:** il modello e le assunzioni esatte del teorema (per esempio modello algebrico o oracoli casuali), e le eventuali condizioni sul setup. Il corpo del paper non è stato letto.
- **Assunzione di questo protocollo.** Finché il teorema non è stato controllato nel testo, il legame `ext_hash` → record è un'**assunzione dichiarata**: nessuno, senza i testimoni, produce una prova valida per input pubblici diversi da quelli di una prova esistente.
- La ri-randomizzazione è osservata nella pratica (B, REVIEW-of-D-code R3). Per questo nessun componente deve identificare un record dai byte della prova.

Chi copia l'envelope in un'altra transazione Bitcoin esegue esattamente il trasferimento autorizzato, che è idempotente grazie ai nullifier. Non può cambiare né destinatari né importi.

### Autorità di spesa

L'autorità di spesa è la conoscenza di `ask` (C1). Non c'è una firma separata, quindi chi produce la prova deve conoscere `ask`. Le alternative sono in §9.

## 6. Controlli del validatore (fuori dal circuito, nell'ordine)

1. **V1 — formato.** Il record è decodificabile. Versione e `vk_id` sono noti: una versione ignota fa ignorare il record senza effetti. La rete è corretta.
2. **V2 — codifica canonica.** Ogni elemento di `F` nel record è `< r`. **Obbligatorio prima di qualsiasi lookup.**
   - Senza questo controllo, `nf` e `nf + r` diventano lo stesso elemento di `F` se il parser usa una conversione con riduzione, ma restano chiavi diverse nel database.
   - Comportamento delle API misurato [REPL]:
     - arkworks `Fr::from_le_bytes_mod_order(x + r)` restituisce `x` (riduzione silenziosa);
     - arkworks `Fr::deserialize_compressed(x + r)` restituisce `Err(InvalidData)` [`logs/ark-canonical-encoding.log`];
     - snarkjs 0.8.0 rifiuta `nf + r` con "Public inputs are not valid" [`logs/snarkjs-verify-ark-bls12-381.log`].
   - Il ledger deve usare solo deserializzazioni che rifiutano, e il controllo va testato.
3. **V3 — anchor.** `anchor` appartiene all'insieme delle radici accettate: radici a fine blocco della catena attiva, fino al blocco precedente.
4. **V4 — nullifier.**
   - `nf_0 ≠ nf_1`, che impedisce di usare la stessa nota due volte nello stesso record.
   - `nf_0` e `nf_1` non sono già nell'insieme, considerando anche i record precedenti dello stesso blocco.
5. **V5 — valori pubblici.**
   - Se `v_pub_in = v_pub_out = 0`, allora `asset_pub = 0` (forma canonica).
   - Se `v_pub_in > 0`, la regola di emissione di `asset_pub` deve autorizzarlo: firma dell'emittente, deposito osservato, tetto di supply. Sono regole del ledger, non del circuito.
   - Se `v_pub_out > 0`, `M` deve contenere una destinazione valida.
6. **V6 — ext_hash.** Si ricalcola `ext_hash` (§5).
7. **V7 — prova.** `Verify(vk[vk_id], x, π) = 1`.
8. **V8 — aggiornamento atomico.**
   - Si inseriscono `nf_0, nf_1`.
   - Si accodano `cm_out_0, cm_out_1`.
   - Si aggiorna la supply pubblica per asset: `S[asset_pub] += v_pub_in − v_pub_out`, che deve restare ≥ 0. È il *turnstile*, l'unico rilevatore di inflazione nascosta se un giorno la prova venisse forgiata.
   - A fine blocco si registra la radice.

## 7. Proprietà e argomento

Argomenti informali, da formalizzare in revisione.

- **Niente creazione di valore.** Segue da C2, C6, C9, C10 e dall'assenza di wrap (§4). Inoltre C11 lega ogni ingresso pubblico all'asset reale, e V5 lo autorizza.
- **Unicità del nullifier per nota.**
  - `nf` dipende solo da `nk` e `cm`.
  - `nk` è fissato da `a_pk` tramite C1, assumendo `H_OWN` resistente alle collisioni.
  - `a_pk` è fissato da `cm` tramite C3.
  - Una nota ha quindi un solo nullifier possibile, e V4 impedisce la doppia spesa.
- **Niente "Faerie Gold".**
  - Due output non possono avere lo stesso `cm`, perché i loro `rho` derivano da nullifier che il ledger garantisce unici (C7 più V4) e dall'indice `j`.
  - Il destinatario non deve verificare l'unicità.
  - Anche i nullifier dei dummy sono pubblicati e controllati.
- **Niente griefing sui nullifier altrui.**
  - Per produrre il nullifier di una nota di Bob serve `nk_Bob`. C1 lo deriva da `nsk_Bob`.
  - Chi ha solo la full viewing key conosce `nk` ma non `nsk`, quindi non può pubblicare quel nullifier.
- **Autorità.** Spendere una nota di `a_pk` richiede `ask` tale che `H_OWN(H_AK(ask), nk) = a_pk`. Senza `ask` serve una seconda preimmagine o una collisione Poseidon.
- **Dummy.** Un input con `v = 0` non richiede appartenenza all'albero e non sposta valore. Il suo nullifier è comunque pubblicato e deve essere fresco.
- **Privacy.** Groth16 su BLS12-381 è zero-knowledge perfetto, quindi la prova non rivela il testimone [MEM-non verificato].
  - `cm`, `nf` e `rho` sono output di Poseidon su input che contengono segreti uniformi (`rcm`, `nk`).
  - Restano visibili: numero di input e output (fisso, 2×2), `v_pub_*`, `asset_pub` quando c'è un valore pubblico, e l'`anchor`, che rivela un limite inferiore all'età delle note spese.

## 8. Cifratura delle note e coerenza con il commitment

### 8.1 E0 — cifratura fuori dal circuito (modello Zcash)

**Schema**
- Si usa un solo `epk` per record.
- Il segreto condiviso con l'output `j` è `S_j = ECDH(esk, PK_j)`.
- La chiave è `k_j = KDF("PBIT/v0/note", S_j ‖ epk ‖ j)`.
- Il ciphertext è `ct_j = ChaCha20-Poly1305(k_j, nonce 0, pt_j)`.

**Plaintext `pt_j`** (73 B):

| campo | byte |
|---|---|
| lead/versione | 1 |
| `v` | 8 |
| `asset` | 32 |
| `rseed` | 32 |

Da `rseed` si derivano `rcm` ed eventualmente `esk`, come in ZIP 212. `rho_j` non viaggia nel ciphertext: il destinatario lo ricalcola dai nullifier pubblici.

**Comportamento del destinatario**
- Decifra.
- Ricostruisce `cm` con `owner = a_pk` proprio e `rho_j` ricalcolato.
- Accetta la nota solo se il risultato è uguale a `cm_out_j`.

**Ciphertext illeggibile o incoerente**
- Il consenso del protocollo lo accetta: né il circuito né V1–V8 lo controllano. È lo stesso comportamento di Zcash §4.20.1 [TEAM via subagente, `logs/` e REPORT §1].
- Conseguenze:
  1. Il valore dell'output è bloccato per sempre se il mittente non rivela fuori banda `(v, rcm)`, perché nessuno può spenderlo senza l'apertura.
  2. Il destinatario non vede nulla. Il caso è indistinguibile da "pagamento mai fatto", quindi G2 vale solo verso mittenti onesti.
  3. Il mittente può affermare di aver pagato. Una prova del contrario richiede che riveli l'apertura.
  - Il valore resta comunque conservato: non c'è inflazione.

### 8.2 E1 — ciphertext legato ma non verificato

Il ciphertext è in `M`, quindi è vincolato da `ext_hash` (§5). Questo **impedisce la sostituzione** da parte di terzi, ad esempio un relayer, ma non impedisce un mittente malevolo. È lo stato della v0.

### 8.3 E2 — cifratura verificata nel circuito (variante VE)

**Modifiche**
- **C1'.** `a_pk = H_OWN(H_AUTH(ak, nk), PK.x, PK.y)`, con `PK` su una curva interna al campo: Jubjub per BLS12-381, BabyJubJub per BN254. In questo modo `owner` vincola la chiave di cifratura del destinatario.
- **C13.** `epk = [esk]·B` (base fissa). `esk` è decomposto in 253 bit.
- **C14.** `S_j = [esk]·PK_j` (base variabile) e `k_j = H_KDF(S_j.x, S_j.y, j)`.
- **C15.** `ct_j = (v_out_j + H_ENC(k_j, 0), rcm_out_j + H_ENC(k_j, 1), asset + H_ENC(k_j, 2))`. Si tratta di 3 elementi di `F`, cioè 96 B. `epk` e `ct` diventano input pubblici.

**Garanzia**
- Se un output è spendibile dal titolare di `(ak, nk, PK)`, allora quel titolare lo decifra con `ivk`.
- Così G2 vale anche contro mittenti malevoli.

**Costo misurato** con circom 2.2.3 su BN254 / BabyJubJub (curva esclusa; lo uso solo come misura strutturale):
- da 19.114 a **27.486** vincoli, cioè **+8.372 (+43,8%)**;
- gli input pubblici passano da 9 a 17 [REPL `logs/constraint-counts-O2.log`].

Su BLS12-381 / Jubjub il costo atteso è dello stesso ordine [INF]. Non è misurato.

**Vincoli della variante**
- La chiave di cifratura deve stare su Jubjub, non su secp256k1. La chiave di scan BIP-352 non è riusabile (REPORT §6).
- La costruzione "PRF Poseidon in modalità contatore", senza MAC, va rivista. L'integrità è data dal confronto con `cm`, che il circuito garantisce.

## 9. Limiti noti della v0 e alternative (da decidere)

| limite | effetto | alternativa | costo stimato |
|---|---|---|---|
| un solo `ask/nsk` per tx | non si combinano note di chiavi diverse | chiavi per input | +3 permutazioni per input [INF] |
| autorità = conoscenza di `ask` | niente prova delegata e niente hardware wallet che firmi senza provare | `rk = ak + [α]G` su Jubjub nel circuito, più firma RedJubjub fuori dal circuito (modello Sapling) | ~3–4k vincoli per input [INF]; +96 B per input (rk 32 + firma 64) |
| 2 output | la commissione interna a un relayer è pubblica (`v_pub_out`) oppure serve un terzo output | variante 2×3 | +1 `H_CM` +1 `H_RHO` +64 bit ≈ +700 vincoli [INF]; +32 B |
| nessun indirizzo diversificato | gli indirizzi di una stessa chiave sono collegabili | `a_pk_d = H(…, d)` più `PK_d` derivata | da progettare |
| un asset per tx | niente swap atomici | value commitment omomorfi per asset (MASP/ZSA) | fuori scope v0 |

## 10. Corrispondenza con i prototipi e differenze

| elemento | arkworks BLS12-381 (`bench/ark-bls12-381`) | circom BN254 (`bench/circom`) |
|---|---|---|
| separazione di dominio | tag nella capacità (§1.1), come in questa bozza | tag come **primo input** (larghezza +1) |
| vincoli (base) | 18.833 | 19.114 |
| vincoli (VE) | non implementata | 27.486 |
| scenario 100 → 37/63 → 12/25 | provato, verificato, alterazioni rifiutate | solo compilazione e setup |
| stato | riferimento per la v0 | solo conteggio strutturale (BN254 esclusa) |

## 11. Vettori di test richiesti alla revisione (F, `acceptance/`)

| vettore | esito atteso |
|---|---|
| prova valida | accettata |
| input pubblico +1 | rifiutata (misurato 9/9) |
| prova di un'altra tx | rifiutata (misurato) |
| testimone con `v_out` 38 invece di 37 | vincoli non soddisfatti (misurato) |
| `nf` duplicato tra record | V4 |
| `nf_0 = nf_1` | V4 |
| `nf + r` | V2 (snarkjs e `deserialize_compressed` rifiutano; `from_*_mod_order` accetta, quindi il ledger deve rifiutare esplicitamente) |
| anchor ignoto | V3 |
| valore `2^64` | nessun testimone |
| asset diverso tra input e output | nessun testimone, perché `asset` è unico nel circuito |
| `ext_hash` di un'altra rete | V6 e V7 |
| ciphertext alterato | V6 |
| ciphertext non decifrabile ma `ext_hash` coerente | accettato in E0/E1, impossibile in E2 |

---

## 12. Proposta v0.2: cifratura verificata nel circuito (E2)

**Stato.**
- Esperimento eseguito nel crate di ricerca `research/D-crypto/e2/`, che ha workspace e `Cargo.lock` propri. pbit-circuit di produzione non è stato toccato.
- La proposta **non è adottata**. Serve una revisione indipendente prima della decisione del coordinatore.
- Delta rispetto alla spec DRAFT 0.5.

### 12.1 Modifiche alla spec

| § | Modifica |
|---|---|
| 2.1 | Nuovi tag Poseidon (stessi parametri, larghezze 3 e 4): `ADDR = 9` (arità 3), `KDF = 10` (arità 3), `ENC = 11` (arità 2) |
| 3.2 | Nuova chiave `ivk_j = int_LE(KDF("encj")[0..32]) mod 2^251`; se vale 0, etichetta `"encj1"`. Il valore è < 2^251 < l, quindi canonico rispetto all'ordine l di Jubjub. `PK_j = [ivk_j]·B`, con B il generatore di ordine primo di Jubjub (arkworks `GENERATOR`; i test verificano che abbia ordine l). Per le note non serve più la chiave secp256k1 `ivk_enc` |
| 3.3 | `auth = H_OWN(ak, nk)` (era `a_pk`); `a_pk = H_ADDR(auth, PK_j.x, PK_j.y)` |
| 3.4 | Indirizzo v1: `0x01 ‖ auth (32 LE) ‖ PK_j (32, Jubjub compresso)` = 65 B. Il decoder verifica `auth` canonico e che `PK_j` sia sulla curva, nel sottogruppo, diverso dall'identità e codificato in modo canonico |
| 5 | R_transfer v0.2, con **18 input pubblici**: i 10 della v0.1 più `epk.x, epk.y, ct_{0,0}, ct_{0,1}, ct_{1,0}, ct_{1,1}, ct_{2,0}, ct_{2,1}`. Vincoli C1–C14 della v0.1 più E1–E5 (§12.2) |
| 6.2 | Record versione `0x01`. `epk` (33 B secp256k1) e `ct_0..2` (3 × 89 B) diventano `epk_j` (32 B, Jubjub compresso) e 6 elementi di F (192 B). TRANSFER **588 B**, contro 664 |
| 6.3 | M non contiene più `epk` e `ct`: sono input pubblici, quindi già vincolati dalla prova |
| 6.4 | Sostituita da §12.3 (cifratura in campo, senza AEAD). `rcm` viaggia cifrato direttamente, senza `rseed` |
| 8.2 V2 | `epk_j` deve decodificarsi in modo canonico, stare sulla curva e nel sottogruppo di ordine primo, ed essere diverso dall'identità. Questo vale anche nel circuito (E2-2). **I 6 elementi di `ct` devono avere codifica canonica (< r)**, come `nf` e `cm` (B E2-5) |

### 12.2 Vincoli aggiunti (implementati in `e2/src/lib.rs`, `CircuitE2`)

- **E1 (C1').**
  - Per gli input: `PK_own = [ivk_own]·B`, ricalcolato nel circuito da 251 bit canonici. `a_pk = H_ADDR(H_OWN(ak, nk), PK_own)`.
  - Per ogni output j: `owner_j = H_ADDR(auth_j, PK_j)`, con `PK_j` allocato con controllo di appartenenza alla curva.
  - **Proiezione (B E2-4).** `EdwardsVar::new_witness` **non rifiuta** un punto fuori dal sottogruppo di ordine primo. Alloca `P·h⁻¹` e lo moltiplica per il cofattore h = 8, cioè **proietta** il testimone sul sottogruppo. L'`owner` è calcolato sulle coordinate proiettate. Un `PK` fuori sottogruppo nel testimone non può quindi coincidere con l'`owner` calcolato nativamente (B, RB2, insoddisfacibile). Il decoder dell'indirizzo (§3.4) rifiuta comunque questi punti.
  - **Non identità (B E2-1).** `PK_own.x · inv = 1` e `PK_j.x · inv = 1` per i tre output. In forma di Edwards x = 0 solo per (0, 1) = O e (0, −1), che ha ordine 2. Dopo la proiezione, quindi, x = 0 se e solo se il punto è O. In questo modo `ivk_own = 0` e `PK_j = O` sono rifiutati. Senza questo vincolo era possibile l'attacco RB1: una nota `H_ADDR(auth_Bob, O)` risultava spendibile da Bob, leggibile da chiunque e invisibile alla scansione di Bob.
- **E2.** `epk = [esk]·B`, con `esk` dato come 251 bit. È quindi canonico (2^251 < l) e c'è un solo testimone per `epk`. **`epk.x · inv = 1` nel circuito (B E2-2)**, oltre al controllo V2.
- **Derivazione di `esk` (B E2-3, con la correzione del coordinatore): regola del wallet.**
  - `esk = int_LE(HMAC-SHA512(key = "PBIT/v0/esk" ‖ nsk_LE, msg = nf_0 ‖ nf_1 ‖ cm_0 ‖ cm_1 ‖ cm_2 ‖ u8(ctr))[0..32]) mod 2^251`, con ctr = 0, 1, … finché `esk ≠ 0` (`derive_esk`).
  - **Segreto:** dipende da `nsk`. Derivarlo dai soli nullifier lo renderebbe calcolabile da chiunque, e con esso `S_j` e le note (correzione del coordinatore alla proposta di B).
  - **Unico per record:** i nullifier sono unici.
  - **Deterministico:** nessun riuso per errori della RNG.
  - **Rispetto a `H_ESK(nsk ‖ nf_0 ‖ nf_1)` aggiungo `cm_0..2`.** Un trasferimento *diverso* costruito dagli stessi input, per esempio dopo un tentativo scaduto ma già visto in mempool, ha nullifier uguali e output diversi. Senza `cm` riuserebbe lo stesso `esk` con plaintext diversi, cioè un two-time pad (RB5). Con `cm`, rifare la *stessa* prova dà ciphertext identici e non rivela nulla; un trasferimento diverso ha un `esk` diverso.
  - **Perché non è dimostrato nel circuito:**
    1. `esk` è segreto e nessun verificatore può controllarne l'origine se non tramite la prova.
    2. Il vincolo proteggerebbe solo dai **bug del wallet del mittente**, non da un avversario: un mittente ostile può comunque divulgare i propri plaintext.
    3. Il costo stimato è di circa 700 vincoli [INF]: un Poseidon di arità ≥ 6, non disponibile con i parametri attuali (arità massima 5) e quindi da comporre, più la decomposizione in bit di un elemento di F con controllo di aliasing.
  - Resta una regola **MUST** del wallet, con test (`derive_esk_properties`).
- **E3.** `S_j = [esk]·PK_j`.
- **E4.** `k_j = H_KDF(S_j.x, S_j.y, j)`.
- **E5.** `ct_{j,0} = v_j + H_ENC(k_j, 0)` e `ct_{j,1} = rcm_j + H_ENC(k_j, 1)`.

**Perché PK_own si ricalcola dentro il circuito.** Se `PK_own` fosse un testimone libero, un mittente potrebbe creare una nota `owner = H_ADDR(auth_Bob, PK_Eve)`.
- Bob non la vedrebbe: è cifrata per Eve.
- Bob potrebbe però spenderla se Alice gli desse l'apertura fuori catena. Si ricadrebbe nel caso E0.

Con `PK_own = [ivk_own]·B` quella nota non è spendibile da nessuno che possieda solo una delle due metà (test `mismatched_auth_and_key_is_unspendable`).

### 12.3 Procedura del destinatario

Per ogni record:
1. `S = [ivk_j]·epk`.
2. Per j = 0, 1, 2:
   - `k_j = H_KDF(S.x, S.y, j)`;
   - `v = ct_{j,0} − H_ENC(k_j, 0)`;
   - se `v ≥ 2^64`, passa al j successivo;
   - altrimenti `rcm = ct_{j,1} − H_ENC(k_j, 1)`, e la nota è accettata se `H_CM(a_pk, v, asset, rho_j, rcm) = cm_j`.

Per chi non è il destinatario, v è uniforme in F, quindi il filtro passa con probabilità circa 2^-191.

### 12.4 Garanzie, eseguite [REPL `logs/e2-tests-v2.log`, 8/8 dopo le correzioni di B]

- **Nessuna prova con ciphertext incoerente.** Sei varianti d'attacco del mittente sono insoddisfacibili e `prove` fallisce:
  1. valore 38 cifrato al posto di 37;
  2. cifratura verso la chiave di Eve con `owner` di Bob;
  3. `rcm` sbagliato;
  4. ciphertext casuale;
  5. `epk ≠ [esk]B`;
  6. chiave del destinatario sostituita nel testimone.
- **Ripristino dal seed.** Nello scenario 100 → 37/63/0 → 12/25/0, ogni wallet ricostruito dal solo seed, leggendo solo i dati pubblici dei record, trova **esattamente** gli output di cui è `owner`:
  - Alice 100, 0, 0, 63, 0;
  - Bob 37, 25, 0;
  - Carla 12.

  Tutte le prove verificano e i 18 input pubblici alterati sono tutti rifiutati.
- **Chi non è destinatario non decifra.** Il resto di Alice non è decifrabile da Bob.
- **Regressioni dalla revisione di B:**
  - RB1: `PK_j = O` lato output e `ivk_own = 0` lato spesa sono insoddisfacibili;
  - RB3: `esk = 0` (`epk = O`) è insoddisfacibile nel circuito;
  - `derive_esk` è deterministico, diverso da 0, minore di 2^251, e dipende da `nsk`, dai nullifier e dai `cm`.
- **Enunciato.** Per ogni record valido e ogni output j: chi può spendere l'output j, cioè conosce `ask` e `nsk` di `auth_j` e `ivk` di `PK_j`, ottiene da `[ivk]·epk` e `ct_j` esattamente il `(v, rcm)` vincolato in `cm_j`. G2 vale quindi **anche contro mittenti ostili**.

### 12.5 Costi misurati [REPL `logs/e2-v2-vs-v01-interleaved.log`, Apple M4, circuito con le correzioni di B]

**Attenzione:** macchina condivisa con altri agenti. v0.1 ed E2 sono misurati **alternati** sotto lo stesso carico. I valori sono del round meno carico (loadavg 12,8). I valori assoluti sono indicativi; il rapporto è il dato più affidabile.

Le misure del 2026-12-19 mattina (33.823 vincoli) erano del circuito **senza** il ricalcolo di `PK_own` e senza i vincoli di non identità. Questa tabella le sostituisce.

| Grandezza | v0.1 | E2 (corretto) | Δ |
|---|---|---|---|
| Vincoli R1CS | 19.479 | **35.081** | +80,1%. Ricalcolo di `PK_own`: circa 1.250 vincoli; non identità: 5 |
| Input pubblici / VK | 10 / 872 B | 18 / 1.256 B | +384 B (una tantum) |
| Proving key (compresso) | 6.266.736 B | 11.584.800 B | +85% (download del wallet) |
| Prova con controlli, 1 thread | 1.022 ms | 1.746 ms | ×1,7 |
| Verifica (VK preparata, 1 thread) | 1,47 ms | 2,13 ms | +0,7 ms |
| Record TRANSFER | 664 B | **588 B** | −76 B |
| vB marginali (modello E: 167,72 + 286,28 fissi) | 167,7 | **148,7** | −19 vB |
| vB autopubblicazione | 454,0 | **435,0** | −19 vB |
| Scansione per record, 1 thread | ≈ 17,5 µs (ECDH secp256k1 + 2 AEAD, misura del 2026-12-16) | 338 µs (non destinatario), 432 µs (destinatario) | ×19–25 |

**Lettura.**
- E2 **risparmia blockspace**: i ciphertext in campo pesano meno dell'AEAD con chiave secp256k1.
- In cambio raddoppia circa il tempo di prova e il proving key.
- La scansione diventa più lenta di un fattore circa 20: 1 milione di record richiede circa 5,5 min su un core, contro circa 17 s.
- Il costo della scansione è dominato dal Poseidon nativo di arkworks, che non è ottimizzato. Accelerarlo è lavoro di ingegneria, non misurato [INF].

### 12.6 Cosa si perde, punti aperti

- **Chiave di scan.** Non si può riusare la chiave di scan BIP-352 (secp256k1), né usare hardware wallet Bitcoin per la decifratura: la chiave è su Jubjub.
- **Costruzione di cifratura.** "PRF Poseidon in modalità contatore", senza MAC: l'integrità viene dalla prova, perché `ct` è un input pubblico. Mancano un argomento IND-CPA formale e la revisione di un crittografo.
- **Esponenti corti.** `ivk` è uniforme su [1, 2^251), e `esk` è pseudo-casuale nello stesso intervallo: copre circa il 55% del gruppo di ordine l ≈ 2^251,86. La sicurezza poggia sull'ipotesi DH con esponenti corti [INF, da rivedere].
- **Stato.** Decisione del coordinatore: E2 entra nella **roadmap v0.2**, condizionato alle correzioni E2-1…E2-5 (applicate qui) e a una seconda verifica di B. Non è integrato nel prototipo v0.1.
- **Nessuna forward secrecy**, come in E1. **Esposizione HNDL** invariata: un avversario quantistico che conosce l'indirizzo decifra.
- **Setup insicuro** a una parte, come in v0.1. Una cerimonia reale per il circuito più grande richiede una fase 1 di almeno 2^16.
- **Proving key più grande** (11,3 MB): peggiora la dipendenza G2/G5 già dichiarata.
