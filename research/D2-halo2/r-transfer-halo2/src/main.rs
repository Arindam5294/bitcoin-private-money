//! CLI for the D2 experiment. Modes: info | scenario | negative | mutation | bench-prove N |
//! bench-verify N | ram-prove | ram-verify
use std::{fs, path::PathBuf, time::Instant};

use ff::{Field, PrimeField};
use halo2_proofs::{dev::CircuitCost, dev::MockProver, plonk::BatchVerifier};
use pasta_curves::vesta;
use r_transfer_halo2::{
    checks::{self, run_suite, run_suite_dyn},
    circuit::{mutant, TransferCircuit, N_PUBLIC, PUBLIC_NAMES},
    harness::*,
    hash::Fp,
    native::*,
};

const SEED: u64 = 20261216;

fn out_dir() -> PathBuf {
    let d = PathBuf::from(env!("CARGO_MANIFEST_DIR")).join("..").join("out");
    fs::create_dir_all(&d).unwrap();
    d
}

fn hexfp(x: &Fp) -> String {
    hex::encode(x.to_repr())
}

/// Process CPU time (user + sys, all threads), via getrusage.
fn cpu_ms() -> f64 {
    let mut ru: libc::rusage = unsafe { std::mem::zeroed() };
    unsafe { libc::getrusage(libc::RUSAGE_SELF, &mut ru) };
    let t = |tv: libc::timeval| tv.tv_sec as f64 * 1e3 + tv.tv_usec as f64 / 1e3;
    t(ru.ru_utime) + t(ru.ru_stime)
}

fn threads() -> String {
    std::env::var("RAYON_NUM_THREADS").unwrap_or_else(|_| "default(all cores)".into())
}

fn info() {
    let c = TransferCircuit::<0>::default();
    let mut cs = halo2_proofs::plonk::ConstraintSystem::<Fp>::default();
    let _ = <TransferCircuit<0> as halo2_proofs::plonk::Circuit<Fp>>::configure(&mut cs);
    println!("cs.degree = {}", cs.degree());
    println!("cs.blinding_factors = {}", cs.blinding_factors());
    println!("cs.minimum_rows = {}", cs.minimum_rows());
    // smallest k for which the honest scenario satisfies MockProver
    let vk_tmp = [0u8; 32];
    let s = build_scenario(&vk_tmp, SEED);
    for k in 10..=13u32 {
        let circuit = TransferCircuit::<0> { w: Some(s.txs[1].witness.clone()) };
        match MockProver::run(k, &circuit, vec![s.txs[1].public.to_vec()]) {
            Ok(p) => println!("k = {k}: MockProver synthesis ok, verify = {:?}", p.verify().map_err(|e| e.len())),
            Err(e) => println!("k = {k}: MockProver synthesis error: {e:?}"),
        }
    }
    let cost = CircuitCost::<vesta::Point, TransferCircuit<0>>::measure(K, &c);
    println!("CircuitCost(k={K}) = {cost:#?}");
    let ps: usize = cost.proof_size(1).into();
    println!("CircuitCost estimated proof size (1 instance) = {ps} B");
}

fn scenario() {
    println!("threads = {}", threads());
    let keys = keygen::<0>(K);
    println!("k = {K}");
    println!("keygen: Params::new = {:.1} ms, keygen_vk = {:.1} ms, keygen_pk = {:.1} ms", keys.t_params_ms, keys.t_vk_ms, keys.t_pk_ms);
    println!("vk_id (SHA256 of pinned VK) = {}", hex::encode(keys.vk_id));
    let s = build_scenario(&keys.vk_id, SEED);
    let names = ["tx0 MINT 100 -> Alice", "tx1 Alice 100 -> Bob 37 / Alice 63 / fee 0", "tx2 Bob 37 -> Carla 12 / Bob 25 / fee 0"];
    let mut proofs = vec![];
    let mut ledger = Ledger::new();
    for (i, tx) in s.txs.iter().enumerate() {
        // validator path: V2/V3/V4 then proof, with public inputs recomputed from the record
        let nfb = [fp_bytes(&tx.record.nf[0]), fp_bytes(&tx.record.nf[1])];
        let cmb = [fp_bytes(&tx.record.cm[0]), fp_bytes(&tx.record.cm[1]), fp_bytes(&tx.record.cm[2])];
        ledger.precheck(&nfb, &cmb, tx.record.anchor_height).expect("precheck");
        let t = Instant::now();
        let proof = prove::<0>(&keys, &tx.witness, &tx.public).expect("prove");
        let tp = t.elapsed().as_secs_f64() * 1e3;
        let public_v = public_from_record(&ledger.roots, &tx.record, &keys.vk_id, s.asset);
        assert_eq!(public_v, tx.public, "validator recomputation of x");
        let t = Instant::now();
        let ok = verify::<0>(&keys, &proof, &public_v);
        let tv = t.elapsed().as_secs_f64() * 1e3;
        let mut rec = tx.record.clone();
        rec.proof = proof.clone();
        let rb = rec.encode();
        println!("{}: prove {:.1} ms, proof {} B, verify {} in {:.2} ms, record {} B (kind 0x{:02x})", names[i], tp, proof.len(), ok, tv, rb.len(), rec.kind);
        assert!(ok);
        ledger.apply(&tx.record.nf, &tx.record.cm);
        fs::write(out_dir().join(format!("proof_tx{i}.bin")), &proof).unwrap();
        fs::write(out_dir().join(format!("record_tx{i}.bin")), &rb).unwrap();
        let pubs: Vec<String> = tx.public.iter().map(hexfp).collect();
        fs::write(out_dir().join(format!("public_tx{i}.txt")), pubs.join("\n") + "\n").unwrap();
        proofs.push(proof);
    }
    // ledger state digest-like summary
    println!("ledger: height {}, leaves {}, nullifiers {}, root {}", ledger.height(), ledger.tree.leaves.len(), ledger.nullifiers.len(), hexfp(ledger.roots.last().unwrap()));
    // balances as decrypted by owners (native notes)
    println!("notes: Bob 37 spent; Alice 63, Carla 12, Bob 25 unspent; zero-value notes: 4 (tx0 x2, tx1 x1, tx2 x1)");

    // altered public inputs, real proofs
    let mut rejected = 0;
    let mut total = 0;
    for (i, tx) in s.txs.iter().enumerate() {
        for j in 0..N_PUBLIC {
            let mut p = tx.public;
            p[j] += Fp::ONE;
            let ok = verify::<0>(&keys, &proofs[i], &p);
            total += 1;
            if !ok { rejected += 1; } else { println!("  ACCEPTED altered {} on tx{i}", PUBLIC_NAMES[j]); }
        }
    }
    println!("altered public input (+1), real proof: rejected {rejected}/{total}");
    // proof of another tx
    let cross = verify::<0>(&keys, &proofs[1], &s.txs[2].public);
    println!("proof of tx1 against public inputs of tx2: verify = {cross}");
    // one flipped byte in the proof
    let mut flipped_rej = 0;
    let positions = [0usize, 100, 500, 1000, proofs[1].len() / 2, proofs[1].len() - 33, proofs[1].len() - 1];
    for &pos in &positions {
        let mut pr = proofs[1].clone();
        pr[pos] ^= 0x01;
        if !verify::<0>(&keys, &pr, &s.txs[1].public) { flipped_rej += 1; }
    }
    println!("proof with one flipped bit at {} positions: rejected {flipped_rej}/{}", positions.len(), positions.len());
    // trailing bytes (zkSecurity 2026 Orchard audit, informational finding) and truncation
    let mut tr = proofs[1].clone();
    tr.extend_from_slice(&[0u8; 7]);
    let mut tc = proofs[1].clone();
    tc.pop();
    println!("proof + 7 trailing zero bytes: verify = {} | proof minus last byte: verify = {}", verify::<0>(&keys, &tr, &s.txs[1].public), verify::<0>(&keys, &tc, &s.txs[1].public));
    // T32: change one byte of M (ciphertext, epk, expiry, anchor height, memo) -> validator recomputes x -> reject
    let roots = &s.ledger_after.roots;
    let mut m_rej = 0;
    let mutations: Vec<(&str, Box<dyn Fn(&mut Record)>)> = vec![
        ("ct_0[10]", Box::new(|r: &mut Record| r.ct[0][10] ^= 1)),
        ("ct_2[88]", Box::new(|r: &mut Record| r.ct[2][88] ^= 1)),
        ("epk[5]", Box::new(|r: &mut Record| r.epk[5] ^= 1)),
        ("expiry_height", Box::new(|r: &mut Record| r.expiry_height = 1000)),
        ("memo", Box::new(|r: &mut Record| r.memo = vec![1])),
        ("kind (TRANSFER->MINT, v_pub_in 0)", Box::new(|r: &mut Record| r.kind = KIND_MINT)),
    ];
    for (name, f) in &mutations {
        let mut r = s.txs[1].record.clone();
        f(&mut r);
        let p = public_from_record(roots, &r, &keys.vk_id, s.asset);
        let ok = verify::<0>(&keys, &proofs[1], &p);
        if !ok { m_rej += 1; } else { println!("  ACCEPTED M change {name}"); }
    }
    // other network / other vk_id
    let mut other_vk = keys.vk_id;
    other_vk[0] ^= 1;
    let p = public_from_record(roots, &s.txs[1].record, &other_vk, s.asset);
    if !verify::<0>(&keys, &proofs[1], &p) { m_rej += 1; }
    println!("T32-style: one change in M (6 record fields + vk_id), recomputed ext_hash: rejected {m_rej}/{}", mutations.len() + 1);
    // V2 canonical encoding: nf + p
    let nf = s.txs[1].record.nf[0];
    let mut le = nf.to_repr();
    // add p (little-endian 256-bit addition) when it does not overflow 2^256
    let p_le: [u8; 32] = {
        let mut x = (-Fp::ONE).to_repr();
        // p - 1 -> p
        let mut carry = 1u16;
        for b in x.iter_mut() { let s = *b as u16 + carry; *b = s as u8; carry = s >> 8; }
        x
    };
    let mut carry = 0u16;
    for (a, b) in le.iter_mut().zip(p_le.iter()) { let s = *a as u16 + *b as u16 + carry; *a = s as u8; carry = s >> 8; }
    let overflow = carry != 0;
    println!("V2: decode(nf_0 + p) -> {:?} (overflowed 2^256: {overflow}); decode(nf_0) -> ok = {}", fp_decode_canonical(&le).map(|x| hexfp(&x)), fp_decode_canonical(&nf.to_repr()).is_some());
    // V4: replay of tx1 after it was applied
    let nfb = [fp_bytes(&s.txs[1].record.nf[0]), fp_bytes(&s.txs[1].record.nf[1])];
    let cmb = [fp_bytes(&s.txs[1].record.cm[0]), fp_bytes(&s.txs[1].record.cm[1]), fp_bytes(&s.txs[1].record.cm[2])];
    println!("V4 replay of tx1 after inclusion: {:?}", ledger.precheck(&nfb, &cmb, 1));
}

fn negative() {
    let keys = keygen::<0>(K);
    let s = build_scenario(&keys.vk_id, SEED);
    let res = run_suite::<0>(&s);
    let mut fails = 0;
    for o in &res {
        println!("[{}] {:<6} expect {:<6} got {:<6} | {} | {}", if o.pass() { "PASS" } else { "FAIL" }, o.id,
            if o.expect_ok { "accept" } else { "reject" }, if o.got.is_ok() { "accept" } else { "reject" }, o.what,
            o.got.as_ref().err().cloned().unwrap_or_default());
        if !o.pass() { fails += 1; }
    }
    println!("suite on honest circuit: {} cases, {} unexpected", res.len(), fails);

    // real-proof attempts for invalid witnesses on the honest circuit
    for c in checks::cases(&s) {
        if c.expect_ok || !["N1", "N5", "N6", "N7"].contains(&c.id) { continue; }
        match prove::<0>(&keys, &c.w, &c.public) {
            Err(e) => println!("real proof {}: prover refused: {}", c.id, e.chars().take(80).collect::<String>()),
            Ok(pr) => println!("real proof {}: proof produced ({} B), verify = {}", c.id, pr.len(), verify::<0>(&keys, &pr, &c.public)),
        }
    }
}

fn mutation() {
    let vk_tmp = [0u8; 32];
    let s = build_scenario(&vk_tmp, SEED);
    println!("baseline (honest circuit):");
    let base = run_suite_dyn(0, &s);
    println!("  {} cases, unexpected: {}", base.len(), base.iter().filter(|o| !o.pass()).count());
    for (m, name) in mutant::ALL {
        let res = run_suite_dyn(m, &s);
        let killers: Vec<String> = res.iter().filter(|o| !o.pass()).map(|o| o.id.clone()).collect();
        println!("mutant {m:>2} ({name}): {}", if killers.is_empty() { "SURVIVED (no MockProver test detects it)".to_string() } else { format!("KILLED by {}", killers.join(",")) });
    }
    // Required mutation demo with real proofs: mutant 1 (no range check on outputs)
    let km = keygen::<{ mutant::NO_C6_RANGE_OUT }>(K);
    let c = checks::cases(&s).into_iter().find(|c| c.id == "N1").unwrap();
    let pr = prove::<{ mutant::NO_C6_RANGE_OUT }>(&km, &c.w, &c.public).expect("mutant proves");
    println!("mutant 1, wrap witness 100 -> 200 + (p-100): real proof {} B, verify = {}", pr.len(), verify::<{ mutant::NO_C6_RANGE_OUT }>(&km, &pr, &c.public));
    let kh = keygen::<0>(K);
    match prove::<0>(&kh, &c.w, &c.public) {
        Err(e) => println!("honest circuit, same witness: prover refused: {}", e.chars().take(80).collect::<String>()),
        Ok(p) => println!("honest circuit, same witness: verify = {}", verify::<0>(&kh, &p, &c.public)),
    }
    // mutant 11: ext_hash not used by any constraint: is it still bound by the proof?
    let k11 = keygen::<{ mutant::NO_C12_EXT_USE }>(K);
    let tx = &s.txs[1];
    let pr = prove::<{ mutant::NO_C12_EXT_USE }>(&k11, &tx.witness, &tx.public).unwrap();
    let mut p = tx.public;
    p[9] += Fp::ONE;
    println!("mutant 11 (ext_hash unused): honest verify = {}, verify with ext_hash+1 = {}", verify::<{ mutant::NO_C12_EXT_USE }>(&k11, &pr, &tx.public), verify::<{ mutant::NO_C12_EXT_USE }>(&k11, &pr, &p));
}

fn bench_prove(n: usize) {
    println!("threads = {}", threads());
    let keys = keygen::<0>(K);
    println!("keygen: Params::new = {:.1} ms, keygen_vk = {:.1} ms, keygen_pk = {:.1} ms", keys.t_params_ms, keys.t_vk_ms, keys.t_pk_ms);
    let s = build_scenario(&keys.vk_id, SEED);
    let tx = &s.txs[1];
    let mut ts = vec![];
    let mut cs = vec![];
    let mut len = 0;
    for _ in 0..n {
        let (t, c) = (Instant::now(), cpu_ms());
        let p = prove::<0>(&keys, &tx.witness, &tx.public).unwrap();
        ts.push(t.elapsed().as_secs_f64() * 1e3);
        cs.push(cpu_ms() - c);
        len = p.len();
    }
    let (m, p95) = median_p95(ts.clone());
    let (cm, cp) = median_p95(cs);
    println!("prove tx1 x{n}: wall median {m:.1} ms, p95 {p95:.1} ms, min {:.1}, max {:.1} | cpu median {cm:.1} ms p95 {cp:.1} ms | proof {len} B", ts.iter().cloned().fold(f64::MAX, f64::min), ts.iter().cloned().fold(0.0, f64::max));
}

fn bench_verify(n: usize) {
    println!("threads = {}", threads());
    let keys = keygen::<0>(K);
    let s = build_scenario(&keys.vk_id, SEED);
    let proofs: Vec<Vec<u8>> = (0..3).map(|i| fs::read(out_dir().join(format!("proof_tx{i}.bin"))).expect("run scenario first")).collect();
    for i in 0..3 { assert!(verify::<0>(&keys, &proofs[i], &s.txs[i].public), "stored proof {i} must verify"); }
    let (mut ok_t, mut ok_c) = (vec![], vec![]);
    let (mut bad_t, mut bad_c) = (vec![], vec![]);
    let (mut junk_t, mut junk_c) = (vec![], vec![]);
    let mut bad_p = s.txs[1].public;
    bad_p[3] += Fp::ONE;
    let mut junk = proofs[1].clone();
    // keep all bytes but perturb one evaluation scalar near the end: points still decode, the
    // final multiopening/IPA check fails (full verification cost)
    let l = junk.len();
    junk[l - 40] ^= 0x01;
    for r in 0..n {
        let i = r % 3;
        let (t, c) = (Instant::now(), cpu_ms());
        assert!(verify::<0>(&keys, &proofs[i], &s.txs[i].public));
        ok_t.push(t.elapsed().as_secs_f64() * 1e3);
        ok_c.push(cpu_ms() - c);
        let (t, c) = (Instant::now(), cpu_ms());
        assert!(!verify::<0>(&keys, &proofs[1], &bad_p));
        bad_t.push(t.elapsed().as_secs_f64() * 1e3);
        bad_c.push(cpu_ms() - c);
        let (t, c) = (Instant::now(), cpu_ms());
        assert!(!verify::<0>(&keys, &junk, &s.txs[1].public));
        junk_t.push(t.elapsed().as_secs_f64() * 1e3);
        junk_c.push(cpu_ms() - c);
    }
    for (name, w, c) in [("verify valid", ok_t, ok_c), ("verify invalid (cm_0 + 1)", bad_t, bad_c), ("verify invalid (1 bit flipped near the end of the proof)", junk_t, junk_c)] {
        let (wm, wp) = median_p95(w);
        let (cm, cp) = median_p95(c);
        println!("{name} x{n}: wall median {wm:.3} ms p95 {wp:.3} ms | cpu median {cm:.3} ms p95 {cp:.3} ms");
    }
    // random 32-byte garbage: how fast is an early rejection
    let mut garbage = vec![0u8; proofs[1].len()];
    for (i, b) in garbage.iter_mut().enumerate() { *b = (i as u8).wrapping_mul(31).wrapping_add(7); }
    let t = Instant::now();
    let g = verify::<0>(&keys, &garbage, &s.txs[1].public);
    println!("verify patterned garbage bytes: {g} in {:.3} ms", t.elapsed().as_secs_f64() * 1e3);
    // batch verification
    for &b in &[8usize, 32, 128] {
        let mut ts = vec![];
        for _ in 0..5 {
            let mut bv = BatchVerifier::<vesta::Affine>::new();
            for j in 0..b { let i = j % 3; bv.add_proof(vec![vec![s.txs[i].public.to_vec()]], proofs[i].clone()); }
            let t = Instant::now();
            assert!(bv.finalize(&keys.params, &keys.vk));
            ts.push(t.elapsed().as_secs_f64() * 1e3);
        }
        let (m, _) = median_p95(ts);
        println!("batch verify {b} valid proofs: median {m:.2} ms total, {:.3} ms per proof", m / b as f64);
    }
}

fn ram_prove() {
    let keys = keygen::<0>(K);
    let s = build_scenario(&keys.vk_id, SEED);
    let p = prove::<0>(&keys, &s.txs[1].witness, &s.txs[1].public).unwrap();
    println!("ram-prove: keygen + 1 proof done, proof {} B, threads {}", p.len(), threads());
}

fn ram_verify() {
    // what a validator must do from scratch: Params::new, keygen_vk, verify
    let t = Instant::now();
    let params: halo2_proofs::poly::commitment::Params<vesta::Affine> = halo2_proofs::poly::commitment::Params::new(K);
    let vk = halo2_proofs::plonk::keygen_vk(&params, &TransferCircuit::<0>::default()).unwrap();
    let t_setup = t.elapsed().as_secs_f64() * 1e3;
    let s = build_scenario(&vk_id(&vk), SEED);
    let proof = fs::read(out_dir().join("proof_tx1.bin")).unwrap();
    let strategy = halo2_proofs::plonk::SingleVerifier::new(&params);
    let mut tr = halo2_proofs::transcript::Blake2bRead::<_, vesta::Affine, halo2_proofs::transcript::Challenge255<_>>::init(&proof[..]);
    let t = Instant::now();
    let ok = halo2_proofs::plonk::verify_proof(&params, &vk, strategy, &[&[&s.txs[1].public[..]]], &mut tr).is_ok();
    println!("ram-verify: Params::new + keygen_vk {t_setup:.1} ms, verify {ok} in {:.2} ms", t.elapsed().as_secs_f64() * 1e3);
}


/// Two-lane layout (k = 11): structure, acceptance cases, proofs, timings.
fn lanes2(n: usize) {
    const K2: u32 = 11;
    println!("threads = {}", threads());
    let c = TransferCircuit::<0, 2>::default();
    let vk_tmp = [0u8; 32];
    let s0 = build_scenario(&vk_tmp, SEED);
    for k in 10..=12u32 {
        let circuit = TransferCircuit::<0, 2> { w: Some(s0.txs[1].witness.clone()) };
        match MockProver::run(k, &circuit, vec![s0.txs[1].public.to_vec()]) {
            Ok(p) => println!("k = {k}: MockProver synthesis ok, verify = {:?}", p.verify().map_err(|e| e.len())),
            Err(e) => println!("k = {k}: MockProver synthesis error: {e:?}"),
        }
    }
    let cost = CircuitCost::<vesta::Point, TransferCircuit<0, 2>>::measure(K2, &c);
    println!("CircuitCost(k={K2}) = {cost:#?}");
    let ps: usize = cost.proof_size(1).into();
    println!("CircuitCost estimated proof size = {ps} B");
    // same witness-level cases as the 1-lane circuit (honest circuit only)
    let mut unexpected = 0;
    let mut total = 0;
    for case in checks::cases(&s0) {
        let got = mock_l::<0, 2>(K2, &case.w, &case.public);
        total += 1;
        if got.is_ok() != case.expect_ok { unexpected += 1; println!("  UNEXPECTED {} {}", case.id, case.what); }
    }
    println!("witness cases on the 2-lane circuit: {total}, unexpected {unexpected}");
    let keys = keygen_l::<0, 2>(K2);
    println!("keygen k={K2}: Params::new = {:.1} ms, keygen_vk = {:.1} ms, keygen_pk = {:.1} ms", keys.t_params_ms, keys.t_vk_ms, keys.t_pk_ms);
    let s = build_scenario(&keys.vk_id, SEED);
    let mut proofs = vec![];
    for tx in &s.txs {
        let (t, c0) = (Instant::now(), cpu_ms());
        let p = prove_l::<0, 2>(&keys, &tx.witness, &tx.public).unwrap();
        println!("prove: wall {:.1} ms, cpu {:.1} ms, proof {} B, verify {}", t.elapsed().as_secs_f64() * 1e3, cpu_ms() - c0, p.len(), verify_l::<0, 2>(&keys, &p, &tx.public));
        proofs.push(p);
    }
    let mut rej = 0;
    for (i, tx) in s.txs.iter().enumerate() {
        for j in 0..N_PUBLIC { let mut p = tx.public; p[j] += Fp::ONE; if !verify_l::<0, 2>(&keys, &proofs[i], &p) { rej += 1; } }
    }
    println!("altered public input (+1), real proof: rejected {rej}/30");
    let (mut w, mut cpu, mut wb, mut cb) = (vec![], vec![], vec![], vec![]);
    let mut bad = s.txs[1].public;
    bad[3] += Fp::ONE;
    for r in 0..n {
        let i = r % 3;
        let (t, c0) = (Instant::now(), cpu_ms());
        assert!(verify_l::<0, 2>(&keys, &proofs[i], &s.txs[i].public));
        w.push(t.elapsed().as_secs_f64() * 1e3); cpu.push(cpu_ms() - c0);
        let (t, c0) = (Instant::now(), cpu_ms());
        assert!(!verify_l::<0, 2>(&keys, &proofs[1], &bad));
        wb.push(t.elapsed().as_secs_f64() * 1e3); cb.push(cpu_ms() - c0);
    }
    for (name, a, b) in [("verify valid", w, cpu), ("verify invalid (cm_0 + 1)", wb, cb)] {
        let (wm, wp) = median_p95(a);
        let (cm, cp) = median_p95(b);
        println!("[2-lane k=11] {name} x{n}: wall median {wm:.3} ms p95 {wp:.3} ms | cpu median {cm:.3} ms p95 {cp:.3} ms");
    }
    let mut pt = vec![];
    let mut pc = vec![];
    for _ in 0..5 {
        let (t, c0) = (Instant::now(), cpu_ms());
        prove_l::<0, 2>(&keys, &s.txs[1].witness, &s.txs[1].public).unwrap();
        pt.push(t.elapsed().as_secs_f64() * 1e3); pc.push(cpu_ms() - c0);
    }
    let (pm, _) = median_p95(pt);
    let (cm, _) = median_p95(pc);
    println!("[2-lane k=11] prove tx1 x5: wall median {pm:.1} ms | cpu median {cm:.1} ms");
}

/// Two-lane layout, verification only: keygen k=11, one proof, N verifications (valid, invalid).
fn bench_verify2(n: usize) {
    let keys = keygen_l::<0, 2>(11);
    let s = build_scenario(&keys.vk_id, SEED);
    let tx = &s.txs[1];
    let proof = prove_l::<0, 2>(&keys, &tx.witness, &tx.public).unwrap();
    let mut bad = tx.public;
    bad[3] += Fp::ONE;
    let (mut w, mut c, mut wb, mut cb) = (vec![], vec![], vec![], vec![]);
    for _ in 0..n {
        let (t, c0) = (Instant::now(), cpu_ms());
        assert!(verify_l::<0, 2>(&keys, &proof, &tx.public));
        w.push(t.elapsed().as_secs_f64() * 1e3); c.push(cpu_ms() - c0);
        let (t, c0) = (Instant::now(), cpu_ms());
        assert!(!verify_l::<0, 2>(&keys, &proof, &bad));
        wb.push(t.elapsed().as_secs_f64() * 1e3); cb.push(cpu_ms() - c0);
    }
    for (name, a, b) in [("verify valid", w, c), ("verify invalid (cm_0 + 1)", wb, cb)] {
        let (wm, wp) = median_p95(a);
        let (cm, cp) = median_p95(b);
        println!("[2-lane k=11, threads {}] {name} x{n}: wall median {wm:.3} ms p95 {wp:.3} ms | cpu median {cm:.3} ms p95 {cp:.3} ms", threads());
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    let n = args.get(2).and_then(|s| s.parse().ok()).unwrap_or(10);
    match args.get(1).map(|s| s.as_str()) {
        Some("info") => info(),
        Some("scenario") => scenario(),
        Some("negative") => negative(),
        Some("mutation") => mutation(),
        Some("bench-prove") => bench_prove(n),
        Some("bench-verify") => bench_verify(n),
        Some("ram-prove") => ram_prove(),
        Some("ram-verify") => ram_verify(),
        Some("lanes2") => lanes2(n),
        Some("bench-verify2") => bench_verify2(n),
        _ => eprintln!("usage: r-transfer-halo2 info|scenario|negative|mutation|bench-prove N|bench-verify N|ram-prove|ram-verify|lanes2 N"),
    }
}
