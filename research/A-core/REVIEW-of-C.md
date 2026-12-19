# Revisione A → C

Data: 2026-12-16. Prove in `logs/review-C/`.

## 1. Verifiche indipendenti

| # | Affermazione di C | Esito | Prova |
|---|---|---|---|
| a | Tabella §3 CONS/POL/CLI/LAC | **confermata con 3 correzioni** (sotto) | mie misure `logs/30`, `40`, `60`, `95` |
| b | Prove hash-based 59.488 / 152.192 / 150.144 B | **confermata** [CODE] | `DESIGN.md:377-389` a fe67a83. La tx di migrazione `0x2675d3a1…` ha 61.444 B di calldata, coerente con una prova shield più gli argomenti [CHAIN] |
| c | Intestazione di 1.167 B; ~50 µs per memo | **confermata con correzione** | formato in `receiveTag.ts:20`. Ho rieseguito 3×3000 su M4: 32,5 + 15,57 + 1,61 = **49,7 µs** (classico X25519: 18,3 µs) [REPL] |
| d | Vault PQ su Ethereum: 3 depositi, 2 prelievi agli stessi importi | **confermata** | Blockscout, sola lettura, 19 eventi. Shielded: USDC 4,494271 (router), 0,00406955 ETH (router), 0,0152 ETH (`0x76b7…`). Unshielded: 0,0152 e 0,00406955 ETH verso `0x76b7…`. Nessun transfer [CHAIN] |
| — | Pagina EF su BN254 | confermata (HTTP 200, frase presente) | `ef_bn254_check.txt` |

**Correzioni**

Alla (a):
1. "Disponibilità CONS se nei blocchi" vale solo per la **pubblicazione**. La **conservazione** non è garantita dal consenso. Un nodo pruned perde il witness, i filtri BIP158 non lo indicizzano e i peer pruned servono solo gli ultimi 288 blocchi [REPL `logs/95`]. Per G2 serve un nodo archivio.
2. Manca un elemento CONS. L'integrità dei byte pubblicati, contro modifiche da terzi, è imposta dal consenso se il leaf contiene un CHECKSIG, perché la firma copre il tapleaf. Il legame fra quei byte e la prova resta CLI. C lo riconosce in U6, ma va scritto nella tabella.
3. Riga "Set dei nullifier: vince il primo nell'ordine dei blocchi". È corretta, ma va aggiunto che due record con lo stesso nullifier stanno in **tx Bitcoin non in conflitto**. Il mempool li accetta entrambi, RBF non interviene e l'ordine lo sceglie il miner. Prova [REPL]: D1 e D5 sono stati minati nello stesso blocco e il validatore applicativo ha accettato solo il primo.

Alla (c):
- l'AES-GCM aggiunge un tag di 16 B, quindi il minimo è 1.183 B + testo in chiaro: ≥ 296 vB nel witness per pagamento, non 292;
- Gloam pubblica il biglietto come **testo** `gloam2t.`+base64url (`commerce.ts:304`, `stringToHex`), circa +33%. Un porting su Bitcoin deve pubblicare i byte binari;
- il benchmark usa OpenSSL nativo e omette HKDF e il parsing: nel browser con `@noble/post-quantum` sarà più lento [INF].

## 2. Cosa non regge del modello EVM su Bitcoin

1. **Radici valide per sempre contro le reorg.** In `IncrementalMerkleTreePoseidon.sol:106-111` ogni radice resta valida per sempre. Su EVM una reorg profonda è rara (finalità ~13 min); su Bitcoin la finalità è solo probabilistica. Una prova costruita su una radice di un blocco poi riorganizzato diventa invalida, e l'esito dei nullifier in conflitto può invertirsi. Servono:
   - una profondità minima per le radici ammesse (anchor depth ≥ N conferme);
   - radici identificate da (altezza, hash del blocco);
   - "pagamento definitivo" solo dopo N conferme anche a livello applicativo.
2. **Nullifier visibili prima della conferma, senza conflitto Bitcoin.** Con le note al portatore di Gloam (U3), il "secure" di Bob e una rispesa di Alice sono due tx indipendenti. Entrambe possono finire nello stesso blocco e il miner decide chi vince. Il "secure" non protegge Bob nemmeno a pagamento concluso: su Bitcoin la nota legata al destinatario (`npk`) non è un'opzione ma un requisito.
3. **Gas contro byte.** I 6 M gas di verifica non hanno equivalente: su Bitcoin si pagano byte. Una transfer hash-based da 152 KB costa **38.606 vB per pagamento** (386.060 sat a 10 sat/vB) [modello A, validato 36/36]. Ne entrano al massimo 2 per tx standard, non può usare TRUC, e due reveal di questo tipo sullo stesso commit non confermato superano il cluster da 101 kvB [REPL].
4. **Prova a pezzi (`GloamProofStage`).** Su Bitcoin più reveal sono possibili, ma l'atomicità diventa una regola CLI: tutte le parti devono essere confermate e le parti orfane sono griefing a costo del pubblicatore. C non lo tratta.
5. **Fee del relayer con commit finanziato dal relayer** (errata C §4.1):
   - se il leaf contiene la chiave effimera dell'utente e l'utente non firma, i BTC del relayer restano bloccati. Serve chiave interna = chiave del relayer, così da recuperarli via key path (R1 e R2 [REPL]);
   - la variante più semplice è pubblicare il record nel commit/reveal del relayer, senza alcuna firma BTC dell'utente: se la prova vincola gli hash dei ciphertext e la nota di fee, il relayer non può alterare nulla di utile [INF].
   - Correzione a "griefing a spese del relayer": se un terzo copia il record e lo fa minare prima, la nota di fee va comunque al relayer vincolato. Perde il copiatore; il relayer perde solo la fee BTC del proprio duplicato, se viene minato.
6. **Separazione di dominio.** Gloam non vincola `chainId` (C, §1.3). Su Bitcoin rete, versione e magic sono vincolabili, ma **uno split di catena** (BIP-110, agosto 2026) duplica lo stato applicativo su entrambi i rami e nessun dominio lo distingue. È un rischio da modellare (F) [INF].

## 3. Divergenze ed esperimenti decisivi

| Divergenza | Evidenza decisiva | Esperimento che può cambiare la conclusione |
|---|---|---|
| Disponibilità "CONS" (C) contro pubblicazione CONS / conservazione non garantita (A) | `logs/95_pruning.log` | ricostruzione del beneficiario solo da peer pruned: deve fallire |
| 292 vB (C) contro ≥ 296 vB per biglietto PQ (A) | `receiveTag.ts`, tag GCM | serializzare un biglietto reale con l'SDK e contarne i byte |
| "griefing a spese del relayer" (C) contro "a spese del copiatore" (A) | regola: la fee è vincolata nella prova | regtest con due pubblicatori dello stesso record e un validatore che accredita la fee |
| Radici sempre valide (Gloam) contro anchor depth (A) | finalità probabilistica | reorg di 2 blocchi su regtest con una prova ancorata nel blocco rimosso |
| Il "secure" protegge Bob (Gloam) contro nessuna protezione su Bitcoin (A) | D1/D5 nello stesso blocco | due record con lo stesso nullifier, fee diverse, ordine scelto da `generateblock` |

## 4. Giudizi sulle conclusioni di C

| Conclusione | Giudizio |
|---|---|
| Su EVM il contratto rifiuta le prove false; su Bitcoin solo il client | **solida** (coincide con il mio §7) |
| Prove PQ di Gloam da 59–152 KB, verificatori non revisionati | **solida** per le dimensioni [CODE]; la revisione dipende dalla dichiarazione del team |
| Note al portatore e passo "secure" | **solida** sul codice; su Bitcoin è peggio di quanto scritto (§2.2) |
| Relayer non pagato nella prova | **solida** (`server.ts:63`) |
| Traduzione del fee payer (errata) | **plausibile**: correggere sul copiatore e sul recupero del commit (§2.5) |
| Tabella §3 | **plausibile**: 3 correzioni (§1a) |
| Scansione: 50 µs e 1.167 B | **plausibile**: tempo confermato, byte +16, codifica testuale da evitare |
| Osservazioni su Ethereum (vault PQ, importi collegati) | **solida** |
| Poteri amministrativi, audit, Starknet e Solana | fuori dal mio ambito: non giudicati |
