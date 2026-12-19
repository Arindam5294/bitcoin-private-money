// review_runs.mjs — F, revisione incrociata (fase 6): leve di progetto emerse dai report di A-E.
// Uso: node review_runs.mjs  -> results/runs_review.csv, results/summary_review.md
// Stesso modello e stesso avversario calibrato di pool_sim.mjs (v2: asset, ritardo minimo, uscite a tagli).
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { runConfig } from './pool_sim.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const OUT = path.join(HERE, 'results');
const H6 = 6 * 3600, M10 = 600;
const jobs = [];
const add = (exp, over, seeds, heurs = ['all']) => { for (const seed of seeds) jobs.push({ exp, over, seed, heurs }); };
const S3 = [1, 2, 3];

// R0 riferimento "relayer finanzia commit e uscita" (A §3.4d, C errata): l'utente non usa UTXO propri dopo il deposito
for (const N of [100, 1000]) for (const mu of [M10, H6]) add('R0_ref_relayer', { N, relayerFrac: 1, delayMean: mu }, S3, ['all', 'noamount']);
add('R0_ref_relayer', { N: 10000, relayerFrac: 1, delayMean: M10 }, [1]);
// R1 regime osservato su Tacit (B U8, E review-B): relayer opzionale, riuso shield<->exit, importi nascosti ai bordi, volume basso
for (const N of [30, 100, 1000]) for (const mu of [M10, H6]) add('R1_tacit_like', { N, relayerFrac: 0.5, delayMean: mu, pDestLink: 0.6 }, S3, ['noamount', 'all']);
// R2 asset pubblico nei record, pool a 5 asset
for (const rap of [false, true]) for (const rho of [0, 0.5]) for (const mu of [M10, H6]) add('R2_asset_public', { N: 1000, nAssets: 5, recordAssetPublic: rap, relayerFrac: rho, delayMean: mu }, S3);
add('R2_asset_public', { N: 1000, nAssets: 1, relayerFrac: 0, delayMean: M10 }, S3);
add('R2_asset_public', { N: 1000, nAssets: 1, relayerFrac: 0, delayMean: H6 }, S3);
// R3 riuso dell'indirizzo shield<->exit / consolidamento
for (const pl of [0, 0.3, 0.6, 1.0]) for (const mu of [M10, H6]) add('R3_dest_link', { N: 1000, relayerFrac: 1, delayMean: mu, pDestLink: pl }, S3);
// R4 ritardo minimo imposto dal wallet, utenti impazienti (mu = 10 min)
for (const md of [0, 3600, H6, 86400]) add('R4_min_delay', { N: 1000, relayerFrac: 1, delayMean: M10, minDelay: md }, S3);
// R5 uscite a tagli (multipli di 1e5 sat) e importi nascosti ai bordi
for (const mu of [M10, H6]) { add('R5_exit_unit', { N: 1000, relayerFrac: 1, delayMean: mu, exitUnit: 1e5 }, S3, ['all']); }
// R6 progetto combinato: relayer 100%, batch 6 blocchi, ritardo minimo 6 h, indirizzo d'uscita mai collegato (0,05), tipo d'indirizzo uniforme, uscite a tagli
const best = { relayerFrac: 1, batchBlocks: 6, minDelay: H6, pDestLink: 0.05, pFpDest: 0, exitUnit: 1e5 };
for (const N of [100, 1000]) for (const mu of [M10, H6]) add('R6_combined', { ...best, N, delayMean: mu }, S3);
add('R6_combined', { ...best, N: 10000, delayMean: M10 }, [1]);
add('R6_combined', { ...best, N: 30, delayMean: M10 }, S3);

fs.mkdirSync(OUT, { recursive: true });
const csv = path.join(OUT, 'runs_review.csv');
let header = null; const lines = []; const T0 = Date.now();
for (const j of jobs) {
  const rows = runConfig(j.over, j.seed, j.heurs);
  for (const r of rows) {
    const row = { experiment: j.exp, ...r };
    if (!header) { header = Object.keys(row); lines.push(header.join(',')); }
    lines.push(header.map((k) => row[k]).join(','));
  }
  fs.writeFileSync(csv, lines.join('\n') + '\n');
  console.error(`[${((Date.now() - T0) / 1000).toFixed(0)}s] ${j.exp} ${JSON.stringify(j.over)} s=${j.seed} ${rows.map((r) => `${r.heuristics}:top1=${r.top1_acc} self=${r.top1_acc_self} pay=${r.top1_acc_payment} AS=${r.median_as}/${r.median_ideal_as}`).join(' | ')}`);
}

// ---------------------------------------------------------------- tabella riassuntiva
const hdr = header; const rows = lines.slice(1).map((l) => Object.fromEntries(l.split(',').map((v, i) => [hdr[i], v])));
const keyCols = ['experiment', 'N', 'relayer_frac', 'delay_mean_s', 'heuristics', 'n_assets', 'record_asset_public', 'p_dest_link', 'p_fp_dest', 'min_delay_s', 'exit_unit', 'batch_blocks'];
const g = new Map();
for (const r of rows) { const k = keyCols.map((c) => r[c]).join('|'); if (!g.has(k)) g.set(k, []); g.get(k).push(r); }
const mean = (rs, c) => { const v = rs.map((r) => Number(r[c])).filter(Number.isFinite); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN; };
const pct = (x) => (Number.isFinite(x) ? (100 * x).toFixed(1) + '%' : '–');
let md = '# Revisione incrociata: risultati del simulatore v2 (dati sintetici)\n\nMedia sui seed (3 per N ≤ 1000, 1 per N = 10 000). Colonne come in `summary.md`. `noamount` = avversario senza H2 (equivale a importi nascosti ai bordi, come i commitment Pedersen di Tacit).\n\n| esperimento | N | relayer | ritardo μ | min | asset (K, pubblico nei record) | p link indirizzo | p fingerprint | uscita a tagli | batch | euristiche | top-1 | auto | pag. | P@0,9 | R@0,9 | AS eff. | AS ideale |\n|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|\n';
for (const [k, rs] of g) {
  const [e, N, rho, mu, h, na, rap, pl, pf, mdl, eu, bb] = k.split('|');
  md += `| ${e} | ${N} | ${Math.round(rho * 100)}% | ${mu / 60} min | ${mdl / 3600} h | ${na}, ${rap === '1' ? 'sì' : 'no'} | ${pl} | ${pf} | ${eu === '0' ? 'no' : eu} | ${bb} | ${h} | ${pct(mean(rs, 'top1_acc'))} | ${pct(mean(rs, 'top1_acc_self'))} | ${pct(mean(rs, 'top1_acc_payment'))} | ${Number.isFinite(mean(rs, 'precision90')) ? mean(rs, 'precision90').toFixed(2) : '–'} | ${mean(rs, 'recall90').toFixed(2)} | ${mean(rs, 'median_as').toFixed(1)} | ${mean(rs, 'median_ideal_as').toFixed(0)} |\n`;
}
fs.writeFileSync(path.join(OUT, 'summary_review.md'), md);
console.error(`done ${jobs.length} jobs in ${((Date.now() - T0) / 1000).toFixed(0)} s`);
