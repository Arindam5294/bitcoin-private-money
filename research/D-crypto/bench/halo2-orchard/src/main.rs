//! Measures Halo2-IPA (Pasta) proofs of the production Zcash Orchard circuit (orchard 0.17.0,
//! circuit version FixedPostNu6_2, i.e. after the ZIP 257 fix). A 2-action bundle is the Orchard
//! equivalent of a 2-input/2-output transfer (padding spends are dummy, but the circuit and the
//! proof size are the same as for real spends). Mirrors orchard-0.17.0/benches/circuit.rs.
use orchard::{
    builder::{Builder, BundleType},
    bundle::BundleVersion,
    circuit::{OrchardCircuitVersion, ProvingKey, VerifyingKey},
    keys::{FullViewingKey, Scope, SpendingKey},
    value::NoteValue,
    Anchor, Bundle,
};
use rand::{rand_core::UnwrapErr, rngs::SysRng};
use std::time::Instant;

fn median(mut v: Vec<f64>) -> f64 { v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[v.len() / 2] }

fn main() {
    let n_actions: usize = std::env::args().nth(1).map(|s| s.parse().unwrap()).unwrap_or(2);
    let reps: usize = std::env::args().nth(2).map(|s| s.parse().unwrap()).unwrap_or(5);
    let rng = UnwrapErr(SysRng);
    let sk = SpendingKey::from_bytes([7; 32]).unwrap(); // public test key from the upstream bench
    let recipient = FullViewingKey::from(&sk).address_at(0u32, Scope::External);
    let t = Instant::now();
    let vk = VerifyingKey::build(OrchardCircuitVersion::FixedPostNu6_2);
    let vk_ms = t.elapsed().as_secs_f64() * 1e3;
    let t = Instant::now();
    let pk = ProvingKey::build(OrchardCircuitVersion::FixedPostNu6_2);
    let pk_ms = t.elapsed().as_secs_f64() * 1e3;

    let mut builder = Builder::new(
        BundleType::DEFAULT,
        BundleVersion::orchard_v2(),
        BundleVersion::orchard_v2().default_flags(),
        Anchor::from_bytes([0; 32]).unwrap(),
    ).unwrap();
    for _ in 0..n_actions {
        builder.add_output(None, recipient, NoteValue::from_raw(10), [0; 512]).unwrap();
    }
    let bundle: Bundle<_, i64> = builder.build(rng).unwrap().unwrap().0;
    let instances: Vec<_> = bundle.actions().iter().map(|a| a.to_instance(*bundle.flags(), *bundle.anchor())).collect();
    let mut pt = vec![];
    let mut proof = None;
    for _ in 0..reps {
        let t = Instant::now();
        let p = bundle.authorization().create_proof(&pk, &instances, rng).unwrap();
        pt.push(t.elapsed().as_secs_f64() * 1e3);
        proof = Some(p);
    }
    let proof = proof.unwrap();
    let mut vt = vec![];
    for _ in 0..10 {
        let t = Instant::now();
        assert!(proof.verify(&vk, &instances).is_ok());
        vt.push(t.elapsed().as_secs_f64() * 1e3);
    }
    let out = serde_json::json!({
        "orchard_crate": "0.17.0", "circuit_version": "FixedPostNu6_2", "k": 11,
        "actions_in_bundle": bundle.actions().len(),
        "proof_bytes": proof.as_ref().len(),
        "vk_build_ms": vk_ms, "pk_build_ms": pk_ms,
        "prove_ms_all": pt, "prove_ms_median": median(pt.clone()),
        "verify_ms_median": median(vt),
    });
    println!("{}", serde_json::to_string_pretty(&out).unwrap());
}
