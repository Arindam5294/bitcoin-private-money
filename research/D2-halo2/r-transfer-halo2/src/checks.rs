//! Witness-level acceptance tests (MockProver) and the mutation matrix.
//! Every negative case is built so that exactly the targeted constraint is the one that breaks
//! on the honest circuit (the failing gate is printed in the log).
use ff::{Field, PrimeField};

use crate::circuit::{InputWitness, OutputWitness, TransferWitness, DEPTH, N_PUBLIC, PUBLIC_NAMES};
use crate::hash::{h_asset, h_nf, h_rho, Fp};
use crate::harness::{mock, Scenario, K};
use crate::native::*;

pub enum In {
    Dummy,
    /// a note in the ledger tree at the given position
    Owned(OwnedNote),
    /// a note NOT in the tree (path of zeros)
    Outside(Note),
}

pub struct Craft<'a> {
    pub ledger: &'a Ledger,
    pub sender: &'a Keys,
    pub asset: Fp,
    pub inputs: [In; 2],
    pub outputs: [(Fp, Fp); 3],
    pub v_pub_in: Fp,
    pub v_pub_out: Fp,
    /// None: asset if any public value is non-zero, else 0
    pub asset_pub: Option<Fp>,
    /// mutant NO_C1_KEY_OWNER only: owner used for the inputs inside the circuit
    /// (None = the real owner of each input note, i.e. what an attacker would supply)
    pub owner_override: Option<Fp>,
}

/// Builds a witness/public pair for arbitrary (possibly invalid) values. ext_hash is a fixed
/// dummy value here: these tests target the circuit, not M.
pub fn craft(c: &Craft) -> (TransferWitness, [Fp; N_PUBLIC]) {
    let k = c.sender;
    let anchor = *c.ledger.roots.last().unwrap();
    let mut ins = vec![];
    let mut nfs = [Fp::ZERO; 2];
    for (i, inp) in c.inputs.iter().enumerate() {
        let (note, bits, sibs) = match inp {
            In::Dummy => (
                Note { owner: k.apk, v: Fp::ZERO, asset: c.asset, rho: Fp::from(1000 + i as u64), rcm: Fp::from(2000 + i as u64) },
                [false; DEPTH],
                [Fp::ZERO; DEPTH],
            ),
            In::Owned(o) => {
                let (b, s) = c.ledger.tree.path(o.pos);
                (o.note.clone(), b, s)
            }
            In::Outside(n) => (n.clone(), [false; DEPTH], [Fp::ZERO; DEPTH]),
        };
        nfs[i] = h_nf(k.nk, note.cm());
        ins.push(InputWitness { v: note.v, rho: note.rho, rcm: note.rcm, path_bits: bits, siblings: sibs, owner_override: Some(c.owner_override.unwrap_or(note.owner)) });
    }
    let mut outs = vec![];
    let mut cms = [Fp::ZERO; 3];
    for (j, (owner, v)) in c.outputs.iter().enumerate() {
        let rcm = Fp::from(3000 + j as u64);
        let note = Note { owner: *owner, v: *v, asset: c.asset, rho: h_rho(nfs[0], nfs[1], j as u64), rcm };
        cms[j] = note.cm();
        outs.push(OutputWitness { owner: *owner, v: *v, rcm });
    }
    let asset_pub = c.asset_pub.unwrap_or(if c.v_pub_in + c.v_pub_out != Fp::ZERO { c.asset } else { Fp::ZERO });
    let public = [anchor, nfs[0], nfs[1], cms[0], cms[1], cms[2], c.v_pub_in, c.v_pub_out, asset_pub, Fp::from(424242u64)];
    let w = TransferWitness {
        ask: k.ask, nsk: k.nsk, asset: c.asset,
        inputs: [ins[0].clone(), ins[1].clone()],
        outputs: [outs[0].clone(), outs[1].clone(), outs[2].clone()],
    };
    (w, public)
}

pub fn two_pow_64() -> Fp {
    Fp::from_u128(1u128 << 64)
}

pub struct Case {
    pub id: &'static str,
    pub what: String,
    pub expect_ok: bool,
    pub w: TransferWitness,
    pub public: [Fp; N_PUBLIC],
}

/// Positive and negative witness cases. `owner_override` is read only by mutant 12 (the
/// honest circuit ignores it); it is the real owner of each input note.
pub fn cases(s: &Scenario) -> Vec<Case> {
    let mut v = vec![];
    let l0 = &s.ledgers_before[0];
    let l1 = &s.ledgers_before[1];
    let l2 = &s.ledgers_before[2];
    let la = &s.ledger_after;
    let (a, b) = (&s.alice, &s.bob);
    let f = |x: u64| Fp::from(x);
    let alice100 = OwnedNote { note: s.txs[0].out_notes[0].clone(), pos: 0 };

    // P: the three honest scenario transactions
    for (i, tx) in s.txs.iter().enumerate() {
        v.push(Case { id: ["P0", "P1", "P2"][i], what: format!("honest tx{i} of the scenario"), expect_ok: true, w: tx.witness.clone(), public: tx.public });
    }
    // P3: maximum value 2^64-1 is accepted (range is exactly 64 bits)
    let (w, p) = craft(&Craft { ledger: l0, sender: a, asset: s.asset, inputs: [In::Dummy, In::Dummy],
        outputs: [(a.apk, Fp::from(u64::MAX)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: Fp::from(u64::MAX), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "P3", what: "MINT 2^64-1 -> output 2^64-1 (upper bound accepted)".into(), expect_ok: true, w, public: p });

    // N1: modular wrap on outputs: 100 -> 200 + (p - 100)
    let (w, p) = craft(&Craft { ledger: l1, sender: a, asset: s.asset, inputs: [In::Owned(alice100.clone()), In::Dummy],
        outputs: [(b.apk, f(200)), (a.apk, -f(100)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N1", what: "wrap: 100 -> 200 + (p-100) [C6]".into(), expect_ok: false, w, public: p });

    // N2: value 2^64 (MINT 2^64 -> output 2^64)
    let (w, p) = craft(&Craft { ledger: l0, sender: a, asset: s.asset, inputs: [In::Dummy, In::Dummy],
        outputs: [(a.apk, two_pow_64()), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: two_pow_64(), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N2", what: "value 2^64 (MINT 2^64 -> 2^64) [C6, C9]".into(), expect_ok: false, w, public: p });

    // N3: input range: a note with v = 2^64 + 5 forced into the tree, split into 2^64-1 and 6
    {
        let mut lx = la.clone();
        let big = Note { owner: a.apk, v: two_pow_64() + f(5), asset: s.asset, rho: f(77), rcm: f(78) };
        let pos = lx.tree.append(big.cm());
        lx.roots.push(lx.tree.root());
        let (w, p) = craft(&Craft { ledger: &lx, sender: a, asset: s.asset, inputs: [In::Owned(OwnedNote { note: big, pos }), In::Dummy],
            outputs: [(b.apk, Fp::from(u64::MAX)), (a.apk, f(6)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
        v.push(Case { id: "N3", what: "input note with v = 2^64+5 present in the tree (bypassing C6 elsewhere) [C2]".into(), expect_ok: false, w, public: p });
    }

    // N4: public value wrap: 100 -> 137 + v_pub_out = p - 37
    let (w, p) = craft(&Craft { ledger: l1, sender: a, asset: s.asset, inputs: [In::Owned(alice100.clone()), In::Dummy],
        outputs: [(b.apk, f(137)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: -f(37), asset_pub: Some(s.asset), owner_override: None });
    v.push(Case { id: "N4", what: "v_pub_out = p-37 so that 100 -> 137 [C9]".into(), expect_ok: false, w, public: p });

    // N5: same note twice (63 + 63 -> 126)
    let (w, p) = craft(&Craft { ledger: l2, sender: a, asset: s.asset, inputs: [In::Owned(s.alice63.clone()), In::Owned(s.alice63.clone())],
        outputs: [(a.apk, f(126)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N5", what: "nf_0 = nf_1: Alice's 63 note as both inputs -> 126 [C13]".into(), expect_ok: false, w, public: p });

    // N6: vacuous record (two dummies, no public input, outputs 0/0/0)
    let (w, p) = craft(&Craft { ledger: la, sender: a, asset: s.asset, inputs: [In::Dummy, In::Dummy],
        outputs: [(a.apk, f(0)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N6", what: "vacuous record: dummy+dummy, v_pub_in = 0 [C14]".into(), expect_ok: false, w, public: p });

    // N7: inflation by 1: Alice 100 -> Bob 38, Alice 63
    let (w, p) = craft(&Craft { ledger: l1, sender: a, asset: s.asset, inputs: [In::Owned(alice100.clone()), In::Dummy],
        outputs: [(b.apk, f(38)), (a.apk, f(63)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N7", what: "100 -> 38 + 63 [C10]".into(), expect_ok: false, w, public: p });

    // N8: MINT with an asset_pub different from the note asset
    let other = h_asset(f(999));
    let (w, p) = craft(&Craft { ledger: l0, sender: a, asset: s.asset, inputs: [In::Dummy, In::Dummy],
        outputs: [(a.apk, f(100)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: f(100), v_pub_out: f(0), asset_pub: Some(other), owner_override: None });
    v.push(Case { id: "N8", what: "MINT 100 of asset X declared as asset Y [C11]".into(), expect_ok: false, w, public: p });

    // N9: a 50-unit note that was never inserted
    let ghost = Note { owner: a.apk, v: f(50), asset: s.asset, rho: f(55), rcm: f(56) };
    let (w, p) = craft(&Craft { ledger: la, sender: a, asset: s.asset, inputs: [In::Outside(ghost), In::Dummy],
        outputs: [(a.apk, f(50)), (a.apk, f(0)), (a.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None, owner_override: None });
    v.push(Case { id: "N9", what: "spend a 50 note not in the tree [C4]".into(), expect_ok: false, w, public: p });

    // N10: Bob spends Alice's 63 note with his own keys (owner in the commitment = Bob's a_pk)
    let (w, p) = craft(&Craft { ledger: l2, sender: b, asset: s.asset, inputs: [In::Owned(s.alice63.clone()), In::Dummy],
        outputs: [(b.apk, f(63)), (b.apk, f(0)), (b.apk, f(0))], v_pub_in: f(0), v_pub_out: f(0), asset_pub: None,
        owner_override: None });
    v.push(Case { id: "N10", what: "Bob spends Alice's 63 note with Bob's keys [C1/C3 -> C4]".into(), expect_ok: false, w, public: p });

    // N11: dummy input with v = 0 but a wrong path is fine (positive control for the exemption)
    // is P1/P2 already. Instead: real input with a valid path but the anchor of an older block.
    {
        let (w, mut p) = (s.txs[2].witness.clone(), s.txs[2].public);
        p[0] = s.ledgers_before[1].roots.last().copied().unwrap(); // root before Bob's note existed
        v.push(Case { id: "N11", what: "tx2 with the anchor of a block before Bob's note [C4]".into(), expect_ok: false, w, public: p });
    }
    v
}

/// Altered public input (MockProver): which instance rows the circuit itself constrains.
/// Expected: rows 0..7 are bound by constraints. asset_pub on a TRANSFER is free by design
/// (C11 multiplies by v_pub_in + v_pub_out = 0; V5 normalises it), and ext_hash is only
/// "used" (C12): neither can be checked against a witness. Both are still bound by the proof
/// (transcript), which the real-proof test shows.
/// The anchor is free when both inputs are dummies (C4 exempts v = 0), e.g. a MINT with no
/// shielded input; V3 still checks it against the chain.
pub fn altered_instance_expectations(tx_kind_mint: bool, all_inputs_dummy: bool) -> [bool; N_PUBLIC] {
    // true = MockProver must reject the altered value
    let mut e = [true; N_PUBLIC];
    e[9] = false; // ext_hash
    if !tx_kind_mint {
        e[8] = false; // asset_pub on TRANSFER
    }
    if all_inputs_dummy {
        e[0] = false; // anchor
    }
    e
}

pub struct Outcome {
    pub id: String,
    pub what: String,
    pub expect_ok: bool,
    pub got: Result<(), String>,
}

impl Outcome {
    pub fn pass(&self) -> bool {
        self.expect_ok == self.got.is_ok()
    }
}

pub fn run_suite<const MUT: u8>(s: &Scenario) -> Vec<Outcome> {
    let mut out = vec![];
    for c in cases(s) {
        let got = mock::<MUT>(K, &c.w, &c.public);
        out.push(Outcome { id: c.id.into(), what: c.what, expect_ok: c.expect_ok, got });
    }
    for (t, tx) in s.txs.iter().enumerate() {
        let all_dummy = tx.witness.inputs.iter().all(|i| i.v == Fp::ZERO);
        let exp = altered_instance_expectations(tx.record.kind == KIND_MINT, all_dummy);
        for i in 0..N_PUBLIC {
            let mut p = tx.public;
            p[i] += Fp::ONE;
            let got = mock::<MUT>(K, &tx.witness, &p);
            out.push(Outcome {
                id: format!("I{t}.{i}"),
                what: format!("tx{t}: {} + 1 (MockProver)", PUBLIC_NAMES[i]),
                expect_ok: !exp[i],
                got,
            });
        }
    }
    out
}

/// Dispatch a runtime mutant id to the const-generic suite.
pub fn run_suite_dyn(m: u8, s: &Scenario) -> Vec<Outcome> {
    macro_rules! go { ($($n:literal),*) => { match m { $($n => run_suite::<$n>(s),)* _ => panic!("unknown mutant") } } }
    go!(0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12)
}
