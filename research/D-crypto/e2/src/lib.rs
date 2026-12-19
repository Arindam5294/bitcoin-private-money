//! pbit-e2 — RESEARCH crate (D). R_transfer v0.2-E2: R_transfer v0.1 (spec/PBIT-v0.md §5) plus
//! in-circuit verifiable encryption of every output note to the recipient's Jubjub key.
//! Not production code: own workspace, own Cargo.lock, insecure single-party Groth16 setup.
//!
//! Changes with respect to v0.1 (relation-draft §8.3, renumbered here as E1..E5):
//! - E1 (C1'): owner = a_pk = H_ADDR(auth, PK.x, PK.y), auth = H_OWN(ak, nk) (the v0.1 a_pk). For the
//!   inputs PK is recomputed in the circuit as [ivk]·B from the spender's 251-bit ivk, so a note whose
//!   owner pairs an auth with a key whose ivk the spender does not hold is unspendable (no "spendable but
//!   not decryptable" notes).
//! - E2 (C13 in the draft): epk = [esk]·B, esk given as 251 little-endian bits (canonical: 2^251 < l).
//! - E3 (C14 in the draft): S_j = [esk]·PK_j, PK_j allocated with on-curve and prime-order checks.
//! - E4: k_j = H_KDF(S_j.x, S_j.y, j).
//! - E5 (C15 in the draft): ct_{j,0} = v_j + H_ENC(k_j, 0), ct_{j,1} = rcm_j + H_ENC(k_j, 1).
//! epk and ct are public inputs. New tags: ADDR = 9 (arity 3), KDF = 10 (arity 3), ENC = 11 (arity 2).
//! Review B (REVIEW-of-E2): E2-1 PK_j != O and PK_own != O, E2-2 epk != O, all as x != 0 constraints (in
//! twisted Edwards x = 0 only for (0, 1) = O and (0, -1) of order 2; after the prime-order projection
//! below, x = 0 iff O). E2-3: esk is derived deterministically by the wallet (`derive_esk`), not in the
//! circuit. E2-4: `EdwardsVar::new_witness` does not reject a point outside the prime-order subgroup: it
//! allocates P·h⁻¹ and multiplies by the cofactor h = 8, i.e. it PROJECTS the witness onto the subgroup;
//! the owner hash then uses the projected coordinates, so a non-subgroup PK in the witness cannot match
//! an owner computed natively from it (B, RB2).
use ark_bls12_381::{Bls12_381, Fr};
use ark_crypto_primitives::sponge::{
    constraints::CryptographicSpongeVar,
    poseidon::{constraints::PoseidonSpongeVar, PoseidonConfig, PoseidonSponge},
    CryptographicSponge,
};
use ark_ec::{AffineRepr, CurveGroup};
use ark_ed_on_bls12_381::{constraints::EdwardsVar, EdwardsAffine as JAffine, EdwardsProjective as JProj, Fr as JFr};
use ark_ff::{AdditiveGroup, BigInteger, Field, One, PrimeField, Zero};
use ark_groth16::{Groth16, ProvingKey, VerifyingKey};
use ark_r1cs_std::{fields::fp::FpVar, groups::CurveVar, prelude::*};
use ark_relations::gr1cs::{ConstraintSynthesizer, ConstraintSystem, ConstraintSystemRef, SynthesisError};
use ark_serialize::{CanonicalDeserialize, CanonicalSerialize, Compress, Validate};
use ark_snark::SNARK;
use hmac::{Hmac, Mac};
use pbit_core::merkle::{MerklePath, DEPTH};
use sha2::Sha512;
use std::{str::FromStr, sync::OnceLock};

// ------------------------------------------------------------------------------------------ tags
pub const T_AK: u64 = 1;
pub const T_NK: u64 = 2;
pub const T_OWN: u64 = 3;
pub const T_CM: u64 = 4;
pub const T_NF: u64 = 5;
pub const T_RHO: u64 = 6;
pub const T_MT: u64 = 7;
pub const T_ADDR: u64 = 9;
pub const T_KDF: u64 = 10;
pub const T_ENC: u64 = 11;
pub const ESK_BITS: usize = 251;
pub const N_PUBLIC: usize = 18;

// ------------------------------------------------------------------------- Poseidon (shared params)
fn configs() -> &'static Vec<PoseidonConfig<Fr>> {
    static CFG: OnceLock<Vec<PoseidonConfig<Fr>>> = OnceLock::new();
    CFG.get_or_init(|| {
        let j: serde_json::Value = serde_json::from_str(&pbit_core::poseidon::export_params_json()).unwrap();
        let p = |v: &serde_json::Value| Fr::from_str(v.as_str().unwrap()).unwrap();
        j["widths"].as_array().unwrap().iter().map(|w| {
            let mat = |k: &str| w[k].as_array().unwrap().iter().map(|r| r.as_array().unwrap().iter().map(p).collect()).collect();
            PoseidonConfig::new(w["full_rounds"].as_u64().unwrap() as usize, w["partial_rounds"].as_u64().unwrap() as usize,
                w["alpha"].as_u64().unwrap(), mat("mds"), mat("ark"), w["rate"].as_u64().unwrap() as usize, 1)
        }).collect()
    })
}
/// Native H_tag over the exported parameters (same permutation as pbit_core::poseidon::hash).
pub fn h(tag: u64, xs: &[Fr]) -> Fr {
    let mut s = PoseidonSponge::new(&configs()[xs.len() - 1]);
    s.state[0] = Fr::from(tag);
    s.absorb(&xs.to_vec());
    s.squeeze_field_elements::<Fr>(1)[0]
}
fn hv(cs: &ConstraintSystemRef<Fr>, tag: u64, xs: &[FpVar<Fr>]) -> Result<FpVar<Fr>, SynthesisError> {
    let mut s = PoseidonSpongeVar::new(cs.clone(), &configs()[xs.len() - 1]);
    s.state[0] = FpVar::Constant(Fr::from(tag));
    s.absorb(&xs.to_vec())?;
    Ok(s.squeeze_field_elements(1)?[0].clone())
}

// ------------------------------------------------------------------------------------ keys, notes
/// Jubjub prime-order generator B (arkworks GENERATOR, checked in tests to have order l).
pub fn base() -> JProj { JAffine::generator().into_group() }

fn kdf(seed64: &[u8; 64], label: &[u8]) -> [u8; 64] {
    let mut key = b"PBIT/v0/".to_vec();
    key.extend_from_slice(label);
    let mut m = Hmac::<Sha512>::new_from_slice(&key).unwrap();
    m.update(seed64);
    m.finalize().into_bytes().into()
}

/// E2 key material: v0.1 spending key (ask, nsk) + Jubjub incoming key ivk_j = int_LE(KDF("encj")) mod l.
#[derive(Clone)]
pub struct E2Keys { pub ask: Fr, pub nsk: Fr, pub nk: Fr, pub auth: Fr, pub ivk: JFr, pub pk: JAffine }
impl E2Keys {
    pub fn from_seed64(seed64: &[u8; 64]) -> Self {
        let sk = pbit_core::note::SpendingKey::from_seed64(seed64);
        let fvk = sk.fvk();
        // ivk = int_LE(KDF("encj")[0..32]) mod 2^251, fallback label "encj1" if 0: canonical (< 2^251 < l)
        let to251 = |b: [u8; 64]| { let mut t = [0u8; 32]; t.copy_from_slice(&b[..32]); t[31] &= 0x07; JFr::from_le_bytes_mod_order(&t) };
        let ivk = to251(kdf(seed64, b"encj"));
        let ivk = if ivk.is_zero() { to251(kdf(seed64, b"encj1")) } else { ivk };
        E2Keys { ask: sk.ask, nsk: sk.nsk, nk: fvk.nk, auth: fvk.a_pk(), ivk, pk: (base() * ivk).into_affine() }
    }
    pub fn a_pk(&self) -> Fr { a_pk_of(self.auth, &self.pk) }
}
pub fn a_pk_of(auth: Fr, pk: &JAffine) -> Fr { h(T_ADDR, &[auth, pk.x, pk.y]) }

#[derive(Clone, Debug, PartialEq, Eq)]
pub struct Note { pub owner: Fr, pub v: u64, pub asset: Fr, pub rho: Fr, pub rcm: Fr }
impl Note {
    pub fn cm(&self) -> Fr { h(T_CM, &[self.owner, Fr::from(self.v), self.asset, self.rho, self.rcm]) }
    pub fn nf(&self, nk: &Fr) -> Fr { h(T_NF, &[*nk, self.cm()]) }
}
pub fn rho_out(nf0: &Fr, nf1: &Fr, j: usize) -> Fr { h(T_RHO, &[*nf0, *nf1, Fr::from(j as u64)]) }

/// Pads of output j under shared point s.
fn pads(s: &JAffine, j: usize) -> (Fr, Fr) {
    let k = h(T_KDF, &[s.x, s.y, Fr::from(j as u64)]);
    (h(T_ENC, &[k, Fr::zero()]), h(T_ENC, &[k, Fr::one()]))
}
/// Sender side: ct_j = (v + pad0, rcm + pad1).
pub fn encrypt(esk: &JFr, pk: &JAffine, j: usize, v: u64, rcm: Fr) -> [Fr; 2] {
    let s = (pk.into_group() * esk).into_affine();
    let (p0, p1) = pads(&s, j);
    [Fr::from(v) + p0, rcm + p1]
}
/// Recipient side: returns (v, rcm) if the decrypted note opens cm_j for this recipient.
pub fn try_decrypt(keys: &E2Keys, epk: &JAffine, ct: &[Fr; 2], j: usize, nf: &[Fr; 2], asset: Fr, cm: &Fr) -> Option<(u64, Fr)> {
    let s = (epk.into_group() * keys.ivk).into_affine();
    let (p0, p1) = pads(&s, j);
    let v_f = ct[0] - p0;
    let big = v_f.into_bigint();
    if big.as_ref()[1..].iter().any(|l| *l != 0) { return None; } // v must be < 2^64 (filter, 1 KDF + 1 ENC)
    let v = big.as_ref()[0];
    let rcm = ct[1] - p1;
    (Note { owner: keys.a_pk(), v, asset, rho: rho_out(&nf[0], &nf[1], j), rcm }.cm() == *cm).then_some((v, rcm))
}
/// Wallet rule (E2-3): esk = int_LE(HMAC-SHA512(key = "PBIT/v0/esk" || nsk_LE, msg = nf_0 || nf_1 || cm_0 ||
/// cm_1 || cm_2 || u8(ctr))[0..32]) mod 2^251, with ctr = 0, 1, ... until esk != 0.
/// - secret: depends on nsk (nullifiers and commitments are public);
/// - unique per record: the nullifiers are unique, so two records never share esk;
/// - deterministic: no dependence on the RNG at proving time;
/// - re-proving the SAME transfer gives the same esk and the same ciphertexts (no leak); a DIFFERENT
///   transfer from the same inputs (e.g. after an expired attempt) has different cm, hence a different esk.
/// Canonical: < 2^251 < l. Not enforced by the circuit (see relation-draft §12.2).
pub fn derive_esk(nsk: &Fr, nf: &[Fr; 2], cm: &[Fr; 3]) -> JFr {
    let le = |x: &Fr| { let v = x.into_bigint().to_bytes_le(); let mut o = [0u8; 32]; o.copy_from_slice(&v[..32]); o };
    let mut key = b"PBIT/v0/esk".to_vec();
    key.extend_from_slice(&le(nsk));
    for ctr in 0u8..=255 {
        let mut m = Hmac::<Sha512>::new_from_slice(&key).unwrap();
        for x in nf.iter().chain(cm.iter()) { m.update(&le(x)); }
        m.update(&[ctr]);
        let d: [u8; 64] = m.finalize().into_bytes().into();
        let mut t = [0u8; 32];
        t.copy_from_slice(&d[..32]);
        t[31] &= 0x07;
        let e = JFr::from_le_bytes_mod_order(&t);
        if !e.is_zero() { return e; }
    }
    unreachable!("256 consecutive zero outputs")
}
fn esk_bits(esk: &JFr) -> [bool; ESK_BITS] {
    let bits = esk.into_bigint().to_bits_le();
    assert!(bits[ESK_BITS..].iter().all(|b| !b), "scalar must be < 2^251");
    std::array::from_fn(|i| bits[i])
}

// ------------------------------------------------------------------------------------------ circuit
pub struct InputW { pub v: u64, pub rho: Fr, pub rcm: Fr, pub path: MerklePath }
pub struct OutputW { pub auth: Fr, pub pk: JAffine, pub v: u64, pub rcm: Fr }
pub struct WitnessE2 { pub ask: Fr, pub nsk: Fr, pub ivk_own: JFr, pub asset: Fr, pub esk: JFr,
                       pub inputs: [InputW; 2], pub outputs: [OutputW; 3] }

/// Public inputs: (anchor, nf0, nf1, cm0, cm1, cm2, v_pub_in, v_pub_out, asset_pub, ext_hash,
///                 epk.x, epk.y, ct00, ct01, ct10, ct11, ct20, ct21).
#[derive(Clone)]
pub struct CircuitE2 {
    pub x: [Fr; N_PUBLIC],
    pub ask: Fr, pub nsk: Fr, pub ivk_own: [bool; ESK_BITS], pub asset: Fr,
    pub esk: [bool; ESK_BITS],
    pub v_in: [u64; 2], pub rho_in: [Fr; 2], pub rcm_in: [Fr; 2], pub bits: [[bool; DEPTH]; 2], pub sib: [[Fr; DEPTH]; 2],
    pub out_auth: [Fr; 3], pub out_pk: [JAffine; 3], pub v_out: [u64; 3], pub rcm_out: [Fr; 3],
}
impl CircuitE2 {
    pub fn new(x: &[Fr; N_PUBLIC], w: &WitnessE2) -> Self {
        CircuitE2 {
            x: *x, ask: w.ask, nsk: w.nsk, ivk_own: esk_bits(&w.ivk_own), asset: w.asset, esk: esk_bits(&w.esk),
            v_in: [w.inputs[0].v, w.inputs[1].v], rho_in: [w.inputs[0].rho, w.inputs[1].rho], rcm_in: [w.inputs[0].rcm, w.inputs[1].rcm],
            bits: [w.inputs[0].path.bits, w.inputs[1].path.bits], sib: [w.inputs[0].path.siblings, w.inputs[1].path.siblings],
            out_auth: std::array::from_fn(|j| w.outputs[j].auth), out_pk: std::array::from_fn(|j| w.outputs[j].pk),
            v_out: std::array::from_fn(|j| w.outputs[j].v), rcm_out: std::array::from_fn(|j| w.outputs[j].rcm),
        }
    }
    pub fn blank() -> Self {
        let g = base().into_affine();
        CircuitE2 {
            x: [Fr::zero(); N_PUBLIC], ask: Fr::zero(), nsk: Fr::zero(), ivk_own: [false; ESK_BITS], asset: Fr::zero(),
            esk: [false; ESK_BITS], v_in: [0; 2], rho_in: [Fr::zero(); 2], rcm_in: [Fr::zero(); 2],
            bits: [[false; DEPTH]; 2], sib: [[Fr::zero(); DEPTH]; 2],
            out_auth: [Fr::zero(); 3], out_pk: [g; 3], v_out: [0; 3], rcm_out: [Fr::zero(); 3],
        }
    }
}

/// x != 0 as x · inv = 1 (1 constraint). `hint` is the expected native value of x.
fn nonzero(cs: &ConstraintSystemRef<Fr>, x: &FpVar<Fr>, hint: Fr) -> Result<(), SynthesisError> {
    let inv = FpVar::new_witness(cs.clone(), || Ok(hint.inverse().unwrap_or(Fr::zero())))?;
    x.mul_equals(&inv, &FpVar::Constant(Fr::one()))
}
fn bits_to_bigint(b: &[bool; ESK_BITS]) -> <JFr as PrimeField>::BigInt {
    let mut v = vec![false; 256];
    v[..ESK_BITS].copy_from_slice(b);
    <JFr as PrimeField>::BigInt::from_bits_le(&v)
}

fn range64(cs: &ConstraintSystemRef<Fr>, v: u64) -> Result<FpVar<Fr>, SynthesisError> {
    let mut acc = FpVar::Constant(Fr::zero());
    let mut c = Fr::one();
    for i in 0..64 {
        acc += FpVar::from(Boolean::new_witness(cs.clone(), || Ok((v >> i) & 1 == 1))?) * c;
        c.double_in_place();
    }
    Ok(acc)
}
fn range64_of_public(cs: &ConstraintSystemRef<Fr>, x: &Fr) -> Result<FpVar<Fr>, SynthesisError> {
    range64(cs, x.into_bigint().as_ref()[0])
}

impl ConstraintSynthesizer<Fr> for CircuitE2 {
    fn generate_constraints(self, cs: ConstraintSystemRef<Fr>) -> Result<(), SynthesisError> {
        let mut x = Vec::new();
        for v in self.x.iter() { x.push(FpVar::new_input(cs.clone(), || Ok(*v))?); }
        let (anchor, nf, cm_pub) = (&x[0], [&x[1], &x[2]], [&x[3], &x[4], &x[5]]);
        let (v_pub_in, v_pub_out, asset_pub, ext_hash) = (&x[6], &x[7], &x[8], &x[9]);
        let (epk_x, epk_y) = (&x[10], &x[11]);
        // E1 (C1'): owner of the inputs
        let ask = FpVar::new_witness(cs.clone(), || Ok(self.ask))?;
        let nsk = FpVar::new_witness(cs.clone(), || Ok(self.nsk))?;
        let ak = hv(&cs, T_AK, &[ask])?;
        let nk = hv(&cs, T_NK, &[nsk])?;
        let auth = hv(&cs, T_OWN, &[ak, nk.clone()])?;
        // the spender's own key is recomputed: PK_own = [ivk_own] B (251 canonical bits)
        let mut multiples = Vec::with_capacity(ESK_BITS);
        let mut m = base();
        for _ in 0..ESK_BITS { multiples.push(m); m.double_in_place(); }
        let ivk_bits: Vec<Boolean<Fr>> = self.ivk_own.iter().map(|b| Boolean::new_witness(cs.clone(), || Ok(*b))).collect::<Result<_, _>>()?;
        let mut pk_own = EdwardsVar::zero();
        pk_own.precomputed_base_scalar_mul_le(ivk_bits.iter().zip(multiples.iter()))?;
        // E2-1: PK_own != O (x != 0), so ivk_own = 0 is rejected
        let pk_own_x = (base() * JFr::from_bigint(bits_to_bigint(&self.ivk_own)).unwrap()).into_affine().x;
        nonzero(&cs, &pk_own.x, pk_own_x)?;
        let apk = hv(&cs, T_ADDR, &[auth, pk_own.x.clone(), pk_own.y.clone()])?;
        let asset = FpVar::new_witness(cs.clone(), || Ok(self.asset))?;
        let mut v_in = Vec::new();
        for i in 0..2 {
            let v = range64(&cs, self.v_in[i])?;                                                   // C2
            let rho = FpVar::new_witness(cs.clone(), || Ok(self.rho_in[i]))?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(self.rcm_in[i]))?;
            let cm = hv(&cs, T_CM, &[apk.clone(), v.clone(), asset.clone(), rho, rcm])?;          // C3
            let mut cur = cm.clone();                                                               // C4
            for k in 0..DEPTH {
                let b = Boolean::new_witness(cs.clone(), || Ok(self.bits[i][k]))?;
                let s = FpVar::new_witness(cs.clone(), || Ok(self.sib[i][k]))?;
                let left = FpVar::conditionally_select(&b, &s, &cur)?;
                let right = &cur + &s - &left;
                cur = hv(&cs, T_MT, &[left, right])?;
            }
            let is_dummy = v.is_eq(&FpVar::Constant(Fr::zero()))?;
            cur.conditional_enforce_equal(anchor, &!is_dummy)?;
            hv(&cs, T_NF, &[nk.clone(), cm])?.enforce_equal(nf[i])?;                              // C5
            v_in.push(v);
        }
        // C13 (v0.1) distinct nullifiers
        let inv_nf = FpVar::new_witness(cs.clone(), || Ok((self.x[1] - self.x[2]).inverse().unwrap_or(Fr::zero())))?;
        (nf[0] - nf[1]).mul_equals(&inv_nf, &FpVar::Constant(Fr::one()))?;
        // E2: epk = [esk] B (fixed base, 251 canonical bits)
        let esk: Vec<Boolean<Fr>> = self.esk.iter().map(|b| Boolean::new_witness(cs.clone(), || Ok(*b))).collect::<Result<_, _>>()?;
        let mut epk = EdwardsVar::zero();
        epk.precomputed_base_scalar_mul_le(esk.iter().zip(multiples.iter()))?;
        epk.x.enforce_equal(epk_x)?;
        epk.y.enforce_equal(epk_y)?;
        nonzero(&cs, epk_x, self.x[10])?; // E2-2: epk != O
        let mut v_out_sum = FpVar::Constant(Fr::zero());
        for j in 0..3 {
            let v = range64(&cs, self.v_out[j])?;                                                  // C6
            let rho = hv(&cs, T_RHO, &[nf[0].clone(), nf[1].clone(), FpVar::Constant(Fr::from(j as u64))])?; // C7
            // E1: owner of output j binds the recipient's encryption key (on curve, prime order)
            // on-curve check and PROJECTION onto the prime-order subgroup (E2-4); then E2-1: PK_j != O
            let pk = EdwardsVar::new_witness(cs.clone(), || Ok(self.out_pk[j].into_group()))?;
            nonzero(&cs, &pk.x, self.out_pk[j].x)?;
            let oauth = FpVar::new_witness(cs.clone(), || Ok(self.out_auth[j]))?;
            let owner = hv(&cs, T_ADDR, &[oauth, pk.x.clone(), pk.y.clone()])?;
            let rcm = FpVar::new_witness(cs.clone(), || Ok(self.rcm_out[j]))?;
            hv(&cs, T_CM, &[owner, v.clone(), asset.clone(), rho, rcm.clone()])?.enforce_equal(cm_pub[j])?; // C8
            // E3, E4, E5
            let s = pk.scalar_mul_le(esk.iter())?;
            let k = hv(&cs, T_KDF, &[s.x.clone(), s.y.clone(), FpVar::Constant(Fr::from(j as u64))])?;
            let p0 = hv(&cs, T_ENC, &[k.clone(), FpVar::Constant(Fr::zero())])?;
            let p1 = hv(&cs, T_ENC, &[k, FpVar::Constant(Fr::one())])?;
            (&v + p0).enforce_equal(&x[12 + 2 * j])?;
            (&rcm + p1).enforce_equal(&x[13 + 2 * j])?;
            v_out_sum += v;
        }
        range64_of_public(&cs, &self.x[6])?.enforce_equal(v_pub_in)?;                          // C9
        range64_of_public(&cs, &self.x[7])?.enforce_equal(v_pub_out)?;
        (&v_in[0] + &v_in[1] + v_pub_in).enforce_equal(&(v_out_sum + v_pub_out))?;             // C10
        (&asset - asset_pub).mul_equals(&(v_pub_in + v_pub_out), &FpVar::Constant(Fr::zero()))?; // C11
        let _ = ext_hash.square()?;                                                              // C12
        let nv = &v_in[0] + v_pub_in;                                                            // C14 (v0.1)
        let inv_nv = FpVar::new_witness(cs.clone(), || Ok((Fr::from(self.v_in[0]) + self.x[6]).inverse().unwrap_or(Fr::zero())))?;
        nv.mul_equals(&inv_nv, &FpVar::Constant(Fr::one()))?;
        Ok(())
    }
}

pub fn num_constraints() -> usize {
    let cs = ConstraintSystem::<Fr>::new_ref();
    CircuitE2::blank().generate_constraints(cs.clone()).unwrap();
    cs.finalize();
    cs.num_constraints()
}
pub fn is_satisfied(c: CircuitE2) -> bool {
    let cs = ConstraintSystem::<Fr>::new_ref();
    c.generate_constraints(cs.clone()).unwrap();
    cs.is_satisfied().unwrap()
}
pub fn setup_insecure(seed: [u8; 32]) -> (ProvingKey<Bls12_381>, VerifyingKey<Bls12_381>) {
    use rand::SeedableRng;
    Groth16::<Bls12_381>::circuit_specific_setup(CircuitE2::blank(), &mut rand::rngs::StdRng::from_seed(seed)).unwrap()
}
pub fn prove(pk: &ProvingKey<Bls12_381>, x: &[Fr; N_PUBLIC], w: &WitnessE2) -> anyhow::Result<[u8; 192]> {
    let c = CircuitE2::new(x, w);
    anyhow::ensure!(is_satisfied(c.clone()), "unsatisfied: the witness does not match the public inputs");
    let p = Groth16::<Bls12_381>::prove(pk, c, &mut rand::thread_rng())?;
    let mut out = [0u8; 192];
    p.serialize_compressed(&mut out[..])?;
    Ok(out)
}
pub fn verify(vk: &VerifyingKey<Bls12_381>, x: &[Fr; N_PUBLIC], proof: &[u8; 192]) -> bool {
    let Ok(p) = ark_groth16::Proof::<Bls12_381>::deserialize_with_mode(&proof[..], Compress::Yes, Validate::Yes) else { return false };
    if p.a.is_zero() || p.b.is_zero() || p.c.is_zero() { return false; }
    Groth16::<Bls12_381>::verify(vk, x, &p).unwrap_or(false)
}
/// Compressed Jubjub encoding of epk for the record (32 bytes, arkworks TE compressed: y LE with the
/// sign of x in the top bit) and strict decoding (on curve, prime-order subgroup, not identity).
pub fn epk_to_bytes(p: &JAffine) -> [u8; 32] { let mut o = [0u8; 32]; p.serialize_compressed(&mut o[..]).unwrap(); o }
pub fn epk_from_bytes(b: &[u8; 32]) -> Option<JAffine> {
    let p = JAffine::deserialize_with_mode(&b[..], Compress::Yes, Validate::Yes).ok()?;
    (!p.is_zero()).then_some(p)
}

/// Builds the 18 public inputs of an E2 transfer from its parts.
pub fn public_inputs(base10: &[Fr; 10], epk: &JAffine, ct: &[[Fr; 2]; 3]) -> [Fr; N_PUBLIC] {
    let mut x = [Fr::zero(); N_PUBLIC];
    x[..10].copy_from_slice(base10);
    x[10] = epk.x; x[11] = epk.y;
    for j in 0..3 { x[12 + 2 * j] = ct[j][0]; x[13 + 2 * j] = ct[j][1]; }
    x
}

#[cfg(test)]
mod tests;
