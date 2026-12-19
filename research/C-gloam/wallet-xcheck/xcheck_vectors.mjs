// Independent check of vectors/wallet/*.json with Node/OpenSSL (no Rust code involved).
import crypto from 'node:crypto';
import fs from 'node:fs';
const dir = process.argv[2];
const enc = JSON.parse(fs.readFileSync(`${dir}/encryption.json`));
const addr = JSON.parse(fs.readFileSync(`${dir}/address.json`));
let ok = 0, fail = 0;
const check = (cond, what) => { if (cond) ok++; else { fail++; console.log('FAIL', what); } };
const R = 0x73eda753299d7d483339d80809a1d80553bda402fffe5bfeffffffff00000001n;
const leToBig = (b) => BigInt('0x' + Buffer.from(b).reverse().toString('hex') || '0');

for (const [ci, c] of enc.cases.entries()) {
  const e = crypto.createECDH('secp256k1'); e.setPrivateKey(Buffer.from(c.esk, 'hex'));
  check(e.getPublicKey('hex', 'compressed') === c.epk, `case ${ci} epk`);
  for (const o of c.outputs) {
    const sx = e.computeSecret(Buffer.from(o.pk_enc, 'hex'));                 // x-coordinate of esk*PK
    const r = crypto.createECDH('secp256k1'); r.setPrivateKey(Buffer.from(o.ivk_enc, 'hex'));
    const rx = r.computeSecret(Buffer.from(c.epk, 'hex'));                   // x-coordinate of ivk*epk
    check(sx.toString('hex') === o.shared_x && rx.equals(sx), `case ${ci} out ${o.j} shared`);
    const k = crypto.createHmac('sha512', 'PBIT/v0/note').update(Buffer.concat([sx, Buffer.from(c.epk, 'hex'), Buffer.from([o.j])])).digest().subarray(0, 32);
    check(k.toString('hex') === o.key, `case ${ci} out ${o.j} key`);
    const v = Buffer.alloc(8); v.writeBigUInt64LE(BigInt(o.v));
    const pt = Buffer.concat([Buffer.from([0]), v, Buffer.from(o.rseed, 'hex'), Buffer.from(o.asset_le, 'hex')]);
    check(pt.toString('hex') === o.plaintext && pt.length === 73, `case ${ci} out ${o.j} plaintext`);
    const ciph = crypto.createCipheriv('chacha20-poly1305', k, Buffer.alloc(12), { authTagLength: 16 });
    ciph.setAAD(Buffer.from('PBIT/v0'));
    const ct = Buffer.concat([ciph.update(pt), ciph.final(), ciph.getAuthTag()]);
    check(ct.toString('hex') === o.ciphertext && ct.length === 89, `case ${ci} out ${o.j} ciphertext`);
    // tamper: one flipped bit must fail authentication
    const bad = Buffer.from(o.ciphertext, 'hex'); bad[40] ^= 1;
    const d = crypto.createDecipheriv('chacha20-poly1305', k, Buffer.alloc(12), { authTagLength: 16 });
    d.setAAD(Buffer.from('PBIT/v0')); d.setAuthTag(bad.subarray(73)); d.update(bad.subarray(0, 73));
    let threw = false; try { d.final(); } catch { threw = true; }
    check(threw, `case ${ci} out ${o.j} tamper rejected`);
  }
}

// bech32m decoder written from BIP-173/350 (no library)
const CS = 'qpzry9x8gf2tvdw0s3jn54khce6mua7l';
function polymod(v) { const G = [0x3b6a57b2, 0x26508e6d, 0x1ea119fa, 0x3d4233dd, 0x2a1462b3]; let c = 1;
  for (const x of v) { const b = c >>> 25; c = ((c & 0x1ffffff) << 5) ^ x; for (let i = 0; i < 5; i++) if ((b >>> i) & 1) c ^= G[i]; } return c >>> 0; }
function decode(s) {
  if (s !== s.toLowerCase() && s !== s.toUpperCase()) throw 'mixed case';
  s = s.toLowerCase(); const p = s.lastIndexOf('1'); const hrp = s.slice(0, p);
  const data = [...s.slice(p + 1)].map(ch => { const i = CS.indexOf(ch); if (i < 0) throw 'char'; return i; });
  const hv = [...hrp].map(c => c.charCodeAt(0) >> 5).concat([0], [...hrp].map(c => c.charCodeAt(0) & 31));
  if (polymod(hv.concat(data)) !== 0x2bc830a3) throw 'checksum';
  const fe = data.slice(0, -6); let acc = 0, bits = 0; const out = [];
  for (const x of fe) { acc = (acc << 5) | x; bits += 5; if (bits >= 8) { bits -= 8; out.push((acc >> bits) & 255); } }
  if (bits > 4 || (acc & ((1 << bits) - 1))) throw 'padding';
  if (hrp !== 'pbrt') throw 'hrp';
  if (out.length !== 66) throw 'length';
  if (out[0] !== 0) throw 'version';
  if (leToBig(out.slice(1, 33)) >= R) throw 'non-canonical a_pk';
  try { crypto.ECDH.convertKey(Buffer.from(out.slice(33, 66)), 'secp256k1', undefined, 'hex', 'compressed'); } catch { throw 'pk_enc'; }
  return { a_pk_le: Buffer.from(out.slice(1, 33)).toString('hex'), pk_enc: Buffer.from(out.slice(33, 66)).toString('hex') };
}
for (const v of addr.valid) { const d = decode(v.address); check(d.a_pk_le === v.a_pk_le && d.pk_enc === v.pk_enc && v.address.length === 117, `valid ${v.address.slice(0, 16)}`); }
for (const v of addr.invalid) { let why = null; try { decode(v.address); } catch (e) { why = String(e); } check(why !== null, `invalid "${v.reason}"`); console.log(`  invalid "${v.reason}" rejected by JS decoder: ${why}`); }
console.log(JSON.stringify({ node: process.version, openssl: process.versions.openssl, passed: ok, failed: fail }));
process.exit(fail ? 1 : 0);
