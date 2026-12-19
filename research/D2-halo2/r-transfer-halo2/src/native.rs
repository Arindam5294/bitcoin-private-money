//! Native side: keys, notes, incremental Merkle tree, record bytes, message M, ext_hash, and a
//! minimal ledger (V2 canonical decoding, V3 anchor, V4 nullifiers). Synthetic data only.
use std::collections::HashSet;

use ff::{Field, FromUniformBytes, PrimeField};
use hmac::{Hmac, Mac};
use rand::RngExt;
use sha2::{Digest, Sha256, Sha512};

use crate::circuit::{InputWitness, OutputWitness, TransferWitness, DEPTH, N_PUBLIC};
use crate::hash::{h_ak, h_asset, h_cm, h_mt, h_nf, h_nk, h_own, h_rho, Fp};

pub const MAGIC_REGTEST: [u8; 4] = [0xfa, 0xbf, 0xb5, 0xda];

fn fp_from_64(bytes: &[u8; 64]) -> Fp {
    // int_LE(bytes) mod p (512-bit reduction, spec §3.2 with r replaced by the Pallas p).
    Fp::from_uniform_bytes(bytes)
}

fn fp_from_32_mod(bytes: &[u8; 32]) -> Fp {
    let mut wide = [0u8; 64];
    wide[..32].copy_from_slice(bytes);
    Fp::from_uniform_bytes(&wide)
}

/// Canonical 32-byte LE decoding: rejects any integer >= p (spec §1, V2).
pub fn fp_decode_canonical(bytes: &[u8; 32]) -> Option<Fp> {
    Option::from(Fp::from_repr(*bytes))
}

pub fn fp_bytes(x: &Fp) -> [u8; 32] {
    x.to_repr()
}

#[derive(Clone, Debug)]
pub struct Keys {
    pub name: String,
    pub ask: Fp,
    pub nsk: Fp,
    pub ak: Fp,
    pub nk: Fp,
    pub apk: Fp,
}

impl Keys {
    /// Spec §3.2: KDF(label) = HMAC-SHA512(key = "PBIT/v0/" || label, msg = seed64).
    /// seed64 here is synthetic: SHA512("D2 synthetic seed" || name), not BIP-39.
    pub fn derive(name: &str) -> Keys {
        let seed64: [u8; 64] = Sha512::new()
            .chain_update(b"D2 synthetic seed")
            .chain_update(name.as_bytes())
            .finalize()
            .into();
        let kdf = |label: &str| -> [u8; 64] {
            let mut mac = Hmac::<Sha512>::new_from_slice(format!("PBIT/v0/{label}").as_bytes())
                .expect("hmac key");
            mac.update(&seed64);
            mac.finalize().into_bytes().into()
        };
        let ask = fp_from_64(&kdf("ask"));
        let nsk = fp_from_64(&kdf("nsk"));
        let ak = h_ak(ask);
        let nk = h_nk(nsk);
        let apk = h_own(ak, nk);
        Keys { name: name.into(), ask, nsk, ak, nk, apk }
    }
}

pub fn asset_from_manifest_id(manifest_id_bytes: &[u8]) -> Fp {
    let d: [u8; 32] = Sha256::new()
        .chain_update(b"PBIT/v0/asset")
        .chain_update(manifest_id_bytes)
        .finalize()
        .into();
    h_asset(fp_from_32_mod(&d))
}

pub fn rcm_from_rseed(rseed: &[u8; 32]) -> Fp {
    let d: [u8; 64] = Sha512::new()
        .chain_update(b"PBIT/v0/rcm")
        .chain_update(rseed)
        .finalize()
        .into();
    fp_from_64(&d)
}

#[derive(Clone, Debug)]
pub struct Note {
    pub owner: Fp,
    pub v: Fp,
    pub asset: Fp,
    pub rho: Fp,
    pub rcm: Fp,
}

impl Note {
    pub fn cm(&self) -> Fp {
        h_cm(self.owner, self.v, self.asset, self.rho, self.rcm)
    }
}

/// Incremental binary Merkle tree, depth 32, empty leaf 0, node = H_MT(l, r) (spec §4).
#[derive(Clone, Debug)]
pub struct Tree {
    pub leaves: Vec<Fp>,
    empty: Vec<Fp>,
}

impl Default for Tree {
    fn default() -> Self {
        Self::new()
    }
}

impl Tree {
    pub fn new() -> Tree {
        let mut empty = vec![Fp::ZERO];
        for l in 0..DEPTH {
            empty.push(h_mt(empty[l], empty[l]));
        }
        Tree { leaves: vec![], empty }
    }

    fn levels(&self) -> Vec<Vec<Fp>> {
        let mut levels = vec![self.leaves.clone()];
        for l in 0..DEPTH {
            let cur = &levels[l];
            let next: Vec<Fp> = cur
                .chunks(2)
                .map(|c| h_mt(c[0], if c.len() == 2 { c[1] } else { self.empty[l] }))
                .collect();
            levels.push(next);
        }
        levels
    }

    pub fn root(&self) -> Fp {
        let levels = self.levels();
        levels[DEPTH].first().copied().unwrap_or(self.empty[DEPTH])
    }

    pub fn path(&self, idx: usize) -> ([bool; DEPTH], [Fp; DEPTH]) {
        let levels = self.levels();
        let mut bits = [false; DEPTH];
        let mut sibs = [Fp::ZERO; DEPTH];
        for l in 0..DEPTH {
            let node = idx >> l;
            bits[l] = node & 1 == 1;
            sibs[l] = levels[l].get(node ^ 1).copied().unwrap_or(self.empty[l]);
        }
        (bits, sibs)
    }

    pub fn append(&mut self, cm: Fp) -> usize {
        self.leaves.push(cm);
        self.leaves.len() - 1
    }
}

pub const KIND_TRANSFER: u8 = 0x01;
pub const KIND_MINT: u8 = 0x02;

/// Record (spec §6.2) with a variable-size proof field.
#[derive(Clone, Debug)]
pub struct Record {
    pub kind: u8,
    pub vk_index: u8,
    pub anchor_height: u32,
    pub expiry_height: u32,
    pub nf: [Fp; 2],
    pub cm: [Fp; 3],
    pub epk: [u8; 33],
    pub ct: [[u8; 89]; 3],
    pub proof: Vec<u8>,
    pub v_pub_in: u64,
    pub issuer_sig: [u8; 64],
    pub memo: Vec<u8>,
}

impl Record {
    /// Bytes as in spec §6.2, `proof` field of len(proof) bytes instead of 192.
    pub fn encode(&self) -> Vec<u8> {
        let mut b = vec![0x00, self.kind, self.vk_index];
        b.extend_from_slice(&self.anchor_height.to_le_bytes());
        b.extend_from_slice(&self.expiry_height.to_le_bytes());
        for x in self.nf.iter().chain(self.cm.iter()) {
            b.extend_from_slice(&fp_bytes(x));
        }
        b.extend_from_slice(&self.epk);
        for c in &self.ct {
            b.extend_from_slice(c);
        }
        b.extend_from_slice(&self.proof);
        if self.kind == KIND_MINT {
            b.extend_from_slice(&self.v_pub_in.to_le_bytes());
            b.extend_from_slice(&self.issuer_sig);
        }
        // varbytes memo (spec §6.2): TRANSFER = 664 B in the spec includes this length byte.
        b.push(self.memo.len() as u8); // CompactSize for len < 253
        b.extend_from_slice(&self.memo);
        b
    }

    /// Message M (spec §6.3). The validator recomputes it; it is never read from the record.
    pub fn message(&self, vk_id: &[u8; 32], anchor_block_hash: &[u8; 32]) -> Vec<u8> {
        let mut m = Vec::new();
        m.extend_from_slice(&MAGIC_REGTEST);
        m.push(0x00);
        m.push(self.kind);
        m.extend_from_slice(vk_id);
        m.extend_from_slice(&self.anchor_height.to_le_bytes());
        m.extend_from_slice(anchor_block_hash);
        m.extend_from_slice(&self.expiry_height.to_le_bytes());
        m.extend_from_slice(&self.epk);
        for c in &self.ct {
            m.extend_from_slice(c);
        }
        if self.kind == KIND_MINT {
            m.extend_from_slice(&self.v_pub_in.to_le_bytes());
        }
        m.push(self.memo.len() as u8); // varint for len < 253
        m.extend_from_slice(&self.memo);
        m
    }
}

/// ext_hash = int_BE(SHA256("PBIT/v0/ext" || M)) mod 2^253 (spec §2.2). Always < p.
pub fn ext_hash(m: &[u8]) -> Fp {
    let d: [u8; 32] = Sha256::new()
        .chain_update(b"PBIT/v0/ext")
        .chain_update(m)
        .finalize()
        .into();
    let mut be = d;
    be[0] &= 0x1f; // clear the 3 high bits: value < 2^253
    let mut le = be;
    le.reverse();
    Option::from(Fp::from_repr(le)).expect("< 2^253 < p")
}

/// Synthetic block hash for height h (no Bitcoin network in this experiment).
pub fn synthetic_block_hash(h: u32) -> [u8; 32] {
    Sha256::new()
        .chain_update(b"D2 synthetic block")
        .chain_update(h.to_le_bytes())
        .finalize()
        .into()
}

/// A note held by a wallet, with its leaf position.
#[derive(Clone, Debug)]
pub struct OwnedNote {
    pub note: Note,
    pub pos: usize,
}

#[derive(Clone, Debug)]
pub struct Ledger {
    pub tree: Tree,
    pub nullifiers: HashSet<[u8; 32]>,
    /// root after block h, for h = 0..height
    pub roots: Vec<Fp>,
}

impl Default for Ledger {
    fn default() -> Self {
        Self::new()
    }
}

impl Ledger {
    pub fn new() -> Ledger {
        let tree = Tree::new();
        let r = tree.root();
        Ledger { tree, nullifiers: HashSet::new(), roots: vec![r] }
    }
    pub fn height(&self) -> u32 {
        (self.roots.len() - 1) as u32
    }
    /// V2 (canonical), V3 (anchor), V4 (nullifiers, incl. nf_0 != nf_1). Proof check is separate.
    pub fn precheck(&self, rec_bytes_nf: &[[u8; 32]; 2], rec_bytes_cm: &[[u8; 32]; 3], anchor_height: u32) -> Result<(), String> {
        for b in rec_bytes_nf.iter().chain(rec_bytes_cm.iter()) {
            if fp_decode_canonical(b).is_none() {
                return Err("V2: non-canonical field element".into());
            }
        }
        if anchor_height > self.height() {
            return Err("V3: unknown anchor".into());
        }
        if rec_bytes_nf[0] == rec_bytes_nf[1] {
            return Err("V4: nf_0 == nf_1".into());
        }
        for nf in rec_bytes_nf {
            if self.nullifiers.contains(nf) {
                return Err("V4: nullifier already spent".into());
            }
        }
        Ok(())
    }
    /// V8 apply, then close the block (one record per block in this test).
    pub fn apply(&mut self, nf: &[Fp; 2], cm: &[Fp; 3]) -> Vec<usize> {
        for x in nf {
            self.nullifiers.insert(fp_bytes(x));
        }
        let pos = cm.iter().map(|c| self.tree.append(*c)).collect();
        self.roots.push(self.tree.root());
        pos
    }
}

/// Everything produced when a wallet builds a transfer.
#[derive(Clone, Debug)]
pub struct BuiltTx {
    pub witness: TransferWitness,
    pub public: [Fp; N_PUBLIC],
    pub record: Record,
    pub out_notes: [Note; 3],
}

pub struct TxSpec<'a> {
    pub sender: &'a Keys,
    pub asset: Fp,
    /// None = dummy input (v = 0)
    pub inputs: [Option<OwnedNote>; 2],
    pub outputs: [(Fp, u64); 3],
    pub v_pub_in: u64,
    pub v_pub_out: u64,
    pub kind: u8,
}

pub fn random_fp<R: rand::Rng>(rng: &mut R) -> Fp {
    let mut b = [0u8; 64];
    rng.fill(&mut b[..]);
    Fp::from_uniform_bytes(&b)
}

/// Builds the witness, public inputs and record for a transfer (spec §4-§6).
pub fn build_tx<R: rand::Rng>(ledger: &Ledger, spec: &TxSpec, vk_id: &[u8; 32], rng: &mut R) -> BuiltTx {
    let k = spec.sender;
    let anchor_height = ledger.height();
    let anchor = ledger.roots[anchor_height as usize];
    let mut inputs: Vec<InputWitness> = Vec::new();
    let mut nfs = [Fp::ZERO; 2];
    for (i, inp) in spec.inputs.iter().enumerate() {
        let (note, bits, sibs) = match inp {
            Some(owned) => {
                assert_eq!(owned.note.owner, k.apk, "input must belong to the sender");
                let (bits, sibs) = ledger.tree.path(owned.pos);
                (owned.note.clone(), bits, sibs)
            }
            None => {
                let note = Note { owner: k.apk, v: Fp::ZERO, asset: spec.asset, rho: random_fp(rng), rcm: random_fp(rng) };
                (note, [false; DEPTH], [Fp::ZERO; DEPTH])
            }
        };
        nfs[i] = h_nf(k.nk, note.cm());
        inputs.push(InputWitness { v: note.v, rho: note.rho, rcm: note.rcm, path_bits: bits, siblings: sibs, owner_override: Some(k.apk) });
    }
    let mut outputs = Vec::new();
    let mut out_notes = Vec::new();
    let mut cms = [Fp::ZERO; 3];
    for (j, (owner, v)) in spec.outputs.iter().enumerate() {
        let mut rseed = [0u8; 32];
        rng.fill(&mut rseed[..]);
        let rcm = rcm_from_rseed(&rseed);
        let rho = h_rho(nfs[0], nfs[1], j as u64);
        let note = Note { owner: *owner, v: Fp::from(*v), asset: spec.asset, rho, rcm };
        cms[j] = note.cm();
        outputs.push(OutputWitness { owner: *owner, v: note.v, rcm });
        out_notes.push(note);
    }
    let mut epk = [0u8; 33];
    epk[0] = 0x02;
    rng.fill(&mut epk[1..]);
    let mut ct = [[0u8; 89]; 3];
    for c in ct.iter_mut() {
        rng.fill(&mut c[..]);
    }
    let record = Record {
        kind: spec.kind,
        vk_index: 0,
        anchor_height,
        expiry_height: 0xFFFF_FFFF,
        nf: nfs,
        cm: cms,
        epk,
        ct,
        proof: vec![],
        v_pub_in: spec.v_pub_in,
        issuer_sig: [0u8; 64],
        memo: vec![],
    };
    let m = record.message(vk_id, &synthetic_block_hash(anchor_height));
    let ext = ext_hash(&m);
    let asset_pub = if spec.v_pub_in + spec.v_pub_out > 0 { spec.asset } else { Fp::ZERO };
    let public = [
        anchor, nfs[0], nfs[1], cms[0], cms[1], cms[2],
        Fp::from(spec.v_pub_in), Fp::from(spec.v_pub_out), asset_pub, ext,
    ];
    let witness = TransferWitness {
        ask: k.ask,
        nsk: k.nsk,
        asset: spec.asset,
        inputs: [inputs[0].clone(), inputs[1].clone()],
        outputs: [outputs[0].clone(), outputs[1].clone(), outputs[2].clone()],
    };
    BuiltTx { witness, public, record, out_notes: [out_notes[0].clone(), out_notes[1].clone(), out_notes[2].clone()] }
}

/// Validator-side recomputation of the public inputs from a record and the chain view.
pub fn public_from_record(ledger_roots: &[Fp], rec: &Record, vk_id: &[u8; 32], asset: Fp) -> [Fp; N_PUBLIC] {
    let anchor = ledger_roots[rec.anchor_height as usize];
    let m = rec.message(vk_id, &synthetic_block_hash(rec.anchor_height));
    let (v_pub_in, v_pub_out) = if rec.kind == KIND_MINT { (rec.v_pub_in, 0) } else { (0, 0) };
    let asset_pub = if v_pub_in + v_pub_out > 0 { asset } else { Fp::ZERO };
    [
        anchor, rec.nf[0], rec.nf[1], rec.cm[0], rec.cm[1], rec.cm[2],
        Fp::from(v_pub_in), Fp::from(v_pub_out), asset_pub, ext_hash(&m),
    ]
}
