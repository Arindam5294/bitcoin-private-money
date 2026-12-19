//! R_transfer v0 (research/D-crypto/relation-draft.md) on BLS12-381 with arkworks Groth16.
//! Bench prototype: NOT reviewed, NOT audited, single-party local setup (NOT a ceremony).
//! Test keys are derived from a fixed seed and are not secrets.
//!
//! Hash convention (spec v0): H_tag(x_1..x_n) = Poseidon permutation of width t = n + 1 over
//! BLS12-381 Fr, x^5 S-box, R_F = 8, R_P from the circomlib table (t=2:56, 3:57, 4:56, 6:60),
//! round constants and MDS from the Grain LFSR (arkworks `find_poseidon_ark_and_mds`),
//! capacity element initialised to `tag` (domain separation), output = state[1].

use ark_bls12_381::{Bls12_381, Fr, G1Affine, G2Affine};
use ark_crypto_primitives::sponge::{
    constraints::CryptographicSpongeVar,
    poseidon::{constraints::PoseidonSpongeVar, find_poseidon_ark_and_mds, PoseidonConfig, PoseidonSponge},
    CryptographicSponge,
};
use ark_ff::{AdditiveGroup, BigInteger, PrimeField, UniformRand, Zero};
use ark_groth16::{prepare_verifying_key, Groth16, Proof, ProvingKey, VerifyingKey};
use ark_r1cs_std::{fields::fp::FpVar, prelude::*};
use ark_relations::gr1cs::{ConstraintSynthesizer, ConstraintSystem, ConstraintSystemRef, SynthesisError};
use ark_serialize::{CanonicalDeserialize, CanonicalSerialize, Compress, Validate};
use ark_snark::SNARK;
use rand::{rngs::StdRng, SeedableRng};
use sha2::{Digest, Sha256};
use std::{collections::HashSet, fs, sync::Arc, time::Instant};

const DEPTH: usize = 32;
// domain tags (capacity values)
const T_AK: u64 = 1;
const T_NK: u64 = 2;
const T_OWN: u64 = 3;
const T_CM: u64 = 4;
const T_NF: u64 = 5;
const T_RHO: u64 = 6;
const T_MT: u64 = 7;
const T_ASSET: u64 = 8;

struct Params {
    by_n: Vec<Option<PoseidonConfig<Fr>>>, // index = number of inputs n
}
impl Params {
    fn new() -> Self {
        let rp = |t: usize| match t { 2 => 56, 3 => 57, 4 => 56, 5 => 60, 6 => 60, 7 => 63, _ => panic!() };
        let mut by_n = vec![None; 7];
        for n in [1usize, 2, 3, 5] {
            let t = n + 1;
            let (ark, mds) = find_poseidon_ark_and_mds::<Fr>(Fr::MODULUS_BIT_SIZE as u64, n, 8, rp(t), 0);
            by_n[n] = Some(PoseidonConfig::new(8, rp(t) as usize, 5, mds, ark, n, 1));
        }
        Params { by_n }
    }
    fn cfg(&self, n: usize) -> &PoseidonConfig<Fr> { self.by_n[n].as_ref().unwrap() }
    fn h(&self, tag: u64, xs: &[Fr]) -> Fr {
        let mut s = PoseidonSponge::new(self.cfg(xs.len()));
        s.state[0] = Fr::from(tag);
        s.absorb(&xs.to_vec());
        s.squeeze_field_elements::<Fr>(1)[0]
    }
    fn hv(&self, cs: &ConstraintSystemRef<Fr>, tag: u64, xs: &[FpVar<Fr>]) -> Result<FpVar<Fr>, SynthesisError> {
        let mut s = PoseidonSpongeVar::new(cs.clone(), self.cfg(xs.len()));
        s.state[0] = FpVar::Constant(Fr::from(tag));
        s.absorb(&xs.to_vec())?;
        Ok(s.squeeze_field_elements(1)?[0].clone())
    }
}

#[derive(Clone)]
struct Keys { ask: Fr, nsk: Fr }
impl Keys {
    fn nk(&self, p: &Params) -> Fr { p.h(T_NK, &[self.nsk]) }
    fn apk(&self, p: &Params) -> Fr { p.h(T_OWN, &[p.h(T_AK, &[self.ask]), self.nk(p)]) }
}

#[derive(Clone)]
struct Note { owner: Fr, v: u64, asset: Fr, rho: Fr, rcm: Fr }
impl Note {
    fn cm(&self, p: &Params) -> Fr { p.h(T_CM, &[self.owner, Fr::from(self.v), self.asset, self.rho, self.rcm]) }
}

struct Tree { leaves: Vec<Fr>, zeros: Vec<Fr> }
impl Tree {
    fn new(p: &Params) -> Self {
        let mut zeros = vec![Fr::zero()];
        for k in 0..DEPTH { let z = zeros[k]; zeros.push(p.h(T_MT, &[z, z])); }
        Tree { leaves: vec![], zeros }
    }
    /// returns (root, pathBits, siblings) for leaf index idx (or just root if idx = None)
    fn path(&self, p: &Params, idx: Option<usize>) -> (Fr, Vec<bool>, Vec<Fr>) {
        let mut nodes = self.leaves.clone();
        let mut i = idx.unwrap_or(0);
        let (mut bits, mut sib) = (vec![], vec![]);
        for k in 0..DEPTH {
            let s = nodes.get(i ^ 1).cloned().unwrap_or(self.zeros[k]);
            bits.push(i & 1 == 1);
            sib.push(s);
            let mut next = vec![];
            for c in nodes.chunks(2) {
                let r = if c.len() == 2 { c[1] } else { self.zeros[k] };
                next.push(p.h(T_MT, &[c[0], r]));
            }
            nodes = next;
            i >>= 1;
        }
        let root = nodes.get(0).cloned().unwrap_or(self.zeros[DEPTH]);
        (root, bits, sib)
    }
}

/// Public inputs, in the order fixed by the relation draft.
#[derive(Clone, Debug)]
struct Public { anchor: Fr, nf: [Fr; 2], cm_out: [Fr; 2], v_pub_in: u64, v_pub_out: u64, asset_pub: Fr, ext_hash: Fr }
impl Public {
    fn to_vec(&self) -> Vec<Fr> {
        vec![self.anchor, self.nf[0], self.nf[1], self.cm_out[0], self.cm_out[1],
             Fr::from(self.v_pub_in), Fr::from(self.v_pub_out), self.asset_pub, self.ext_hash]
    }
}

#[derive(Clone)]
struct Transfer {
    p: Arc<Params>,
    public: Public,
    keys: Keys,
    asset: Fr,
    inp: [Note; 2],
    bits: [Vec<bool>; 2],
    sib: [Vec<Fr>; 2],
    out: [Note; 2],
}

fn u64_bits_var(cs: &ConstraintSystemRef<Fr>, v: u64) -> Result<FpVar<Fr>, SynthesisError> {
    // 64 boolean witnesses; returns the linear combination sum b_i 2^i (range check: 64 constraints)
    let mut acc = FpVar::Constant(Fr::zero());
    let mut coeff = Fr::from(1u64);
    for i in 0..64 {
        let b = Boolean::new_witness(cs.clone(), || Ok((v >> i) & 1 == 1))?;
        acc += FpVar::from(b) * coeff;
        coeff.double_in_place();
    }
    Ok(acc)
}

impl ConstraintSynthesizer<Fr> for Transfer {
    fn generate_constraints(self, cs: ConstraintSystemRef<Fr>) -> Result<(), SynthesisError> {
        let p = &self.p;
        let pb = &self.public;
        // ---- public inputs ----
        let anchor = FpVar::new_input(cs.clone(), || Ok(pb.anchor))?;
        let nf = [FpVar::new_input(cs.clone(), || Ok(pb.nf[0]))?, FpVar::new_input(cs.clone(), || Ok(pb.nf[1]))?];
        let cm_out = [FpVar::new_input(cs.clone(), || Ok(pb.cm_out[0]))?, FpVar::new_input(cs.clone(), || Ok(pb.cm_out[1]))?];
        let v_pub_in = FpVar::new_input(cs.clone(), || Ok(Fr::from(pb.v_pub_in)))?;
        let v_pub_out = FpVar::new_input(cs.clone(), || Ok(Fr::from(pb.v_pub_out)))?;
        let asset_pub = FpVar::new_input(cs.clone(), || Ok(pb.asset_pub))?;
        let ext_hash = FpVar::new_input(cs.clone(), || Ok(pb.ext_hash))?;
        // ---- C1 keys ----
        let ask = FpVar::new_witness(cs.clone(), || Ok(self.keys.ask))?;
        let nsk = FpVar::new_witness(cs.clone(), || Ok(self.keys.nsk))?;
        let ak = p.hv(&cs, T_AK, &[ask])?;
        let nk = p.hv(&cs, T_NK, &[nsk])?;
        let apk = p.hv(&cs, T_OWN, &[ak, nk.clone()])?;
        let asset = FpVar::new_witness(cs.clone(), || Ok(self.asset))?;
        let mut v_in_sum = FpVar::Constant(Fr::zero());
        for i in 0..2 {
            let n = &self.inp[i];
            // C2 range
            let v = u64_bits_var(&cs, n.v)?;
            v_in_sum += &v;
            // C3 opening
            let rho = FpVar::new_witness(cs.clone(), || Ok(n.rho))?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(n.rcm))?;
            let cm = p.hv(&cs, T_CM, &[apk.clone(), v.clone(), asset.clone(), rho, rcm])?;
            // C4 membership, enforced iff v != 0
            let mut cur = cm.clone();
            for k in 0..DEPTH {
                let b = Boolean::new_witness(cs.clone(), || Ok(self.bits[i][k]))?;
                let s = FpVar::new_witness(cs.clone(), || Ok(self.sib[i][k]))?;
                let left = FpVar::conditionally_select(&b, &s, &cur)?;
                let right = &cur + &s - &left;
                cur = p.hv(&cs, T_MT, &[left, right])?;
            }
            let is_dummy = v.is_eq(&FpVar::Constant(Fr::zero()))?;
            cur.conditional_enforce_equal(&anchor, &!is_dummy)?;
            // C5 nullifier
            let nf_c = p.hv(&cs, T_NF, &[nk.clone(), cm])?;
            nf_c.enforce_equal(&nf[i])?;
        }
        let mut v_out_sum = FpVar::Constant(Fr::zero());
        for j in 0..2 {
            let o = &self.out[j];
            // C6 range
            let v = u64_bits_var(&cs, o.v)?;
            v_out_sum += &v;
            // C7 rho derivation
            let rho = p.hv(&cs, T_RHO, &[nf[0].clone(), nf[1].clone(), FpVar::Constant(Fr::from(j as u64))])?;
            // C8 output commitment
            let owner = FpVar::new_witness(cs.clone(), || Ok(o.owner))?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(o.rcm))?;
            let cm = p.hv(&cs, T_CM, &[owner, v, asset.clone(), rho, rcm])?;
            cm.enforce_equal(&cm_out[j])?;
        }
        // C9 range of public values
        let vpi = u64_bits_var(&cs, pb.v_pub_in)?;
        vpi.enforce_equal(&v_pub_in)?;
        let vpo = u64_bits_var(&cs, pb.v_pub_out)?;
        vpo.enforce_equal(&v_pub_out)?;
        // C10 conservation
        (v_in_sum + &v_pub_in).enforce_equal(&(v_out_sum + &v_pub_out))?;
        // C11 (asset - asset_pub) * (v_pub_in + v_pub_out) == 0
        let diff = &asset - &asset_pub;
        let pubsum = &v_pub_in + &v_pub_out;
        diff.mul_equals(&pubsum, &FpVar::Constant(Fr::zero()))?;
        // C12 ext_hash used in a constraint
        let _sq = ext_hash.square()?;
        Ok(())
    }
}

fn ext_hash(record_bytes: &[u8]) -> Fr {
    let mut h = Sha256::new();
    h.update(b"PBIT/v0/regtest/ext");
    h.update(record_bytes);
    let mut d: [u8; 32] = h.finalize().into();
    d[0] &= 0x1f; // keep 253 bits, < r
    Fr::from_be_bytes_mod_order(&d)
}

struct Ledger { tree: Tree, roots: Vec<Fr>, nfs: HashSet<Vec<u8>> }

fn fr_bytes(x: &Fr) -> Vec<u8> { x.into_bigint().to_bytes_le() }

/// Build a 2x2 transfer. Inputs: (note, leaf index) or None for a dummy.
fn build(p: &Arc<Params>, led: &Ledger, rng: &mut StdRng, keys: &Keys, asset: Fr,
         inputs: [Option<(Note, usize)>; 2], outs: [(Fr, u64); 2], v_pub_in: u64, v_pub_out: u64) -> Transfer {
    let (root, _, _) = led.tree.path(p, None);
    let apk = keys.apk(p);
    let nk = keys.nk(p);
    let mut inp = vec![]; let mut bits = vec![]; let mut sib = vec![];
    for i in 0..2 {
        match &inputs[i] {
            Some((n, idx)) => {
                let (r, b, s) = led.tree.path(p, Some(*idx));
                assert_eq!(r, root);
                inp.push(n.clone()); bits.push(b); sib.push(s);
            }
            None => {
                inp.push(Note { owner: apk, v: 0, asset, rho: Fr::rand(rng), rcm: Fr::rand(rng) });
                bits.push(vec![false; DEPTH]); sib.push(vec![Fr::zero(); DEPTH]);
            }
        }
    }
    let nf = [p.h(T_NF, &[nk, inp[0].cm(p)]), p.h(T_NF, &[nk, inp[1].cm(p)])];
    let mut out = vec![];
    for j in 0..2 {
        let rho = p.h(T_RHO, &[nf[0], nf[1], Fr::from(j as u64)]);
        out.push(Note { owner: outs[j].0, v: outs[j].1, asset, rho, rcm: Fr::rand(rng) });
    }
    let cm_out = [out[0].cm(p), out[1].cm(p)];
    let asset_pub = if v_pub_in + v_pub_out > 0 { asset } else { Fr::zero() };
    let mut rec = vec![];
    for x in [nf[0], nf[1], cm_out[0], cm_out[1]] { rec.extend(fr_bytes(&x)); }
    let public = Public { anchor: root, nf, cm_out, v_pub_in, v_pub_out, asset_pub, ext_hash: ext_hash(&rec) };
    Transfer { p: p.clone(), public, keys: keys.clone(), asset,
               inp: [inp[0].clone(), inp[1].clone()], bits: [bits[0].clone(), bits[1].clone()],
               sib: [sib[0].clone(), sib[1].clone()], out: [out[0].clone(), out[1].clone()] }
}

fn apply(p: &Params, led: &mut Ledger, t: &Transfer) -> [usize; 2] {
    assert!(led.roots.contains(&t.public.anchor), "unknown anchor");
    assert_ne!(t.public.nf[0], t.public.nf[1], "duplicate nullifier in tx");
    for n in &t.public.nf { assert!(led.nfs.insert(fr_bytes(n)), "double spend"); }
    let i0 = led.tree.leaves.len();
    led.tree.leaves.push(t.public.cm_out[0]);
    led.tree.leaves.push(t.public.cm_out[1]);
    led.roots.push(led.tree.path(p, None).0);
    [i0, i0 + 1]
}

fn median(mut v: Vec<f64>) -> f64 { v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[v.len() / 2] }

fn g1_json(p: &G1Affine) -> serde_json::Value { serde_json::json!([p.x.to_string(), p.y.to_string(), "1"]) }
fn g2_json(p: &G2Affine) -> serde_json::Value {
    serde_json::json!([[p.x.c0.to_string(), p.x.c1.to_string()], [p.y.c0.to_string(), p.y.c1.to_string()], ["1", "0"]])
}

fn scenario(p: &Arc<Params>, rng: &mut StdRng) -> (Vec<Transfer>, Ledger, Vec<(&'static str, Keys)>) {
    let alice = Keys { ask: Fr::rand(rng), nsk: Fr::rand(rng) };
    let bob = Keys { ask: Fr::rand(rng), nsk: Fr::rand(rng) };
    let carla = Keys { ask: Fr::rand(rng), nsk: Fr::rand(rng) };
    let asset = p.h(T_ASSET, &[Fr::from(1u64)]);
    let tree = Tree::new(p);
    let r0 = tree.path(p, None).0;
    let mut led = Ledger { tree, roots: vec![r0], nfs: HashSet::new() };
    let mut txs = vec![];
    // tx0: issuance of 100 units to Alice (public value in, asset revealed)
    let t0 = build(p, &led, rng, &alice, asset, [None, None], [(alice.apk(p), 100), (alice.apk(p), 0)], 100, 0);
    let idx0 = apply(p, &mut led, &t0);
    let a100 = t0.out[0].clone();
    txs.push(t0);
    // tx1: Alice pays 37 to Bob, keeps 63
    let t1 = build(p, &led, rng, &alice, asset, [Some((a100, idx0[0])), None], [(bob.apk(p), 37), (alice.apk(p), 63)], 0, 0);
    let idx1 = apply(p, &mut led, &t1);
    let b37 = t1.out[0].clone();
    txs.push(t1);
    // tx2: Bob pays 12 to Carla, keeps 25
    let t2 = build(p, &led, rng, &bob, asset, [Some((b37, idx1[0])), None], [(carla.apk(p), 12), (bob.apk(p), 25)], 0, 0);
    apply(p, &mut led, &t2);
    txs.push(t2);
    (txs, led, vec![("alice", alice), ("bob", bob), ("carla", carla)])
}

fn main() {
    let mode = std::env::args().nth(1).unwrap_or("all".into());
    if mode == "attack" { attack::run(); return; }
    let out = std::path::Path::new("out");
    fs::create_dir_all(out).unwrap();
    let t = Instant::now();
    let p = Arc::new(Params::new());
    let param_ms = t.elapsed().as_secs_f64() * 1e3;
    let mut rng = StdRng::seed_from_u64(20261216);
    let (txs, led, _keys) = scenario(&p, &mut rng);
    let mut res = serde_json::Map::new();
    res.insert("poseidon_param_gen_ms".into(), param_ms.into());
    res.insert("rayon_threads".into(), (rayon_threads() as u64).into());

    if mode == "all" || mode == "setup" {
        // constraint count
        let cs = ConstraintSystem::<Fr>::new_ref();
        txs[1].clone().generate_constraints(cs.clone()).unwrap();
        cs.finalize();
        assert!(cs.is_satisfied().unwrap());
        res.insert("num_constraints".into(), (cs.num_constraints() as u64).into());
        res.insert("num_instance_vars".into(), (cs.num_instance_variables() as u64).into());
        res.insert("num_witness_vars".into(), (cs.num_witness_variables() as u64).into());
        // setup (single party, local randomness: NOT a ceremony)
        let mut srng = StdRng::from_entropy();
        let t = Instant::now();
        let (pk, vk) = Groth16::<Bls12_381>::circuit_specific_setup(txs[1].clone(), &mut srng).unwrap();
        res.insert("setup_ms".into(), (t.elapsed().as_secs_f64() * 1e3).into());
        for (name, c) in [("compressed", Compress::Yes), ("uncompressed", Compress::No)] {
            res.insert(format!("pk_bytes_{name}"), (pk.serialized_size(c) as u64).into());
            res.insert(format!("vk_bytes_{name}"), (vk.serialized_size(c) as u64).into());
        }
        let mut f = vec![]; pk.serialize_uncompressed(&mut f).unwrap(); fs::write(out.join("pk.bin"), f).unwrap();
        let mut f = vec![]; vk.serialize_compressed(&mut f).unwrap(); fs::write(out.join("vk.bin"), f).unwrap();
    }
    if mode == "all" || mode == "prove" {
        let t = Instant::now();
        let pk = ProvingKey::<Bls12_381>::deserialize_with_mode(&fs::read(out.join("pk.bin")).unwrap()[..], Compress::No, Validate::No).unwrap();
        res.insert("pk_load_ms".into(), (t.elapsed().as_secs_f64() * 1e3).into());
        let mut times = vec![];
        let reps = if mode == "prove" { 1 } else { 5 };
        for (k, tx) in txs.iter().enumerate() {
            let mut last = None;
            for _ in 0..(if k == 1 { reps } else { 1 }) {
                let t = Instant::now();
                let proof = Groth16::<Bls12_381>::prove(&pk, tx.clone(), &mut rng).unwrap();
                times.push(t.elapsed().as_secs_f64() * 1e3);
                last = Some(proof);
            }
            let proof = last.unwrap();
            let mut f = vec![]; proof.serialize_compressed(&mut f).unwrap();
            res.insert("proof_bytes_compressed".into(), (f.len() as u64).into());
            res.insert("proof_bytes_uncompressed".into(), (proof.serialized_size(Compress::No) as u64).into());
            fs::write(out.join(format!("proof_tx{k}.bin")), &f).unwrap();
            let pubs: Vec<String> = tx.public.to_vec().iter().map(|x| x.to_string()).collect();
            fs::write(out.join(format!("public_tx{k}.json")), serde_json::to_string_pretty(&pubs).unwrap()).unwrap();
            let pj = serde_json::json!({"protocol": "groth16", "curve": "bls12381",
                "pi_a": g1_json(&proof.a), "pi_b": g2_json(&proof.b), "pi_c": g1_json(&proof.c)});
            fs::write(out.join(format!("proof_tx{k}.snarkjs.json")), serde_json::to_string_pretty(&pj).unwrap()).unwrap();
        }
        res.insert("prove_ms_all".into(), serde_json::json!(times));
        res.insert("prove_ms_median".into(), median(times).into());
    }
    if mode == "all" || mode == "verify" {
        let vk = VerifyingKey::<Bls12_381>::deserialize_compressed(&fs::read(out.join("vk.bin")).unwrap()[..]).unwrap();
        let vkj = serde_json::json!({"protocol": "groth16", "curve": "bls12381", "nPublic": 9,
            "vk_alpha_1": g1_json(&vk.alpha_g1), "vk_beta_2": g2_json(&vk.beta_g2),
            "vk_gamma_2": g2_json(&vk.gamma_g2), "vk_delta_2": g2_json(&vk.delta_g2),
            "IC": vk.gamma_abc_g1.iter().map(g1_json).collect::<Vec<_>>()});
        fs::write(out.join("vk.snarkjs.json"), serde_json::to_string_pretty(&vkj).unwrap()).unwrap();
        let pvk = prepare_verifying_key(&vk);
        let mut vt = vec![];
        let mut ok = vec![];
        for (k, tx) in txs.iter().enumerate() {
            let proof = Proof::<Bls12_381>::deserialize_compressed(&fs::read(out.join(format!("proof_tx{k}.bin"))).unwrap()[..]).unwrap();
            let pubs = tx.public.to_vec();
            for _ in 0..20 {
                let t = Instant::now();
                let r = Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &pubs, &proof).unwrap();
                vt.push(t.elapsed().as_secs_f64() * 1e3);
                assert!(r);
            }
            ok.push(true);
            // negative tests: each public input altered by +1 must be rejected
            let mut rejected = 0;
            for i in 0..pubs.len() {
                let mut bad = pubs.clone();
                bad[i] += Fr::from(1u64);
                if !Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &bad, &proof).unwrap() { rejected += 1; }
            }
            res.insert(format!("tx{k}_tampered_public_rejected"), format!("{rejected}/{}", pubs.len()).into());
            // proof from another tx with this tx's public inputs
            let other = Proof::<Bls12_381>::deserialize_compressed(&fs::read(out.join(format!("proof_tx{}.bin", (k + 1) % 3))).unwrap()[..]).unwrap();
            res.insert(format!("tx{k}_foreign_proof_rejected"),
                (!Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &pubs, &other).unwrap()).into());
        }
        res.insert("verify_ms_median".into(), median(vt).into());
        res.insert("verify_ok_all_txs".into(), ok.iter().all(|x| *x).into());
        // unsatisfied witness: Alice tries to pay 38 with a 100 note while keeping 63
        let mut bad = txs[1].clone();
        bad.out[0].v = 38;
        bad.public.cm_out[0] = bad.out[0].cm(&p);
        let cs = ConstraintSystem::<Fr>::new_ref();
        bad.generate_constraints(cs.clone()).unwrap();
        res.insert("inflation_witness_unsatisfied".into(), (!cs.is_satisfied().unwrap()).into());
        // ledger: replay of tx1 must be refused by the nullifier set
        let replay = led.nfs.contains(&fr_bytes(&txs[1].public.nf[0]));
        res.insert("ledger_nullifier_present_for_replay_check".into(), replay.into());
    }
    // final balances (from ledger + note openings known to the test)
    res.insert("scenario_final_values".into(), serde_json::json!({
        "alice_change": txs[1].out[1].v, "bob_change": txs[2].out[1].v, "carla": txs[2].out[0].v }));
    let s = serde_json::to_string_pretty(&serde_json::Value::Object(res)).unwrap();
    println!("{s}");
    fs::write(out.join(format!("results_{mode}.json")), s).unwrap();
}

fn rayon_threads() -> usize { std::env::var("RAYON_NUM_THREADS").ok().and_then(|s| s.parse().ok()).unwrap_or_else(|| std::thread::available_parallelism().map(|n| n.get()).unwrap_or(1)) }

#[allow(dead_code)]
fn _unused(_: G1Affine, _: G2Affine) {}

mod attack;

