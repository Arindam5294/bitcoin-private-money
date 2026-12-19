// ======================= Agent B review of E2 (copy in scratchpad; not part of D's crate) =======================
mod review_b {
    use super::*;
    use ark_ed_on_bls12_381::Fq as JFq;

    fn fake(auth: Fr, pk: JAffine) -> E2Keys { E2Keys { ask: Fr::zero(), nsk: Fr::zero(), nk: Fr::zero(), auth, ivk: JFr::zero(), pk } }

    /// RB1: output key PK_j = identity with Bob's auth. Provable; everyone can decrypt (S = identity);
    /// Bob's standard scan does not find it; Bob alone spends it with ivk_own = 0.
    #[test]
    fn rb1_identity_recipient_key() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let mut tree = Tree::new();
        let t0 = build(&tree, &alice, [None, None], [(&alice, 100), (&alice, 0), (&alice, 0)], 100);
        let p0: Vec<u64> = t0.notes.iter().map(|n| tree.append(n.cm())).collect();
        let evil = fake(bob.auth, JAffine::zero());
        let t1 = build(&tree, &alice, [Some((t0.notes[0].clone(), p0[0])), None], [(&evil, 37), (&alice, 63), (&alice, 0)], 0);
        assert!(is_satisfied(CircuitE2::new(&t1.x, &t1.w)), "identity recipient key is accepted by the circuit");
        let r1 = record(&t1);
        assert!(verify(&keys().1, &r1.x, &r1.proof));
        // Bob's wallet (standard procedure §12.3) does not see the 37
        assert!(restore(&seed(2), &[r1.clone()]).is_empty());
        // anyone decrypts output 0 with the public key S = identity
        let (p0_, _) = pads(&JAffine::zero(), 0);
        assert_eq!(r1.ct[0][0] - p0_, Fr::from(37u64));
        // Bob spends it with his auth keys and ivk_own = 0 (PK_own = [0]B = identity)
        let p1: Vec<u64> = t1.notes.iter().map(|n| tree.append(n.cm())).collect();
        let bob_zero = E2Keys { ivk: JFr::zero(), pk: JAffine::zero(), ..bob.clone() };
        let t2 = build(&tree, &bob_zero, [Some((t1.notes[0].clone(), p1[0])), None], [(&bob, 37), (&bob, 0), (&bob, 0)], 0);
        assert!(is_satisfied(CircuitE2::new(&t2.x, &t2.w)), "spendable with ivk_own = 0");
    }

    /// RB2: a small-order recipient key (order-2 point (0, -1)). The witness allocation of EdwardsVar
    /// projects to the prime-order part (identity), so owner/ct computed natively on (0,-1) do not match.
    #[test]
    fn rb2_small_order_recipient_key() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let p2 = JAffine::new_unchecked(JFq::zero(), -JFq::one());
        assert!(p2.is_on_curve() && !p2.is_in_correct_subgroup_assuming_on_curve());
        let tree = Tree::new();
        let evil = fake(bob.auth, p2);
        let t = build(&tree, &alice, [None, None], [(&evil, 100), (&alice, 0), (&alice, 0)], 100);
        assert!(!is_satisfied(CircuitE2::new(&t.x, &t.w)), "native (0,-1) owner differs from the projected one");
    }

    /// RB3: esk = 0 gives epk = identity. The circuit accepts it; only V2 (epk_from_bytes) rejects it.
    #[test]
    fn rb3_esk_zero() {
        let alice = E2Keys::from_seed64(&seed(1));
        let tree = Tree::new();
        let mut t = build(&tree, &alice, [None, None], [(&alice, 100), (&alice, 0), (&alice, 0)], 100);
        // recompute epk and ciphertexts with esk = 0
        t.w.esk = JFr::zero();
        t.x[10] = JAffine::zero().x; t.x[11] = JAffine::zero().y;
        for j in 0..3 {
            let ct = encrypt(&JFr::zero(), &alice.pk, j, t.w.outputs[j].v, t.w.outputs[j].rcm);
            t.x[12 + 2 * j] = ct[0]; t.x[13 + 2 * j] = ct[1];
        }
        assert!(is_satisfied(CircuitE2::new(&t.x, &t.w)), "esk = 0 is provable");
        assert_eq!(epk_from_bytes(&epk_to_bytes(&JAffine::zero())), None, "V2 rejects epk = identity");
        let (p0, _) = pads(&JAffine::zero(), 0);
        assert_eq!(t.x[12] - p0, Fr::from(100u64), "and anyone can decrypt it");
    }

    /// RB4: ciphertext of another output of the same record (swap ct_0 and ct_1) is not provable/verifiable.
    #[test]
    fn rb4_swapped_ciphertexts() {
        let (alice, bob) = (E2Keys::from_seed64(&seed(1)), E2Keys::from_seed64(&seed(2)));
        let tree = Tree::new();
        let t = build(&tree, &alice, [None, None], [(&bob, 60), (&alice, 40), (&alice, 0)], 100);
        let r = record(&t);
        let mut x = r.x;
        x.swap(12, 14); x.swap(13, 15);
        assert!(!is_satisfied(CircuitE2::new(&x, &t.w)));
        assert!(!verify(&keys().1, &x, &r.proof));
        // two outputs to the same recipient in one record use different pads (k_j depends on j)
        let s = (alice.pk.into_group() * t.esk).into_affine();
        assert_ne!(pads(&s, 1), pads(&s, 2));
    }

    /// RB5: reusing esk across records for the same recipient and output index is a two-time pad.
    #[test]
    fn rb5_esk_reuse_leaks_value_difference() {
        let bob = E2Keys::from_seed64(&seed(2));
        let esk = sample_esk(&mut rand::thread_rng());
        let a = encrypt(&esk, &bob.pk, 0, 37, rnd());
        let b = encrypt(&esk, &bob.pk, 0, 12, rnd());
        assert_eq!(a[0] - b[0], Fr::from(25u64), "difference of the two values is public");
    }
}
