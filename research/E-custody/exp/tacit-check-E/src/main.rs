//! tacit-shield-check <rawtx.hex> <params-k13.bin> <vk.bin> <expected vk_hash>
//! Extracts the TACIT envelope from vin[0] (script-path witness), parses a T_BTC_SHIELD (0x6C) payload per
//! SPEC §3.10, derives the 12 public inputs the way the indexer does (root = 0, no nullifiers), verifies the
//! cross-curve boundary and the Halo2-KZG proof, then repeats with a flipped proof byte and a flipped body
//! byte (both must fail).
use btc_pool_zk_core::{asset_field, big_from_fr, body_hash, boundary};
use serde_json::json;

fn rd_varint(b: &[u8], p: &mut usize) -> u64 {
    let x = b[*p];
    *p += 1;
    match x {
        0xfd => { let v = u16::from_le_bytes([b[*p], b[*p + 1]]) as u64; *p += 2; v }
        0xfe => { let v = u32::from_le_bytes(b[*p..*p + 4].try_into().unwrap()) as u64; *p += 4; v }
        0xff => { let v = u64::from_le_bytes(b[*p..*p + 8].try_into().unwrap()); *p += 8; v }
        _ => x as u64,
    }
}

/// Returns the witness stacks of every input of a segwit transaction.
fn witnesses(tx: &[u8]) -> Vec<Vec<Vec<u8>>> {
    let mut p = 4;
    assert!(tx[p] == 0 && tx[p + 1] == 1, "not a segwit tx");
    p += 2;
    let nin = rd_varint(tx, &mut p);
    for _ in 0..nin {
        p += 36;
        let l = rd_varint(tx, &mut p) as usize;
        p += l + 4;
    }
    let nout = rd_varint(tx, &mut p);
    for _ in 0..nout {
        p += 8;
        let l = rd_varint(tx, &mut p) as usize;
        p += l;
    }
    let mut all = vec![];
    for _ in 0..nin {
        let n = rd_varint(tx, &mut p);
        let mut st = vec![];
        for _ in 0..n {
            let l = rd_varint(tx, &mut p) as usize;
            st.push(tx[p..p + l].to_vec());
            p += l;
        }
        all.push(st);
    }
    all
}

/// Payload of `... OP_FALSE OP_IF "TACIT" <0x01> <pushes...> OP_ENDIF`.
fn tacit_payload(script: &[u8]) -> Option<Vec<u8>> {
    let tag = b"TACIT";
    let k = script.windows(5).position(|w| w == tag)? + 5;
    let mut p = k;
    let mut pushes: Vec<Vec<u8>> = vec![];
    while p < script.len() {
        let op = script[p];
        if op == 0x68 { break; }
        let (n, h) = match op {
            1..=75 => (op as usize, 1),
            0x4c => (script[p + 1] as usize, 2),
            0x4d => (u16::from_le_bytes([script[p + 1], script[p + 2]]) as usize, 3),
            _ => return None,
        };
        p += h;
        pushes.push(script[p..p + n].to_vec());
        p += n;
    }
    if pushes.first()? != &vec![1u8] { return None; }
    Some(pushes[1..].concat())
}

fn dec(x: &bn::Fr) -> String { big_from_fr(x).to_string() }

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let tx = hex::decode(std::fs::read_to_string(&a[1]).unwrap().trim()).unwrap();
    let params = btc_pool_halo2::srs::read_params(&std::fs::read(&a[2]).unwrap()).unwrap();
    let vk = btc_pool_halo2::vk_from_bytes(&std::fs::read(&a[3]).unwrap()).unwrap();
    let digest = btc_pool_halo2::vk_digest(&vk);
    println!("vk_digest_matches_pin: {}", digest == a[4]);
    let w = witnesses(&tx);
    let st = &w[0];
    let script = &st[st.len() - 2];
    let pl = tacit_payload(script).expect("no TACIT envelope in vin[0]");
    println!("payload_len: {} opcode: 0x{:02x}", pl.len(), pl[0]);
    assert_eq!(pl[0], 0x6c, "not T_BTC_SHIELD");
    let mut p = 1;
    let asset: [u8; 32] = pl[p..p + 32].try_into().unwrap(); p += 32;
    let n_in = pl[p]; p += 1;
    let n_out = pl[p] as usize; p += 1;
    let mut leaves = vec![];
    for _ in 0..n_out { leaves.push(pl[p..p + 32].to_vec()); p += 89; }
    let bd = &pl[p..p + boundary::BOUNDARY_LEN]; p += boundary::BOUNDARY_LEN;
    let body = pl[..p].to_vec();
    p += 64; // kernel_sig
    let plen = u16::from_le_bytes([pl[p], pl[p + 1]]) as usize; p += 2;
    let proof = pl[p..p + plen].to_vec(); p += plen;
    println!("asset: {} n_in: {} n_out: {} proof_len: {} trailing: {}", hex::encode(asset), n_in, n_out, plen, pl.len() - p);
    let dep = boundary::verify_bytes(bd);
    println!("boundary_verifies: {}", dep.is_some());
    let dep = dep.expect("boundary invalid");
    let id = btc_pool_zk_core::identity();
    let leaf_dec: Vec<String> = (0..3).map(|i| if i < leaves.len() { num_bigint::BigUint::from_bytes_be(&leaves[i]).to_string() } else { "0".into() }).collect();
    let publics = |body: &[u8]| -> Vec<String> {
        let mut v = vec!["0".to_string(), dec(&body_hash(body)), dec(&asset_field(&asset)), "0".into(), "0".into()];
        v.extend(leaf_dec.clone());
        v.extend([dec(&id.0), dec(&id.1), dec(&dep.0), dec(&dep.1)]);
        v
    };
    let ok = |proof: &[u8], pubs: Vec<String>| btc_pool_halo2::verify_json(&params, &vk, &json!({"proof": hex::encode(proof), "publics": pubs})).unwrap();
    println!("publics: {:?}", publics(&body));
    let t = std::time::Instant::now();
    println!("proof_valid: {} ({:.1} ms)", ok(&proof, publics(&body)), t.elapsed().as_secs_f64() * 1e3);
    let mut bad = proof.clone(); bad[100] ^= 1;
    println!("flipped_proof_byte_valid: {}", ok(&bad, publics(&body)));
    let mut b2 = body.clone(); let last = b2.len() - 1; b2[last] ^= 1;
    println!("flipped_body_byte_valid: {}", ok(&proof, publics(&b2)));
}
