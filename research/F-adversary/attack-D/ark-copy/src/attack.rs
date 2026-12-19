//! F (valutazione indipendente) — attacchi al prototipo R_transfer v0 di D.
//! Copia di lavoro: research/F-adversary/attack-D/ark-copy (i file di D non sono modificati).
//! Ogni attacco usa il circuito di D così com'è (`super::Transfer`), salvo A5, che costruisce
//! di proposito un MUTANTE senza range check per mostrare che i test di D non lo distinguono.
//! Setup a una sola parte, chiavi di test da seed fisso: nessun segreto.

use super::*;
use ark_ec::AffineRepr;
use std::panic::{catch_unwind, AssertUnwindSafe};

type G = Groth16<Bls12_381>;

/// Ricalcola gli input pubblici come farebbe un prover malevolo coerente: nf dagli input (con l'unico
/// `asset` del circuito), rho e cm degli output, ext_hash. L'anchor resta quello impostato.
fn recompute(p: &Params, t: &mut Transfer) {
    let nk = t.keys.nk(p); let apk = t.keys.apk(p);
    let cmi = |n: &Note| p.h(T_CM, &[apk, Fr::from(n.v), t.asset, n.rho, n.rcm]);
    let nf = [p.h(T_NF, &[nk, cmi(&t.inp[0])]), p.h(T_NF, &[nk, cmi(&t.inp[1])])];
    for j in 0..2 { t.out[j].rho = p.h(T_RHO, &[nf[0], nf[1], Fr::from(j as u64)]); t.out[j].asset = t.asset; }
    t.public.nf = nf;
    t.public.cm_out = [t.out[0].cm(p), t.out[1].cm(p)];
    let mut rec = vec![]; for x in [nf[0], nf[1], t.public.cm_out[0], t.public.cm_out[1]] { rec.extend(fr_bytes(&x)); }
    t.public.ext_hash = ext_hash(&rec);
}

fn sat(t: &Transfer) -> (bool, Option<String>) {
    let cs = ConstraintSystem::<Fr>::new_ref();
    t.clone().generate_constraints(cs.clone()).unwrap();
    cs.finalize();
    let ok = cs.is_satisfied().unwrap();
    let which = if ok { None } else { cs.which_is_unsatisfied().unwrap() };
    (ok, which)
}

fn prove_verify(pk: &ProvingKey<Bls12_381>, pvk: &ark_groth16::PreparedVerifyingKey<Bls12_381>, t: &Transfer, rng: &mut StdRng) -> bool {
    let proof = G::prove(pk, t.clone(), rng).unwrap();
    G::verify_with_processed_vk(pvk, &t.public.to_vec(), &proof).unwrap()
}

/// Validatore V4 come scritto da D (prototipo `apply`): nf_0 != nf_1, poi inserimento uno per uno.
fn v4_strict(nfs: &HashSet<Vec<u8>>, t: &Transfer) -> Result<(), &'static str> {
    if t.public.nf[0] == t.public.nf[1] { return Err("nf_0 == nf_1"); }
    let mut s = nfs.clone();
    for n in &t.public.nf { if !s.insert(fr_bytes(n)) { return Err("double spend"); } }
    Ok(())
}
/// Validatore "ingenuo" plausibile: controlla entrambi i nullifier contro lo stato PRIMA di inserirli.
fn v4_naive(nfs: &HashSet<Vec<u8>>, t: &Transfer) -> Result<(), &'static str> {
    for n in &t.public.nf { if nfs.contains(&fr_bytes(n)) { return Err("double spend"); } }
    Ok(())
}

// ------------------------------------------------------------------ A5: copia parametrica del circuito
// Stessi vincoli di `Transfer::generate_constraints`, ma i valori sono elementi di F e il range check
// si può disattivare (mutante). Con range = true deve produrre lo stesso numero di vincoli di D.
#[derive(Clone)]
struct TransferF { base: Transfer, vin: [Fr; 2], vout: [Fr; 2], range: bool }

fn val_var(cs: &ConstraintSystemRef<Fr>, x: Fr, range: bool) -> Result<FpVar<Fr>, SynthesisError> {
    if range {
        let lo = x.into_bigint().as_ref()[0]; // 64 bit bassi: il prover onesto userebbe questi bit
        u64_bits_var(cs, lo)
    } else {
        FpVar::new_witness(cs.clone(), || Ok(x))
    }
}

impl ConstraintSynthesizer<Fr> for TransferF {
    fn generate_constraints(self, cs: ConstraintSystemRef<Fr>) -> Result<(), SynthesisError> {
        let t = &self.base; let p = &t.p; let pb = &t.public;
        let anchor = FpVar::new_input(cs.clone(), || Ok(pb.anchor))?;
        let nf = [FpVar::new_input(cs.clone(), || Ok(pb.nf[0]))?, FpVar::new_input(cs.clone(), || Ok(pb.nf[1]))?];
        let cm_out = [FpVar::new_input(cs.clone(), || Ok(pb.cm_out[0]))?, FpVar::new_input(cs.clone(), || Ok(pb.cm_out[1]))?];
        let v_pub_in = FpVar::new_input(cs.clone(), || Ok(Fr::from(pb.v_pub_in)))?;
        let v_pub_out = FpVar::new_input(cs.clone(), || Ok(Fr::from(pb.v_pub_out)))?;
        let asset_pub = FpVar::new_input(cs.clone(), || Ok(pb.asset_pub))?;
        let ext_hash = FpVar::new_input(cs.clone(), || Ok(pb.ext_hash))?;
        let ask = FpVar::new_witness(cs.clone(), || Ok(t.keys.ask))?;
        let nsk = FpVar::new_witness(cs.clone(), || Ok(t.keys.nsk))?;
        let ak = p.hv(&cs, T_AK, &[ask])?;
        let nk = p.hv(&cs, T_NK, &[nsk])?;
        let apk = p.hv(&cs, T_OWN, &[ak, nk.clone()])?;
        let asset = FpVar::new_witness(cs.clone(), || Ok(t.asset))?;
        let mut v_in_sum = FpVar::Constant(Fr::zero());
        for i in 0..2 {
            let n = &t.inp[i];
            let v = val_var(&cs, self.vin[i], self.range)?;
            v_in_sum += &v;
            let rho = FpVar::new_witness(cs.clone(), || Ok(n.rho))?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(n.rcm))?;
            let cm = p.hv(&cs, T_CM, &[apk.clone(), v.clone(), asset.clone(), rho, rcm])?;
            let mut cur = cm.clone();
            for k in 0..DEPTH {
                let b = Boolean::new_witness(cs.clone(), || Ok(t.bits[i][k]))?;
                let s = FpVar::new_witness(cs.clone(), || Ok(t.sib[i][k]))?;
                let left = FpVar::conditionally_select(&b, &s, &cur)?;
                let right = &cur + &s - &left;
                cur = p.hv(&cs, T_MT, &[left, right])?;
            }
            let is_dummy = v.is_eq(&FpVar::Constant(Fr::zero()))?;
            cur.conditional_enforce_equal(&anchor, &!is_dummy)?;
            let nf_c = p.hv(&cs, T_NF, &[nk.clone(), cm])?;
            nf_c.enforce_equal(&nf[i])?;
        }
        let mut v_out_sum = FpVar::Constant(Fr::zero());
        for j in 0..2 {
            let o = &t.out[j];
            let v = val_var(&cs, self.vout[j], self.range)?;
            v_out_sum += &v;
            let rho = p.hv(&cs, T_RHO, &[nf[0].clone(), nf[1].clone(), FpVar::Constant(Fr::from(j as u64))])?;
            let owner = FpVar::new_witness(cs.clone(), || Ok(o.owner))?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(o.rcm))?;
            let cm = p.hv(&cs, T_CM, &[owner, v, asset.clone(), rho, rcm])?;
            cm.enforce_equal(&cm_out[j])?;
        }
        let vpi = val_var(&cs, Fr::from(pb.v_pub_in), self.range)?;
        vpi.enforce_equal(&v_pub_in)?;
        let vpo = val_var(&cs, Fr::from(pb.v_pub_out), self.range)?;
        vpo.enforce_equal(&v_pub_out)?;
        (v_in_sum + &v_pub_in).enforce_equal(&(v_out_sum + &v_pub_out))?;
        let diff = &asset - &asset_pub;
        let pubsum = &v_pub_in + &v_pub_out;
        diff.mul_equals(&pubsum, &FpVar::Constant(Fr::zero()))?;
        let _sq = ext_hash.square()?;
        Ok(())
    }
}

fn cm_f(p: &Params, owner: Fr, v: Fr, asset: Fr, rho: Fr, rcm: Fr) -> Fr { p.h(T_CM, &[owner, v, asset, rho, rcm]) }

fn satf(t: &TransferF) -> (bool, usize) {
    let cs = ConstraintSystem::<Fr>::new_ref();
    t.clone().generate_constraints(cs.clone()).unwrap();
    cs.finalize();
    (cs.is_satisfied().unwrap(), cs.num_constraints())
}

pub fn run() {
    let p = Arc::new(Params::new());
    let mut rng = StdRng::seed_from_u64(20261216); // stesso seed dello scenario di D
    let (txs, mut led, keys) = scenario(&p, &mut rng);
    let alice = keys[0].1.clone(); let bob = keys[1].1.clone();
    let asset = p.h(T_ASSET, &[Fr::from(1u64)]);
    let mut res = serde_json::Map::new();
    let out = std::path::Path::new("out");
    // chiavi Groth16 del circuito di D (setup a una parte, generato in questa copia con `setup`)
    let pk = ProvingKey::<Bls12_381>::deserialize_with_mode(&fs::read(out.join("pk.bin")).unwrap()[..], Compress::No, Validate::No).unwrap();
    let vk = VerifyingKey::<Bls12_381>::deserialize_compressed(&fs::read(out.join("vk.bin")).unwrap()[..]).unwrap();
    let pvk = prepare_verifying_key(&vk);
    let a63 = txs[1].out[1].clone(); // resto di Alice, foglia 3, non speso
    let a63_idx = 3usize;
    assert_eq!(a63.cm(&p), led.tree.leaves[a63_idx]);

    // ---------------- A1: stessa nota come due input (inflazione 63 -> 126)
    let t = build(&p, &led, &mut rng, &alice, asset, [Some((a63.clone(), a63_idx)), Some((a63.clone(), a63_idx))],
                  [(bob.apk(&p), 100), (alice.apk(&p), 26)], 0, 0);
    let (ok, _) = sat(&t);
    let v = prove_verify(&pk, &pvk, &t, &mut rng);
    res.insert("A1_dup_input_circuit_satisfied".into(), ok.into());
    res.insert("A1_dup_input_proof_verifies".into(), v.into());
    res.insert("A1_nf0_eq_nf1".into(), (t.public.nf[0] == t.public.nf[1]).into());
    res.insert("A1_v4_strict_D".into(), format!("{:?}", v4_strict(&led.nfs, &t)).into());
    res.insert("A1_v4_naive_check_then_insert".into(), format!("{:?}", v4_naive(&led.nfs, &t)).into());
    let applied = catch_unwind(AssertUnwindSafe(|| { let mut l2 = Ledger { tree: Tree { leaves: led.tree.leaves.clone(), zeros: led.tree.zeros.clone() }, roots: led.roots.clone(), nfs: led.nfs.clone() }; apply(&p, &mut l2, &t); }));
    res.insert("A1_D_apply_panics".into(), applied.is_err().into());

    // ---------------- A1b: stessa nota spesa in due record diversi nello STESSO blocco
    let t_a = build(&p, &led, &mut rng, &alice, asset, [Some((a63.clone(), a63_idx)), None], [(bob.apk(&p), 63), (alice.apk(&p), 0)], 0, 0);
    let t_b = build(&p, &led, &mut rng, &alice, asset, [Some((a63.clone(), a63_idx)), None], [(alice.apk(&p), 63), (alice.apk(&p), 0)], 0, 0);
    res.insert("A1b_both_records_verify".into(), (prove_verify(&pk, &pvk, &t_a, &mut rng) && prove_verify(&pk, &pvk, &t_b, &mut rng)).into());
    res.insert("A1b_same_nf_in_both".into(), (t_a.public.nf[0] == t_b.public.nf[0]).into());
    // validatore che controlla tutto il blocco contro lo stato precedente al blocco (errore plausibile)
    let block_naive = v4_naive(&led.nfs, &t_a).is_ok() && v4_naive(&led.nfs, &t_b).is_ok();
    res.insert("A1b_block_naive_accepts_both".into(), block_naive.into());

    // ---------------- A2: valori al limite con il circuito di D
    let max = u64::MAX;
    let cases: Vec<(&str, [(Fr, u64); 2], u64, u64)> = vec![
        ("A2a_out_2^64-1_from_63", [(bob.apk(&p), max), (alice.apk(&p), 0)], 0, 0),
        ("A2b_vpub_out_2^64-1_from_63", [(bob.apk(&p), 0), (alice.apk(&p), 0)], 0, max),
        ("A2c_out_sum_63_plus_2^64_wrap", [(bob.apk(&p), max), (alice.apk(&p), 64)], 0, 0),
    ];
    for (name, outs, vin, vout) in cases {
        let t = build(&p, &led, &mut rng, &alice, asset, [Some((a63.clone(), a63_idx)), None], outs, vin, vout);
        let (ok, which) = sat(&t);
        res.insert(format!("{name}_satisfied"), ok.into());
        res.insert(format!("{name}_unsat_constraint"), format!("{:?}", which).into());
        res.insert(format!("{name}_proof_verifies"), prove_verify(&pk, &pvk, &t, &mut rng).into());
    }
    // A2d: emissione arbitraria di un asset inventato (v_pub_in = 2^64-1): il circuito la accetta, solo V5 può fermarla
    let asset_b = p.h(T_ASSET, &[Fr::from(999u64)]);
    let t_iss = build(&p, &led, &mut rng, &alice, asset_b, [None, None], [(alice.apk(&p), max), (alice.apk(&p), 0)], max, 0);
    res.insert("A2d_arbitrary_issuance_satisfied".into(), sat(&t_iss).0.into());
    res.insert("A2d_arbitrary_issuance_verifies".into(), prove_verify(&pk, &pvk, &t_iss, &mut rng).into());
    // A2e: record valido a valore zero (due dummy, uscite 0/0): spam valido che cresce albero e insieme dei nullifier
    let t_zero = build(&p, &led, &mut rng, &alice, asset, [None, None], [(alice.apk(&p), 0), (alice.apk(&p), 0)], 0, 0);
    res.insert("A2e_zero_value_record_verifies".into(), prove_verify(&pk, &pvk, &t_zero, &mut rng).into());
    res.insert("A2e_zero_value_record_v4_ok".into(), v4_strict(&led.nfs, &t_zero).is_ok().into());

    // ---------------- A3: confusione di asset. Si emette asset_b ad Alice (foglie nuove), poi si prova a spenderlo come asset A
    let idx_b = apply(&p, &mut led, &t_iss);
    let note_b = t_iss.out[0].clone();
    let mut t_conf = build(&p, &led, &mut rng, &alice, asset, [None, None], [(bob.apk(&p), 0), (alice.apk(&p), 0)], 0, 0);
    // il prover malevolo inserisce come input la nota di asset_b con il suo percorso reale, ma il circuito usa un solo `asset`
    let (r, b, s) = led.tree.path(&p, Some(idx_b[0]));
    // il prover dichiara la nota di asset_b (valore reale 2^64-1, percorso reale) ma il circuito la apre con asset A
    t_conf.inp[0] = note_b.clone(); t_conf.bits[0] = b; t_conf.sib[0] = s; t_conf.public.anchor = r;
    t_conf.out[0].v = max; t_conf.out[1].v = 0;
    recompute(&p, &mut t_conf);
    let (ok, which) = sat(&t_conf);
    res.insert("A3_asset_confusion_satisfied".into(), ok.into());
    res.insert("A3_asset_confusion_unsat_constraint".into(), format!("{:?}", which).into());
    // A3b: stessa nota con asset corretto e valore reale (controllo: deve essere soddisfatto se l'apertura è giusta)
    let mut t_ok = build(&p, &led, &mut rng, &alice, asset_b, [Some((note_b.clone(), idx_b[0])), None], [(bob.apk(&p), max), (alice.apk(&p), 0)], 0, 0);
    t_ok.public.anchor = led.tree.path(&p, None).0;
    res.insert("A3b_control_same_asset_satisfied".into(), sat(&t_ok).0.into());

    // ---------------- A4: appartenenza falsa (nota da 50 mai inserita)
    let fake = Note { owner: alice.apk(&p), v: 50, asset, rho: Fr::rand(&mut rng), rcm: Fr::rand(&mut rng) };
    let mut t_fake = build(&p, &led, &mut rng, &alice, asset, [None, None], [(bob.apk(&p), 50), (alice.apk(&p), 0)], 0, 0);
    t_fake.inp[0] = fake;
    recompute(&p, &mut t_fake);
    let (ok, which) = sat(&t_fake);
    res.insert("A4_fake_membership_satisfied".into(), ok.into());
    res.insert("A4_fake_membership_unsat_constraint".into(), format!("{:?}", which).into());

    // ---------------- A5: valore "negativo" r-100 (wrap modulare). Circuito di D vs mutante senza range check
    let minus100 = -Fr::from(100u64);
    let a100 = txs[0].out[0].clone(); // nota da 100 di Alice, già spesa nel ledger ma valida per il test di soddisfacibilità
    let led0 = { let mut l = Ledger { tree: Tree::new(&p), roots: vec![], nfs: HashSet::new() }; l.roots.push(l.tree.path(&p, None).0); apply(&p, &mut l, &txs[0]); l };
    let mut base = build(&p, &led0, &mut rng, &alice, asset, [Some((a100.clone(), 0)), None], [(bob.apk(&p), 0), (alice.apk(&p), 0)], 0, 0);
    let (o0, o1) = (base.out[0].clone(), base.out[1].clone());
    base.public.cm_out = [cm_f(&p, o0.owner, Fr::from(200u64), asset, o0.rho, o0.rcm), cm_f(&p, o1.owner, minus100, asset, o1.rho, o1.rcm)];
    let honest_d = TransferF { base: txs[1].clone(), vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(37u64), Fr::from(63u64)], range: true };
    let (_, n_d) = satf(&honest_d);
    res.insert("A5_copy_constraint_count_range_on".into(), (n_d as u64).into());
    let atk_d = TransferF { base: base.clone(), vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(200u64), minus100], range: true };
    res.insert("A5_wrap_attack_on_D_circuit_satisfied".into(), satf(&atk_d).0.into());
    let atk_m = TransferF { base: base.clone(), vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(200u64), minus100], range: false };
    let (okm, n_m) = satf(&atk_m);
    res.insert("A5_wrap_attack_on_MUTANT_satisfied".into(), okm.into());
    res.insert("A5_mutant_constraint_count".into(), (n_m as u64).into());
    // i test di D passano anche sul mutante? (scenario onesto + testimone "38")
    let mut srng = StdRng::seed_from_u64(7);
    let (pk_m, vk_m) = G::circuit_specific_setup(TransferF { base: txs[1].clone(), vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(37u64), Fr::from(63u64)], range: false }, &mut srng).unwrap();
    let pvk_m = prepare_verifying_key(&vk_m);
    let honest_m = TransferF { base: txs[1].clone(), vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(37u64), Fr::from(63u64)], range: false };
    let prf = G::prove(&pk_m, honest_m.clone(), &mut rng).unwrap();
    res.insert("A5_mutant_honest_scenario_tx1_verifies".into(), G::verify_with_processed_vk(&pvk_m, &txs[1].public.to_vec(), &prf).unwrap().into());
    let mut bad38 = txs[1].clone(); bad38.out[0].v = 38; bad38.public.cm_out[0] = bad38.out[0].cm(&p);
    let m38 = TransferF { base: bad38, vin: [Fr::from(100u64), Fr::zero()], vout: [Fr::from(38u64), Fr::from(63u64)], range: false };
    res.insert("A5_mutant_D_test_38_unsatisfied".into(), (!satf(&m38).0).into());
    let prf_atk = G::prove(&pk_m, atk_m.clone(), &mut rng).unwrap();
    res.insert("A5_mutant_inflation_proof_verifies".into(), G::verify_with_processed_vk(&pvk_m, &base.public.to_vec(), &prf_atk).unwrap().into());

    // ---------------- A6: malleabilità Groth16 (stessa affermazione, byte diversi)
    let pr = Proof::<Bls12_381>::deserialize_compressed(&fs::read(out.join("proof_tx1.bin")).unwrap()[..]).unwrap();
    let pr2 = G::rerandomize_proof(&vk, &pr, &mut rng);
    let (mut b1, mut b2) = (vec![], vec![]); pr.serialize_compressed(&mut b1).unwrap(); pr2.serialize_compressed(&mut b2).unwrap();
    res.insert("A6_rerandomized_bytes_differ".into(), (b1 != b2).into());
    res.insert("A6_rerandomized_verifies".into(), G::verify_with_processed_vk(&pvk, &txs[1].public.to_vec(), &pr2).unwrap().into());

    // ---------------- A7: ext_hash del prototipo: quali byte copre
    res.insert("A7_ext_hash_covers".into(), "solo nf_0||nf_1||cm_0||cm_1 con dominio 'PBIT/v0/regtest/ext' (nessun ciphertext, destinazione, fee, versione, vk_id)".into());

    // ---------------- A8: tempi di verifica (prova preparata; deserializzazione con validazione + verifica)
    let mut t_pv = vec![]; let mut t_full = vec![];
    let pubs = txs[1].public.to_vec();
    for _ in 0..300 {
        let t0 = Instant::now(); let r = G::verify_with_processed_vk(&pvk, &pubs, &pr).unwrap(); t_pv.push(t0.elapsed().as_secs_f64() * 1e3); assert!(r);
        let t0 = Instant::now();
        let prd = Proof::<Bls12_381>::deserialize_compressed(&b1[..]).unwrap();
        let r = G::verify_with_processed_vk(&pvk, &pubs, &prd).unwrap();
        t_full.push(t0.elapsed().as_secs_f64() * 1e3); assert!(r);
    }
    res.insert("A8_verify_prepared_ms_median".into(), median(t_pv.clone()).into());
    res.insert("A8_verify_prepared_ms_p95".into(), { let mut v = t_pv; v.sort_by(|a, b| a.partial_cmp(b).unwrap()); v[(v.len() * 95) / 100] }.into());
    res.insert("A8_deser_validate_plus_verify_ms_median".into(), median(t_full.clone()).into());
    res.insert("A8_rayon_threads".into(), (rayon_threads() as u64).into());
    // prova casuale (punti validi ma non legati allo statement): costo di rifiuto
    let junk = Proof::<Bls12_381> { a: (G1Affine::generator() * Fr::rand(&mut rng)).into(), b: (G2Affine::generator() * Fr::rand(&mut rng)).into(), c: (G1Affine::generator() * Fr::rand(&mut rng)).into() };
    let mut jb = vec![]; junk.serialize_compressed(&mut jb).unwrap();
    let mut t_junk = vec![];
    for _ in 0..300 { let t0 = Instant::now(); let prd = Proof::<Bls12_381>::deserialize_compressed(&jb[..]).unwrap(); let r = G::verify_with_processed_vk(&pvk, &pubs, &prd).unwrap(); t_junk.push(t0.elapsed().as_secs_f64() * 1e3); assert!(!r); }
    res.insert("A8_reject_junk_proof_ms_median".into(), median(t_junk).into());

    let s = serde_json::to_string_pretty(&serde_json::Value::Object(res)).unwrap();
    println!("{s}");
    fs::write(out.join("attack_results.json"), s).unwrap();
}
