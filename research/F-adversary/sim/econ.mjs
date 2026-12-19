// econ.mjs — F, prima ondata: modello di costo parametrico e microbenchmark di scansione.
// Uso: node econ.mjs  -> results/econ_fees.csv, results/econ_spam.csv, results/scan_bench.csv
// Tutte le dimensioni sono ARITMETICA DEI PESI (BIP 141/341) su un modello di record parametrico,
// non misure su transazioni reali: la misura spetta ad A/E in regtest (seconda ondata).
// Il microbenchmark misura solo primitive Node/OpenSSL (non libsecp256k1, non un verificatore ZK).

import crypto from 'node:crypto';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, 'results');
fs.mkdirSync(OUT, { recursive: true });

// ------------------------------------------------------------ pesi (WU)
// overhead tx segwit: version 4 + locktime 4 + varint nIn 1 + varint nOut 1 = 10 B *4 = 40 WU, + marker/flag 2 WU
const TX_OVERHEAD_WU = 42;
const P2TR_OUT_WU = 43 * 4;           // 8 value + 1 len + 34 script
const P2TR_KEYPATH_IN_WU = 41 * 4 + 66; // outpoint 36 + scriptSig len 1 + nSequence 4; witness: count 1 + len 1 + sig 64
// reveal con envelope ord: input script-path; witness = count(1) + sig(1+64) + script(varint + script) + control block(1+33)
function envelopeScriptBytes(dataLen) {
  // <32B xonly> OP_CHECKSIG (34) OP_FALSE OP_IF (2) push "ord" (4) push tag1 + push ct "application/octet-stream" (1+1+1+24)
  // OP_0 (1) + chunk da 520 B (OP_PUSHDATA2: 3 B di intestazione per chunk) + OP_ENDIF (1)
  const chunks = Math.ceil(dataLen / 520);
  return 34 + 2 + 4 + 27 + 1 + chunks * 3 + dataLen + 1;
}
const varintLen = (n) => (n < 0xfd ? 1 : n <= 0xffff ? 3 : 5);
function revealWeight(dataLen, nOut = 1) {
  const s = envelopeScriptBytes(dataLen);
  const witness = 1 + 65 + varintLen(s) + s + 34;
  return TX_OVERHEAD_WU + 41 * 4 + witness + nOut * P2TR_OUT_WU;
}
const commitWeight = (nIn = 1, nOut = 2) => TX_OVERHEAD_WU + nIn * P2TR_KEYPATH_IN_WU + nOut * P2TR_OUT_WU;
// OP_RETURN in un'unica tx: output 8 + varint + (OP_RETURN 1 + pushdata hdr) + dati, tutto non-witness (x4)
function opReturnWeight(dataLen) {
  const spk = 1 + (dataLen <= 75 ? 1 : dataLen <= 255 ? 2 : dataLen <= 520 ? 3 : 3) + dataLen; // >520: più push
  const out = 8 + varintLen(spk) + spk;
  return TX_OVERHEAD_WU + P2TR_KEYPATH_IN_WU + P2TR_OUT_WU + out * 4;
}
const vsize = (wu) => Math.ceil(wu / 4);

// ------------------------------------------------------------ modello di record (byte) [INF]
// header 8 + radice 32 + nullifier 32/input + commitment 32/output + epk 32/output + ciphertext C/output + prova + firma 64
function recordBytes({ nIn = 2, nOut = 2, C = 100, proof = 192 }) {
  return 8 + 32 + 32 * nIn + 32 * nOut + 32 * nOut + C * nOut + proof + 64;
}
const RECORDS = [
  { name: 'groth16_2x2', proof: 192 },   // Groth16 su BLS12-381 compresso: 48+96+48 B [INF]; BN254 sconsigliata (threat-model §4-bis)
  { name: 'plonkish_2x2', proof: 1200 }, // ordine di grandezza per famiglie PLONK/Halo2 KZG [INF, da misurare da D]
  { name: 'halo2ipa_2x2', proof: 5000 }, // ordine di grandezza IPA senza setup [INF, da misurare da D]
];
const FEERATES = [0.1, 1, 5, 10, 25, 50, 100];
const PRICE = { usd: 43886, eur: 41075, src: 'https://mempool.space/api/v1/prices', utc: '2026-12-16T13:23:47Z' };

const feeRows = [];
for (const r of RECORDS) {
  const bytes = recordBytes(r);
  // A) autopubblicazione: commit (1 in, 2 out) + reveal (1 out da 330 sat postage)
  const selfW = commitWeight(1, 2) + revealWeight(bytes, 1);
  // B) relayer con batch di k record in un'unica inscription (overhead commit+reveal ripartito)
  // C) OP_RETURN singolo (policy v32.1: MAX_OP_RETURN_RELAY = 100000 B)
  const opW = opReturnWeight(bytes);
  const scen = [
    { arch: 'self_commit_reveal', k: 1, wu: selfW, extraSat: 330 },
    { arch: 'self_op_return', k: 1, wu: opW, extraSat: 0 },
  ];
  for (const k of [10, 100]) scen.push({ arch: 'relayer_batch', k, wu: commitWeight(1, 2) + revealWeight(bytes * k, 1), extraSat: 330 });
  for (const s of scen) {
    const vPer = vsize(s.wu) / s.k;
    for (const fr of FEERATES) {
      const satPer = vPer * fr + s.extraSat / s.k;
      feeRows.push({ record: r.name, record_bytes: bytes, arch: s.arch, batch_k: s.k, total_wu: s.wu, vbytes_per_record: vPer.toFixed(1), feerate_sat_vb: fr, sat_per_record: satPer.toFixed(1), usd_per_record: (satPer * PRICE.usd / 1e8).toFixed(4) });
    }
  }
}
const toCsv = (rows) => [Object.keys(rows[0]).join(','), ...rows.map((r) => Object.values(r).join(','))].join('\n') + '\n';
fs.writeFileSync(path.join(OUT, 'econ_fees.csv'), toCsv(feeRows));

// ------------------------------------------------------------ microbenchmark di scansione [REPL]
function bench(name, n, fn) {
  const runs = [];
  for (let rep = 0; rep < 5; rep++) {
    const t0 = process.hrtime.bigint();
    for (let i = 0; i < n; i++) fn(i);
    runs.push(Number(process.hrtime.bigint() - t0) / 1e3 / n);
  }
  runs.sort((a, b) => a - b);
  return { op: name, iterations_per_run: n, runs: 5, us_per_op_median: runs[2].toFixed(2), us_per_op_min: runs[0].toFixed(2), us_per_op_max: runs[4].toFixed(2) };
}
const benchRows = [];
// X25519: chiave di visione fissa, epk diverso per ogni record (parse JWK incluso)
const viewKey = crypto.generateKeyPairSync('x25519');
const epks = Array.from({ length: 256 }, () => crypto.generateKeyPairSync('x25519').publicKey.export({ format: 'jwk' }).x);
benchRows.push(bench('x25519_ecdh_incl_parse', 3000, (i) => {
  const pub = crypto.createPublicKey({ key: { kty: 'OKP', crv: 'X25519', x: epks[i & 255] }, format: 'jwk' });
  crypto.diffieHellman({ privateKey: viewKey.privateKey, publicKey: pub });
}));
// secp256k1 ECDH (OpenSSL), epk compresso 33 B
const ecdh = crypto.createECDH('secp256k1'); ecdh.generateKeys();
const pubs = Array.from({ length: 256 }, () => { const e = crypto.createECDH('secp256k1'); e.generateKeys(); return e.getPublicKey(null, 'compressed'); });
benchRows.push(bench('secp256k1_ecdh_openssl', 3000, (i) => { ecdh.computeSecret(pubs[i & 255]); }));
// KDF + ChaCha20-Poly1305 su 100 B con tag errato (caso tipico: nota non nostra)
const ct = crypto.randomBytes(100), tag = crypto.randomBytes(16), nonce = Buffer.alloc(12);
benchRows.push(bench('sha256_kdf_plus_chacha20poly1305_reject_100B', 20000, (i) => {
  const key = crypto.createHash('sha256').update(ct.subarray(0, 32)).update(String(i)).digest();
  const d = crypto.createDecipheriv('chacha20-poly1305', key, nonce, { authTagLength: 16 });
  d.setAuthTag(tag); d.update(ct);
  try { d.final(); } catch { /* atteso: tag non valido */ }
}));
fs.writeFileSync(path.join(OUT, 'scan_bench.csv'), toCsv(benchRows));

// ------------------------------------------------------------ spam: costo per l'attaccante vs lavoro per ogni client
const trialUs = Number(benchRows[0].us_per_op_median) + Number(benchRows[2].us_per_op_median); // X25519 + AEAD
const spamRows = [];
const MAXW = 4_000_000;
for (const r of RECORDS) {
  const bytes = recordBytes(r);
  // attaccante: k record invalidi per reveal fino al limite standard di 400 000 WU per tx
  let k = 1; while (commitWeight(1, 2) + revealWeight(bytes * (k + 1), 1) <= 400_000) k++;
  const wuPer = (commitWeight(1, 2) + revealWeight(bytes * k, 1)) / k;
  const recPerBlock = Math.floor(MAXW / wuPer);
  for (const verifyMs of [1, 5, 50]) {
    for (const fr of [0.1, 1, 10]) {
      const satPerRecord = (wuPer / 4) * fr;
      const cpuPerRecordS = verifyMs / 1000 + 2 * trialUs / 1e6; // 2 output da provare a decifrare
      spamRows.push({
        record: r.name, record_bytes: bytes, records_per_tx: k, wu_per_record: wuPer.toFixed(1), feerate_sat_vb: fr, verify_ms_assumed: verifyMs,
        sat_per_invalid_record: satPerRecord.toFixed(2),
        client_cpu_s_per_invalid_record: cpuPerRecordS.toFixed(5),
        client_cpu_s_per_btc_spent: (cpuPerRecordS * 1e8 / satPerRecord).toFixed(0),
        records_per_full_block: recPerBlock,
        btc_per_full_block: (recPerBlock * satPerRecord / 1e8).toFixed(4),
        client_cpu_s_per_full_block: (recPerBlock * cpuPerRecordS).toFixed(1),
        btc_per_day_all_blocks: (144 * recPerBlock * satPerRecord / 1e8).toFixed(3),
        client_cpu_h_per_day_all_blocks: (144 * recPerBlock * cpuPerRecordS / 3600).toFixed(2),
      });
    }
  }
}
fs.writeFileSync(path.join(OUT, 'econ_spam.csv'), toCsv(spamRows));
console.log(JSON.stringify({ price: PRICE, bench: benchRows, sample_fee: feeRows.filter((x) => x.feerate_sat_vb === 10 && x.record === 'groth16_2x2'), recordBytes: RECORDS.map((r) => [r.name, recordBytes(r)]) }, null, 1));
