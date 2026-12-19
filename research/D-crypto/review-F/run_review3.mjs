import { runConfig } from './sim_patched/pool_sim.mjs';
const H6 = 6 * 3600, M10 = 600;
const best = { relayerFrac: 1, batchBlocks: 6, minDelay: H6, pDestLink: 0.05, pFpDest: 0, exitUnit: 1e5 };
for (const [cn, over] of [['R6 mu=10min', { ...best, N: 1000, delayMean: M10 }], ['R6 mu=6h', { ...best, N: 1000, delayMean: H6 }]]) for (const [vn, vo] of [['fixFpPi', { fixFpPi: true }], ['priorSum', { priorSum: true }]]) {
  const t = [], sf = []; for (let s = 1; s <= 20; s++) { const [r] = runConfig({ ...over, ...vo }, s, ['all']); t.push(r.top1_acc); sf.push(r.top1_acc_self); }
  const m = (a) => a.reduce((x, y) => x + y, 0) / a.length;
  console.log(`${cn} ${vn}: top1 ${(100 * m(t)).toFixed(1)}% roundtrip ${(100 * m(sf)).toFixed(1)}%`);
}
