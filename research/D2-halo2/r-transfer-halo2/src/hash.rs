//! Domain-separated Poseidon over the Pallas base field.
//!
//! Primitive: `P128Pow5T3` from `halo2_poseidon 0.2.1` (width 3, rate 2, x^5, R_F = 8, R_P = 56),
//! the instance used by Zcash Orchard. No new constants are generated here.
//!
//! Domain separation (analogue of spec §2.1 "tag in the capacity element"):
//! - the sponge starts from `[0, 0, tag]`: the tag is the capacity element;
//! - the message is zero-padded to a multiple of the rate (each tag has a fixed arity, so the
//!   padding is unambiguous), absorbed two elements per permutation;
//! - the output is state element 0 after the last permutation.
//!
//! Difference from the BLS12-381 spec: there, `H_tag` is a single permutation of width n+1.
//! Here the width is fixed at 3, so arity 3 (RHO) costs 2 permutations and arity 5 (CM) costs 3.
//! Tags are 1..8 (< 2^64), disjoint from `ConstantLength<L>` capacities (L * 2^64), so these
//! domains never collide with Orchard's.
use core::iter;

use ff::{Field, PrimeField};
use halo2_poseidon::{Domain, P128Pow5T3, Spec};
use pasta_curves::pallas;

pub type Fp = pallas::Base;

pub const T_AK: u64 = 1;
pub const T_NK: u64 = 2;
pub const T_OWN: u64 = 3;
pub const T_CM: u64 = 4;
pub const T_NF: u64 = 5;
pub const T_RHO: u64 = 6;
pub const T_MT: u64 = 7;
pub const T_ASSET: u64 = 8;

/// Fixed-length Poseidon domain with the tag in the capacity element.
#[derive(Clone, Copy, Debug)]
pub struct Tagged<const TAG: u64, const L: usize>;

impl<F: PrimeField, const RATE: usize, const TAG: u64, const L: usize> Domain<F, RATE>
    for Tagged<TAG, L>
{
    type Padding = iter::Take<iter::Repeat<F>>;

    fn name() -> String {
        format!("PBIT-v0.1-pasta tag={TAG} len={L}")
    }

    fn initial_capacity_element() -> F {
        F::from(TAG)
    }

    fn padding(input_len: usize) -> Self::Padding {
        assert_eq!(input_len, L);
        let k = L.div_ceil(RATE);
        iter::repeat(F::ZERO).take(k * RATE - L)
    }
}

/// The P128Pow5T3 permutation, through the library's public `Spec::try_permute`
/// (the same code path used by `halo2_poseidon::Hash`).
fn permute(state: [Fp; 3]) -> [Fp; 3] {
    <P128Pow5T3 as Spec<Fp, 3, 2>>::try_permute(state).expect("P128Pow5T3 has precomputed constants")
}

/// Native sponge with an arbitrary capacity element; mirrors `halo2_poseidon::Sponge`
/// (absorb RATE words, add into the rate part, permute; squeeze state[0]).
pub fn sponge(capacity: Fp, padded_msg: &[Fp]) -> Fp {
    assert!(!padded_msg.is_empty() && padded_msg.len() % 2 == 0);
    let mut state = [Fp::ZERO, Fp::ZERO, capacity];
    for chunk in padded_msg.chunks(2) {
        state[0] += chunk[0];
        state[1] += chunk[1];
        state = permute(state);
    }
    state[0]
}

/// `H_tag(x_1..x_L)` natively.
pub fn h<const TAG: u64, const L: usize>(msg: [Fp; L]) -> Fp {
    let padded: Vec<Fp> = msg
        .iter()
        .copied()
        .chain(<Tagged<TAG, L> as Domain<Fp, 2>>::padding(L))
        .collect();
    sponge(Fp::from(TAG), &padded)
}

pub fn h_ak(ask: Fp) -> Fp {
    h::<T_AK, 1>([ask])
}
pub fn h_nk(nsk: Fp) -> Fp {
    h::<T_NK, 1>([nsk])
}
pub fn h_own(ak: Fp, nk: Fp) -> Fp {
    h::<T_OWN, 2>([ak, nk])
}
pub fn h_cm(owner: Fp, v: Fp, asset: Fp, rho: Fp, rcm: Fp) -> Fp {
    h::<T_CM, 5>([owner, v, asset, rho, rcm])
}
pub fn h_nf(nk: Fp, cm: Fp) -> Fp {
    h::<T_NF, 2>([nk, cm])
}
pub fn h_rho(nf0: Fp, nf1: Fp, j: u64) -> Fp {
    h::<T_RHO, 3>([nf0, nf1, Fp::from(j)])
}
pub fn h_mt(l: Fp, r: Fp) -> Fp {
    h::<T_MT, 2>([l, r])
}
pub fn h_asset(id: Fp) -> Fp {
    h::<T_ASSET, 1>([id])
}

#[cfg(test)]
mod tests {
    use super::*;
    use halo2_poseidon::{ConstantLength, Hash};

    /// The hand-written sponge loop equals the library sponge when given the library's
    /// capacity element for ConstantLength<L>.
    #[test]
    fn sponge_matches_library_constant_length() {
        let a = Fp::from(12345u64);
        let b = Fp::from(678u64);
        let c = -Fp::from(9u64);
        let lib2 = Hash::<Fp, P128Pow5T3, ConstantLength<2>, 3, 2>::init().hash([a, b]);
        assert_eq!(sponge(Fp::from_u128(2u128 << 64), &[a, b]), lib2);
        let lib5 =
            Hash::<Fp, P128Pow5T3, ConstantLength<5>, 3, 2>::init().hash([a, b, c, a, b]);
        assert_eq!(
            sponge(Fp::from_u128(5u128 << 64), &[a, b, c, a, b, Fp::ZERO]),
            lib5
        );
    }

    #[test]
    fn tags_separate_domains() {
        let x = Fp::from(1u64);
        let y = Fp::from(2u64);
        assert_ne!(h_mt(x, y), h_nf(x, y));
        assert_ne!(h_mt(x, y), h_own(x, y));
        assert_ne!(h_ak(x), h_nk(x));
        assert_ne!(h_ak(x), h_asset(x));
    }
}
