// Trial-decryption cost per memo, classical and post-quantum KEM parts, using only Node built-ins.
import crypto from 'node:crypto';
const N = Number(process.argv[2] || 2000);
const out = { node: process.version, openssl: process.versions.openssl, n: N };
// P-256 ECDH (what a gloamr1 ticket needs per memo)
{
  const r = crypto.createECDH('prime256v1'); r.generateKeys();
  const eph = []; for (let i=0;i<N;i++){ const e=crypto.createECDH('prime256v1'); e.generateKeys(); eph.push(e.getPublicKey()); }
  const t0 = process.hrtime.bigint(); for (const p of eph) r.computeSecret(p); const t1 = process.hrtime.bigint();
  out.p256_ecdh_us_per_op = Number(t1-t0)/1e3/N;
}
// X25519 for comparison
{
  const { privateKey } = crypto.generateKeyPairSync('x25519');
  const pubs = []; for (let i=0;i<N;i++){ pubs.push(crypto.generateKeyPairSync('x25519').publicKey); }
  const t0 = process.hrtime.bigint(); for (const p of pubs) crypto.diffieHellman({privateKey, publicKey:p}); const t1 = process.hrtime.bigint();
  out.x25519_us_per_op = Number(t1-t0)/1e3/N;
}
// ML-KEM-768 decapsulation, if this Node exposes it
try {
  const { publicKey, privateKey } = crypto.generateKeyPairSync('ml-kem-768');
  const cts = []; for (let i=0;i<N;i++){ cts.push(crypto.encapsulate(publicKey).ciphertext); }
  const t0 = process.hrtime.bigint(); for (const c of cts) crypto.decapsulate(privateKey, c); const t1 = process.hrtime.bigint();
  out.mlkem768_decaps_us_per_op = Number(t1-t0)/1e3/N;
  out.mlkem768_ct_bytes = cts[0].length;
} catch (e) { out.mlkem768 = 'unavailable: ' + e.message; }
// AES-256-GCM open of a 200-byte payload (fails auth for non-recipients; cost is the same order)
{
  const key = crypto.randomBytes(32), iv = crypto.randomBytes(12), pt = crypto.randomBytes(200);
  const c = crypto.createCipheriv('aes-256-gcm', key, iv); const ct = Buffer.concat([c.update(pt), c.final()]); const tag = c.getAuthTag();
  const t0 = process.hrtime.bigint(); for (let i=0;i<N;i++){ const d=crypto.createDecipheriv('aes-256-gcm', key, iv); d.setAuthTag(tag); d.update(ct); d.final(); } const t1 = process.hrtime.bigint();
  out.aesgcm200_us_per_op = Number(t1-t0)/1e3/N;
}
console.log(JSON.stringify(out, null, 1));
