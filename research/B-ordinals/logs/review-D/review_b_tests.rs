// ======================= Agent B review of D (copy in scratchpad; not part of D's crate) =======================
mod review_b {
    use super::*;
    use ark_ec::{AffineRepr, CurveGroup};
    use ark_ff::UniformRand;

    fn other_asset() -> Fr { asset_from_manifest_id(&[8u8; 36]) }

    /// Alice's 100 note in a tree (built with the deployment asset), returned with its position.
    fn alice_note() -> (Tree, SpendingKey, Note, u64) {
        let alice = sk(1);
        let a = alice.fvk().a_pk();
        let mut tree = Tree::new();
        let t0 = build(&tree, &alice, [None, None], [(a, 100), (a, 0), (a, 0)], 100, 0, "rb-mint");
        let p: Vec<u64> = t0.out_notes.iter().map(|n| tree.append(n.cm())).collect();
        (tree, alice, t0.out_notes[0].clone(), p[0])
    }

    /// R1a: witness asset B for both sides while the input note in the tree has asset A.
    #[test]
    fn r1a_asset_swap_in_witness_is_unsatisfiable() {
        let (tree, alice, note, pos) = alice_note();
        let b = sk(2).fvk().a_pk();
        let mut t = build(&tree, &alice, [Some((note, pos)), None], [(b, 100), (b, 0), (b, 0)], 0, 0, "rb-r1a");
        t.w.asset = other_asset();
        // recompute the public output commitments with asset B so that only the input side can fail
        for j in 0..3 {
            let n = Note { owner: t.w.outputs[j].owner, v: t.w.outputs[j].v, asset: other_asset(),
                           rho: rho_out(&t.public[1], &t.public[2], j as u8), rcm: t.w.outputs[j].rcm };
            t.public[3 + j] = n.cm();
        }
        // the nullifier of input 0 also depends on its cm, recompute it as an attacker would
        let fvk = alice.fvk();
        let n_b = Note { owner: fvk.a_pk(), v: 100, asset: other_asset(), rho: t.w.inputs[0].rho, rcm: t.w.inputs[0].rcm };
        t.public[1] = n_b.nullifier(&fvk.nk);
        assert!(!satisfied(TransferCircuit::from_witness(&t.public, &t.w)), "input asset != tree asset must fail (C3/C4)");
        assert!(prove(&keys().pk, &t.public, &t.w).is_err());
    }

    /// R1b: witness asset A (matches the input) but outputs committed with asset B.
    #[test]
    fn r1b_output_asset_different_from_input_is_unsatisfiable() {
        let (tree, alice, note, pos) = alice_note();
        let b = sk(2).fvk().a_pk();
        let mut t = build(&tree, &alice, [Some((note, pos)), None], [(b, 100), (b, 0), (b, 0)], 0, 0, "rb-r1b");
        let n0 = Note { owner: b, v: 100, asset: other_asset(), rho: rho_out(&t.public[1], &t.public[2], 0), rcm: t.w.outputs[0].rcm };
        t.public[3] = n0.cm();
        assert!(!satisfied(TransferCircuit::from_witness(&t.public, &t.w)), "output asset != input asset must fail (C8)");
    }

    /// R2: a flipped Merkle path bit breaks a real input but not a dummy input (v = 0, by design of C4).
    #[test]
    fn r2_flipped_path_bits() {
        let (tree, alice, note, pos) = alice_note();
        let b = sk(2).fvk().a_pk();
        let t = build(&tree, &alice, [Some((note, pos)), None], [(b, 37), (b, 63), (b, 0)], 0, 0, "rb-r2");
        assert!(satisfied(TransferCircuit::from_witness(&t.public, &t.w)));
        for k in [0usize, 1, 5, 31] {
            let mut w = TransferCircuit::from_witness(&t.public, &t.w);
            w.inputs[0].bits[k] = !w.inputs[0].bits[k];
            assert!(!satisfied(w), "flipped bit {k} on the real input must fail");
            let mut d = TransferCircuit::from_witness(&t.public, &t.w);
            d.inputs[1].bits[k] = !d.inputs[1].bits[k];
            d.inputs[1].siblings[k] = Fr::from(123u64);
            assert!(satisfied(d), "dummy input: path not checked (C4 real_i = 0)");
        }
    }

    /// R3: Groth16 proofs are re-randomisable: (s·A, s^-1·B, C) verifies with different bytes.
    #[test]
    fn r3_proof_malleability() {
        let (x, p) = proofs()[1];
        let pr = Proof::<Bls12_381>::deserialize_compressed(&p[..]).unwrap();
        let s = Fr::rand(&mut rand::thread_rng());
        let mauled = Proof::<Bls12_381> { a: (pr.a * s).into_affine(), b: (pr.b * s.inverse().unwrap()).into_affine(), c: pr.c };
        let mut bytes = [0u8; 192];
        mauled.serialize_compressed(&mut bytes[..]).unwrap();
        assert_ne!(bytes, p);
        assert!(verify(&keys().vk, &x, &bytes), "re-randomised proof verifies");
        assert!(batch_verify(&keys().vk, &[(x, p), (x, bytes)]));
        assert!(!pr.a.is_zero());
    }

    /// R4: asset_pub is unconstrained when no public value moves (C11 only binds it when v_pub_in + v_pub_out > 0).
    #[test]
    fn r4_asset_pub_free_when_no_public_value() {
        let (tree, alice, note, pos) = alice_note();
        let b = sk(2).fvk().a_pk();
        let mut t = build(&tree, &alice, [Some((note, pos)), None], [(b, 37), (b, 63), (b, 0)], 0, 0, "rb-r4");
        t.public[8] = Fr::from(987654321u64);
        assert!(satisfied(TransferCircuit::from_witness(&t.public, &t.w)), "any asset_pub is accepted for a TRANSFER");
    }

    /// R5: v_pub_in = 2^64 (outside the 64-bit range) is unsatisfiable (C9), and v_pub = r - 1 too.
    #[test]
    fn r5_public_value_range() {
        let alice = sk(1);
        let a = alice.fvk().a_pk();
        let tree = Tree::new();
        let mut t = build(&tree, &alice, [None, None], [(a, 100), (a, 0), (a, 0)], 100, 0, "rb-r5");
        assert!(satisfied(TransferCircuit::from_witness(&t.public, &t.w)));
        t.public[6] = Fr::from(2u64).pow([64u64]);
        assert!(!satisfied(TransferCircuit::from_witness(&t.public, &t.w)));
        t.public[6] = -Fr::one();
        assert!(!satisfied(TransferCircuit::from_witness(&t.public, &t.w)));
    }
}
