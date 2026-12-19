# Seconda ondata — piano, proprietà dei file, interfacce congelate

Data: 2026-12-16. Coordinatore. Base normativa:
- `spec/PBIT-v0.md` (DRAFT 0.2, relazione R_transfer v0.1: 2 input, 3 output, vincoli C1–C14);
- `decision.md` (revisione R1).

## Regole comuni

1. Solo regtest isolato, chiavi effimere, unità sintetiche (carta §5). Ogni nodo si avvia con `infra/regtest.sh` oppure con flag equivalenti, e si verifica `chain == regtest` prima di procedere.
2. **Proprietà dei file.** Ogni agente scrive solo nei file elencati per il suo ruolo. Per cambiare una firma pubblica serve il coordinatore: si scrive in `research/<ruolo>/URGENT.md` e si attende.
3. **Dipendenze.** Solo quelle di `[workspace.dependencies]` nel `Cargo.toml` alla radice. Se ne serve una nuova si chiede al coordinatore. `Cargo.lock` lo aggiorna solo il coordinatore.
4. **Build condivisa.** Un solo `target/` nella radice; gli accessi concorrenti di cargo si serializzano da soli.
5. **Test.** Ogni modulo ha test unitari (`cargo test -p <crate>`). I vettori canonici vanno in `vectors/` (JSON); li produce chi possiede la primitiva.
6. **Report.** Se Write rifiuta REPORT.md, il testo va restituito nel messaggio finale e lo trascrive il coordinatore. Non si aggira il blocco.
7. **Niente AI slop:** niente codice morto, niente mock nel percorso dichiarato ZK, niente "TODO" lasciati in silenzio. Ogni limite va dichiarato nel report.

## Proprietà

| Ruolo | File e directory | Consegna |
|---|---|---|
| **D** | `crates/pbit-core/src/{field,poseidon,note,merkle}.rs`, `crates/pbit-circuit/**`, `params/`, `vectors/crypto/` | primitive e circuito R_transfer v0.1 (C1–C14) con Groth16 BLS12-381; setup a una parte (marcato insicuro); prove, verify e batch_verify; export snarkjs; vettori |
| **B** | `crates/pbit-core/src/{record,manifest}.rs`, `crates/pbit-ledger/**`, `vectors/records/` | codec dei record, M ed `ext_hash`, manifest; ledger deterministico con V-1…V8, staging per transazione portante, reorg, digest di stato |
| **C** | `crates/pbit-core/src/{encryption,address}.rs`, `crates/pbit-wallet/**` | cifratura delle note, indirizzi, CLI `pbit` (init, restore, address, scan, balance, send, publish da sé, export del record per il relayer) |
| **A** | `crates/pbit-btc/**`, `crates/pbit-relayer/**`, `transport/` | RPC, lettura dei blocchi con prevout, envelope canonico (codifica e decodifica), commit e reveal per autopubblicazione e relayer, CLI relayer con batch |
| **F** | `acceptance/**` | secondo lettore indipendente in **Python**: Poseidon rigenerato con la Grain LFSR, Merkle, record, prove verificate con **snarkjs** e non con arkworks, digest di stato. Test T01–T36 e scenario a tre wallet |
| **E** | `benchmarks/**`; prima, revisione indipendente di `spec/PBIT-v0.md` | misure per 1, 2, 8, 32 e 128 pagamenti; tabelle di fee e throughput |
| **D2** (nuovo) | `research/D2-halo2/**` | R_transfer v0.1 in halo2 (Pasta, IPA): esperimento decisivo di decision.md §5.5 |
| **Coordinatore** | `spec/`, `decisions/`, `Cargo.toml`, `Cargo.lock`, `crates/pbit-core/src/lib.rs`, `infra/`, file alla radice | interfacce, integrazione, report finale |

## Interfacce congelate

`pbit-core`: le firme sono in `crates/pbit-core/src/*.rs`, con i corpi lasciati a `todo!()` per il proprietario.

`pbit-circuit` (D) espone:

```rust
pub struct InputWitness  { pub v: u64, pub rho: Fr, pub rcm: Fr, pub path: pbit_core::merkle::MerklePath }
pub struct OutputWitness { pub owner: Fr, pub v: u64, pub rcm: Fr }
pub struct TransferWitness { pub ask: Fr, pub nsk: Fr, pub asset: Fr,
                             pub inputs: [InputWitness; 2], pub outputs: [OutputWitness; 3] }
pub struct Keys { pub pk: ark_groth16::ProvingKey<Bls12_381>, pub vk: ark_groth16::VerifyingKey<Bls12_381> }

pub fn setup_insecure_single_party(seed: [u8; 32]) -> Keys;            // INSECURE: prototype only
pub fn prove(pk: &ProvingKey<Bls12_381>, public: &[Fr; 10], w: &TransferWitness) -> anyhow::Result<[u8; 192]>;
pub fn verify(vk: &VerifyingKey<Bls12_381>, public: &[Fr; 10], proof: &[u8; 192]) -> bool; // subgroup checks included
pub fn batch_verify(vk: &VerifyingKey<Bls12_381>, items: &[([Fr; 10], [u8; 192])]) -> bool;
pub fn vk_to_bytes(vk) -> Vec<u8>;  pub fn vk_from_bytes(&[u8]) -> anyhow::Result<VerifyingKey<_>>;
pub fn vk_id(vk) -> [u8; 32];       // SHA256(vk_to_bytes)
pub fn pk_save(pk, path) / pk_load(path);
pub fn snarkjs_vk_json(vk) -> String; pub fn snarkjs_proof_json(&[u8; 192]) -> String; pub fn snarkjs_public_json(&[Fr; 10]) -> String;
```

`pbit-btc` (A) espone:

```rust
pub struct Rpc { .. }  impl Rpc { pub fn new(url: &str, cookie_file: &Path) -> Result<Self>;
   pub fn call(&self, method: &str, params: serde_json::Value) -> Result<serde_json::Value>;
   pub fn assert_regtest(&self) -> Result<()>; pub fn block_count(&self) -> Result<u32>;
   pub fn block_hash(&self, h: u32) -> Result<BlockHash>; }
pub struct CarrierTx { pub index_in_block: u32, pub tx: Transaction, pub prevouts: Vec<TxOut>, pub fee_sat: u64, pub vsize: u64 }
pub struct BlockData { pub height: u32, pub hash: BlockHash, pub prev: BlockHash, pub txs: Vec<CarrierTx> }
pub fn fetch_block(rpc: &Rpc, height: u32) -> Result<BlockData>;           // getblock verbosity 3
pub fn extract_envelopes(tx: &Transaction) -> Vec<(u32, Vec<u8>)>;        // (input index, payload); strict spec §7.1
pub fn envelope_leaf(xonly: &XOnlyPublicKey, payload: &[u8]) -> ScriptBuf;  // canonical pushes only
pub fn publish(rpc: &Rpc, wallet: &str, signing_key: &SecretKey, payload: &[u8], feerate_sat_vb: f64)
   -> Result<(Txid, Txid)>;  // commit + reveal; key = commit_key (self) or relayer key
```

`pbit-ledger` (B) espone:

```rust
pub struct Ledger { .. }
impl Ledger {
  pub fn new(manifest: Manifest, manifest_id: [u8; 36], vks: Vec<VerifyingKey<Bls12_381>>) -> Self;
  pub fn apply_block(&mut self, b: &BlockData) -> BlockReport;   // atomic per record, staging per carrier tx
  pub fn sync(&mut self, rpc: &Rpc) -> Result<SyncReport>;        // follows the tip, handles reorgs
  pub fn tip(&self) -> Option<(u32, BlockHash)>;
  pub fn state_digest(&self) -> [u8; 32];                         // spec §8.4
  pub fn root_at(&self, h: u32) -> Option<(Fr, BlockHash)>;
  pub fn tree(&self) -> &Tree;  pub fn is_spent(&self, nf: &Fr) -> bool;
  pub fn records_since(&self, h: u32) -> impl Iterator<Item = &AppliedRecord>; // for wallet scanning
  pub fn save(&self, path) / load(path);
}
pub struct AppliedRecord { pub height: u32, pub txid: Txid, pub input: u32, pub index: u32,
                           pub record: Record, pub cm_positions: [u64; 3] }
pub struct BlockReport { pub height: u32, pub accepted: Vec<RecordId>, pub rejected: Vec<(RecordId, Reject)> }
```

## Ordine e dipendenze

1. **Subito, in parallelo:**
   - D: primitive, poi circuito;
   - B: record e manifest, poi ledger, contro gli stub;
   - C: cifratura e indirizzi, poi CLI;
   - A: pbit-btc, poi relayer;
   - F: lettore Python e rigenerazione di Poseidon;
   - E: revisione della spec, poi l'impianto dei benchmark;
   - D2: halo2.
2. **Appena D consegna primitive e vettori:** B, C, F integrano e verificano contro i vettori.
3. **Integrazione (coordinatore):** scenario Alice 100 → Bob 37 / 63, poi Bob → Carla 12 / 25, con tre wallet isolati, prima senza servizi opzionali e poi con relayer. Poi ripristino da zero, reorg, record invalidi, due lettori concordi.
4. **Validazione finale:** F, con un revisore diverso dall'autore per ogni modulo.

## Criteri di accettazione (mandato §5, ripresi)

- Saldi 63 / 25 / 12 dopo la seconda spesa, con tre wallet senza database condiviso. Si ripete senza servizi opzionali.
- Lettore Rust e lettore Python concordano su radice, nullifier e offerta (digest di stato) a ogni altezza, anche dopo una reorg.
- Un record invalido non altera lo stato.
- Il ripristino dal seed più i blocchi recupera le note. Se fallisce, si elencano i byte mancanti.
- Prova ZK reale: verificata, e rifiutata dopo un'alterazione.
- Ogni voce del README marcata come eseguita, fallita, simulata o non verificata.

## Modifiche alle interfacce (2026-12-17)

- **Ledger::precheck** (approvata, su richiesta di A W6). Serve al relayer per validare un record candidato senza duplicare V3 e V6:
  ```rust
  pub fn precheck(&self, record: &Record, height: u32) -> Result<[Fr; 10], Reject>;
  ```
  - Esegue V1–V6 (nessuna prova) sullo stato corrente, come se il record fosse incluso a `height`.
  - Restituisce gli input pubblici, che il relayer passa a `pbit_circuit::verify`.
  - Proprietario: B.
- **pbit-btc al posto di `chain.rs`** (A W5): B usa `pbit_btc::{BlockData, CarrierTx, extract_envelopes, fetch_block}` invece del lettore provvisorio.
- **Spec DRAFT 0.3** (A W2–W4):
  - un envelope per input, con la foglia esattamente uguale al template;
  - push canoniche per lunghezza, non push minimali BIP62;
  - chiave interna del commit = chiave di firma, non più NUMS, così un commit si annulla senza pubblicare l'envelope.
- **Cargo.lock** rigenerato dal coordinatore il 2026-12-17: solo i pacchetti del workspace, nessuna versione esterna cambiata; `cargo build --locked` torna a funzionare.
