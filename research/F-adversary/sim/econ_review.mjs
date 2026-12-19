// econ_review.mjs — F, revisione incrociata: costi e spam ricalcolati con le MISURE di A (regtest, v32.1)
// e con il tempo di verifica Halo2-KZG misurato da B ed E (2,2 ms, prova Tacit, M4).
// Fonti: research/A-core/REPORT.md §5.4 (434 vB singolo, 280 vB reveal, 158,3 vB/pag. a K=32, max 668 record/reveal),
// §6 (73,8 vB/record da 256 B a K=32), §5.4 Halo2-KZG (909 / 633,0 vB, max 160 record/reveal);
// research/B-ordinals/REPORT.md §5.1 (verifica 2,2 ms); F scan_bench.csv (X25519 18,55 µs, AEAD 4,19 µs).
// Uso: node econ_review.mjs -> results/econ_review.csv (stampa anche su stdout)
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const OUT = path.join(path.dirname(fileURLToPath(import.meta.url)), 'results');
const PRICE_USD = 43886; // mempool.space 2026-12-16T13:23:47Z
const TRIAL_US = 18.55 + 4.19; // F, una prova di decifrazione per output
const MAXW = 4_000_000, MAX_TX_WU = 400_000, COMMIT_VB = 154;
// payload per record [A]: prova + F (F = 400 B, ipotesi di A)
const C = [
  { name: 'Groth16 BLS12-381 (A §5.4)', payload: 592, single_vb: 434, batch32_vb: 158.3, max_per_reveal: 668, verify_ms: [1, 2, 5], verify_src: 'non misurato: scenari' },
  { name: 'Halo2-KZG 2080 B (Tacit, A §5.4)', payload: 2480, single_vb: 909, batch32_vb: 633.0, max_per_reveal: 160, verify_ms: [2.2], verify_src: 'B/E REPL 2,2 ms (BN254)' },
  { name: 'hash-based 152 KB (Gloam, A §5.4)', payload: 152400, single_vb: 38606, batch32_vb: 38464, max_per_reveal: 2, verify_ms: [10, 50], verify_src: 'non misurato: scenari' },
];
const rows = [];
for (const c of C) {
  // record invalidi impacchettati nel reveal standard più grande: vB per record ≈ (commit + reveal da ~400 kWU)/k
  const vbPerSpam = (COMMIT_VB + MAX_TX_WU / 4) / c.max_per_reveal;
  const perBlock = Math.floor(MAXW / (vbPerSpam * 4));
  for (const v of c.verify_ms) for (const fr of [0.1, 1, 10]) {
    const cpu = v / 1000 + 2 * TRIAL_US / 1e6;
    rows.push({
      candidato: c.name, payload_B: c.payload, vB_singolo: c.single_vb, vB_batch32: c.batch32_vb,
      sat_singolo_1_10_100: [1, 10, 100].map((x) => Math.round(c.single_vb * x)).join('/'),
      usd_singolo_1_10_100: [1, 10, 100].map((x) => (c.single_vb * x * PRICE_USD / 1e8).toFixed(2)).join('/'),
      sat_batch32_1_10_100: [1, 10, 100].map((x) => Math.round(c.batch32_vb * x)).join('/'),
      verify_ms: v, verify_src: c.verify_src, feerate: fr,
      spam_vB_per_record: vbPerSpam.toFixed(1), spam_records_per_block: perBlock,
      client_cpu_s_per_block: (perBlock * cpu).toFixed(1),
      client_cpu_s_per_btc: Math.round(cpu * 1e8 / (vbPerSpam * fr)),
      fc_dos_1: (perBlock * cpu <= 15 && cpu * 1e8 / (vbPerSpam * 1) <= 1000) ? 'supera' : 'fallisce',
      btc_per_day_all_blocks: (144 * perBlock * vbPerSpam * fr / 1e8).toFixed(3),
    });
  }
}
const csv = [Object.keys(rows[0]).join(';'), ...rows.map((r) => Object.values(r).join(';'))].join('\n') + '\n';
fs.writeFileSync(path.join(OUT, 'econ_review.csv'), csv);
console.log(csv);
// throughput: pagamenti Groth16 in batch K=32 (158,3 vB) a quota di peso del blocco
for (const share of [0.001, 0.01, 0.05]) { const perBlock = Math.floor(share * 1e6 / 158.3); console.log(`quota ${share * 100}% -> ${perBlock} pag./blocco, ${perBlock * 144}/giorno (intervallo medio 600 s)`); }
