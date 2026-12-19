# F — Revisione indipendente di D: relazione R_transfer v0, prototipo, misure

Data: 2026-12-16 UTC. Letti: `D-crypto/REPORT.md`, `relation-draft.md`, `URGENT.md`, `bench/results.csv`, `bench/cost_per_payment.csv`, `bench/ark-bls12-381/src/main.rs` (riga per riga), e i sorgenti arkworks usati da D (`ark-crypto-primitives-0.6.1` `sponge/poseidon/mod.rs` righe 124-153, `absorb.rs` righe 302-326; `ark-groth16-0.6.0` `prover.rs` riga 231).

Nessun file di D è stato modificato. Il lavoro di F sta in `research/F-adversary/attack-D/`:
- `ark-copy/` è una copia del progetto di D più `src/attack.rs`, scritto da F;
- binario compilato `--offline` con lo stesso `Cargo.lock`;
- log in `attack-D/logs/01-05`.

Il setup Groth16 della copia è a una sola parte, con seed di test, e non contiene segreti.

## 0. Sintesi

1. Il circuito **impone ciò che il documento dichiara**.
   - Una copia parametrica, con i range check attivi, ha esattamente 18.833 vincoli, come quella di D.
   - I valori al limite (2^64−1, somme oltre 2^64, wrap a r−100), la confusione di asset e l'appartenenza falsa sono **tutti rifiutati** dal circuito `[REPL]`.
2. Tre proprietà di sicurezza **non stanno nel circuito ma nel validatore**, che nel prototipo è incompleto:
   - doppio uso della stessa nota nello stesso record: la prova verifica (A1);
   - doppia spesa fra record dello stesso blocco (A1b);
   - emissione arbitraria di un asset inventato, con `v_pub_in = 2^64−1` (A2d).
   Il prototipo protegge solo dal primo caso, con un `assert`.
3. `ext_hash` nel codice copre solo `nf` e `cm`, non il messaggio M del §5. La cifratura E1 ("ciphertext legato") e il legame a destinazione, fee, versione e `vk_id` **non sono implementati**.
4. I test di D **non distinguono** un circuito con range check da uno senza. Un mutante senza C2/C6/C9 (384 vincoli in meno):
   - supera lo scenario onesto e il test "38";
   - accetta un'inflazione 100 → 200 + (r−100).
5. Misure confermate:
   - verifica 1,26-1,30 ms con chiave di verifica preparata, 1,44 ms includendo deserializzazione e validazione della prova;
   - snarkjs verifica 3/3 prove e rifiuta `nf + r`.
   Rispetto a FC-DOS-1 il margine è sottile: supera con record da 592 B (984 s di CPU per BTC speso), fallisce con il record da 541 B di D (1.076 s/BTC).

Scala di gravità:
- **critica** = inflazione o furto senza altre condizioni;
- **alta** = inflazione o furto se un controllo del validatore manca o è scritto male;
- **media** = privacy, DoS, o specifica incompleta che porta a errori;
- **bassa** = qualità o limite noto.

## 1. Revisione vincolo per vincolo

| Vincolo | Il codice fa ciò che dice il documento? | Problema e attacco concreto | Gravità | Correzione |
|---|---|---|---|---|
| Primitive H_tag | sì: l'absorb di arkworks non aggiunge prefissi di lunghezza; rate = n, capacità = tag, output = permutazione(tag, x)[1] `[CODE]` | `R_P` presi dalla tabella circomlib (BN254); test MDS non applicati (D lo dichiara). Tag di `H_AUTH`, `H_KDF`, `H_ENC` (variante VE) non assegnati in §1.1 | media | parametri dallo script di riferimento prima del congelamento; tag 9-11 per VE |
| C1 chiavi | sì (`hv(T_AK/T_NK/T_OWN)`) | autorità = conoscenza di `ask`: niente firma esterna, niente HW wallet; un solo `ask/nsk` per tx | bassa | come §9 di D |
| C2, C6 range | sì: `Boolean::new_witness` impone la booleanità; la somma è lineare | nessun attacco sul circuito (A2a-c, A5). **Lacuna nei test**: il mutante senza range check supera la suite di D (A5) | alta (processo) | vettore negativo a livello di testimone (uscite 200 e r−100 da 100) e test di mutazione obbligatorio (T27) |
| C3 apertura | sì: un solo `asset`, `owner = apk` | confusione di asset impossibile: fallisce al vincolo 8797, appartenenza (A3; il controllo con lo stesso asset è soddisfatto) | — | — |
| C4 appartenenza | sì; dummy se `v = 0` | (i) appartenenza falsa rifiutata (A4); (ii) **record a valore zero validi** (due dummy, uscite 0/0): la prova verifica e V4 li accetta (A2e). È spam che non si può rifiutare: +2 foglie e +2 nullifier, costa solo le fee. Albero da 2^32 foglie: riempirlo con blocchi pieni richiede ~5,6 anni e ~294 BTC a 0,1 sat/vB `[INF]` | media | regola "almeno un input reale o `v_pub_in > 0`" (riduce, non elimina); più alberi per epoca |
| C5 nullifier | sì (`H_NF(nk, cm)`) | **`nf_0 = nf_1` è soddisfacibile**: due input con la stessa nota da 63, uscite 100 + 26, la prova verifica (A1). Lo ferma solo V4 | alta | aggiungere `(nf_0 − nf_1)·inv = 1` nel circuito (1 vincolo, difesa in profondità); V4 resta obbligatorio |
| C7 rho | sì | `rho` è calcolabile da chiunque dai nullifier pubblici; l'occultamento dipende solo da `rcm`. Corretto, come in Orchard. Faerie Gold escluso perché i nullifier sono unici | — | — |
| C8 commitment | sì | `owner` è un testimone libero: corretto, lo sceglie il mittente | — | — |
| C9 valori pubblici | sì (bit da `pb.v_pub_*` + `enforce_equal`) | `v_pub_out = 2^64−1` da 63 viene rifiutato (A2b, vincolo 18830) | — | — |
| C10 conservazione | sì | uscite 2^64−1 o somma oltre 2^64: rifiutate al vincolo 18830 (A2a, A2c) | — | — |
| C11 asset | sì (`mul_equals`) | se non c'è valore pubblico, `asset_pub` è libero: canale nascosto che solo V5 normalizza | bassa | V5 impone `asset_pub = 0` |
| C12 `ext_hash` | il vincolo esiste (`square`), ma **il contenuto no** | il prototipo calcola SHA-256("PBIT/v0/regtest/ext" ‖ nf ‖ cm), non M (§5: rete, versione, `vk_id`, anchor, epk/ct, fee, destinazione, memo). E1 e il legame alla destinazione di riscatto non sono testati né implementati | alta (per le uscite) | implementare M canonico (con B) prima di T07 e T16 |
| C13-C15 (VE) | non implementati su BLS12-381 | `esk` in 253 bit contro un ordine di Jubjub di ~252 bit: serve una riduzione o un range canonico; C1' cambia `a_pk`, quindi gli indirizzi della variante base e di quella VE sono incompatibili | media | specificare prima di misurare |
| V2 canonicità | confermata (snarkjs e `deserialize_compressed` rifiutano `x + r`) | il ledger di B deve usare solo deserializzazioni che rifiutano | — | T04(d) |
| V3 anchor | — | non dice nulla su reorg e profondità (A, revisione di C): una prova su una radice riorganizzata diventa invalida e l'esito dei conflitti si può invertire | media | anchor con almeno k conferme, identificato da (altezza, hash) in M |
| V4 nullifier | il prototipo fa `assert_ne` più inserimento uno per uno | A1 e A1b: un validatore che confronta i nullifier con lo stato **prima** di inserirli, o tutto il blocco con lo stato precedente, accetta 63 → 126 e la doppia spesa nello stesso blocco | alta | regola esplicita e test T04(b)(c) |
| V5 emissione | **assente nel prototipo** | A2d: il circuito accetta `v_pub_in = 2^64−1` di un asset inventato. Senza V5 il turnstile non misura nulla. Un record copiato in un'altra tx Bitcoin (A) non deve poter rivendicare il deposito di altri | alta | emissione solo con firma dell'emittente o deposito impegnato in M per outpoint di input della stessa tx (noto prima del commit, nessuna circolarità) |
| V7 prova | sì | la prova è rimodellabile: A6 produce byte diversi che verificano. L'identità del record non può essere la prova | bassa | deduplicare per nullifier (B U9) |
| V8 turnstile | specificato, non implementato | la somma della supply può superare 2^64 | bassa | interi da ≥ 128 bit |
| Limite 2×2 | — | **non c'è un output per la fee del relayer**. Pagare il relayer con `v_pub_out` rivela asset e importo e lo collega al relayer; usare un output per il relayer toglie il resto. È in conflitto con il requisito R1 di F (relayer obbligatorio, fee vincolata nella prova) | media-alta (privacy) | variante 2×3 (~+700 vincoli secondo la stima di D) |

## 2. Attacchi eseguiti (log `attack-D/logs/04-attack.log`, risultati `ark-copy/out/attack_results.json`)

| Id | Attacco | Esito `[REPL]` |
|---|---|---|
| A1 | stessa nota due volte nello stesso record (63 → 100 + 26) | circuito soddisfatto, **prova valida**; V4 di D rifiuta (`nf_0 == nf_1`); un V4 "controlla poi inserisci" accetta |
| A1b | due record nello stesso blocco spendono la stessa nota | entrambe le prove valide; un validatore per blocco "ingenuo" le accetta entrambe |
| A2a-c | uscita 2^64−1; `v_pub_out` 2^64−1; somma 63 = 2^64−1 + 64 (wrap a 64 bit) | non soddisfatti (vincolo 18830); prove invalide |
| A2d | emissione di 2^64−1 unità di un asset inventato | soddisfatto, **prova valida**: dipende tutto da V5 |
| A2e | record a valore zero | **prova valida**, V4 ok |
| A3 | nota dell'asset B spesa come asset A | non soddisfatto (8797, appartenenza); il controllo con lo stesso asset è soddisfatto |
| A4 | nota da 50 mai inserita | non soddisfatto (8797) |
| A5 | uscite 200 e −100 (= r−100) da una nota da 100 | circuito di D: **non soddisfatto**. Mutante senza range check: soddisfatto e prova valida; il mutante supera anche lo scenario onesto e il test "38" di D |
| A6 | prova rimodellata | byte diversi, verifica |

## 3. Misure di D rieseguite

| Misura | D | F (copia, stesso M4) |
|---|---|---|
| Vincoli / scenario 63-25-12 / input alterati / prova estranea | 18.833 / ok / 27/27 / rifiutata | identico (`logs/02-D-all-rerun.log`) |
| Verifica, chiave preparata | 1,39 ms | 1,297 ms (10 thread), 1,286 ms (1 thread) con la modalità `verify` di D; 1,257 ms di mediana e 1,63 ms di p95 su 300 campioni |
| Deserializzazione con validazione + verifica | — | **1,435 ms** |
| Rifiuto di una prova spazzatura (punti validi casuali) | — | **1,411 ms**: all'attaccante non serve una prova "quasi valida" |
| snarkjs 0.8.0 | 3/3; tampered e `nf + r` rifiutati | 3/3 sulle mie prove e 3/3 sui file di D. `nf + r` → "Public inputs are not valid"; `v_pub_in + 1` ed `ext_hash + 1` → "Invalid proof"; una prova di D con la mia VK → "Invalid proof" (`logs/05`) |

**FC-DOS-1** (soglie: ≤ 1.000 s di CPU client per BTC speso a 1 sat/vB, ≤ 15 s per blocco pieno sull'M4). Calcolo con 1,435 ms più due tentativi di decifrazione da 22,7 µs ciascuno:

| Record | Record per blocco | s per BTC | s per blocco | s per blocco su un dispositivo 4× più lento | Esito |
|---|---:|---:|---:|---:|---|
| 592 B (A) | 6.649 | 984 | 9,8 | 39,4 | supera di poco |
| 541 B (D) | 7.268 | 1.076 | 10,8 | 43,0 | **fallisce di poco** |

La verifica in batch non aiuta contro lo spam: un batch con una prova invalida fallisce e si ripiega sulla verifica singola.

Mitigazione proposta `[INF]`: una regola del client che ignora i record la cui tx portante paga meno di F_min sat/vB. Si controlla **prima** della prova, con i prevout del nodo, e alza il costo dell'attaccante in proporzione. Va valutata con A, perché fa pagare anche gli utenti onesti.

## 4. Scelte di D contro i criteri FC-*

| Scelta | Criterio | Giudizio |
|---|---|---|
| E0 (cifratura fuori dal circuito) | FC-G2-2, T16 | fallisce contro un mittente malevolo (dichiarato da D); il valore resta conservato |
| E1 (ciphertext dentro `ext_hash`) | FC-G2-2; T07 | **non implementata** nel prototipo (§1, C12); come specificata impedisce solo la sostituzione da parte di terzi |
| E2 (cifratura verificata) | FC-G2-2 | è l'unica che supera FC-G2-2. Costo +43,8% misurato solo su BN254; su BLS12-381/Jubjub va misurato |
| View tag omesso | FC-DOS-1, FC-RCV-1 | **solida**: l'ECDH (16 µs) domina e il rifiuto Poly1305 costa 0,33 µs; con view tag e AEAD a lunghezza fissa non ci sono fughe |
| Indirizzo BIP-352 da 98 B con `b_scan` come `ivk_enc` | FC-COL-2, FC-BAL-2 | **da correggere**. La scansione SP usa `b_scan·ΣA` per tx, quella delle note `ivk·epk` per record: sono moltiplicazioni diverse, quindi riusare la chiave non fa risparmiare CPU. In cambio chi delega `b_scan` a un server SP (client leggeri) gli consegna anche importi e note. Meglio un `ivk_enc` indipendente nello stesso indirizzo da 98 B |
| "Doppia prova" (Groth16 + prova hash-based facoltativa aggregata per epoca) | FC-FORGE-2/3 | **plausibile da provare, ma da facoltativa non limita nulla**: un falsificatore non invia la seconda prova, e un validatore non distingue una tx onesta non coperta da una forgiata. Funziona solo se la copertura è obbligatoria per la finalità (note "non coperte" non possono uscire) e se la prova d'epoca è pubblicabile da chiunque (~50.000 vB per epoca). Altrimenti l'aggregatore diventa un A-SEQ che censura |
| Groth16 su BLS12-381 | FC-FORGE-1 | supera (≈ 2^120,4, ePrint 2026/2831). Restano setup fidato e proving key da 6,1 MB fuori catena: è una dipendenza G2 da dichiarare |

## 5. Divergenze con D e giudizi

| Conclusione di D | Giudizio | Evidenza decisiva / esperimento che può cambiarla |
|---|---|---|
| 18.833 vincoli, scenario 63/25/12, rifiuto delle alterazioni | **solida** | rieseguito identico |
| Verifica 1,39 ms | **solida** | 1,26-1,44 ms; il margine su FC-DOS-1 dipende dalla dimensione del record. Esperimento: misura su un ARM da telefono |
| "Niente creazione di valore" (§7) | **plausibile**: vera nel circuito (A2, A3, A5), ma la proprietà regge solo con V4 e V5 corretti (A1, A1b, A2d) | test T04(b)(c) e T28 sul ledger di B |
| "Il prototipo implementa C1-C12" | **plausibile**: i vincoli sì; `ext_hash` di C12 non lega M | rifare dopo M canonico |
| E1 "stato della v0" | **da rifare** | assente nel codice |
| Test negativi sufficienti | **da rifare** | il mutante A5 supera la suite (T27) |
| Costo singolo 246-296 vB | **da rifare** | A misura ~421 vB per un payload generico da 541 B (interpolazione da 414 vB a 512 B e 543 vB a 1.024 B); l'overhead commit+reveal è ~280 vB, non 110-160. Il batch (146 vB) è coerente con A |
| Groth16-BLS12-381 primo candidato | **plausibile** | supera FC-FORGE-1; FC-DOS-1 al limite; servono cerimonia e distribuzione del proving key |
| Halo2-IPA 3-6 KB per la nostra relazione | **da misurare** | `[INF]`: scrivere R_transfer in halo2 |
| View tag omesso | **solida** | — |
| BIP-352 con `b_scan` riusato | **da correggere** | test: un server SP che riceve `b_scan` legge le note? (sì per costruzione) |
| E2 +43,8% | **plausibile** | misura su BLS12-381/Jubjub |
| Doppia prova | **plausibile solo se obbligatoria e senza permessi** | T18 con setup volutamente compromesso e copertura parziale |
| "Il rischio dominante è il circuito" | **solida** | A5 lo conferma: un bug di range passa inosservato |
| Parametri Poseidon da validare | **concordo** | — |
| Fee del relayer con 2×2 | divergenza: per F serve 2×3 | simulatore P4 con fee in `v_pub_out` contro un output dedicato; conteggio dei vincoli 2×3 |
| `nf_0 ≠ nf_1` solo nel validatore (D) contro anche nel circuito (F) | divergenza | A1: un vincolo costa poco e toglie un punto singolo di rottura |

## Comandi

```sh
F=research/F-adversary/attack-D
export CARGO_TARGET_DIR=$F/target
cd $F/ark-copy && ~/.cargo/bin/cargo build --release --offline
$CARGO_TARGET_DIR/release/d-ark-bench all       # rifà setup, prove, test di D in out/ della copia
$CARGO_TARGET_DIR/release/d-ark-bench verify
$CARGO_TARGET_DIR/release/d-ark-bench attack    # attacchi A1-A8
node research/D-crypto/bench/circom/node_modules/snarkjs/build/cli.cjs groth16 verify out/vk.snarkjs.json out/public_tx1.json out/proof_tx1.snarkjs.json
```

## Limiti

- Il setup della copia è a una parte; la solidità di Groth16 è presunta.
- Non ho verificato i parametri Poseidon né la sicurezza della variante VE.
- I tempi sono misurati su M4 con 10 core; il fattore 4× per il telefono è un'ipotesi.
- I validatori "ingenui" di A1 e A1b sono errori plausibili scritti da F, non codice di B.
