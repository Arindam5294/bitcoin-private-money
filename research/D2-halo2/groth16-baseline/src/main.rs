//! Usage: d2-groth16-baseline <D out dir> <N>. Reads vk.bin, proof_tx1.bin, public_tx1.json
//! (read-only), verifies N times with a prepared VK; also N times with public input 3 altered
//! (invalid record). Reports wall and process-CPU (getrusage) median / p95 per verification.
use std::{fs, path::PathBuf, str::FromStr, time::Instant};

use ark_bls12_381::{Bls12_381, Fr};
use ark_groth16::{prepare_verifying_key, Groth16, Proof, VerifyingKey};
use ark_serialize::CanonicalDeserialize;
use ark_snark::SNARK;

fn cpu_ms() -> f64 {
    let mut ru: libc::rusage = unsafe { std::mem::zeroed() };
    unsafe { libc::getrusage(libc::RUSAGE_SELF, &mut ru) };
    let t = |tv: libc::timeval| tv.tv_sec as f64 * 1e3 + tv.tv_usec as f64 / 1e3;
    t(ru.ru_utime) + t(ru.ru_stime)
}

fn med_p95(mut v: Vec<f64>) -> (f64, f64) {
    v.sort_by(|a, b| a.partial_cmp(b).unwrap());
    let i = ((v.len() as f64) * 0.95).ceil() as usize - 1;
    (v[v.len() / 2], v[i.min(v.len() - 1)])
}

fn main() {
    let dir = PathBuf::from(std::env::args().nth(1).expect("dir"));
    let n: usize = std::env::args().nth(2).and_then(|s| s.parse().ok()).unwrap_or(200);
    let vk_bytes = fs::read(dir.join("vk.bin")).unwrap();
    let proof_bytes = fs::read(dir.join("proof_tx1.bin")).unwrap();
    let pubs: Vec<Fr> = fs::read_to_string(dir.join("public_tx1.json")).unwrap()
        .split('"').filter(|s| s.chars().all(|c| c.is_ascii_digit()) && !s.is_empty())
        .map(|s| Fr::from_str(s).unwrap()).collect();
    assert_eq!(pubs.len(), 9);
    let vk = VerifyingKey::<Bls12_381>::deserialize_compressed(&vk_bytes[..]).unwrap();
    let pvk = prepare_verifying_key(&vk);
    let mut bad = pubs.clone();
    bad[3] += Fr::from(1u64);
    let (mut w_ok, mut c_ok, mut w_bad, mut c_bad, mut w_full, mut c_full) = (vec![], vec![], vec![], vec![], vec![], vec![]);
    for _ in 0..n {
        let (t, c) = (Instant::now(), cpu_ms());
        let proof = Proof::<Bls12_381>::deserialize_compressed(&proof_bytes[..]).unwrap();
        assert!(Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &pubs, &proof).unwrap());
        w_full.push(t.elapsed().as_secs_f64() * 1e3); c_full.push(cpu_ms() - c);
        let proof = Proof::<Bls12_381>::deserialize_compressed(&proof_bytes[..]).unwrap();
        let (t, c) = (Instant::now(), cpu_ms());
        assert!(Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &pubs, &proof).unwrap());
        w_ok.push(t.elapsed().as_secs_f64() * 1e3); c_ok.push(cpu_ms() - c);
        let (t, c) = (Instant::now(), cpu_ms());
        assert!(!Groth16::<Bls12_381>::verify_with_processed_vk(&pvk, &bad, &proof).unwrap());
        w_bad.push(t.elapsed().as_secs_f64() * 1e3); c_bad.push(cpu_ms() - c);
    }
    let threads = std::env::var("RAYON_NUM_THREADS").unwrap_or_else(|_| "default".into());
    for (name, w, c) in [("groth16 verify valid (prepared vk)", w_ok, c_ok), ("groth16 verify invalid (x3+1)", w_bad, c_bad), ("groth16 deserialize(validate)+verify", w_full, c_full)] {
        let (wm, wp) = med_p95(w);
        let (cm, cp) = med_p95(c);
        println!("{name} x{n} [threads {threads}]: wall median {wm:.3} ms p95 {wp:.3} ms | cpu median {cm:.3} ms p95 {cp:.3} ms");
    }
}
