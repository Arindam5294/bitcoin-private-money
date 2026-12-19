//! Groth16 (BLS12-381) verification cost breakdown and batch verification (random linear combination).
//! Reads out/vk.bin, out/proof_tx{0,1,2}.bin, out/public_tx{0,1,2}.json produced by `d-ark-bench all`.
//! Batch check: prod_i e(r_i A_i, B_i) * e(-(sum r_i) alpha, beta) * e(-acc, gamma) * e(-sum r_i C_i, delta) == 1,
//! with acc = MSM(IC, (sum r_i, sum_i r_i x_i1, ...)) (public inputs aggregated before the MSM).
use ark_bls12_381::{Bls12_381, Fr, G1Affine, G1Projective, G2Affine};
use ark_ec::{pairing::Pairing, AffineRepr, CurveGroup, VariableBaseMSM};
use ark_ff::{PrimeField, UniformRand, Zero};
use ark_groth16::{prepare_verifying_key, Groth16, Proof, VerifyingKey};
use ark_serialize::{CanonicalDeserialize, Compress, Validate};
use rand::{rngs::StdRng, SeedableRng};
use std::{fs, str::FromStr, time::Instant};

fn median(mut v: Vec<f64>) -> f64 { v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[v.len() / 2] }

fn batch_verify(vk: &VerifyingKey<Bls12_381>, items: &[(Proof<Bls12_381>, Vec<Fr>)], rng: &mut StdRng) -> bool {
    let n = items.len();
    let mut rs = Vec::with_capacity(n);
    for _ in 0..n { let b: u128 = rand::Rng::gen(rng); rs.push(Fr::from(b)); } // 128-bit random weights
    let k = vk.gamma_abc_g1.len();
    let mut agg = vec![Fr::zero(); k];
    let mut rsum = Fr::zero();
    for ((_, x), r) in items.iter().zip(&rs) { rsum += r; agg[0] += r; for j in 0..x.len() { agg[j + 1] += *r * x[j]; } }
    let acc = G1Projective::msm(&vk.gamma_abc_g1, &agg).unwrap();
    let cs: Vec<G1Affine> = items.iter().map(|(p, _)| p.c).collect();
    let csum = G1Projective::msm(&cs, &rs).unwrap();
    let mut g1: Vec<G1Affine> = items.iter().zip(&rs).map(|((p, _), r)| (p.a * r).into_affine()).collect();
    let mut g2: Vec<G2Affine> = items.iter().map(|(p, _)| p.b).collect();
    g1.push((-(vk.alpha_g1 * rsum)).into_affine()); g2.push(vk.beta_g2);
    g1.push((-acc).into_affine()); g2.push(vk.gamma_g2);
    g1.push((-csum).into_affine()); g2.push(vk.delta_g2);
    Bls12_381::multi_pairing(g1, g2).is_zero()
}

fn main() {
    let vk = VerifyingKey::<Bls12_381>::deserialize_compressed(&fs::read("out/vk.bin").unwrap()[..]).unwrap();
    let pvk = prepare_verifying_key(&vk);
    let mut base = vec![];
    let mut raw = vec![];
    for k in 0..3 {
        let b = fs::read(format!("out/proof_tx{k}.bin")).unwrap();
        let p = Proof::<Bls12_381>::deserialize_compressed(&b[..]).unwrap();
        let s: Vec<String> = serde_json::from_str(&fs::read_to_string(format!("out/public_tx{k}.json")).unwrap()).unwrap();
        let x: Vec<Fr> = s.iter().map(|v| Fr::from_str(v).unwrap()).collect();
        base.push((p, x)); raw.push(b);
    }
    // 1) deserialization with full validation (on-curve + subgroup), per proof
    let mut t = vec![];
    for i in 0..300 { let st = Instant::now(); let p = Proof::<Bls12_381>::deserialize_with_mode(&raw[i % 3][..], Compress::Yes, Validate::Yes).unwrap(); t.push(st.elapsed().as_secs_f64() * 1e3); std::hint::black_box(p); }
    let deser_ms = median(t);
    let mut t = vec![];
    for i in 0..300 { let st = Instant::now(); let p = Proof::<Bls12_381>::deserialize_with_mode(&raw[i % 3][..], Compress::Yes, Validate::No).unwrap(); t.push(st.elapsed().as_secs_f64() * 1e3); std::hint::black_box(p); }
    let deser_novalidate_ms = median(t);
    // 2) single verification breakdown
    let mut tp = vec![]; let mut tv = vec![]; let mut tall = vec![];
    for i in 0..300 {
        let (p, x) = &base[i % 3];
        let st = Instant::now(); let acc = Groth16::<Bls12_381>::prepare_inputs(&pvk, x).unwrap(); tp.push(st.elapsed().as_secs_f64() * 1e3);
        let st = Instant::now(); let ok = Groth16::<Bls12_381>::verify_proof_with_prepared_inputs(&pvk, p, &acc).unwrap(); tv.push(st.elapsed().as_secs_f64() * 1e3);
        assert!(ok);
        let st = Instant::now(); assert!(Groth16::<Bls12_381>::verify_proof(&pvk, p, x).unwrap()); tall.push(st.elapsed().as_secs_f64() * 1e3);
    }
    // single verify with public inputs via MSM instead of sequential scalar mults
    let mut tmsm = vec![];
    for i in 0..300 {
        let (p, x) = &base[i % 3];
        let st = Instant::now();
        let mut sc = vec![Fr::from(1u64)]; sc.extend_from_slice(x);
        let acc = G1Projective::msm(&vk.gamma_abc_g1, &sc).unwrap();
        let ok = Groth16::<Bls12_381>::verify_proof_with_prepared_inputs(&pvk, p, &acc).unwrap();
        tmsm.push(st.elapsed().as_secs_f64() * 1e3); assert!(ok);
    }
    // 3) batch verification
    let mut rng = StdRng::seed_from_u64(7);
    let mut out = serde_json::Map::new();
    out.insert("deserialize_validate_ms".into(), deser_ms.into());
    out.insert("deserialize_novalidate_ms".into(), deser_novalidate_ms.into());
    out.insert("single_prepare_inputs_ms".into(), median(tp).into());
    out.insert("single_pairing_ms".into(), median(tv).into());
    out.insert("single_verify_total_ms".into(), median(tall).into());
    out.insert("single_verify_msm_inputs_ms".into(), median(tmsm).into());
    for n in [1usize, 2, 8, 64, 668] {
        let items: Vec<_> = (0..n).map(|i| base[i % 3].clone()).collect();
        let reps = if n >= 64 { 5 } else { 30 };
        let mut tb = vec![];
        for _ in 0..reps { let st = Instant::now(); assert!(batch_verify(&vk, &items, &mut rng)); tb.push(st.elapsed().as_secs_f64() * 1e3); }
        let m = median(tb);
        out.insert(format!("batch_n{n}_total_ms"), m.into());
        out.insert(format!("batch_n{n}_per_proof_ms"), (m / n as f64).into());
        // one tampered public input inside the batch must make the batch fail
        let mut bad = items.clone(); let last = n - 1; bad[last].1[1] += Fr::from(1u64);
        out.insert(format!("batch_n{n}_with_one_tampered_rejected"), (!batch_verify(&vk, &bad, &mut rng)).into());
    }
    out.insert("threads".into(), std::env::var("RAYON_NUM_THREADS").unwrap_or("default(10)".into()).into());
    println!("{}", serde_json::to_string_pretty(&serde_json::Value::Object(out)).unwrap());
}
