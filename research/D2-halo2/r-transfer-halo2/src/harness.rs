//! Keygen / prove / verify helpers and the scenario Alice 100 -> Bob 37/63/0 -> Carla 12/25/0.
use std::time::Instant;

use halo2_proofs::{
    dev::MockProver,
    plonk::{create_proof, keygen_pk, keygen_vk, verify_proof, ProvingKey, SingleVerifier, VerifyingKey},
    poly::commitment::Params,
    transcript::{Blake2bRead, Blake2bWrite, Challenge255},
};
use pasta_curves::vesta;
use rand::{rand_core::UnwrapErr, rngs::SysRng, SeedableRng};
use sha2::{Digest, Sha256};

use crate::circuit::{TransferCircuit, TransferWitness, N_PUBLIC};
use crate::hash::Fp;
use crate::native::*;

pub const K: u32 = 12;

pub struct Keys2<const MUT: u8, const LANES: usize = 1> {
    pub params: Params<vesta::Affine>,
    pub vk: VerifyingKey<vesta::Affine>,
    pub pk: ProvingKey<vesta::Affine>,
    pub vk_id: [u8; 32],
    pub t_params_ms: f64,
    pub t_vk_ms: f64,
    pub t_pk_ms: f64,
}

/// vk_id = SHA256 of the pinned VK representation (the same string halo2 hashes, with
/// Blake2b, into `transcript_repr`). zcash/halo2 0.4 has no byte serialization of a VK; the VK
/// is regenerated from code.
pub fn vk_id(vk: &VerifyingKey<vesta::Affine>) -> [u8; 32] {
    Sha256::digest(format!("{:?}", vk.pinned()).as_bytes()).into()
}

pub fn keygen<const MUT: u8>(k: u32) -> Keys2<MUT> {
    keygen_l::<MUT, 1>(k)
}

pub fn keygen_l<const MUT: u8, const LANES: usize>(k: u32) -> Keys2<MUT, LANES> {
    let t = Instant::now();
    let params: Params<vesta::Affine> = Params::new(k);
    let t_params_ms = t.elapsed().as_secs_f64() * 1e3;
    let empty = TransferCircuit::<MUT, LANES>::default();
    let t = Instant::now();
    let vk = keygen_vk(&params, &empty).expect("keygen_vk");
    let t_vk_ms = t.elapsed().as_secs_f64() * 1e3;
    let t = Instant::now();
    let pk = keygen_pk(&params, vk.clone(), &empty).expect("keygen_pk");
    let t_pk_ms = t.elapsed().as_secs_f64() * 1e3;
    let vk_id = vk_id(&vk);
    Keys2 { params, vk, pk, vk_id, t_params_ms, t_vk_ms, t_pk_ms }
}

pub fn prove<const MUT: u8>(keys: &Keys2<MUT>, w: &TransferWitness, public: &[Fp; N_PUBLIC]) -> Result<Vec<u8>, String> {
    prove_l::<MUT, 1>(keys, w, public)
}

pub fn prove_l<const MUT: u8, const LANES: usize>(keys: &Keys2<MUT, LANES>, w: &TransferWitness, public: &[Fp; N_PUBLIC]) -> Result<Vec<u8>, String> {
    let circuit = TransferCircuit::<MUT, LANES> { w: Some(w.clone()) };
    let mut transcript = Blake2bWrite::<_, vesta::Affine, Challenge255<_>>::init(vec![]);
    create_proof(&keys.params, &keys.pk, &[circuit], &[&[&public[..]]], UnwrapErr(SysRng), &mut transcript)
        .map_err(|e| format!("{e:?}"))?;
    Ok(transcript.finalize())
}

pub fn verify<const MUT: u8>(keys: &Keys2<MUT>, proof: &[u8], public: &[Fp; N_PUBLIC]) -> bool {
    verify_l::<MUT, 1>(keys, proof, public)
}

pub fn verify_l<const MUT: u8, const LANES: usize>(keys: &Keys2<MUT, LANES>, proof: &[u8], public: &[Fp; N_PUBLIC]) -> bool {
    let strategy = SingleVerifier::new(&keys.params);
    let mut transcript = Blake2bRead::<_, vesta::Affine, Challenge255<_>>::init(proof);
    verify_proof(&keys.params, &keys.vk, strategy, &[&[&public[..]]], &mut transcript).is_ok()
}

/// MockProver: Ok(()) if every constraint is satisfied, Err(summary) otherwise.
pub fn mock<const MUT: u8>(k: u32, w: &TransferWitness, public: &[Fp; N_PUBLIC]) -> Result<(), String> {
    mock_l::<MUT, 1>(k, w, public)
}

pub fn mock_l<const MUT: u8, const LANES: usize>(k: u32, w: &TransferWitness, public: &[Fp; N_PUBLIC]) -> Result<(), String> {
    let circuit = TransferCircuit::<MUT, LANES> { w: Some(w.clone()) };
    let prover = MockProver::run(k, &circuit, vec![public.to_vec()]).map_err(|e| format!("synthesis: {e:?}"))?;
    prover.verify().map_err(|fails| {
        let mut kinds: Vec<String> = fails
            .iter()
            .map(|f| {
                let s = format!("{f}");
                // keep the first line, trimmed, to identify the failing gate / lookup / copy
                s.lines().next().unwrap_or("").chars().take(110).collect::<String>()
            })
            .collect();
        kinds.sort();
        kinds.dedup();
        format!("{} failure(s): {}", fails.len(), kinds.into_iter().take(4).collect::<Vec<_>>().join(" | "))
    })
}

pub fn median_p95(mut v: Vec<f64>) -> (f64, f64) {
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let med = v[v.len() / 2];
    let idx = ((v.len() as f64) * 0.95).ceil() as usize - 1;
    (med, v[idx.min(v.len() - 1)])
}

/// The three-transaction scenario state.
pub struct Scenario {
    pub alice: Keys,
    pub bob: Keys,
    pub carla: Keys,
    pub asset: Fp,
    pub txs: Vec<BuiltTx>,
    /// ledger snapshot before each tx (for anchor lookup / negative tests)
    pub ledgers_before: Vec<Ledger>,
    pub ledger_after: Ledger,
    pub alice63: OwnedNote,
    pub bob25: OwnedNote,
    pub carla12: OwnedNote,
}

/// Builds the scenario natively (no proofs): tx0 MINT 100 -> Alice; tx1 Alice 100 -> Bob 37,
/// Alice 63, fee 0; tx2 Bob 37 -> Carla 12, Bob 25, fee 0. Each tx is applied in its own block.
pub fn build_scenario(vk_id: &[u8; 32], seed: u64) -> Scenario {
    let mut rng = rand::rngs::StdRng::seed_from_u64(seed);
    let alice = Keys::derive("alice");
    let bob = Keys::derive("bob");
    let carla = Keys::derive("carla");
    let asset = asset_from_manifest_id(b"D2 synthetic manifest inscription id");
    let mut ledger = Ledger::new();
    let mut txs = vec![];
    let mut before = vec![];

    // tx0: MINT 100 to Alice (v_pub_in = 100, dummy inputs)
    let spec0 = TxSpec {
        sender: &alice, asset, inputs: [None, None],
        outputs: [(alice.apk, 100), (alice.apk, 0), (alice.apk, 0)],
        v_pub_in: 100, v_pub_out: 0, kind: KIND_MINT,
    };
    let tx0 = build_tx(&ledger, &spec0, vk_id, &mut rng);
    before.push(ledger.clone());
    let pos0 = ledger.apply(&tx0.record.nf, &tx0.record.cm);
    let alice100 = OwnedNote { note: tx0.out_notes[0].clone(), pos: pos0[0] };
    txs.push(tx0);

    // tx1: Alice 100 -> Bob 37, Alice 63, relayer-fee slot 0 (to Alice)
    let spec1 = TxSpec {
        sender: &alice, asset, inputs: [Some(alice100), None],
        outputs: [(bob.apk, 37), (alice.apk, 63), (alice.apk, 0)],
        v_pub_in: 0, v_pub_out: 0, kind: KIND_TRANSFER,
    };
    let tx1 = build_tx(&ledger, &spec1, vk_id, &mut rng);
    before.push(ledger.clone());
    let pos1 = ledger.apply(&tx1.record.nf, &tx1.record.cm);
    let bob37 = OwnedNote { note: tx1.out_notes[0].clone(), pos: pos1[0] };
    let alice63 = OwnedNote { note: tx1.out_notes[1].clone(), pos: pos1[1] };
    txs.push(tx1);

    // tx2: Bob 37 -> Carla 12, Bob 25, fee slot 0 (to Bob)
    let spec2 = TxSpec {
        sender: &bob, asset, inputs: [Some(bob37), None],
        outputs: [(carla.apk, 12), (bob.apk, 25), (bob.apk, 0)],
        v_pub_in: 0, v_pub_out: 0, kind: KIND_TRANSFER,
    };
    let tx2 = build_tx(&ledger, &spec2, vk_id, &mut rng);
    before.push(ledger.clone());
    let pos2 = ledger.apply(&tx2.record.nf, &tx2.record.cm);
    let carla12 = OwnedNote { note: tx2.out_notes[0].clone(), pos: pos2[0] };
    let bob25 = OwnedNote { note: tx2.out_notes[1].clone(), pos: pos2[1] };
    txs.push(tx2);

    Scenario { alice, bob, carla, asset, txs, ledgers_before: before, ledger_after: ledger, alice63, bob25, carla12 }
}
