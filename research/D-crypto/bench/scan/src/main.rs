//! Receiver-side scanning cost per output: ECDH (secp256k1 via libsecp256k1, Jubjub via arkworks),
//! tagged-hash KDF, 2-byte view tag, and ChaCha20-Poly1305 trial decryption of an 89-byte note.
use ark_ec::{CurveGroup, PrimeGroup};
use ark_ed_on_bls12_381::{EdwardsProjective as Jubjub, Fr as JFr};
use ark_std::UniformRand;
use chacha20poly1305::{aead::{Aead, KeyInit}, ChaCha20Poly1305, Nonce};
use secp256k1::{ecdh::SharedSecret, PublicKey, Secp256k1, SecretKey};
use sha2::{Digest, Sha256};
use std::time::Instant;

fn main() {
    let n = 20_000usize;
    let secp = Secp256k1::new();
    let mut rng = rand::thread_rng();
    let mut sk = || { loop { let b: [u8; 32] = rand::Rng::gen(&mut rng); if let Ok(k) = SecretKey::from_byte_array(b) { return k; } } };
    let b_scan = sk();
    let epks: Vec<PublicKey> = (0..n).map(|_| PublicKey::from_secret_key(&secp, &sk())).collect();
    let mut rng = rand::thread_rng();
    // secp256k1 ECDH (libsecp256k1 ecdh module: x||y hashed with SHA256 by default)
    let t = Instant::now();
    let mut acc = 0u8;
    for e in &epks { let s = SharedSecret::new(e, &b_scan); acc ^= s.as_ref()[0]; }
    let secp_us = t.elapsed().as_secs_f64() * 1e6 / n as f64;
    // Jubjub variable-base scalar multiplication (arkworks, projective + normalize)
    let ivk = JFr::rand(&mut rng);
    let jepks: Vec<_> = (0..n).map(|_| (Jubjub::generator() * JFr::rand(&mut rng)).into_affine()).collect();
    let t = Instant::now();
    for e in &jepks { let s = (*e * ivk).into_affine(); acc ^= (s.x.0 .0[0] & 1) as u8; }
    let jub_us = t.elapsed().as_secs_f64() * 1e6 / n as f64;
    // KDF + view tag + AEAD trial decryption of 89-byte ciphertext (73-byte plaintext + 16 tag)
    let key = [7u8; 32];
    let cipher = ChaCha20Poly1305::new(&key.into());
    let ct = cipher.encrypt(Nonce::from_slice(&[0u8; 12]), &[1u8; 73][..]).unwrap();
    let t = Instant::now();
    for i in 0..n {
        let mut h = Sha256::new(); h.update(b"PBIT/v0/note-key"); h.update(&(i as u64).to_le_bytes()); h.update(&key);
        let k: [u8; 32] = h.finalize().into();
        acc ^= k[0];
    }
    let kdf_us = t.elapsed().as_secs_f64() * 1e6 / n as f64;
    let t = Instant::now();
    for _ in 0..n { let pt = cipher.decrypt(Nonce::from_slice(&[0u8; 12]), ct.as_ref()).unwrap(); acc ^= pt[0]; }
    let aead_us = t.elapsed().as_secs_f64() * 1e6 / n as f64;
    println!("{{\"samples\": {n}, \"secp256k1_ecdh_us\": {secp_us:.2}, \"jubjub_varbase_mul_us\": {jub_us:.2}, \"sha256_kdf_us\": {kdf_us:.3}, \"chacha20poly1305_decrypt_89B_us\": {aead_us:.3}, \"sink\": {acc}}}");
}
