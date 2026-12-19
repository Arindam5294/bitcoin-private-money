//! E2 measurements (release): constraints, insecure setup, key sizes, prove, verify, record bytes,
//! receiver scanning cost, and vB with E's measured cost model (benchmarks/results/cost_model.csv).
use ark_bls12_381::Fr;
use ark_ec::CurveGroup;
use ark_ff::{UniformRand, Zero};
use ark_serialize::{CanonicalSerialize, Compress};
use pbit_core::merkle::{MerklePath, Tree, DEPTH};
use pbit_e2::*;
use ark_snark::SNARK;
use std::time::Instant;

fn median(mut v: Vec<f64>) -> f64 { v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[v.len() / 2] }

fn main() {
    let reps: usize = std::env::args().nth(1).map(|s| s.parse().unwrap()).unwrap_or(5);
    let mut rng = rand::thread_rng();
    let n_constraints = num_constraints();
    let t = Instant::now();
    let (pk, vk) = setup_insecure([0x2b; 32]);
    let setup_ms = t.elapsed().as_secs_f64() * 1e3;
    let (alice, bob) = (E2Keys::from_seed64(&[1; 64]), E2Keys::from_seed64(&[2; 64]));
    let asset = pbit_core::note::asset_from_manifest_id(&[7u8; 36]);
    // Alice spends a 100 note in a 3-leaf tree: 37 to Bob, 63 change, 0 fee
    let n100 = Note { owner: alice.a_pk(), v: 100, asset, rho: Fr::rand(&mut rng), rcm: Fr::rand(&mut rng) };
    let mut tree = Tree::new();
    tree.append(Fr::rand(&mut rng));
    let pos = tree.append(n100.cm());
    tree.append(Fr::rand(&mut rng));
    let dummy = Note { owner: alice.a_pk(), v: 0, asset, rho: Fr::rand(&mut rng), rcm: Fr::rand(&mut rng) };
    let nf = [n100.nf(&alice.nk), dummy.nf(&alice.nk)];
    let outs = [(&bob, 37u64), (&alice, 63u64), (&alice, 0u64)];
    let rcm: Vec<Fr> = (0..3).map(|_| Fr::rand(&mut rng)).collect();
    let cm: Vec<Fr> = (0..3).map(|j| Note { owner: outs[j].0.a_pk(), v: outs[j].1, asset, rho: rho_out(&nf[0], &nf[1], j), rcm: rcm[j] }.cm()).collect();
    let esk = derive_esk(&alice.nsk, &nf, &[cm[0], cm[1], cm[2]]);
    let epk = (base() * esk).into_affine();
    let ct: [[Fr; 2]; 3] = std::array::from_fn(|j| encrypt(&esk, &outs[j].0.pk, j, outs[j].1, rcm[j]));
    let x = public_inputs(&[tree.root(), nf[0], nf[1], cm[0], cm[1], cm[2], Fr::zero(), Fr::zero(), Fr::zero(), Fr::from(9u64)], &epk, &ct);
    let w = WitnessE2 {
        ask: alice.ask, nsk: alice.nsk, ivk_own: alice.ivk, asset, esk,
        inputs: [InputW { v: 100, rho: n100.rho, rcm: n100.rcm, path: tree.path(pos).unwrap() },
                 InputW { v: 0, rho: dummy.rho, rcm: dummy.rcm, path: MerklePath { siblings: [Fr::zero(); DEPTH], bits: [false; DEPTH] } }],
        outputs: std::array::from_fn(|j| OutputW { auth: outs[j].0.auth, pk: outs[j].0.pk, v: outs[j].1, rcm: rcm[j] }),
    };
    let mut pt = vec![];
    let mut st = vec![];
    let mut proof = [0u8; 192];
    for _ in 0..reps {
        let t = Instant::now(); assert!(is_satisfied(CircuitE2::new(&x, &w))); st.push(t.elapsed().as_secs_f64() * 1e3);
        let t = Instant::now(); proof = prove(&pk, &x, &w).unwrap(); pt.push(t.elapsed().as_secs_f64() * 1e3);
    }
    // verification with a VK prepared once (same convention as the v0.1 measurements): strict decoding + pairing check
    let pvk = ark_groth16::prepare_verifying_key(&vk);
    let mut vt = vec![];
    for _ in 0..(reps * 10) {
        let t = Instant::now();
        let p = <ark_groth16::Proof<ark_bls12_381::Bls12_381> as ark_serialize::CanonicalDeserialize>::deserialize_compressed(&proof[..]).unwrap();
        assert!(ark_groth16::Groth16::<ark_bls12_381::Bls12_381>::verify_with_processed_vk(&pvk, &x, &p).unwrap());
        vt.push(t.elapsed().as_secs_f64() * 1e3);
    }
    assert!(verify(&vk, &x, &proof));
    // receiver scanning: one record, recipient (Bob) and non-recipient (Carla) over the 3 outputs
    let carla = E2Keys::from_seed64(&[3; 64]);
    let scan = |k: &E2Keys| {
        let mut v = vec![];
        for _ in 0..200 {
            let t = Instant::now();
            let e = epk_from_bytes(&epk_to_bytes(&epk)).unwrap();
            for j in 0..3 { std::hint::black_box(try_decrypt(k, &e, &ct[j], j, &nf, asset, &cm[j])); }
            v.push(t.elapsed().as_secs_f64() * 1e6);
        }
        median(v)
    };
    let (scan_hit_us, scan_miss_us) = (scan(&bob), scan(&carla));
    // record bytes: v0.1 TRANSFER (spec §6.2) = 664; E2 replaces epk(33) + 3 x ct(89) by epk_jubjub(32) + 6 x Fr(32)
    let rec_v01 = 664usize;
    let rec_e2 = rec_v01 - 33 - 3 * 89 + 32 + 6 * 32;
    // E's measured model: marginal 167.72 vB per v0.1 record, fixed 286.28 vB per carrier; witness = 1 WU/B
    let marginal_e2 = 167.72 - (rec_v01 as f64 - rec_e2 as f64) / 4.0;
    let out = serde_json::json!({
        "relation": "R_transfer v0.2-E2 (v0.1 + C1' + E2..E5), research crate",
        "threads": std::env::var("RAYON_NUM_THREADS").unwrap_or("default(10)".into()),
        "num_constraints": n_constraints, "num_public_inputs": N_PUBLIC,
        "setup_insecure_ms": setup_ms,
        "pk_bytes_compressed": pk.serialized_size(Compress::Yes), "vk_bytes_compressed": vk.serialized_size(Compress::Yes),
        "satisfaction_check_ms_median": median(st), "prove_ms_median": median(pt.clone()), "prove_includes": "satisfaction check + Groth16 prove", "prove_ms_all": pt,
        "verify_ms_median": median(vt),
        "scan_one_record_recipient_us": scan_hit_us, "scan_one_record_non_recipient_us": scan_miss_us,
        "record_bytes_v01": rec_v01, "record_bytes_e2": rec_e2,
        "vB_marginal_v01": 167.72, "vB_marginal_e2": marginal_e2,
        "vB_self_publish_v01": 286.28 + 167.72, "vB_self_publish_e2": 286.28 + marginal_e2,
    });
    println!("{}", serde_json::to_string_pretty(&out).unwrap());
}
