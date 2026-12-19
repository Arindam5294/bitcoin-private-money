<!-- Trascritto dal coordinatore il 2026-12-16 dal messaggio finale dell'agente D: il harness impedisce ai sottoagenti di scrivere REPORT.md. Testo non modificato. -->

# D: Sistemi monetari e crittografia (prima ondata)

- **Autore:** agente D.
- **Data di riferimento:** 2026-12-16 UTC.
- **Hardware delle misure:** Apple M4, 10 core, 16 GB, macOS (Darwin 25.6.0).
- **Toolchain:** rustc 1.100.1, Node v24.15.0.

**Etichette di evidenza** (carta §3):

| Etichetta | Significato |
|---|---|
| [TEAM] | dichiarazione del team o documentazione del progetto |
| [CODE] | lettura del codice sorgente |
| [REPL] | misura o replica di D, con log in `logs/` |
| [INF] | inferenza di D |
| [MEM-non verificato] | ricordo non verificato |
| "via subagente" | fatto letto in questa sessione da un subagente di ricerca di D e non riletto da D |

Le fonti `[Sn]` sono in `sources.md`.

> **Vincolo del coordinatore (2026-12-16): BN254 è esclusa.**
> - Ethereum Foundation, 2026-12-06: "BN254 should now be treated as insecure, including against classical, non-quantum attackers" [S15, letto da D].
> - eprint 2026/2831: attacco completo ≈ 2^95.4 istruzioni su BN254 e ≈ 2^120.4 su BLS12-381 [S16, abstract letto da D].
> - Tutti i sistemi su BN254 sono marcati **ESCLUSO**. Le misure circom/snarkjs su BN254 restano solo come conteggio strutturale.

## 0. Sintesi semplice

Per pagare in privato su Bitcoin servono tre cose:
1. una busta cifrata che solo il destinatario apre;
2. un'impronta pubblica di ogni moneta privata, che non rivela cosa contiene;
3. una prova verificabile da chiunque che dica: "ho speso monete esistenti, una volta sola, senza creare valore".

La prova non rivela quali monete né quanto. Ogni byte su Bitcoin si paga, quindi la scelta della prova decide il costo del pagamento.

Misure su questo portatile:

| Sistema | Prova | Tempo di prova | Setup | Costo per pagamento (stima, pubblicazione singola, numeri di A) |
|---|---|---|---|---|
| Groth16 su BLS12-381 | 192 byte | 0,3 s | cerimonia per circuito | ~250–300 vB, cioè ~2.500–3.000 sat a 10 sat/vB |
| Halo2 senza setup (circuito Orchard di Zcash) | 7.264 byte | 0,7 s | nessuno | ~2.000 vB |
| Prove hash-based / STARK (fonti) | ~60–200 KB | — | nessuno | sostenibili solo aggregando molti pagamenti in una prova |

Le prove hash-based resistono al quantum.

**Raccomandazione:**
1. Groth16-BLS12-381 come primo candidato.
2. Halo2-IPA come alternativa senza cerimonia e senza accoppiamenti.
3. Prove hash-based con aggregazione come traccia post-quantistica.

Il rischio dominante è il circuito, non il sistema di prova. Zcash Orchard ha avuto nel 2026 un bug di soundness nel circuito che "could have allowed balance violation and theft of funds" [S2, ZIP 257, letto da D].

## 1. Sistemi monetari privati (stato al 2026-12)

Le somme di byte sono mie [INF]. Il resto è etichettato.

### Zcash Sapling
- **Stato:** attivo. ZIP 219 (Draft, 2026-10-27) vieterebbe nuovo valore in Sapling da NU8.
- **Nasconde:** mittente, destinatario, importo dentro il pool.
- **Visibile:** nf, cm, numero di spend/output, valueBalance, anchor, parte trasparente, fee.
- **Verifica:** tutti i full node.
- **Dimensioni:**
  - Spend v5: 96 B + prova 192 + firma 64.
  - Output: 756 B (encCiphertext 580, outCiphertext 80) + prova 192.
  - Tx con 1 spend e 2 output ≈ 2,35 KB [INF].
- **Evidenza:** [TEAM S1 §7.1/7.3/7.4 via subagente], [S5].

### Zcash Orchard
- **Stato:**
  - Disattivato da h 3363426 per un bug di soundness; riattivato a NU6.2 (2026-06-03).
  - Da NU6.3 è solo-spesa; il nuovo pool è "Ironwood".
- **Nasconde e mostra:** come Sapling. Un'Action vale 1 spend + 1 output.
- **Verifica:** tutti i full node.
- **Dimensioni:**
  - Action 820 B + prova `2720 + 2272·n` B. Con n=2 ho misurato **7.264 B** [REPL].
  - Bundle a 2 azioni ≈ 9,1 KB [INF].
- **Evidenza:** [TEAM S1, S2 letto da D], [REPL].

### Namada MASP
- **Stato:**
  - Mainnet da dicembre 2024.
  - Ricompense ridotte dalla proposta #36.
  - Un drenaggio a giugno 2026 è riportato solo dalla stampa.
- **Nasconde:** importo e asset. Il generatore di valore è derivato dall'asset ID.
- **Visibile:** shield/unshield; l'asset all'unshield.
- **Verifica:** validatori CometBFT.
- **Dimensioni:**
  - Groth16 BLS12-381, 192 B.
  - encCiphertext 612 B.
  - Circuito Convert: 47.358 vincoli.
- **Evidenza:** [CODE masp@7c0ecb37, TEAM via subagente], [stampa non verificata].

### Penumbra
- **Stato:**
  - Release fino alla v2.1.1 (gennaio 2026).
  - Lo shutdown di Penumbra Labs è citato solo in uno snippet non letto.
- **Nasconde:** importo, asset, controparti.
- **Visibile:** importi di delega, coppia e lotto degli swap.
- **Verifica:** validatori CometBFT.
- **Dimensioni:** Groth16 BLS12-377 (decaf377), 192 B. Ciphertext 176 B.
- **Evidenza:** [CODE penumbra@36a31c17, TEAM via subagente].

### Monero
- **Stato:**
  - RingCT: anello di 16, CLSAG, BP+.
  - FCMP++ non attivo. Il piano indica la settimana 23 del 2027 (stima del planner).
- **Nasconde:** importo e destinatario. Il mittente è uno dei 16 membri dell'anello.
- **Visibile:** anelli, key image, numero di input/output, fee, view tag da 1 B.
- **Verifica:** tutti i full node.
- **Dimensioni:**
  - 2-in/2-out: 2,16–2,18 kB (15 tx del blocco 3829214, explorer).
  - FCMP++ con 2 input: 8,0–8,8 KB [INF dal codice].
- **Evidenza:** [TEAM getmonero.org; CODE seraphis-migration@01a30a80, monero-oxide@31c26d96; via subagente].

### Grin
- **Stato:** attivo.
- **Nasconde:** importi. Non ci sono indirizzi.
- **Visibile:** il grafo prima dell'aggregazione, i kernel con la fee, i commitment.
- **Verifica:** tutti i full node.
- **Dimensioni:** output 33 B + BP 675 B; kernel 106–114 B. Il protocollo è interattivo.
- **Evidenza:** [CODE grin@dbaff34, via subagente].

### Beam
- **Stato:** hard fork a giugno 2026 per un difetto nei Bulletproofs. Proposta di "lustration" a luglio 2026.
- **Nasconde:** importi e asset (Lelantus-MW).
- **Visibile:** come Grin.
- **Verifica:** tutti i full node.
- **Dimensioni:** non verificate.
- **Evidenza:** [TEAM beam.mw via subagente].

### Litecoin MWEB
- **Stato:**
  - Attivo dal 2022.
  - Nel 2026 un bug ha permesso un peg-out falso di 85.034 LTC: output congelato, catena invalida di 13 blocchi.
- **Nasconde:** importi e indirizzi nell'extension block.
- **Visibile:** gli importi di peg-in e peg-out.
- **Verifica:** i nodi aggiornati.
- **Dimensioni:** output ≈ 897 B [INF dal codice].
- **Evidenza:** [CODE litecoin@817a1574; TEAM LIP; stampa; via subagente].

### Liquid / Elements
- **Stato:** attivo. Simplicity è su mainnet dal 2025-07-31.
- **Nasconde:** importo e asset (CT + CA).
- **Visibile:** fee esplicita, grafo, indirizzi, peg.
- **Verifica:** i full node per CT. Una federazione 11-of-15 gestisce peg e blocchi.
- **Dimensioni:**
  - Rangeproof Borromean: 2.564 B per 32 bit.
  - Witness di un output confidenziale: 4.277 B.
  - Tx 2-in/3-out: 10.536 WU.
- **Evidenza:** [TEAM ELIP 200; CODE secp256k1-zkp; via subagente].

### Cashu
- **Stato:** NUT-00 è passato a firme cieche BLS su BLS12-381 (merge del 2026-12-05).
- **Nasconde:** alla mint, il legame tra emissione e riscatto.
- **Visibile alla mint:** tagli, tempi, operazioni Lightning. La mint è custodiale.
- **Verifica:** la mint.
- **Dimensioni:** token V4 CBOR, una mint per token.
- **Evidenza:** [TEAM nuts@804d4915 via subagente].

### Fedimint
- **Stato:** attivo.
- **Nasconde:** ai guardiani, il legame tra emissione e riscatto.
- **Visibile:** tagli e tempi. La custodia è federata.
- **Verifica:** AlephBFT, con soglia `n−⌊(n−1)/3⌋`.
- **Dimensioni:** firme cieche a soglia su BLS12-381.
- **Evidenza:** [CODE fedimint@69e4a78 via subagente].

### Tre lezioni per il nostro caso

**(a) Ciphertext e commitment non sono legati dal consenso.** In Zcash il consenso non verifica la coerenza tra ciphertext e commitment. Lo statement Sapling vincola `epk` ma non `C_enc`; quello Orchard non vincola nessuno dei due [S1 §4.18.3/4.18.4/4.20.1 via subagente].

**(b) Il valore si controlla solo ai bordi del pool ("turnstile").** Lo spec dice che i movimenti tra pool "always reveal the amount transferred" [S1 §1.2 via subagente]. La supply pubblica per asset è il nostro unico rilevatore di inflazione se le prove venissero forgiate.

**(c) Nel 2026 tre bug sono stati nel circuito o nella validazione, non nelle primitive:** Orchard, MWEB, Beam.

## 2. Cosa nascondono le primitive (due livelli)

**Firma**
- *Semplice:* prova che il titolare ha approvato *questo* messaggio.
- *Formale:* `Sign(sk,m)→σ`, `Verify(pk,m,σ)`, sicurezza EUF-CMA. BIP340 è Schnorr su secp256k1.
- *Non nasconde:* nulla. È autenticazione, non occultamento.

**ECDH + AEAD**
- *Semplice:* mittente e destinatario calcolano lo stesso segreto senza scambiarlo, e con quel segreto sigillano una busta che si accorge delle manomissioni.
- *Formale:* `S = esk·PK = sk·EPK`, `k = KDF(S)`, `ct = AEAD(k, pt)`. Sicurezza IND-CCA2 sotto GDH più l'AEAD.
- *Non nasconde:* lunghezza del messaggio ed `EPK`. Non c'è forward secrecy verso `sk`.

**Commitment**
- *Semplice:* una busta sigillata che non si può riaprire con un valore diverso.
- *Formale:*
  - Hiding e binding.
  - Pedersen `m·G + r·H`: hiding perfetto, binding computazionale (DL), omomorfo.
  - Poseidon: hiding e binding computazionali, non omomorfo.
- *Non nasconde:* l'esistenza della busta e il momento in cui compare.

**Prova di intervallo**
- *Semplice:* il numero nascosto sta tra 0 e 2^64, quindi niente "negativi" che si avvolgono sul modulo.
- *Formale:* ZK per `C = Com(v;r) ∧ v ∈ [0,2^n)`.
  - Bulletproofs: 672 B per 64 bit [via subagente].
  - In un circuito: 64 vincoli booleani.
- *Non nasconde:* `n`.

**Prova ZK**
- *Semplice:* "conosco dati segreti che rispettano le regole", senza mostrarli.
- *Formale:* per `R(x,w)` valgono completezza, (knowledge) soundness e zero-knowledge tramite un simulatore.
- *Non nasconde:* lo statement pubblico `x` (nf, cm, anchor, valori pubblici) e la forma 2×2.

## 3. Sistemi di prova rispetto a R_transfer v0

La relazione completa è in `relation-draft.md`. Su BLS12-381 conta 18.833 vincoli R1CS [REPL].

**Confrontabilità delle misure.**
- Solo le righe REPL sono misurate da D sullo stesso hardware.
- Solo la riga Groth16 usa la *nostra* relazione.
- La riga Halo2-IPA usa il circuito Orchard di produzione, più ricco del nostro (ECC, Sinsemilla, diversificazione). Il suo tempo è un limite superiore plausibile, non un confronto alla pari [INF].

### Sistemi misurati da D [REPL]

**Groth16 BLS12-381 (arkworks 0.6.0)**
- **Curva:** BLS12-381, Fr di 255 bit.
- **Setup:** per circuito.
- **Licenza:** MIT/Apache-2.0.
- **Maturità:** il README di arkworks dice "academic proof-of-concept… NOT ready for production"; nessun audit trovato [via subagente]. bellman/groth16 su BLS12-381 è in produzione in Sapling.
- **Prova:** **192 B** compressa (384 non compressa).
- **VK:** **824 B** con 9 input pubblici.
- **Tempo di prova:** **0,29–0,30 s** con 10 thread; **0,95 s** con 1 thread.
- **Verifica:** **1,39 ms**.
- **RAM:** 141 MB in prova, 17 MB in verifica.

**Halo2-IPA (zcash/halo2 0.4.2, orchard 0.17.0)**
- **Curva:** Pallas/Vesta, circa 126 bit.
- **Setup:** nessuno.
- **Licenza:** MIT/Apache-2.0.
- **Maturità:**
  - Audit NCC del 2021; audit zkSecurity giugno–luglio 2026 [via subagente].
  - Bug di soundness nei gadget nel 2026 [S2].
- **Prova:** **7.264 B** con 2 azioni, 11.808 B con 4.
- **VK:** rigenerata dal codice in 0,4 s.
- **Tempo di prova:** **0,70 s** con 10 thread; **2,25 s** con 1 thread.
- **Verifica:** **3,4 ms**.
- **RAM:** 127 MB.

### Sistemi da fonti o stimati (non misurati da D)

**Groth16 BN254 — ESCLUSO**
- 128 B di prova; VK 232+32(ℓ+1) B.
- mopro, Semaphore-32 su iPhone 16 Pro: 143–151 ms nativo, 0,9–1,0 s con snarkjs [via subagente, non confrontabile].

**PLONK su BLS12-381 (snarkjs)**
- Setup universale.
- snarkjs 0.8.0 dichiara il supporto BLS12-381; la cerimonia BLS12-381 di iden3 è "in progress" [via subagente].
- Prova: 9 G1 + 6 Fr = **624 B** [INF].

**fflonk su BLS12-381 ("Beta")**
- Prova: 4 G1 + 16 Fr = **704 B** [INF].

**UltraHonk — ESCLUSO (BN254)**
- Non-ZK: 32·(67+11·logN) B, cioè 7.776 B a logN=16. La variante ZK è più grande.
- Licenza Apache. Il README dice "highly experimental" [via subagente].

**Halo2-KZG del fork PSE — ESCLUSO (BN254)**
- Repository archiviato il 2026-08-17.
- Tacit: 2.080 B (dato del coordinatore).

**RISC Zero succinct**
- Trasparente, licenza Apache.
- Prova **~200 KB**.
- "98 bits of conjectured security" [via subagente].

**Wrapper Groth16 di RISC Zero e SP1 — ESCLUSO (BN254)**
- 256 B e ~260 B.

**SP1 e S-two (Circle STARK)**
- Benchmark del vendor StarkWare: Fibonacci 2^20, compressed: SP1 1.315 KB, RISC Zero 223 KB, S-two 808 KB [via subagente].
- **Non confrontabile** con la nostra relazione.

**Spartan + Ligero (Gloam)**
- Trasparente, basato su Keccak.
- Transfer ≈ 152 KB, shield ≈ 59 KB. Dato di C, non verificato da D.

**Bulletproofs (dalek 5.0.0)**
- Licenza MIT.
- Range proof: 672 B per 64 bit; BP+ 576 B.
- R1CS mai rilasciato. Verifica lineare, quindi inadatto a un Merkle di profondità 32 [INF].

### Sicurezza delle curve

| Curva | Stima | Fonte |
|---|---|---|
| BN254 | ~100 bit (IETF draft-16); 2^95.4 (< 80 bit normalizzati) | [S17, S16] |
| BLS12-381 | ~126 bit (IETF); 2^120.4, "neither curve faces a practical break today" | [S16] |
| Pasta | 126 bit generici | [S1] |

### 3.2 Aggregazione e compressione

**(a) Più trasferimenti in una sola prova Groth16.** Da escludere: il prover vede tutti i testimoni [INF].

**(b) Aggregare prove Groth16 individuali.**
- Non serve per i byte: la prova è già da 192 B.
- Non aggiunge solidità: se gli accoppiamenti si rompono, l'aggregato attesta prove forgiate [INF].

**(c) Prove hash-based individuali più aggregazione ricorsiva.**
- L'aggregatore vede solo prove ZK, non i segreti.
- È una dipendenza di vivacità.
- L'uscita forzata pubblicando la propria prova costa 38–50k vB [INF].

**(d) Compressione STARK→Groth16.**
- I wrapper esistenti sono BN254, quindi esclusi.
- Un wrapper su BLS12-381 richiede un circuito e una cerimonia nuovi [INF].

**(e) "Prova individuale piccola + aggregazione periodica", in forma utile: doppia prova.**
- L'utente pubblica Groth16 (192 B).
- Facoltativamente invia anche una prova hash-based della **stessa R1CS** a un aggregatore.
- L'aggregatore pubblica per epoca una prova ricorsiva (~200 KB).
- Se un giorno BLS12-381 cade, le epoche coperte restano valide; il resto è limitato dal turnstile.
- **Costo:**
  - circa 50.000 vB per epoca (≈ 0,005 BTC a 10 sat/vB);
  - una seconda prova sul client, non misurata [INF].

## 4. Candidati e ordine

### 4.1 Candidato 1: Groth16 su BLS12-381 (R1CS + Poseidon; arkworks come prima implementazione)

**Byte.**
- Prova 192 B, VK 824 B. Record 2×2 da 541 B.
- Costo: ~246–296 vB in pubblicazione singola, ~146 vB in batch.
- È circa 8× più economico di Halo2-IPA.

**Due verificatori indipendenti già funzionanti.**
- snarkjs 0.8.0 (JS) verifica 3/3 prove prodotte da arkworks (Rust).
- Rifiuta l'input alterato e rifiuta `nf + r` [REPL].
- Un terzo verificatore Python (py_ecc) è fattibile ma non è stato fatto.

**Sicurezza.** ~120–126 bit [S16, S17]. Il rischio sugli accoppiamenti resta.

**Setup.** Serve la fase 1 su BLS12-381 almeno fino a 2^15. Opzioni [via subagente]:

| Fonte della fase 1 | Dimensione | Contributi | Utilizzabile per Groth16? |
|---|---|---|---|
| Zcash Powers of Tau | 2^21 | 87 (2017–18) | sì |
| Filecoin | 2^27 | 19 in tabella | sì |
| Ethereum KZG ceremony | — | — | **no**: solo 65 potenze in G2 e niente α/β |

La fase 2 si può fare con snarkjs (manca però un `.ptau` BLS12-381 pubblicato), gnark mpcsetup o bellman phase2. La **conversione dei formati non è verificata**: è il primo esperimento.

**G5 (inscrivibilità).**
- VK e lista dei contributi sono inscrivibili (centinaia di byte ciascuno).
- Il **proving key (6,11 MB) no**: sarebbero ~1,53 M vB, cioè ~0,15 BTC a 10 sat/vB.
- La fase 1 usata (alcuni MB) e la sua provenienza restano fuori da Bitcoin.

**Gadget.**
- Poseidon, Merkle e range composti da D in circa 250 righe, usando ark-crypto-primitives.
- Parametri Poseidon da validare.
- Alternativa: gnark std (Poseidon2, audit) [via subagente].

**Browser e telefono.**
- snarkjs 0.8 dichiara il supporto BLS12-381 in WASM; non misurato.
- Su 1 thread M4 la prova richiede 0,95 s [REPL]. Su telefono stimo 1–4 s [INF].

### 4.2 Candidato 2: Halo2-IPA su Pasta

- **Setup:** nessuna cerimonia, nessun accoppiamento. Il proving key si rigenera dal codice in 0,6 s, quindi per G5 basta inscrivere codice e manifest.
- **Byte:** 7.264 B per un 2×2 in stile Orchard, ~2.000 vB per pagamento.
- **Stima per la nostra relazione:** 3–6 KB [INF]. La parte fissa da 2.720 B si paga una volta e ci sono meno colonne.
- **Gadget:** Poseidon P128Pow5T3 e range check via lookup in halo2_gadgets.
- **Secondo verificatore indipendente:** non ne conosco uno [MEM-non verificato].
- **Rischio:** il bug del 2026 nel gadget di moltiplicazione scalare a base variabile [S2].

### 4.3 Ordine

1. **Groth16-BLS12-381.** È l'unico con costo per pagamento compatibile con l'uso su L1. Ha due verificatori. La sua R1CS è riusabile da backend hash-based (percorso di migrazione).
2. **Halo2-IPA.** Niente cerimonia né accoppiamenti, al prezzo di ~8× i byte. Va misurato con la nostra relazione.
3. **Hash-based (traccia separata).** Solo con aggregazione.

**Esclusi:** tutto ciò che è su BN254, e Bulletproofs come sistema generale.

### 4.4 Indipendenza del circuito

Ci sono due codifiche della stessa relazione:

| Codifica | Curva | Vincoli |
|---|---|---|
| arkworks | BLS12-381 | 18.833 |
| circom | BN254 | 19.114 |

Prossimi passi:
- portare circom su `--prime bls12381`, supportato da circom 2.2.3 [via subagente], con le stesse costanti Poseidon (quelle di circomlib sono solo BN254);
- eseguire test differenziali tra le due codifiche.

## 5. Misure reali e stime

Tutti i dati sono in `bench/results.csv`; i comandi in `bench/commands.sh`.

### Misure reali [REPL]

**R_transfer v0 su BLS12-381 (Groth16, arkworks 0.6).**
- Scenario: emissione 100 → Alice paga 37 a Bob e conserva 63 → Bob paga 12 a Carla e conserva 25.
- Esito: saldi 63/25/12, nullifier unici, anchor accettate.

| Metrica | Valore |
|---|---|
| Vincoli | 18.833 |
| Variabili | 10 istanza, 18.898 witness |
| Setup (una sola parte, **non è una cerimonia**) | 294 ms |
| Proving key | 6.111.216 B compresso; 12.222.384 B non compresso |
| VK | 824 B |
| Prova | 192 B |
| Tempo di prova | 287–298 ms (10 thread); 951 ms (1 thread) |
| Verifica | 1,39 ms |
| RSS | 141 MB in prova, 17 MB in verifica |
| Input pubblico alterato | rifiutato in 27/27 casi |
| Prova di un'altra transazione | rifiutata |
| Testimone di inflazione | non soddisfatto |
| Verifica con snarkjs (JS) | 3/3 OK |

**Halo2-IPA (Orchard 0.17.0, FixedPostNu6_2).**

| Azioni | Prova | Tempo (10 thread) | Tempo (1 thread) | Verifica | RSS |
|---|---|---|---|---|---|
| 2 | 7.264 B | 702 ms | 2.251 ms | 3,4 ms | 127 MB |
| 4 | 11.808 B | 1.154 ms | — | — | — |

**circom 2.2.3 su BN254 (solo strutturale).**

| Circuito | Vincoli |
|---|---|
| Poseidon(2/3/4/6) | 240 / 261 / 297 / 354 |
| Merkle 32 | 7.744 |
| transfer2x2 | 19.114 |
| transfer2x2_ve | 27.486 |

**Scansione (1 thread).**

| Operazione | Tempo |
|---|---|
| ECDH secp256k1 | 16,1–16,8 µs |
| Moltiplicazione Jubjub a base variabile | 52–62 µs |
| ChaCha20-Poly1305 su 89 B | 0,33 µs |

**Codifica non canonica di `x + r`.**
- arkworks `from_le_bytes_mod_order` restituisce `x` senza errori.
- arkworks `deserialize_compressed` restituisce `Err(InvalidData)`.

### Stime [INF]

| Cosa | Stima |
|---|---|
| Halo2-IPA con la nostra relazione | 3–6 KB |
| PLONK / fflonk su BLS12-381 | 624 / 704 B |
| VE su BLS12-381 | circa +8,4k vincoli |
| Telefono, Groth16 | 1–4 s |
| Telefono, Halo2 | 3–10 s |

Le stime sul telefono non hanno alcuna misura alle spalle.

## 6. Schema delle note e cifratura

### 6.1 Schema

Il dettaglio è in `relation-draft.md`.

**Chiavi** (dal seed, con derivazione hardened): `ask`, `nsk` ∈ F e `ivk_enc`.

**Derivazioni:**
- `ak = H_AK(ask)`
- `nk = H_NK(nsk)`
- `a_pk = H_OWN(ak, nk)`
- indirizzo `addr = (a_pk, PK_enc)`

**Nota:** `(owner, v, asset, rho, rcm)`.
- `cm = H_CM(·)`
- `nf = H_NF(nk, cm)`
- `rho_j = H_RHO(nf_0, nf_1, j)`

**Scelta di fondo.** Solo hash Poseidon, niente RedJubjub né Pedersen.
- *Vantaggio:* meno vincoli; 96 B in meno per input rispetto a Sapling; binding che regge contro un computer quantistico. Zcash invece dichiara che i suoi commitment "lose binding" [S3].
- *Svantaggio:* chi genera la prova deve conoscere `ask`, quindi niente prova delegata.

**Record E0/E1: 349 B senza prova, 541 B con Groth16-BLS12-381.**

| Campo | Byte |
|---|---|
| header | 2 |
| anchor per altezza | 4 |
| nf | 2×32 |
| cm | 2×32 |
| flag | 1 |
| epk | 32 |
| ciphertext | 2×(73+16) |
| view tag | 2×2 |

### 6.2 Curva ECDH

**secp256k1 (fuori dal circuito).**
- *Pro:* libsecp256k1, hardware wallet, riuso della chiave di scan BIP-352.
- *Contro:* non è dimostrabile nel circuito.
- *Costo:* 16 µs per record [REPL].

**Jubjub (dentro BLS12-381 Fr).**
- *Pro:* permette E2, la cifratura verificata nel circuito.
- *Contro:* niente BIP-352, niente hardware wallet Bitcoin.
- *Costo:* 52–62 µs per record [REPL].

**BabyJubJub e Grumpkin:** esclusi (BN254).

**AEAD:** ChaCha20-Poly1305, come Zcash §8.7 e BIP324. 0,33 µs per nota.

### 6.3 View tag

- **E0:** il tag Poly1305 scarta un ciphertext estraneo in 0,33 µs, contro 16 µs di ECDH. Un view tag risparmierebbe meno del 3%, quindi **in E0 lo ometto** (−4 B per record) [INF da REPL].
- **E2:** un view tag da 1 B evita il ricalcolo di Poseidon sul 99,6% dei record.
- **Tempo di scansione per 1 milione di record con secp256k1:** circa 17 s su 1 core, circa 2 s su 10 core [INF].

### 6.4 Ciphertext illeggibile o incoerente

**E0 (Zcash).**
- *Garantisce:* nulla. Un mittente malevolo blocca il valore e il destinatario non lo vede. G2 vale solo con mittenti onesti; il consenso conserva comunque il valore.
- *Costo:* 0.

**E1 (ciphertext dentro `ext_hash`).**
- *Garantisce:* nessun terzo, relayer o miner, può sostituire il ciphertext. Il mittente può ancora mentire.
- *Costo:* 0. È la v0.

**E2 (cifratura verificata nel circuito).**
- *Garantisce:* "spendibile da Bob ⇒ decifrabile da Bob".
- *Costo misurato su BN254:* +8.372 vincoli (+43,8%).
- *Costo atteso:* prova circa 1,4× più lenta [INF].
- *Byte:* 96 B per output contro 89 B.

**Raccomandazione:** E1 nella v0, E2 come esperimento prioritario.

### 6.5 BIP-352 come coordinata unica

Lettura di `third_party/bips/bip-0352.mediawiki` [S38].

**Cosa funziona [INF]:**
- `b_scan` può fare da `ivk_enc` in E0/E1, con KDF separate per dominio. Così una sola scansione copre sia i Silent Payments in BTC sia le note.
- Stesso seed e stessa derivazione hardened.
- Esiste un analogo delle etichette (m=0 per il resto).

**Cosa non funziona [INF]:**
1. **`B_spend` non può essere l'autorità di spesa.**
   - Serve aritmetica secp256k1 non nativa nel circuito.
   - Rivelare `P = B_spend + t·G` alla spesa permetterebbe al **mittente**, che conosce `P`, di riconoscere quando Bob spende.
2. **Un segreto condiviso derivato dagli input Bitcoin** (che risparmierebbe 32 B) funziona solo se è il mittente a finanziare la pubblicazione. Con un relayer, il relayer imparerebbe il segreto.
3. **In E2 la chiave deve essere Jubjub.**

**Proposta.**
- Indirizzo `(B_scan, B_spend, a_pk)`: 98 B, ~165 caratteri bech32m. BIP-352 suggerisce un limite di 1023.
- In alternativa, due indirizzi dallo stesso seed.

**Effetto per l'utente:** un seed, una scansione, un indirizzo più lungo.

### 6.6 Backup e ricevute

- **Backup:** seed + altezza di nascita.
  - Note in entrata e resti si ricostruiscono dai blocchi: da mittenti onesti in E0/E1, sempre in E2.
- **Ricevuta di un pagamento fatto:**
  - l'importo si deduce per conservazione (100−63=37);
  - il destinatario no: serve un out-ciphertext opzionale (Zcash usa 80 B).
- **Dipendenza con Groth16:** il proving key da 6,1 MB. Senza, le note si vedono ma non si spendono.

## 7. Costo per pagamento

**Ipotesi** (dati di A):
- witness a 1 WU/B;
- 110–160 vB di overhead per pubblicazione singola;
- circa 10 vB per record in batch;
- 349 B di dati più la prova.

Il calcolo completo è in `bench/cost_per_payment.csv`.

| Sistema | vB singolo | sat a 1 sat/vB | sat a 10 sat/vB | sat a 50 sat/vB | vB batch | sat a 10 sat/vB (batch) |
|---|---|---|---|---|---|---|
| Groth16-BLS12-381 (541 B) | 246–296 | 246–296 | 2.460–2.960 | 12.300–14.800 | 146 | 1.460 |
| Halo2-IPA Orchard (7.613 B) | 2.014–2.064 | ~2.000 | ~20.400 | ~101.000 | 1.914 | 19.140 |
| Hash-based Gloam (~152 KB) | ~38.200 | ~38.200 | ~382.000 | ~1,9 M | 38.098 | ~381.000 |

**STARK aggregato** (prova da 200 KB, ipotesi):

| N per prova | vB | sat a 10 sat/vB |
|---|---|---|
| 32 | 1.661 | 16.610 |
| 128 | 489 | 4.890 |
| 1024 | 147 | 1.470 |

Le tariffe usate sono scenari, non tariffe correnti.

## 8. Migrazione e rischio post-quantistico

**Migrazione (G5) [INF].**
- La R1CS e lo stato (albero, nullifier, supply) sono indipendenti dal backend.
- Manifest v1: Groth16 identificato da `vk_id`.
- Manifest v2: aggiunge un verificatore hash-based per la stessa R1CS e rifiuta Groth16 da un'altezza H.
- Le note non si spostano.
- Rischio residuo: una rottura prima di H. È limitata solo dal turnstile.

**Effetti di un computer quantistico (Shor).**
- **Groth16-BLS12-381:**
  - prove forgiabili, quindi inflazione nascosta ("lose soundness", [S3]);
  - la privacy passata regge: "proofs do not leak further information relevant to Privacy when addresses are unknown" [S3];
  - **solidità futura rotta**.
- **Halo2-IPA:** stesso esito (logaritmo discreto su Pasta).
- **Hash-based:** solo Grover; la solidità futura regge.
- **ECDH delle note:** con l'indirizzo pubblicato su Bitcoin più il ciphertext si ottiene "Harvest Now, Decrypt Later" [S3]. **Importi e grafo restano esposti.**
- **Poseidon (cm, nf, autorità):** regge, con margine dimezzato da Grover [INF].

**Mitigazione possibile:** KEM ibrido con ML-KEM-768, circa +1.088 B per output [MEM-non verificato], cioè circa +272 vB.

## 9. Effetto sull'utente

**Groth16-BLS12-381**
- Prova: 0,3 s su portatile (misurato); 1–4 s su telefono [INF].
- Backup: seed + altezza.
- Download: proving key da 6,1 MB.
- Costo a 10 sat/vB: ~2.500–3.000 sat, ~1.500 in batch.
- Rischio: se il proving key sparisce, non si spende.

**Halo2-IPA**
- Prova: 0,7 s su portatile (Orchard); 3–10 s su telefono [INF].
- Backup: seed.
- Download: nessuno.
- Costo a 10 sat/vB: ~20.000 sat.

**Hash-based con aggregatore**
- Prova: non misurata.
- Backup: seed.
- Costo a 10 sat/vB: ~1.500–16.600 sat secondo N.
- Senza aggregatore: ~380.000 sat.

**E2 (cifratura verificata)**
- Prova circa +44% più lenta [INF].
- Il seed basta anche con mittenti ostili.
- +14 B per record.
- Non compatibile con BIP-352.

## Opportunità

**O1. Una R1CS, due backend.**
- *Idea:* Groth16 oggi, hash-based domani, senza spostare le note. Gloam ha fatto la stessa migrazione (via C).
- *Ostacolo:* byte, tempo e RAM di una prova hash-based per 18.833 vincoli, e la ricorsione.
- *Esperimento:* esportare `cs.to_matrices()` da arkworks e darle a un prover della famiglia Spartan.
- *Utente:* indirizzo e backup invariati.

**O2. E2: "ogni nota spendibile si recupera dal seed", anche contro mittenti ostili.**
- *Ostacolo:* +43,8% di vincoli (misurato su BN254) e la costruzione PRF da rivedere.
- *Esperimento:* C13–C15 con `ark-ed-on-bls12-381`; verificare che un ciphertext falso non sia dimostrabile.
- *Utente:* il backup è davvero solo il seed.

**O3. Una chiave di scan per i Silent Payments in BTC e per l'asset privato (E0/E1).**
- *Ostacolo:* nessun wallet esistente lo supporta.
- *Esperimento:* scansione combinata su regtest.
- *Utente:* un solo indirizzo.

**O4. Stato tutto hash-based.** Solo la prova e la cifratura dipendono dal logaritmo discreto.
- *Ostacolo:* il costo di ML-KEM.
- *Esperimento:* misurare record e tempo di scansione con ML-KEM-768.
- *Utente:* l'opzione "privacy a lungo termine" costa circa 3×.

## 10. Limiti

**Non misurato:**
- E2 su BLS12-381;
- la nostra relazione scritta in halo2;
- prover STARK o hash-based;
- telefono e browser;
- il prover snarkjs su BLS12-381;
- PLONK e fflonk su BLS12-381.

**Setup:** quello misurato è a una sola parte. La conversione delle fasi 1 Zcash e Filecoin non è verificata.

**Parametri Poseidon:** non validati.

**Fatti via subagente:** riletti solo in parte. Riletti da D: ZIP 257, ZIP 2005, l'avviso EF, eprint 2026/2831, BIP-352 e la SPEC di Tacit. Le voci [stampa] non sono confermate.

**Circuito non auditato:** i rifiuti dopo alterazione dimostrano un percorso ZK reale, non la correttezza del circuito.
