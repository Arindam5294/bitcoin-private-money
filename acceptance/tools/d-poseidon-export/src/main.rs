// F acceptance tool (read-only use of D's pbit-core): params JSON + H_tag test vectors.
use ark_ff::{BigInteger, PrimeField};
use pbit_core::poseidon::{export_params_json, hash, Tag};
use pbit_core::Fr;
fn dec(x: &Fr) -> String { x.into_bigint().to_string() }
fn main() {
    let mode = std::env::args().nth(1).unwrap_or_default();
    if mode == "params" { println!("{}", export_params_json()); return; }
    let tags = [(Tag::Ak, "AK"), (Tag::Nk, "NK"), (Tag::Own, "OWN"), (Tag::Cm, "CM"), (Tag::Nf, "NF"), (Tag::Rho, "RHO"), (Tag::Mt, "MT"), (Tag::Asset, "ASSET")];
    let mut out = vec![];
    for (t, name) in tags {
        let n = t.arity();
        let xs: Vec<Fr> = (0..n).map(|i| Fr::from(1000u64 + i as u64)).collect();
        let big: Vec<Fr> = (0..n).map(|i| -Fr::from(1u64 + i as u64)).collect();
        out.push(format!("{{\"tag\":\"{}\",\"inputs\":[{}],\"out\":\"{}\"}}", name, xs.iter().map(|x| format!("\"{}\"", dec(x))).collect::<Vec<_>>().join(","), dec(&hash(t, &xs))));
        out.push(format!("{{\"tag\":\"{}\",\"inputs\":[{}],\"out\":\"{}\"}}", name, big.iter().map(|x| format!("\"{}\"", dec(x))).collect::<Vec<_>>().join(","), dec(&hash(t, &big))));
    }
    println!("[{}]", out.join(","));
    let _ = Fr::MODULUS.to_bytes_le();
}
