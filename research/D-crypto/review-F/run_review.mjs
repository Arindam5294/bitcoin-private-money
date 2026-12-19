// D: riesecuzione di configurazioni di F (copia non modificata) e varianti con correzioni (copia patchata).
import { runConfig as runOrig } from './sim_orig/pool_sim.mjs';
import { runConfig as runPatch } from './sim_patched/pool_sim.mjs';
import fs from 'node:fs';
const H6 = 6 * 3600, M10 = 600;
const best = { relayerFrac: 1, batchBlocks: 6, minDelay: H6, pDestLink: 0.05, pFpDest: 0, exitUnit: 1e5 };
const configs = [
  ['R0_ref_relayer', { N: 1000, relayerFrac: 1, delayMean: M10 }],
  ['R6_combined', { ...best, N: 1000, delayMean: M10 }],
  ['R6_combined', { ...best, N: 1000, delayMean: H6 }],
];
const variants = [
  ['orig_unmodified', runOrig, {}],
  ['patched_defaults', runPatch, {}],
  ['fixFpPi', runPatch, { fixFpPi: true }],
  ['fixFpPi+priorSum', runPatch, { fixFpPi: true, priorSum: true }],
  ['pFpDest0.9_orig', runPatch, { pFpDest: 0.9 }],
  ['pFpDest0.9_fixFpPi', runPatch, { pFpDest: 0.9, fixFpPi: true }],
];
const out = [];
for (const [exp, over] of configs) for (const [vn, fn, vo] of variants) {
  if (vn.startsWith('pFpDest0.9') && exp !== 'R6_combined') continue;
  for (const seed of [1, 2, 3]) {
    const t0 = Date.now();
    const [r] = fn({ ...over, ...vo }, seed, ['all']);
    out.push({ exp, variant: vn, mu: over.delayMean, seed, top1: r.top1_acc, self: r.top1_acc_self, pay: r.top1_acc_payment, as: r.median_as, ideal: r.median_ideal_as, cal_pi: r.cal_pi ?? '', ms: Date.now() - t0 });
    console.error(JSON.stringify(out[out.length - 1]));
  }
}
const hdr = Object.keys(out[0]);
fs.writeFileSync('runs_review_D.csv', [hdr.join(','), ...out.map((r) => hdr.map((k) => r[k]).join(','))].join('\n') + '\n');
// medie
const g = {}; for (const r of out) { const k = `${r.exp}|mu=${r.mu}|${r.variant}`; (g[k] ||= []).push(r); }
const m = (a, c) => a.reduce((x, y) => x + Number(y[c]), 0) / a.length;
let md = '| config | variante | top-1 | round trip | pagamenti | AS eff. | AS ideale | cal_pi |\n|---|---|---:|---:|---:|---:|---:|---:|\n';
for (const [k, a] of Object.entries(g)) { const [e, mu, v] = k.split('|'); md += `| ${e} ${mu} | ${v} | ${(100 * m(a, 'top1')).toFixed(1)}% | ${(100 * m(a, 'self')).toFixed(1)}% | ${(100 * m(a, 'pay')).toFixed(1)}% | ${m(a, 'as').toFixed(0)} | ${m(a, 'ideal').toFixed(0)} | ${a[0].cal_pi} |\n`; }
fs.writeFileSync('summary_review_D.md', md); console.log(md);
