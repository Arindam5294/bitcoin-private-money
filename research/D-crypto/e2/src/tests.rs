//! E2 tests: tag consistency, Jubjub base, scenario with restore-from-seed scanning, and the core claim:
//! a sender cannot prove a transfer whose ciphertext is inconsistent with the committed note.
use super::*;
use ark_ff::{BigInteger, PrimeField, UniformRand};
use pbit_core::merkle::Tree;
use pbit_core::poseidon::{hash as core_hash, Tag};
use std::sync::OnceLock;

fn keys() -> &'static (ProvingKey<Bls12_381>, VerifyingKey<Bls12_381>) {
    static K: OnceLock<(ProvingKey<Bls12_381>, VerifyingKey<Bls12_381>)> = OnceLock::new();
    K.get_or_init(|| setup_insecure([0x2b; 32]))
}
fn seed(b: u8) -> [u8; 64] { [b; 64] }
fn asset() -> Fr { pbit_core::note::asset_from_manifest_id(&[7u8; 36]) }
fn rnd() -> Fr { Fr::rand(&mut rand::thread_rng()) }
fn dummy_path() -> MerklePath { MerklePath { siblings: [Fr::zero(); DEPTH], bits: [false; DEPTH] } }

/// Public data of an E2 record as a reader sees it.
#[derive(Clone)]
struct Rec { nf: [Fr; 2], cm: [Fr; 3], epk: [u8; 32], ct: [[Fr; 2]; 3], x: [Fr; N_PUBLIC], proof: [u8; 192] }

struct Built { x: [Fr; N_PUBLIC], w: WitnessE2, notes: [Note; 3], esk: JFr }

fn build(tree: &Tree, from: &E2Keys, inputs: [Option<(Note, u64)>; 2], outs: [(&E2Keys, u64); 3], v_pub_in: u64) -> Built {
    let a = from.a_pk();
    let mut iw = Vec::new();
    let mut nf = Vec::new();
    for i in &inputs {
        let (n, path) = match i {
            Some((n, pos)) => (n.clone(), tree.path(*pos).unwrap()),
            None => (Note { owner: a, v: 0, asset: asset(), rho: rnd(), rcm: rnd() }, dummy_path()),
        };
        nf.push(n.nf(&from.nk));
        iw.push(InputW { v: n.v, rho: n.rho, rcm: n.rcm, path });
    }
    let mut notes = Vec::new();
    let mut ow = Vec::new();
    for (j, (rk, v)) in outs.iter().enumerate() {
        let rcm = rnd();
        notes.push(Note { owner: rk.a_pk(), v: *v, asset: asset(), rho: rho_out(&nf[0], &nf[1], j), rcm });
        ow.push(OutputW { auth: rk.auth, pk: rk.pk, v: *v, rcm });
    }
    let esk = derive_esk(&from.nsk, &[nf[0], nf[1]], &[notes[0].cm(), notes[1].cm(), notes[2].cm()]);
    let epk = (base() * esk).into_affine();
    let ct: [[Fr; 2]; 3] = std::array::from_fn(|j| encrypt(&esk, &outs[j].0.pk, j, outs[j].1, ow[j].rcm));
    let asset_pub = if v_pub_in > 0 { asset() } else { Fr::zero() };
    let base10 = [tree.root(), nf[0], nf[1], notes[0].cm(), notes[1].cm(), notes[2].cm(), Fr::from(v_pub_in), Fr::zero(), asset_pub, Fr::from(777u64)];
    let x = public_inputs(&base10, &epk, &ct);
    let mut it = iw.into_iter();
    let mut ot = ow.into_iter();
    Built {
        x, esk,
        w: WitnessE2 { ask: from.ask, nsk: from.nsk, ivk_own: from.ivk, asset: asset(), esk,
                       inputs: [it.next().unwrap(), it.next().unwrap()], outputs: [ot.next().unwrap(), ot.next().unwrap(), ot.next().unwrap()] },
        notes: [notes[0].clone(), notes[1].clone(), notes[2].clone()],
    }
}

fn record(b: &Built) -> Rec {
    let proof = prove(&keys().0, &b.x, &b.w).expect("valid witness");
    Rec { nf: [b.x[1], b.x[2]], cm: [b.x[3], b.x[4], b.x[5]], epk: epk_to_bytes(&(base() * b.esk).into_affine()),
          ct: [[b.x[12], b.x[13]], [b.x[14], b.x[15]], [b.x[16], b.x[17]]], x: b.x, proof }
}

/// A wallet restored from its seed: scans every record (public data only) and keeps what it can open.
fn restore(seed64: &[u8; 64], recs: &[Rec]) -> Vec<(u64, Fr)> {
    let k = E2Keys::from_seed64(seed64);
    let mut found = Vec::new();
    for r in recs {
        let epk = epk_from_bytes(&r.epk).expect("valid epk");
        for j in 0..3 {
            if let Some((v, _rcm)) = try_decrypt(&k, &epk, &r.ct[j], j, &r.nf, asset(), &r.cm[j]) { found.push((v, r.cm[j])); }
        }
    }
    found
}

#[test]
fn tags_match_pbit_core_and_base_has_prime_order() {
    let xs: Vec<Fr> = (0..5).map(|_| rnd()).collect();
    for (tag, t, n) in [(Tag::Ak, 1, 1), (Tag::Nk, 2, 1), (Tag::Own, 3, 2), (Tag::Cm, 4, 5), (Tag::Nf, 5, 2), (Tag::Rho, 6, 3), (Tag::Mt, 7, 2), (Tag::Asset, 8, 1)] {
        assert_eq!(h(t, &xs[..n]), core_hash(tag, &xs[..n]));
    }
    assert!((base() * JFr::from(0u64)).is_zero());
    assert!(base().into_affine().mul_bigint(JFr::MODULUS).is_zero(), "B has order l");
    assert!(!base().is_zero());
    // 2^251 < l: 251-bit esk is canonical
    let two_251 = num_bits_value(251);
    assert!(two_251 < JFr::MODULUS.to_bytes_be());
    let e = derive_esk(&rnd(), &[rnd(), rnd()], &[rnd(), rnd(), rnd()]);
    assert_eq!(epk_from_bytes(&epk_to_bytes(&(base() * e).into_affine())), Some((base() * e).into_affine()));
    assert_eq!(epk_from_bytes(&epk_to_bytes(&JAffine::zero())), None, "identity epk rejected");
}
fn num_bits_value(k: usize) -> Vec<u8> { let mut b = vec![0u8; 32]; b[31 - k / 8] = 1 << (k % 8); b }

#[test]
fn scenario_and_restore_from_seed() {
    let (alice, bob, carla) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)), E2Keys::from_seed64(&seed(3)));
    let mut tree = Tree::new();
    let mut recs = Vec::new();
    let t0 = build(&tree, &alice, [None, None], [(&alice, 100), (&alice, 0), (&alice, 0)], 100);
    recs.push(record(&t0));
    let p0: Vec<u64> = t0.notes.iter().map(|n| tree.append(n.cm())).collect();
    let t1 = build(&tree, &alice, [Some((t0.notes[0].clone(), p0[0])), None], [(&bob, 37), (&alice, 63), (&alice, 0)], 0);
    recs.push(record(&t1));
    let p1: Vec<u64> = t1.notes.iter().map(|n| tree.append(n.cm())).collect();
    let t2 = build(&tree, &bob, [Some((t1.notes[0].clone(), p1[0])), None], [(&carla, 12), (&bob, 25), (&bob, 0)], 0);
    recs.push(record(&t2));
    for r in &recs { assert!(verify(&keys().1, &r.x, &r.proof)); }
    // restore from seed: each wallet finds exactly the outputs it can spend (owner = its a_pk)
    for (s, k) in [(1u8, &alice), (2, &bob), (3, &carla)] {
        let found = restore(&seed(s), &recs);
        let spendable: Vec<(u64, Fr)> = [&t0, &t1, &t2].iter().flat_map(|t| t.notes.iter())
            .filter(|n| n.owner == k.a_pk()).map(|n| (n.v, n.cm())).collect();
        assert_eq!(found, spendable, "wallet {s}");
    }
    let vals = |s: u8| restore(&seed(s), &recs).iter().map(|x| x.0).collect::<Vec<_>>();
    assert_eq!(vals(1), vec![100, 0, 0, 63, 0]);
    assert_eq!(vals(2), vec![37, 25, 0]);
    assert_eq!(vals(3), vec![12]);
    // each of the 18 public inputs altered by +1 is rejected
    for i in 0..N_PUBLIC {
        let mut bad = recs[1].x;
        bad[i] += Fr::one();
        assert!(!verify(&keys().1, &bad, &recs[1].proof), "input {i}");
    }
}

/// The core E2 claim: an inconsistent ciphertext admits no proof.
#[test]
fn inconsistent_ciphertext_cannot_be_proven() {
    let (alice, bob, eve) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)), E2Keys::from_seed64(&seed(9)));
    let tree = Tree::new();
    let t = build(&tree, &alice, [None, None], [(&bob, 37), (&alice, 63), (&alice, 0)], 100);
    assert!(is_satisfied(CircuitE2::new(&t.x, &t.w)), "honest witness");
    let cases: Vec<(&str, Box<dyn Fn(&mut [Fr; N_PUBLIC], &mut WitnessE2)>)> = vec![
        ("ct of Bob's output encrypts 38 instead of 37", Box::new(|x, w| {
            let c = encrypt(&w.esk, &w.outputs[0].pk, 0, 38, w.outputs[0].rcm); x[12] = c[0]; x[13] = c[1]; })),
        ("ct of Bob's output encrypted to Eve's key (owner still binds Bob's key)", {
            let epk_eve = eve.pk; Box::new(move |x, w| {
            let c = encrypt(&w.esk, &epk_eve, 0, 37, w.outputs[0].rcm); x[12] = c[0]; x[13] = c[1]; }) }),
        ("ct with a wrong rcm (note unopenable)", Box::new(|x, w| {
            let c = encrypt(&w.esk, &w.outputs[0].pk, 0, 37, w.outputs[0].rcm + Fr::one()); x[13] = c[1]; })),
        ("random ciphertext", Box::new(|x, _w| { x[12] = rnd(); x[13] = rnd(); })),
        ("epk not equal to [esk]B", Box::new(|x, _w| { let p = (base() * JFr::from(5u64)).into_affine(); x[10] = p.x; x[11] = p.y; })),
        ("Eve's key in the witness for output 0 (prover swaps the recipient key)", {
            let pk_eve = eve.pk; Box::new(move |_x, w| { w.outputs[0].pk = pk_eve; }) }),
    ];
    for (name, f) in cases {
        let mut x = t.x;
        let mut w = WitnessE2 { ask: t.w.ask, nsk: t.w.nsk, ivk_own: t.w.ivk_own, asset: t.w.asset, esk: t.w.esk,
            inputs: [InputW { v: t.w.inputs[0].v, rho: t.w.inputs[0].rho, rcm: t.w.inputs[0].rcm, path: dummy_path() },
                     InputW { v: t.w.inputs[1].v, rho: t.w.inputs[1].rho, rcm: t.w.inputs[1].rcm, path: dummy_path() }],
            outputs: std::array::from_fn(|j| OutputW { auth: t.w.outputs[j].auth, pk: t.w.outputs[j].pk, v: t.w.outputs[j].v, rcm: t.w.outputs[j].rcm }) };
        f(&mut x, &mut w);
        assert!(!is_satisfied(CircuitE2::new(&x, &w)), "{name}: must be unsatisfiable");
        assert!(prove(&keys().0, &x, &w).is_err(), "{name}");
        println!("rejected: {name}");
    }
}

#[test]
fn non_recipient_never_decrypts() {
    let (alice, bob, eve) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)), E2Keys::from_seed64(&seed(9)));
    let t = build(&Tree::new(), &alice, [None, None], [(&bob, 37), (&alice, 63), (&alice, 0)], 100);
    let epk = (base() * t.esk).into_affine();
    let nf = [t.x[1], t.x[2]];
    for j in 0..3 {
        let ct = [t.x[12 + 2 * j], t.x[13 + 2 * j]];
        assert!(try_decrypt(&eve, &epk, &ct, j, &nf, asset(), &t.x[3 + j]).is_none());
    }
    assert!(try_decrypt(&bob, &epk, &[t.x[12], t.x[13]], 0, &nf, asset(), &t.x[3]).is_some());
    assert!(try_decrypt(&bob, &epk, &[t.x[14], t.x[15]], 1, &nf, asset(), &t.x[4]).is_none(), "Alice's change is not Bob's");
}

/// A note whose owner pairs Bob's auth with Eve's key: Eve can decrypt but not spend; Bob, even if Alice
/// hands him (v, rcm) off-chain, cannot spend it because the circuit recomputes PK from the spender's ivk.
#[test]
fn mismatched_auth_and_key_is_unspendable() {
    let (alice, bob, eve) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)), E2Keys::from_seed64(&seed(9)));
    let mut tree = Tree::new();
    let mixed = E2Keys { pk: eve.pk, ivk: eve.ivk, ..bob.clone() }; // auth of Bob, key of Eve
    let t = build(&tree, &alice, [None, None], [(&mixed, 37), (&alice, 63), (&alice, 0)], 100);
    assert!(is_satisfied(CircuitE2::new(&t.x, &t.w)), "the sender can create it");
    let pos = t.notes.iter().map(|n| tree.append(n.cm())).next().unwrap();
    // Bob tries to spend it with the opening (v, rcm) given by Alice
    let spend = build(&tree, &bob, [Some((t.notes[0].clone(), pos)), None], [(&bob, 37), (&bob, 0), (&bob, 0)], 0);
    assert!(!is_satisfied(CircuitE2::new(&spend.x, &spend.w)), "Bob cannot spend a note bound to Eve's key");
    // and Bob's scanner does not see it, while Eve's does (but Eve lacks ak, nk)
    let epk = (base() * t.esk).into_affine();
    assert!(try_decrypt(&bob, &epk, &[t.x[12], t.x[13]], 0, &[t.x[1], t.x[2]], asset(), &t.x[3]).is_none());
    assert!(try_decrypt(&mixed, &epk, &[t.x[12], t.x[13]], 0, &[t.x[1], t.x[2]], asset(), &t.x[3]).is_some());
}

/// Regression for B RB1 (E2-1): recipient key = identity. Before the fix the note was provable,
/// spendable by Bob with ivk_own = 0, readable by anyone and invisible to Bob's scan.
#[test]
fn rb1_identity_recipient_key_is_rejected() {
    let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
    let bob_o = E2Keys { pk: JAffine::zero(), ivk: JFr::zero(), ..bob.clone() }; // auth of Bob, PK = O
    let t = build(&Tree::new(), &alice, [None, None], [(&bob_o, 37), (&alice, 63), (&alice, 0)], 100);
    assert!(!is_satisfied(CircuitE2::new(&t.x, &t.w)), "PK_j = O must be rejected (output side)");
    // spend side: a note owned by H_ADDR(auth_Bob, O) planted in the tree; Bob tries ivk_own = 0
    let mut tree = Tree::new();
    let planted = Note { owner: bob_o.a_pk(), v: 37, asset: asset(), rho: rnd(), rcm: rnd() };
    let pos = tree.append(planted.cm());
    let spend = build(&tree, &bob_o, [Some((planted, pos)), None], [(&bob, 37), (&bob, 0), (&bob, 0)], 0);
    assert!(!is_satisfied(CircuitE2::new(&spend.x, &spend.w)), "ivk_own = 0 (PK_own = O) must be rejected");
}

/// Regression for B RB3 (E2-2): esk = 0, epk = O, is now unsatisfiable in the circuit (not only in V2).
#[test]
fn rb3_zero_esk_is_rejected_in_circuit() {
    let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
    let t = build(&Tree::new(), &alice, [None, None], [(&bob, 37), (&alice, 63), (&alice, 0)], 100);
    let mut x = t.x;
    let o = JAffine::zero();
    x[10] = o.x; x[11] = o.y;
    for j in 0..3 { let c = encrypt(&JFr::zero(), &t.w.outputs[j].pk, j, t.w.outputs[j].v, t.w.outputs[j].rcm); x[12 + 2 * j] = c[0]; x[13 + 2 * j] = c[1]; }
    let w = WitnessE2 { esk: JFr::zero(), ..t.w };
    assert!(!is_satisfied(CircuitE2::new(&x, &w)));
}

/// E2-3: deterministic, secret, unique, canonical esk.
#[test]
fn derive_esk_properties() {
    let (nsk, nf, cm) = (rnd(), [rnd(), rnd()], [rnd(), rnd(), rnd()]);
    let e = derive_esk(&nsk, &nf, &cm);
    assert_eq!(e, derive_esk(&nsk, &nf, &cm), "deterministic");
    assert!(!e.is_zero());
    assert!(e.into_bigint().to_bits_le()[ESK_BITS..].iter().all(|b| !b), "< 2^251");
    assert_ne!(e, derive_esk(&rnd(), &nf, &cm), "depends on the secret nsk");
    assert_ne!(e, derive_esk(&nsk, &[nf[0], rnd()], &cm), "depends on the nullifiers");
    let mut cm2 = cm; cm2[2] = rnd();
    assert_ne!(e, derive_esk(&nsk, &nf, &cm2), "a different transfer from the same inputs gets another esk");
}
