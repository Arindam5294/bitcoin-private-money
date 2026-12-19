// F acceptance tool: f-deploy <seed-hex-32-bytes> <out-dir>  -> out-dir/vk.bin, out-dir/pk.bin; prints vk_id hex.
// INSECURE by construction (spec §0): single-party setup with a seed known to whoever runs it. Regtest only.
fn main() {
    let a: Vec<String> = std::env::args().collect();
    assert!(a.len() == 3, "usage: f-deploy <seed hex 32 bytes> <out-dir>");
    let seed: [u8; 32] = hex::decode(&a[1]).expect("hex seed").try_into().expect("32 bytes");
    let out = std::path::Path::new(&a[2]);
    std::fs::create_dir_all(out).unwrap();
    let keys = pbit_circuit::setup_insecure_single_party(seed);
    std::fs::write(out.join("vk.bin"), pbit_circuit::vk_to_bytes(&keys.vk)).unwrap();
    pbit_circuit::pk_save(&keys.pk, &out.join("pk.bin")).unwrap();
    // spec 0.7 §8.5.10: pk_sha256 = SHA256 of the canonical COMPRESSED PK, while pk.bin is stored uncompressed
    std::fs::write(out.join("pk_sha256.txt"), hex::encode(pbit_circuit::pk_sha256(&keys.pk))).unwrap();
    println!("{}", hex::encode(pbit_circuit::vk_id(&keys.vk)));
}
