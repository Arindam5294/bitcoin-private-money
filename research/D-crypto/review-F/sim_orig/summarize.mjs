// summarize.mjs — aggrega results/runs.csv (media sui seed) in results/summary.md e results/*.svg
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
const HERE = path.dirname(fileURLToPath(import.meta.url));
const R = path.join(HERE, 'results');
const lines = fs.readFileSync(path.join(R, 'runs.csv'), 'utf8').trim().split('\n');
const hdr = lines[0].split(',');
const rows = lines.slice(1).map((l) => Object.fromEntries(l.split(',').map((v, i) => [hdr[i], v])));
const mean = (rs, c) => { const v = rs.map((r) => r[c]).filter((x) => x !== '').map(Number); return v.length ? v.reduce((a, b) => a + b, 0) / v.length : NaN; };
const sd = (rs, c) => { const v = rs.map((r) => r[c]).filter((x) => x !== '').map(Number); if (v.length < 2) return NaN; const m = v.reduce((a, b) => a + b, 0) / v.length; return Math.sqrt(v.reduce((a, b) => a + (b - m) ** 2, 0) / (v.length - 1)); };
const group = (filt, keys) => { const g = new Map(); for (const r of rows) if (filt(r)) { const k = keys.map((x) => r[x]).join('|'); if (!g.has(k)) g.set(k, []); g.get(k).push(r); } return g; };
const fmt = (x, d = 2) => (Number.isFinite(x) ? x.toFixed(d) : '–');
const pct = (x) => (Number.isFinite(x) ? (100 * x).toFixed(1) + '%' : '–');
const muName = { 600: '10 min', 21600: '6 h', 259200: '72 h' };

let md = '# Risultati del simulatore (dati sintetici)\n\nGenerato da `summarize.mjs` a partire da `runs.csv`. Media sui seed (1, 2, 3 per N ≤ 1000; solo seed 1 per N = 10 000). `±` = deviazione standard tra seed.\n\n';
md += 'Legenda: **top-1** = frazione di prelievi per cui l\'avversario indica come finanziatore più probabile quello vero; **auto** = prelievi di note proprie (round trip: deposito o resto ritirati dallo stesso utente); **pag.** = prelievi di note ricevute da un altro utente; **P@0,5 / R@0,5** = precisione e richiamo delle affermazioni con posteriore ≥ 0,5; **AS eff.** = mediana di exp(entropia del posteriore); **AS ideale** = mediana del numero di candidati (pool senza fughe). Baseline BTC trasparente: precisione = richiamo = 1, AS = 1 per costruzione (il cluster del pagatore è l\'input della tx).\n\n';

md += '## Tabella 1 — griglia principale (tutte le euristiche)\n\n| N | relayer | ritardo | prelievi | top-1 | top-1 auto | top-1 pag. | P@0,5 | R@0,5 | P@0,9 | R@0,9 | AS eff. | AS ideale |\n|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|\n';
const g1 = group((r) => r.experiment === 'main' && r.heuristics === 'all', ['N', 'relayer_frac', 'delay_mean_s']);
const keys1 = [...g1.keys()].sort((a, b) => { const x = a.split('|').map(Number), y = b.split('|').map(Number); return x[0] - y[0] || x[1] - y[1] || x[2] - y[2]; });
for (const k of keys1) {
  const rs = g1.get(k); const [N, rho, mu] = k.split('|');
  md += `| ${N} | ${Math.round(rho * 100)}% | ${muName[mu]} | ${Math.round(mean(rs, 'n_withdrawals'))} | ${pct(mean(rs, 'top1_acc'))}${rs.length > 1 ? ' ±' + (100 * sd(rs, 'top1_acc')).toFixed(1) : ''} | ${pct(mean(rs, 'top1_acc_self'))} | ${pct(mean(rs, 'top1_acc_payment'))} | ${fmt(mean(rs, 'precision50'))} | ${fmt(mean(rs, 'recall50'))} | ${fmt(mean(rs, 'precision90'))} | ${fmt(mean(rs, 'recall90'))} | ${fmt(mean(rs, 'median_as'), 1)} | ${fmt(mean(rs, 'median_ideal_as'), 0)} |\n`;
}

md += '\n## Tabella 2 — ablazione delle euristiche (N = 1000)\n\n| relayer | ritardo | euristica | top-1 | top-1 auto | top-1 pag. | AS eff. |\n|---:|---|---|---:|---:|---:|---:|\n';
const g2 = group((r) => r.experiment === 'main' && r.N === '1000' && (r.relayer_frac === '0' || r.relayer_frac === '1'), ['relayer_frac', 'delay_mean_s', 'heuristics']);
const order = { timing: 0, amount: 1, feepayer: 2, all: 3 };
const keys2 = [...g2.keys()].sort((a, b) => { const x = a.split('|'), y = b.split('|'); return x[0] - y[0] || x[1] - y[1] || order[x[2]] - order[y[2]]; });
const hName = { timing: 'H1 tempi', amount: 'H2 importi', feepayer: 'H3 fee payer + metadati', all: 'tutte' };
for (const k of keys2) { const rs = g2.get(k); const [rho, mu, h] = k.split('|'); md += `| ${Math.round(rho * 100)}% | ${muName[mu]} | ${hName[h]} | ${pct(mean(rs, 'top1_acc'))} | ${pct(mean(rs, 'top1_acc_self'))} | ${pct(mean(rs, 'top1_acc_payment'))} | ${fmt(mean(rs, 'median_as'), 1)} |\n`; }

md += '\n## Tabella 3 — politiche (N = 1000, relayer 100%)\n\n| esperimento | ritardo | variante | top-1 | top-1 auto | top-1 pag. | AS eff. |\n|---|---|---|---:|---:|---:|---:|\n';
const ref = group((r) => r.experiment === 'main' && r.N === '1000' && r.relayer_frac === '1' && r.heuristics === 'all' && r.delay_mean_s !== '259200', ['delay_mean_s']);
for (const [k, rs] of ref) md += `| riferimento (importi liberi, batch 1, collegamenti attivi) | ${muName[k]} | — | ${pct(mean(rs, 'top1_acc'))} | ${pct(mean(rs, 'top1_acc_self'))} | ${pct(mean(rs, 'top1_acc_payment'))} | ${fmt(mean(rs, 'median_as'), 1)} |\n`;
const g3 = group((r) => r.experiment.startsWith('policy') && r.heuristics === 'all', ['experiment', 'delay_mean_s', 'batch_blocks']);
const pName = { policy_denom: 'tagli fissi 1e5/1e6/1e7', policy_batch: 'batch del relayer', policy_nolink: 'nessun collegamento indirizzo/fingerprint' };
for (const [k, rs] of g3) { const [e, mu, b] = k.split('|'); md += `| ${pName[e]} | ${muName[mu]} | ${e === 'policy_batch' ? 'ogni ' + b + ' blocchi' : '—'} | ${pct(mean(rs, 'top1_acc'))} | ${pct(mean(rs, 'top1_acc_self'))} | ${pct(mean(rs, 'top1_acc_payment'))} | ${fmt(mean(rs, 'median_as'), 1)} |\n`; }
fs.writeFileSync(path.join(R, 'summary.md'), md);

// ---------------------------------------------------------------- SVG: AS effettivo e top-1 vs N, ritardo 6 h
function chart(file, title, col, ylog, ylabel) {
  const W = 640, H = 380, L = 70, Rm = 150, T = 40, B = 50;
  const Ns = [10, 100, 1000, 10000];
  const rhos = ['0', '0.5', '0.9', '1'];
  const colors = ['#b2182b', '#ef8a62', '#67a9cf', '#2166ac'];
  const series = rhos.map((rho) => Ns.map((N) => { const rs = rows.filter((r) => r.experiment === 'main' && r.heuristics === 'all' && r.N === String(N) && r.relayer_frac === rho && r.delay_mean_s === '21600'); return mean(rs, col); }));
  const ideal = Ns.map((N) => mean(rows.filter((r) => r.experiment === 'main' && r.heuristics === 'all' && r.N === String(N) && r.delay_mean_s === '21600'), 'median_ideal_as'));
  const x = (i) => L + (i / (Ns.length - 1)) * (W - L - Rm);
  const ymin = ylog ? 1 : 0, ymax = ylog ? 10000 : 1;
  const y = (v) => { const t = ylog ? (Math.log10(Math.max(v, 1)) - Math.log10(ymin)) / (Math.log10(ymax) - Math.log10(ymin)) : (v - ymin) / (ymax - ymin); return T + (1 - t) * (H - T - B); };
  let s = `<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" font-family="sans-serif" font-size="12">\n<rect width="100%" height="100%" fill="white"/>\n<text x="${L}" y="22" font-size="14">${title}</text>\n`;
  const ticks = ylog ? [1, 10, 100, 1000, 10000] : [0, 0.25, 0.5, 0.75, 1];
  for (const t of ticks) s += `<line x1="${L}" x2="${W - Rm}" y1="${y(t)}" y2="${y(t)}" stroke="#ddd"/><text x="${L - 8}" y="${y(t) + 4}" text-anchor="end">${ylog ? t : (t * 100) + '%'}</text>\n`;
  Ns.forEach((N, i) => { s += `<text x="${x(i)}" y="${H - B + 18}" text-anchor="middle">${N}</text>\n`; });
  s += `<text x="${(L + W - Rm) / 2}" y="${H - 12}" text-anchor="middle">numero di utenti N (scala log)</text>\n<text x="16" y="${(T + H - B) / 2}" transform="rotate(-90 16 ${(T + H - B) / 2})" text-anchor="middle">${ylabel}</text>\n`;
  const poly = (vals, color, dash) => `<polyline fill="none" stroke="${color}" stroke-width="2" ${dash ? 'stroke-dasharray="5,4"' : ''} points="${vals.map((v, i) => `${x(i)},${y(v)}`).join(' ')}"/>` + vals.map((v, i) => `<circle cx="${x(i)}" cy="${y(v)}" r="3" fill="${color}"/>`).join('') + '\n';
  if (ylog) { s += poly(ideal, '#555', true); s += `<text x="${W - Rm + 8}" y="${y(ideal[3]) + 4}" fill="#555">pool ideale</text>\n`; s += poly([1, 1, 1, 1], '#000', true); s += `<text x="${W - Rm + 8}" y="${y(1) - 4}">BTC trasparente</text>\n`; }
  else { s += poly([1, 1, 1, 1], '#000', true); s += `<text x="${W - Rm + 8}" y="${y(1) + 14}">BTC trasparente</text>\n`; }
  series.forEach((vals, j) => { s += poly(vals, colors[j], false); s += `<text x="${W - Rm + 8}" y="${T + 40 + 16 * j}" fill="${colors[j]}">relayer ${Math.round(rhos[j] * 100)}%</text>\n`; });
  s += `<text x="${L}" y="${T - 6}" fill="#555" font-size="11">ritardo medio fra azioni 6 h; tutte le euristiche; dati sintetici</text>\n</svg>\n`;
  fs.writeFileSync(path.join(R, file), s);
}
chart('as_vs_n_6h.svg', 'Anonymity set effettivo (mediana) vs N', 'median_as', true, 'AS effettivo');
chart('top1_vs_n_6h.svg', 'Collegamento corretto (top-1) vs N', 'top1_acc', false, 'top-1');
console.log('ok: summary.md, as_vs_n_6h.svg, top1_vs_n_6h.svg');
