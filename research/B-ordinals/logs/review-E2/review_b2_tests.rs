// ======================= Agent B second check of E2 (copy in scratchpad) =======================
mod review_b2 {
    use super::*;
    use ark_ed_on_bls12_381::Fq as JFq;

    fn fake(auth: Fr, pk: JAffine) -> E2Keys { E2Keys { ask: Fr::zero(), nsk: Fr::zero(), nk: Fr::zero(), auth, ivk: JFr::zero(), pk } }

    /// RB1 (E2-1): identity recipient key must now be unsatisfiable, and a note owned by
    /// (auth_Bob, O) must not be spendable with ivk_own = 0.
    #[test]
    fn rb1_identity_key_rejected() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let mut tree = Tree::new();
        let t0 = build(&tree, &alice, [None, None], [(&alice, 100), (&alice, 0), (&alice, 0)], 100);
        let p0: Vec<u64> = t0.notes.iter().map(|n| tree.append(n.cm())).collect();
        let evil = fake(bob.auth, JAffine::zero());
        let t1 = build(&tree, &alice, [Some((t0.notes[0].clone(), p0[0])), None], [(&evil, 37), (&alice, 63), (&alice, 0)], 0);
        assert!(!is_satisfied(CircuitE2::new(&t1.x, &t1.w)), "PK_j = O must be rejected");
        assert!(prove(&keys().0, &t1.x, &t1.w).is_err());
        // spend side: a note owned by (auth_Bob, O) placed in the tree directly
        let n = Note { owner: a_pk_of(bob.auth, &JAffine::zero()), v: 37, asset: asset(), rho: rnd(), rcm: rnd() };
        let pos = tree.append(n.cm());
        let bob_zero = E2Keys { ivk: JFr::zero(), pk: JAffine::zero(), ..bob.clone() };
        let t2 = build(&tree, &bob_zero, [Some((n, pos)), None], [(&bob, 37), (&bob, 0), (&bob, 0)], 0);
        assert!(!is_satisfied(CircuitE2::new(&t2.x, &t2.w)), "ivk_own = 0 (PK_own = O) must be rejected");
    }

    /// RB2: small-order recipient key, still unsatisfiable.
    #[test]
    fn rb2_small_order_key() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let p2 = JAffine::new_unchecked(JFq::zero(), -JFq::one());
        let t = build(&Tree::new(), &alice, [None, None], [(&fake(bob.auth, p2), 100), (&alice, 0), (&alice, 0)], 100);
        assert!(!is_satisfied(CircuitE2::new(&t.x, &t.w)));
    }

    /// RB3 (E2-2): esk = 0 now unsatisfiable in the circuit.
    #[test]
    fn rb3_esk_zero_rejected() {
        let alice = E2Keys::from_seed64(&seed(1));
        let mut t = build(&Tree::new(), &alice, [None, None], [(&alice, 100), (&alice, 0), (&alice, 0)], 100);
        t.w.esk = JFr::zero();
        t.x[10] = JAffine::zero().x; t.x[11] = JAffine::zero().y;
        for j in 0..3 {
            let ct = encrypt(&JFr::zero(), &alice.pk, j, t.w.outputs[j].v, t.w.outputs[j].rcm);
            t.x[12 + 2 * j] = ct[0]; t.x[13 + 2 * j] = ct[1];
        }
        assert!(!is_satisfied(CircuitE2::new(&t.x, &t.w)));
    }

    /// RB4: swapped ciphertexts, still rejected.
    #[test]
    fn rb4_swapped_ciphertexts() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let t = build(&Tree::new(), &alice, [None, None], [(&bob, 60), (&alice, 40), (&alice, 0)], 100);
        let r = record(&t);
        let mut x = r.x;
        x.swap(12, 14); x.swap(13, 15);
        assert!(!is_satisfied(CircuitE2::new(&x, &t.w)));
        assert!(!verify(&keys().1, &x, &r.proof));
    }

    /// RB5 (E2-3): with derive_esk two records never share esk. Two transfers from the same sender to
    /// the same recipient with the same output index get different pads; the same transfer re-proved
    /// gets the same esk (same ciphertexts, nothing new leaks).
    #[test]
    fn rb5_derived_esk_never_repeats() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let ta = build(&Tree::new(), &alice, [None, None], [(&bob, 37), (&alice, 0), (&alice, 0)], 37);
        let tb = build(&Tree::new(), &alice, [None, None], [(&bob, 12), (&alice, 0), (&alice, 0)], 12);
        assert_ne!(ta.esk, tb.esk);
        assert_ne!(ta.x[12] - tb.x[12], Fr::from(25u64), "no two-time pad");
        let again = derive_esk(&alice.nsk, &[ta.x[1], ta.x[2]], &[ta.x[3], ta.x[4], ta.x[5]]);
        assert_eq!(again, ta.esk);
        // the mathematical leak remains if a wallet ignores the rule (manual reuse)
        let a = encrypt(&ta.esk, &bob.pk, 0, 37, rnd());
        let b = encrypt(&ta.esk, &bob.pk, 0, 12, rnd());
        assert_eq!(a[0] - b[0], Fr::from(25u64));
    }
}
