// D: 20 seed per R0/R6, varianti dell'avversario (copia patchata; default = F).
import { runConfig } from './sim_patched/pool_sim.mjs';
import fs from 'node:fs';
const H6 = 6 * 3600, M10 = 600;
const best = { relayerFrac: 1, batchBlocks: 6, minDelay: H6, pDestLink: 0.05, pFpDest: 0, exitUnit: 1e5 };
const configs = [['R0 mu=10min', { N: 1000, relayerFrac: 1, delayMean: M10 }], ['R6 mu=10min', { ...best, N: 1000, delayMean: M10 }], ['R6 mu=6h', { ...best, N: 1000, delayMean: H6 }]];
const variants = [['F (originale)', {}], ['randTie', { randTie: true }], ['fixFpPi+priorSum', { fixFpPi: true, priorSum: true }], ['fixFpPi+priorSum+randTie', { fixFpPi: true, priorSum: true, randTie: true }]];
const seeds = Array.from({ length: 20 }, (_, i) => i + 1);
let md = '| config | variante | top-1 media | dev. std tra seed | IC95 media | round trip | pagamenti |\n|---|---|---:|---:|---:|---:|---:|\n';
const rows = [];
for (const [cn, over] of configs) for (const [vn, vo] of variants) {
  const t = [], sf = [], py = [];
  for (const s of seeds) { const [r] = runConfig({ ...over, ...vo }, s, ['all']); t.push(r.top1_acc); sf.push(r.top1_acc_self); py.push(r.top1_acc_payment); rows.push([cn, vn, s, r.top1_acc, r.top1_acc_self, r.top1_acc_payment].join(',')); }
  const m = (a) => a.reduce((x, y) => x + y, 0) / a.length; const sd = (a) => Math.sqrt(a.reduce((x, y) => x + (y - m(a)) ** 2, 0) / (a.length - 1));
  md += `| ${cn} | ${vn} | ${(100 * m(t)).toFixed(1)}% | ${(100 * sd(t)).toFixed(1)} | ±${(100 * 1.96 * sd(t) / Math.sqrt(t.length)).toFixed(1)} | ${(100 * m(sf)).toFixed(1)}% | ${(100 * m(py)).toFixed(1)}% |\n`;
}
fs.writeFileSync('runs_review_D_20seeds.csv', 'config,variant,seed,top1,self,pay\n' + rows.join('\n') + '\n');
fs.writeFileSync('summary_review_D_20seeds.md', md); console.log(md);
