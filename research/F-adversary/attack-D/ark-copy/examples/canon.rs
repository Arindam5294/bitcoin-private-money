// Does arkworks accept a non-canonical (>= r) 32-byte encoding of an Fr element?
use ark_bls12_381::Fr;
use ark_ff::{BigInteger, PrimeField};
use ark_serialize::CanonicalDeserialize;
fn main() {
    let x = Fr::from(12345u64);
    let mut le = x.into_bigint().to_bytes_le();
    // add r to the little-endian integer: x + r < 2^256 since r < 2^255
    let r = Fr::MODULUS.to_bytes_le();
    let mut carry = 0u16;
    for i in 0..32 { let s = le[i] as u16 + r[i] as u16 + carry; le[i] = s as u8; carry = s >> 8; }
    let mod_order = Fr::from_le_bytes_mod_order(&le);
    let deser = Fr::deserialize_compressed(&le[..]);
    let deser_unchecked = Fr::deserialize_compressed_unchecked(&le[..]);
    println!("{{\"from_le_bytes_mod_order_equals_x\": {}, \"deserialize_compressed\": \"{}\", \"deserialize_compressed_unchecked\": \"{}\"}}",
        mod_order == x,
        match deser { Ok(v) => format!("Ok(eq_x={})", v == x), Err(e) => format!("Err({e:?})") },
        match deser_unchecked { Ok(v) => format!("Ok(eq_x={})", v == x), Err(e) => format!("Err({e:?})") });
}
