//! R_transfer v0.1 (spec/PBIT-v0.md §5): 2 inputs, 3 outputs, constraints C1-C14,
//! written with halo2_proofs 0.4.2 + halo2_gadgets 0.6.0 over the Pallas base field.
//!
//! Gadgets reused from halo2_gadgets (no hand-written cryptography):
//! - Poseidon: `poseidon::Pow5Chip` + `poseidon::Sponge` with `P128Pow5T3`;
//! - Merkle left/right selection: `utilities::cond_swap::CondSwapChip` (constrains the bit boolean);
//! - 64-bit range checks: `utilities::lookup_range_check::LookupRangeCheckConfig<Fp, 8>`
//!   (8 words of 8 bits, strict: the final running sum is constrained to 0).
//! The only custom gates are the linear/quadratic relations C4 (anchor), C10, C11, C12, C13, C14.
//!
//! Public inputs (one instance column, rows 0..9, spec §5 order):
//! anchor, nf_0, nf_1, cm_0, cm_1, cm_2, v_pub_in, v_pub_out, asset_pub, ext_hash.
//!
//! `MUT` selects a mutant that drops exactly one constraint (0 = honest circuit). Mutants exist
//! only to check that the test suite detects a missing constraint (F REVIEW-of-D, A5 / T27).
use ff::Field;
use halo2_gadgets::{
    poseidon::{primitives::Absorbing, PaddedWord, Pow5Chip, Pow5Config, Sponge},
    utilities::{
        cond_swap::{CondSwapChip, CondSwapConfig, CondSwapInstructions},
        lookup_range_check::{LookupRangeCheck, LookupRangeCheckConfig},
    },
};
use halo2_poseidon::{Domain, P128Pow5T3};
use halo2_proofs::{
    circuit::{floor_planner::V1, AssignedCell, Layouter, Value},
    plonk::{
        Advice, Circuit, Column, ConstraintSystem, Constraints, Error, Instance, Selector,
        TableColumn,
    },
    poly::Rotation,
};

use crate::hash::{Fp, Tagged, T_AK, T_CM, T_MT, T_NF, T_NK, T_OWN, T_RHO};

pub const DEPTH: usize = 32;
/// Range-check word size (bits). 64 = 8 * 8, so the decomposition is exact.
pub const RC_K: usize = 8;
pub const RC_WORDS: usize = 8;

/// Instance rows.
pub const I_ANCHOR: usize = 0;
pub const I_NF0: usize = 1;
pub const I_NF1: usize = 2;
pub const I_CM0: usize = 3;
pub const I_VPUB_IN: usize = 6;
pub const I_VPUB_OUT: usize = 7;
pub const I_ASSET_PUB: usize = 8;
pub const I_EXT: usize = 9;
pub const N_PUBLIC: usize = 10;
pub const PUBLIC_NAMES: [&str; N_PUBLIC] = [
    "anchor", "nf_0", "nf_1", "cm_0", "cm_1", "cm_2", "v_pub_in", "v_pub_out", "asset_pub",
    "ext_hash",
];

/// Mutants (each removes exactly one constraint).
pub mod mutant {
    pub const NONE: u8 = 0;
    pub const NO_C6_RANGE_OUT: u8 = 1;
    pub const NO_C2_RANGE_IN: u8 = 2;
    pub const NO_C9_RANGE_PUB: u8 = 3;
    pub const NO_C13_DISTINCT_NF: u8 = 4;
    pub const NO_C14_NONVACUITY: u8 = 5;
    pub const NO_C10_CONSERVATION: u8 = 6;
    pub const NO_C11_ASSET: u8 = 7;
    pub const NO_C4_ANCHOR: u8 = 8;
    pub const NO_C5_NF_BINDING: u8 = 9;
    pub const NO_C8_CM_BINDING: u8 = 10;
    pub const NO_C12_EXT_USE: u8 = 11;
    pub const NO_C1_KEY_OWNER: u8 = 12;
    pub const ALL: [(u8, &str); 12] = [
        (NO_C6_RANGE_OUT, "C6 range on v_out removed"),
        (NO_C2_RANGE_IN, "C2 range on v_in removed"),
        (NO_C9_RANGE_PUB, "C9 range on v_pub removed"),
        (NO_C13_DISTINCT_NF, "C13 nf_0 != nf_1 removed"),
        (NO_C14_NONVACUITY, "C14 non-vacuity removed"),
        (NO_C10_CONSERVATION, "C10 conservation removed"),
        (NO_C11_ASSET, "C11 asset reveal removed"),
        (NO_C4_ANCHOR, "C4 root == anchor removed"),
        (NO_C5_NF_BINDING, "C5 nf not bound to instance"),
        (NO_C8_CM_BINDING, "C8 cm_out not bound to instance"),
        (NO_C12_EXT_USE, "C12 ext_hash not used"),
        (NO_C1_KEY_OWNER, "C1/C3 input owner free (not a_pk)"),
    ];
}

#[derive(Clone, Debug)]
pub struct InputWitness {
    pub v: Fp,
    pub rho: Fp,
    pub rcm: Fp,
    /// bit l = 1 iff the current node is the right child at level l.
    pub path_bits: [bool; DEPTH],
    pub siblings: [Fp; DEPTH],
    /// Only used by mutant NO_C1_KEY_OWNER: owner of the input note.
    pub owner_override: Option<Fp>,
}

#[derive(Clone, Debug)]
pub struct OutputWitness {
    pub owner: Fp,
    pub v: Fp,
    pub rcm: Fp,
}

#[derive(Clone, Debug)]
pub struct TransferWitness {
    pub ask: Fp,
    pub nsk: Fp,
    pub asset: Fp,
    pub inputs: [InputWitness; 2],
    pub outputs: [OutputWitness; 3],
}

/// `LANES` = 1: one Poseidon chip, 5 advice columns, k = 12 (the measured configuration).
/// `LANES` = 2: a second Poseidon + CondSwap lane in 4 more advice columns, so that the two
/// Merkle paths are laid out side by side and the circuit fits k = 11 (fewer rows, more columns).
/// Constraints are identical; only the layout differs.
#[derive(Clone, Debug, Default)]
pub struct TransferCircuit<const MUT: u8, const LANES: usize = 1> {
    pub w: Option<TransferWitness>,
}

#[derive(Clone, Debug)]
pub struct TransferConfig {
    advice: [Column<Advice>; 5],
    instance: Column<Instance>,
    poseidon: Vec<Pow5Config<Fp, 3, 2>>,
    swap: Vec<CondSwapConfig>,
    range: LookupRangeCheckConfig<Fp, RC_K>,
    table: TableColumn,
    q_conserve: Selector,
    q_asset: Selector,
    q_anchor: Selector,
    q_distinct: Selector,
    q_nonvac: Selector,
    q_square: Selector,
}

type Cell = AssignedCell<Fp, Fp>;

fn hash_gadget<const TAG: u64, const L: usize>(
    chip: &Pow5Config<Fp, 3, 2>,
    mut layouter: impl Layouter<Fp>,
    msg: [Cell; L],
) -> Result<Cell, Error> {
    let mut sponge = Sponge::<
        Fp,
        Pow5Chip<Fp, 3, 2>,
        P128Pow5T3,
        Absorbing<PaddedWord<Fp>, 2>,
        Tagged<TAG, L>,
        3,
        2,
    >::new(Pow5Chip::construct(chip.clone()), layouter.namespace(|| "init"))?;
    for (i, word) in msg
        .into_iter()
        .map(PaddedWord::Message)
        .chain(<Tagged<TAG, L> as Domain<Fp, 2>>::padding(L).map(PaddedWord::Padding))
        .enumerate()
    {
        sponge.absorb(layouter.namespace(|| format!("absorb {i}")), word)?;
    }
    sponge
        .finish_absorbing(layouter.namespace(|| "finish"))?
        .squeeze(layouter.namespace(|| "squeeze"))
}

impl<const MUT: u8, const LANES: usize> TransferCircuit<MUT, LANES> {
    fn val<T>(&self, f: impl FnOnce(&TransferWitness) -> T) -> Value<T> {
        match &self.w {
            Some(w) => Value::known(f(w)),
            None => Value::unknown(),
        }
    }
}

impl<const MUT: u8, const LANES: usize> Circuit<Fp> for TransferCircuit<MUT, LANES> {
    type Config = TransferConfig;
    type FloorPlanner = V1;

    fn without_witnesses(&self) -> Self {
        Self { w: None }
    }

    fn configure(meta: &mut ConstraintSystem<Fp>) -> TransferConfig {
        let advice = [(); 5].map(|_| meta.advice_column());
        for c in advice {
            meta.enable_equality(c);
        }
        let instance = meta.instance_column();
        meta.enable_equality(instance);

        let rc_a = [(); 3].map(|_| meta.fixed_column());
        let rc_b = [(); 3].map(|_| meta.fixed_column());
        // Constants share rc_b[0] (already equality-enabled by Pow5Chip), as Orchard shares a
        // fixed column for constants.
        meta.enable_constant(rc_b[0]);

        assert!(LANES == 1 || LANES == 2);
        let mut poseidon = vec![Pow5Chip::configure::<P128Pow5T3>(
            meta,
            [advice[0], advice[1], advice[2]],
            advice[3],
            rc_a,
            rc_b,
        )];
        let mut swap = vec![CondSwapChip::configure(meta, advice)];
        if LANES == 2 {
            let lane = [(); 4].map(|_| meta.advice_column());
            for c in lane {
                meta.enable_equality(c);
            }
            let rc_a2 = [(); 3].map(|_| meta.fixed_column());
            let rc_b2 = [(); 3].map(|_| meta.fixed_column());
            poseidon.push(Pow5Chip::configure::<P128Pow5T3>(
                meta,
                [lane[0], lane[1], lane[2]],
                lane[3],
                rc_a2,
                rc_b2,
            ));
            // the 5th CondSwap column is shared with the range-check column
            swap.push(CondSwapChip::configure(meta, [lane[0], lane[1], lane[2], lane[3], advice[4]]));
        }
        let table = meta.lookup_table_column();
        let range = <LookupRangeCheckConfig<Fp, RC_K> as LookupRangeCheck<Fp, RC_K>>::configure(
            meta, advice[4], table,
        );

        let q_conserve = meta.selector();
        let q_asset = meta.selector();
        let q_anchor = meta.selector();
        let q_distinct = meta.selector();
        let q_nonvac = meta.selector();
        let q_square = meta.selector();

        // C10: v_in_0 + v_in_1 + v_pub_in = v_out_0 + v_out_1 + v_out_2 + v_pub_out
        // row r:   [v_in_0, v_in_1, v_pub_in, v_out_0, v_out_1]
        // row r+1: [v_out_2, v_pub_out, -, -, -]
        meta.create_gate("C10 conservation", |meta| {
            let q = meta.query_selector(q_conserve);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            let a2 = meta.query_advice(advice[2], Rotation::cur());
            let a3 = meta.query_advice(advice[3], Rotation::cur());
            let a4 = meta.query_advice(advice[4], Rotation::cur());
            let n0 = meta.query_advice(advice[0], Rotation::next());
            let n1 = meta.query_advice(advice[1], Rotation::next());
            Constraints::with_selector(q, [("C10", (a0 + a1 + a2) - (a3 + a4 + n0 + n1))])
        });
        // C11: (asset - asset_pub) * (v_pub_in + v_pub_out) = 0
        meta.create_gate("C11 asset reveal", |meta| {
            let q = meta.query_selector(q_asset);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            let a2 = meta.query_advice(advice[2], Rotation::cur());
            let a3 = meta.query_advice(advice[3], Rotation::cur());
            Constraints::with_selector(q, [("C11", (a0 - a1) * (a2 + a3))])
        });
        // C4 (exemption for dummies): (root_i - anchor) * v_in_i = 0
        // v_in_i is an integer in [0, 2^64) (C2), so the product is 0 iff v = 0 or root = anchor.
        // Equivalent to spec (root - anchor) * real_i with real_i = 1 - IsZero(v).
        meta.create_gate("C4 anchor", |meta| {
            let q = meta.query_selector(q_anchor);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            let a2 = meta.query_advice(advice[2], Rotation::cur());
            Constraints::with_selector(q, [("C4", (a0 - a1) * a2)])
        });
        // C13: (nf_0 - nf_1) * inv_nf = 1
        meta.create_gate("C13 distinct nullifiers", |meta| {
            let q = meta.query_selector(q_distinct);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            let a2 = meta.query_advice(advice[2], Rotation::cur());
            let one = halo2_proofs::plonk::Expression::Constant(Fp::ONE);
            Constraints::with_selector(q, [("C13", (a0 - a1) * a2 - one)])
        });
        // C14: (v_in_0 + v_pub_in) * inv_nv = 1
        meta.create_gate("C14 non-vacuity", |meta| {
            let q = meta.query_selector(q_nonvac);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            let a2 = meta.query_advice(advice[2], Rotation::cur());
            let one = halo2_proofs::plonk::Expression::Constant(Fp::ONE);
            Constraints::with_selector(q, [("C14", (a0 + a1) * a2 - one)])
        });
        // C12: ext_hash^2 = e (explicit use of the public input, as in relation-draft C12)
        meta.create_gate("C12 ext_hash use", |meta| {
            let q = meta.query_selector(q_square);
            let a0 = meta.query_advice(advice[0], Rotation::cur());
            let a1 = meta.query_advice(advice[1], Rotation::cur());
            Constraints::with_selector(q, [("C12", a0.clone() * a0 - a1)])
        });

        TransferConfig {
            advice,
            instance,
            poseidon,
            swap,
            range,
            table,
            q_conserve,
            q_asset,
            q_anchor,
            q_distinct,
            q_nonvac,
            q_square,
        }
    }

    fn synthesize(&self, cfg: TransferConfig, mut layouter: impl Layouter<Fp>) -> Result<(), Error> {
        use mutant::*;
        let adv = cfg.advice;
        let inst = cfg.instance;

        // Lookup table [0, 2^RC_K).
        layouter.assign_table(
            || "range table",
            |mut table| {
                for i in 0..(1usize << RC_K) {
                    table.assign_cell(|| "idx", cfg.table, i, || Value::known(Fp::from(i as u64)))?;
                }
                Ok(())
            },
        )?;

        // lane 0: keys, input 0, output 0; lane LANES-1: input 1, outputs 1 and 2
        let pos = |lane: usize| &cfg.poseidon[lane.min(LANES - 1)];
        let swap = |lane: usize| CondSwapChip::<Fp>::construct(cfg.swap[lane.min(LANES - 1)].clone());

        // --- Values region (C10 lives here) ---------------------------------------------
        let (v_in, v_pub_in, v_out, v_pub_out) = layouter.assign_region(
            || "values + C10",
            |mut region| {
                if MUT != NO_C10_CONSERVATION {
                    cfg.q_conserve.enable(&mut region, 0)?;
                }
                let v_in0 = region.assign_advice(|| "v_in_0", adv[0], 0, || self.val(|w| w.inputs[0].v))?;
                let v_in1 = region.assign_advice(|| "v_in_1", adv[1], 0, || self.val(|w| w.inputs[1].v))?;
                let v_pub_in =
                    region.assign_advice_from_instance(|| "v_pub_in", inst, I_VPUB_IN, adv[2], 0)?;
                let v_out0 = region.assign_advice(|| "v_out_0", adv[3], 0, || self.val(|w| w.outputs[0].v))?;
                let v_out1 = region.assign_advice(|| "v_out_1", adv[4], 0, || self.val(|w| w.outputs[1].v))?;
                let v_out2 = region.assign_advice(|| "v_out_2", adv[0], 1, || self.val(|w| w.outputs[2].v))?;
                let v_pub_out =
                    region.assign_advice_from_instance(|| "v_pub_out", inst, I_VPUB_OUT, adv[1], 1)?;
                Ok(([v_in0, v_in1], v_pub_in, [v_out0, v_out1, v_out2], v_pub_out))
            },
        )?;

        // --- Other private witnesses --------------------------------------------------------
        let priv_vals: Vec<Value<Fp>> = vec![
            self.val(|w| w.ask),
            self.val(|w| w.nsk),
            self.val(|w| w.asset),
            self.val(|w| w.inputs[0].rho),
            self.val(|w| w.inputs[0].rcm),
            self.val(|w| w.inputs[1].rho),
            self.val(|w| w.inputs[1].rcm),
            self.val(|w| w.outputs[0].owner),
            self.val(|w| w.outputs[0].rcm),
            self.val(|w| w.outputs[1].owner),
            self.val(|w| w.outputs[1].rcm),
            self.val(|w| w.outputs[2].owner),
            self.val(|w| w.outputs[2].rcm),
        ];
        let mut priv_vals = priv_vals;
        if MUT == NO_C1_KEY_OWNER {
            priv_vals.push(self.val(|w| w.inputs[0].owner_override.unwrap_or(Fp::ZERO)));
            priv_vals.push(self.val(|w| w.inputs[1].owner_override.unwrap_or(Fp::ZERO)));
        }
        let p = layouter.assign_region(
            || "private witnesses",
            |mut region| {
                priv_vals
                    .iter()
                    .enumerate()
                    .map(|(i, v)| region.assign_advice(|| format!("w{i}"), adv[i % 5], i / 5, || *v))
                    .collect::<Result<Vec<_>, _>>()
            },
        )?;
        let (ask, nsk, asset) = (p[0].clone(), p[1].clone(), p[2].clone());
        let rho_in = [p[3].clone(), p[5].clone()];
        let rcm_in = [p[4].clone(), p[6].clone()];
        let owner_out = [p[7].clone(), p[9].clone(), p[11].clone()];
        let rcm_out = [p[8].clone(), p[10].clone(), p[12].clone()];
        let owner_override: Vec<Cell> = p.iter().skip(13).cloned().collect();

        // --- C1: key derivation -------------------------------------------------------------
        let ak = hash_gadget::<T_AK, 1>(pos(0), layouter.namespace(|| "C1 ak"), [ask])?;
        let nk = hash_gadget::<T_NK, 1>(pos(0), layouter.namespace(|| "C1 nk"), [nsk])?;
        let apk = hash_gadget::<T_OWN, 2>(pos(0), layouter.namespace(|| "C1 a_pk"), [ak, nk.clone()])?;

        // --- Inputs: C3 opening, C5 nullifier, C4 membership --------------------------------
        let mut nfs = Vec::with_capacity(2);
        for i in 0..2 {
            let owner = if MUT == NO_C1_KEY_OWNER { owner_override[i].clone() } else { apk.clone() };
            let cm_in = hash_gadget::<T_CM, 5>(
                pos(i),
                layouter.namespace(|| format!("C3 cm_in_{i}")),
                [owner, v_in[i].clone(), asset.clone(), rho_in[i].clone(), rcm_in[i].clone()],
            )?;
            let nf = hash_gadget::<T_NF, 2>(
                pos(i),
                layouter.namespace(|| format!("C5 nf_{i}")),
                [nk.clone(), cm_in.clone()],
            )?;
            if MUT != NO_C5_NF_BINDING {
                layouter.constrain_instance(nf.cell(), inst, I_NF0 + i)?;
            }
            nfs.push(nf);

            let mut cur = cm_in;
            for l in 0..DEPTH {
                let sib = self.val(|w| w.inputs[i].siblings[l]);
                let bit = self.val(|w| w.inputs[i].path_bits[l]);
                let (left, right) =
                    swap(i).swap(layouter.namespace(|| format!("C4 swap {i}/{l}")), (cur, sib), bit)?;
                cur = hash_gadget::<T_MT, 2>(
                    pos(i),
                    layouter.namespace(|| format!("C4 node {i}/{l}")),
                    [left, right],
                )?;
            }
            let root = cur;
            let v = v_in[i].clone();
            layouter.assign_region(
                || format!("C4 anchor check {i}"),
                |mut region| {
                    if MUT != NO_C4_ANCHOR {
                        cfg.q_anchor.enable(&mut region, 0)?;
                    }
                    root.copy_advice(|| "root", &mut region, adv[0], 0)?;
                    region.assign_advice_from_instance(|| "anchor", inst, I_ANCHOR, adv[1], 0)?;
                    v.copy_advice(|| "v_in", &mut region, adv[2], 0)?;
                    Ok(())
                },
            )?;
        }

        // --- C13: nf_0 != nf_1 ------------------------------------------------------------
        layouter.assign_region(
            || "C13",
            |mut region| {
                if MUT != NO_C13_DISTINCT_NF {
                    cfg.q_distinct.enable(&mut region, 0)?;
                }
                let a = nfs[0].copy_advice(|| "nf_0", &mut region, adv[0], 0)?;
                let b = nfs[1].copy_advice(|| "nf_1", &mut region, adv[1], 0)?;
                let inv = a
                    .value()
                    .zip(b.value())
                    .map(|(a, b)| Option::<Fp>::from((*a - *b).invert()).unwrap_or(Fp::ZERO));
                region.assign_advice(|| "inv_nf", adv[2], 0, || inv)?;
                Ok(())
            },
        )?;

        // --- C7 rho, C8 output commitments ------------------------------------------------
        let js = layouter.assign_region(
            || "output indices",
            |mut region| {
                (0..3u64)
                    .map(|j| region.assign_advice_from_constant(|| "j", adv[j as usize], 0, Fp::from(j)))
                    .collect::<Result<Vec<_>, _>>()
            },
        )?;
        for j in 0..3 {
            let lane = if j == 0 { 0 } else { 1 };
            let rho = hash_gadget::<T_RHO, 3>(
                pos(lane),
                layouter.namespace(|| format!("C7 rho_{j}")),
                [nfs[0].clone(), nfs[1].clone(), js[j].clone()],
            )?;
            let cm = hash_gadget::<T_CM, 5>(
                pos(lane),
                layouter.namespace(|| format!("C8 cm_out_{j}")),
                [owner_out[j].clone(), v_out[j].clone(), asset.clone(), rho, rcm_out[j].clone()],
            )?;
            if MUT != NO_C8_CM_BINDING {
                layouter.constrain_instance(cm.cell(), inst, I_CM0 + j)?;
            }
        }

        // --- C2 / C6 / C9: 64-bit range checks ------------------------------------------
        let mut ranged: Vec<(&str, &Cell)> = Vec::new();
        if MUT != NO_C2_RANGE_IN {
            ranged.push(("C2 v_in_0", &v_in[0]));
            ranged.push(("C2 v_in_1", &v_in[1]));
        }
        if MUT != NO_C6_RANGE_OUT {
            ranged.push(("C6 v_out_0", &v_out[0]));
            ranged.push(("C6 v_out_1", &v_out[1]));
            ranged.push(("C6 v_out_2", &v_out[2]));
        }
        if MUT != NO_C9_RANGE_PUB {
            ranged.push(("C9 v_pub_in", &v_pub_in));
            ranged.push(("C9 v_pub_out", &v_pub_out));
        }
        for (name, cell) in ranged {
            cfg.range
                .copy_check(layouter.namespace(|| name), (*cell).clone(), RC_WORDS, true)?;
        }

        // --- C11: asset reveal --------------------------------------------------------------
        layouter.assign_region(
            || "C11",
            |mut region| {
                if MUT != NO_C11_ASSET {
                    cfg.q_asset.enable(&mut region, 0)?;
                }
                asset.copy_advice(|| "asset", &mut region, adv[0], 0)?;
                region.assign_advice_from_instance(|| "asset_pub", inst, I_ASSET_PUB, adv[1], 0)?;
                v_pub_in.copy_advice(|| "v_pub_in", &mut region, adv[2], 0)?;
                v_pub_out.copy_advice(|| "v_pub_out", &mut region, adv[3], 0)?;
                Ok(())
            },
        )?;

        // --- C14: non-vacuity ---------------------------------------------------------------
        layouter.assign_region(
            || "C14",
            |mut region| {
                if MUT != NO_C14_NONVACUITY {
                    cfg.q_nonvac.enable(&mut region, 0)?;
                }
                let a = v_in[0].copy_advice(|| "v_in_0", &mut region, adv[0], 0)?;
                let b = v_pub_in.copy_advice(|| "v_pub_in", &mut region, adv[1], 0)?;
                let inv = a
                    .value()
                    .zip(b.value())
                    .map(|(a, b)| Option::<Fp>::from((*a + *b).invert()).unwrap_or(Fp::ZERO));
                region.assign_advice(|| "inv_nv", adv[2], 0, || inv)?;
                Ok(())
            },
        )?;

        // --- C12: ext_hash used ------------------------------------------------------------
        if MUT != NO_C12_EXT_USE {
            layouter.assign_region(
                || "C12",
                |mut region| {
                    cfg.q_square.enable(&mut region, 0)?;
                    let e = region.assign_advice_from_instance(|| "ext_hash", inst, I_EXT, adv[0], 0)?;
                    region.assign_advice(|| "ext^2", adv[1], 0, || e.value().map(|x| x.square()))?;
                    Ok(())
                },
            )?;
        }
        Ok(())
    }
}
