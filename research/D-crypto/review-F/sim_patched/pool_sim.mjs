// pool_sim.mjs — F (valutazione indipendente), prima ondata.
// Esperimento di correlazione su DATI SINTETICI: pool schermato i cui trasferimenti interni
// sono nascosti, mentre ingressi (deposit/shield), uscite (withdraw/unshield) e le transazioni
// Bitcoin che pubblicano i record sono visibili. Nessun dato reale, nessuna rete.
//
// Uso:  node pool_sim.mjs [--quick]       (scrive results/runs.csv)
// Dipendenze: solo Node >= 18 (testato con v24.15.0). Nessun pacchetto esterno.
//
// Modello in breve (dettagli in ../REPORT.md, sezione "Simulatore"):
//  - N utenti, ognuno con un cluster di indirizzi BTC (l'osservatore conosce i cluster: ipotesi forte),
//    un fingerprint del wallet (6 tipi, popolarità Zipf) e un'impostazione "usa relayer" (prob. rho).
//  - Ogni utente fa 1+Poisson(0.5) depositi in [0, 0.6*H]; importi log-normali (mediana 1e6 sat).
//  - Ogni nota, dopo un ritardo Exp(mu), viene pagata a un altro utente, ritirata o tenuta.
//  - Record interni: se l'utente non usa il relayer, la tx Bitcoin che pubblica il record è pagata
//    da un UTXO del suo cluster (visibile); con relayer non c'è identità visibile.
//  - Prelievo: importo visibile; se auto-finanziato, la fee proviene dal cluster del prelevatore
//    (visibile); se via relayer, l'indirizzo di destinazione è collegato al cluster con prob. pDestLink
//    (riuso/consolidamento). Il tipo di indirizzo di destinazione rivela il wallet con prob. pFpDest.
//  - Avversario: Bayes ingenuo calibrato su una popolazione di addestramento con seed diverso
//    (conosce i parametri di comportamento, non i segreti individuali). Euristiche:
//      H1 timing (istogramma log del ritardo evento->prelievo), H2 importo (esatto / somma di due
//      prelievi / infattibile), H3 fee payer e metadati (cluster del pagatore della fee, collegamento
//      dell'indirizzo, fingerprint del wallet).
//  - Obiettivo dell'avversario per ogni prelievo W: identificare il "finanziatore immediato" della
//    nota ritirata (chi l'ha creata: il pagatore dell'ultimo trasferimento interno, oppure lo stesso
//    prelevatore se si tratta di deposito/resto proprio = round trip).
//  - Baseline pubblica: gli stessi pagamenti in BTC trasparente rivelano il cluster del pagatore
//    (precisione = richiamo = 1, anonymity set = 1). Baseline "pool ideale": posteriore uniforme
//    sui candidati.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const HERE = path.dirname(fileURLToPath(import.meta.url));

// ---------------------------------------------------------------- PRNG (mulberry32)
function makeRng(seed) {
  let a = seed >>> 0;
  const next = () => {
    a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296; // [0,1)
  };
  const rng = {
    u: () => next(),
    uo: () => 1 - next(), // (0,1]
    int: (n) => Math.floor(next() * n),
    exp: (mean) => -mean * Math.log(1 - next()),
    normal: () => Math.sqrt(-2 * Math.log(1 - next())) * Math.cos(2 * Math.PI * next()),
    poisson: (lam) => { const L = Math.exp(-lam); let k = 0, p = 1; do { k++; p *= next(); } while (p > L); return k - 1; },
    weighted: (w) => { let s = 0; for (const x of w) s += x; let r = next() * s; for (let i = 0; i < w.length; i++) { r -= w[i]; if (r <= 0) return i; } return w.length - 1; },
  };
  return rng;
}

// ---------------------------------------------------------------- parametri
export const DEFAULTS = {
  N: 1000,
  horizonDays: 30,
  depositWindowFrac: 0.6,
  depositsExtraLambda: 0.5,
  amountMedianSat: 1e6,
  amountSigma: 1.2,
  pRound: 0.5,                 // probabilità che un importo scelto dall'utente sia "tondo"
  amountPolicy: 'free',        // 'free' | 'denom' (tagli fissi 1e5, 1e6, 1e7)
  denoms: [1e5, 1e6, 1e7],
  delayMean: 6 * 3600,         // secondi, media del ritardo esponenziale fra azioni
  relayerFrac: 0.5,            // frazione di utenti che pubblicano via relayer (record e prelievi)
  batchBlocks: 1,              // il relayer pubblica ogni batchBlocks blocchi
  pDestLink: 0.3,              // prob. che l'indirizzo di prelievo venga collegato al cluster
  fpWeights: [0.40, 0.25, 0.15, 0.10, 0.06, 0.04],
  pFpDest: 0.9,                // prob. che il tipo di indirizzo di destinazione riveli il wallet
  relayFeeRecord: 2000,        // sat interni pagati al relayer per un record
  relayFeeWMin: 3000, relayFeeWMax: 15000, // sat interni trattenuti al prelievo via relayer
  denomRelayFeeFrac: 0.005,
  Fmax: 20000,                 // tolleranza di importo nota all'avversario
  dust: 10000,
  actOwn: { pay: 0.55, withdraw: 0.25 },      // nota propria (deposito o resto)
  actReceived: { pay: 0.25, withdraw: 0.55 }, // nota ricevuta
  nBins: 48,
  randPairSamples: 300000,
  // v2 (revisione incrociata): leve di progetto emerse dai report di A-E
  nAssets: 1,                  // numero di asset nel pool (1 = mono-asset, come Tacit oggi)
  assetWeights: [0.6, 0.2, 0.1, 0.06, 0.04],
  recordAssetPublic: false,    // asset in chiaro nei record XFER (Tacit: campo asset pubblico)
  minDelay: 0,                 // ritardo minimo imposto dal wallet prima di ogni azione (s)
  exitUnit: 0,                 // >0: le uscite sono multipli di exitUnit sat, il resto resta nel pool
  // D review switches (default = comportamento originale di F)
  fixFpPi: false,              // stima pi come peso di mistura: (P(match) - sum p^2) / (1 - sum p^2)
  randTie: false,              // pareggi top-1 rotti a caso (reservoir) invece che a favore del primo evento
  priorSum: false,             // punteggio utente = somma dei LR (prior proporzionale all'attivita') invece della media
};

// ---------------------------------------------------------------- generatore
function generate(P, seed) {
  const rng = makeRng(seed);
  const H = P.horizonDays * 86400;
  const bt = []; let tt = 0;
  while (tt < H + 40 * 86400) { tt += rng.exp(600); bt.push(tt); }
  const blockTimes = Float64Array.from(bt);
  const confIdx = (t) => { let lo = 0, hi = blockTimes.length - 1; while (lo < hi) { const m = (lo + hi) >> 1; if (blockTimes[m] >= t) hi = m; else lo = m + 1; } return lo; };
  const confTime = (t, relayed) => {
    let i = confIdx(t);
    if (relayed && P.batchBlocks > 1) i = Math.ceil((i + 1) / P.batchBlocks) * P.batchBlocks - 1;
    return blockTimes[Math.min(i, blockTimes.length - 1)];
  };

  const N = P.N;
  const fp = new Int32Array(N), relayer = new Uint8Array(N);
  const uasset = new Int32Array(N);
  const aw = P.assetWeights.slice(0, Math.max(1, P.nAssets));
  for (let u = 0; u < N; u++) { fp[u] = rng.weighted(P.fpWeights); relayer[u] = rng.u() < P.relayerFrac ? 1 : 0; uasset[u] = P.nAssets > 1 ? rng.weighted(aw) : 0; }

  const roundSig = (x, k) => { const e = Math.floor(Math.log10(x)) - (k - 1); const m = Math.pow(10, e); return Math.max(m, Math.round(x / m) * m); };
  const drawAmount = () => {
    let a = P.amountMedianSat * Math.exp(P.amountSigma * rng.normal());
    a = Math.max(a, 50000);
    if (P.amountPolicy === 'denom') {
      let best = P.denoms[0], bd = Infinity;
      for (const d of P.denoms) { const dd = Math.abs(Math.log(a / d)); if (dd < bd) { bd = dd; best = d; } }
      return best;
    }
    if (rng.u() < P.pRound) a = roundSig(a, rng.u() < 0.5 ? 1 : 2);
    return Math.round(a);
  };

  // eventi visibili con identità: tipo 0 = deposito, 1 = record auto-pubblicato
  const ev = []; // {type,user,t,amount}
  const wd = []; // prelievi
  // note
  const notes = []; // {owner,value,funder,kind,depEv,depUser,srcRecEv}
  // heap minimo su (t, noteId)
  const heapT = [], heapN = [];
  const hpush = (t, n) => { heapT.push(t); heapN.push(n); let i = heapT.length - 1; while (i > 0) { const p = (i - 1) >> 1; if (heapT[p] <= heapT[i]) break; [heapT[p], heapT[i]] = [heapT[i], heapT[p]]; [heapN[p], heapN[i]] = [heapN[i], heapN[p]]; i = p; } };
  const hpop = () => { const t = heapT[0], n = heapN[0]; const lt = heapT.pop(), ln = heapN.pop(); if (heapT.length) { heapT[0] = lt; heapN[0] = ln; let i = 0; for (;;) { const l = 2 * i + 1, r = l + 1; let m = i; if (l < heapT.length && heapT[l] < heapT[m]) m = l; if (r < heapT.length && heapT[r] < heapT[m]) m = r; if (m === i) break; [heapT[m], heapT[i]] = [heapT[i], heapT[m]]; [heapN[m], heapN[i]] = [heapN[i], heapN[m]]; i = m; } } return [t, n]; };
  const schedule = (nid, t0) => { const t = t0 + P.minDelay + rng.exp(P.delayMean); if (t < H) hpush(t, nid); };
  const newNote = (o) => { notes.push(o); return notes.length - 1; };

  let recordsTotal = 0, recordsSelf = 0;
  for (let u = 0; u < N; u++) {
    const k = 1 + rng.poisson(P.depositsExtraLambda);
    for (let j = 0; j < k; j++) {
      const t = rng.u() * H * P.depositWindowFrac;
      const tc = confTime(t, false);
      const a = drawAmount();
      ev.push({ type: 0, user: u, t: tc, amount: a, asset: uasset[u] });
      const nid = newNote({ owner: u, value: a, funder: u, kind: 0, depEv: ev.length - 1, depUser: u, srcRecEv: -1, asset: uasset[u] });
      schedule(nid, tc);
    }
  }
  while (heapT.length) {
    const [t, nid] = hpop();
    const n = notes[nid];
    const o = n.owner;
    const probs = n.kind === 0 ? P.actOwn : P.actReceived;
    const r = rng.u();
    if (r < probs.pay && N > 1) {
      let rcpt = rng.int(N - 1); if (rcpt >= o) rcpt++;
      let v, change;
      const rel = relayer[o] === 1;
      if (P.amountPolicy === 'denom') { v = n.value; change = 0; }
      else {
        v = n.value * (0.1 + 0.8 * rng.u());
        if (rng.u() < P.pRound) v = roundSig(v, rng.u() < 0.5 ? 1 : 2);
        v = Math.round(v);
        change = n.value - v - (rel ? P.relayFeeRecord : 0);
        if (v < P.dust || v >= n.value) continue; // pagamento impossibile: la nota resta ferma
      }
      const tr = confTime(t, rel);
      recordsTotal++;
      let recEv = -1;
      if (!rel) { ev.push({ type: 1, user: o, t: tr, amount: -1, asset: P.recordAssetPublic ? n.asset : -1 }); recEv = ev.length - 1; recordsSelf++; }
      const pn = newNote({ owner: rcpt, value: v, funder: o, kind: 1, depEv: n.depEv, depUser: n.depUser, srcRecEv: recEv, asset: n.asset });
      schedule(pn, tr);
      if (change >= P.dust) {
        const cn = newNote({ owner: o, value: change, funder: o, kind: 0, depEv: n.depEv, depUser: n.depUser, srcRecEv: recEv, asset: n.asset });
        schedule(cn, tr);
      }
    } else if (r < probs.pay + probs.withdraw) {
      const rel = relayer[o] === 1;
      const tw = confTime(t, rel);
      let amount;
      if (P.amountPolicy === 'denom') amount = rel ? Math.round(n.value * (1 - P.denomRelayFeeFrac)) : n.value;
      else amount = rel ? n.value - Math.round(P.relayFeeWMin + rng.u() * (P.relayFeeWMax - P.relayFeeWMin)) : n.value;
      if (P.exitUnit > 0) {
        // uscita a tagli: solo multipli di exitUnit; fee del relayer e resto restano nella nota (tenuta)
        const fee = rel ? Math.round(P.relayFeeWMin + rng.u() * (P.relayFeeWMax - P.relayFeeWMin)) : 0;
        amount = Math.floor((n.value - fee) / P.exitUnit) * P.exitUnit;
      }
      if (amount <= 0) continue;
      const cW = !rel ? o : (rng.u() < P.pDestLink ? o : -1);
      const fpDest = rng.u() < P.pFpDest ? fp[o] : rng.weighted(P.fpWeights);
      // evento sorgente visibile per la calibrazione: record auto-pubblicato del finanziatore, altrimenti
      // deposito del finanziatore alla radice della linea (se il finanziatore è il depositante)
      let src = -1;
      if (n.srcRecEv >= 0) src = n.srcRecEv; else if (n.funder === n.depUser) src = n.depEv;
      wd.push({ t: tw, amount, cW, fpDest, funder: n.funder, withdrawer: o, self: n.funder === o, rel, srcEv: src, depUser: n.depUser, asset: n.asset });
    }
    // altrimenti: tenuta
  }

  // ordina eventi per tempo mantenendo la mappa degli indici (per srcEv)
  const order = ev.map((e, i) => i).sort((i, j) => ev[i].t - ev[j].t || i - j);
  const remap = new Int32Array(ev.length); order.forEach((old, nw) => { remap[old] = nw; });
  const evs = order.map((i) => ev[i]);
  for (const w of wd) if (w.srcEv >= 0) w.srcEv = remap[w.srcEv];
  wd.sort((a, b) => a.t - b.t);
  return { P, H, N, fp, relayer, ev: evs, wd, recordsTotal, recordsSelf };
}

// ---------------------------------------------------------------- caratteristiche osservabili
function makeBinner(P, H) {
  const lo = Math.log(60), hi = Math.log(H + 40 * 86400), nb = P.nBins;
  const w = (hi - lo) / (nb - 1);
  return (dt) => { if (dt < 60) return 0; const b = 1 + Math.floor((Math.log(dt) - lo) / w); return b >= nb ? nb - 1 : b; };
}

// matrice di bit: split[d][w] = esiste un altro prelievo W2 con a_W + a_W2 in [a_D - tol, a_D]
function splitBitset(tol, ev, wd) {
  const depIdx = []; for (let i = 0; i < ev.length; i++) if (ev[i].type === 0) depIdx.push(i);
  const M = wd.length, words = (M + 31) >>> 5;
  const perm = wd.map((w, i) => i).sort((i, j) => wd[i].amount - wd[j].amount);
  const A = Float64Array.from(perm.map((i) => wd[i].amount));
  const bits = new Uint32Array(depIdx.length * words);
  const rowOf = new Int32Array(ev.length).fill(-1);
  const upper = (x) => { let lo = 0, hi = M; while (lo < hi) { const m = (lo + hi) >> 1; if (A[m] <= x) lo = m + 1; else hi = m; } return lo; };
  const lower = (x) => { let lo = 0, hi = M; while (lo < hi) { const m = (lo + hi) >> 1; if (A[m] < x) lo = m + 1; else hi = m; } return lo; };
  depIdx.forEach((ei, row) => {
    rowOf[ei] = row;
    const aD = ev[ei].amount;
    if (M === 0) return;
    let hiP = upper(aD - A[0]), loP = lower(aD - A[0] - tol);
    for (let k = 0; k < M; k++) {
      const aW = A[k];
      if (aW > aD) break;
      const hiV = aD - aW, loV = aD - aW - tol;
      while (hiP > 0 && A[hiP - 1] > hiV) hiP--;
      while (loP > 0 && A[loP - 1] >= loV) loP--;
      let cnt = hiP - loP;
      if (aW >= loV && aW <= hiV) cnt--; // escludi W stesso
      if (cnt > 0) { const wi = perm[k]; bits[row * words + (wi >>> 5)] |= (1 << (wi & 31)); }
    }
  });
  return { bits, words, rowOf };
}
// classi di importo per la coppia (deposito D, prelievo W):
//  EXACT0: a_W == a_D (nota di deposito ritirata intera con fee pagata dal proprio UTXO)
//  EXACT : 0 < a_D - a_W <= Fmax (ritiro intero con fee trattenuta dal relayer)
//  SPLIT0: esiste W2 con a_W + a_W2 in [a_D - relayFeeRecord, a_D] (somma quasi esatta)
//  SPLIT : esiste W2 con a_W + a_W2 in [a_D - 2*Fmax, a_D]
//  INFEAS: a_W > a_D + Fmax (il deposito non può aver finanziato da solo il prelievo)
//  OTHER : resto
const AMT_EXACT0 = 0, AMT_EXACT = 1, AMT_SPLIT0 = 2, AMT_SPLIT = 3, AMT_INFEAS = 4, AMT_OTHER = 5, N_AMT = 6;
function makeSplit(P, ev, wd) { return { tight: splitBitset(P.relayFeeRecord, ev, wd), loose: splitBitset(2 * P.Fmax, ev, wd) }; }
function hasBit(B, ei, wi) { const row = B.rowOf[ei]; return row >= 0 && ((B.bits[row * B.words + (wi >>> 5)] >>> (wi & 31)) & 1) === 1; }
function amountClass(aD, aW, wi, ei, S, Fmax) {
  const diff = aD - aW;
  if (diff < -Fmax) return AMT_INFEAS;
  if (diff === 0) return AMT_EXACT0;
  if (diff > 0 && diff <= Fmax) return AMT_EXACT;
  if (diff < 0) return AMT_OTHER;
  if (hasBit(S.tight, ei, wi)) return AMT_SPLIT0;
  if (hasBit(S.loose, ei, wi)) return AMT_SPLIT;
  return AMT_OTHER;
}

// ---------------------------------------------------------------- calibrazione dell'avversario
function calibrate(data) {
  const { P, H, ev, wd } = data;
  const bin = makeBinner(P, H);
  const S = makeSplit(P, ev, wd);
  const nb = P.nBins;
  const hSrc = [new Float64Array(nb), new Float64Array(nb)], hRnd = [new Float64Array(nb), new Float64Array(nb)];
  const aSrc = new Float64Array(N_AMT), aRnd = new Float64Array(N_AMT);
  let nSrc = 0, nNoSrc = 0, nSelf = 0, nFpMatch = 0;
  const evT = Float64Array.from(ev.map((e) => e.t));
  const prefix = (t) => { let lo = 0, hi = evT.length; while (lo < hi) { const m = (lo + hi) >> 1; if (evT[m] <= t) lo = m + 1; else hi = m; } return lo; };
  wd.forEach((w, wi) => {
    if (w.self) nSelf++;
    if (w.fpDest === data.fp[w.withdrawer]) nFpMatch++;
    if (w.srcEv >= 0 && ev[w.srcEv].t <= w.t) {
      nSrc++;
      const e = ev[w.srcEv];
      hSrc[e.type][bin(w.t - e.t)]++;
      if (e.type === 0) aSrc[amountClass(e.amount, w.amount, wi, w.srcEv, S, P.Fmax)]++;
    } else nNoSrc++;
  });
  // coppie casuali (evento visibile precedente, prelievo)
  const rng = makeRng(0xC0FFEE);
  for (let s = 0; s < P.randPairSamples && wd.length; s++) {
    const wi = rng.int(wd.length), w = wd[wi];
    const p = prefix(w.t); if (p === 0) continue;
    const ei = rng.int(p), e = ev[ei];
    if (e.asset >= 0 && e.asset !== w.asset) continue; // l'avversario scarta gli eventi di asset diverso
    hRnd[e.type][bin(w.t - e.t)]++;
    if (e.type === 0) aRnd[amountClass(e.amount, w.amount, wi, ei, S, P.Fmax)]++;
  }
  const alpha = 0.5;
  const lrT = [0, 1].map((ty) => {
    const s = hSrc[ty], r = hRnd[ty];
    const ss = s.reduce((a, b) => a + b, 0) + alpha * nb, rs = r.reduce((a, b) => a + b, 0) + alpha * nb;
    return Float64Array.from(s.map((x, i) => ((x + alpha) / ss) / ((r[i] + alpha) / rs)));
  });
  const as = aSrc.reduce((a, b) => a + b, 0) + 0.5 * N_AMT, ar = aRnd.reduce((a, b) => a + b, 0) + 0.5 * N_AMT;
  const lrA = Float64Array.from(aSrc.map((x, i) => ((x + 0.5) / as) / ((aRnd[i] + 0.5) / ar)));
  const nW = Math.max(1, wd.length);
  return {
    lrT, lrA,
    piNone: (nNoSrc + 1) / (nW + 2),
    s: (nSelf + 1) / (nW + 2),
    pi: (() => { const pm = (nFpMatch + 1) / (nW + 2); if (!P.fixFpPi) return pm; const ws = P.fpWeights.reduce((a, b) => a + b, 0); const q2 = P.fpWeights.reduce((a, b) => a + (b / ws) * (b / ws), 0); return Math.max(0, Math.min(1, (pm - q2) / (1 - q2))); })(),
    stats: { nW: wd.length, nSrc, nNoSrc, aSrc: Array.from(aSrc), aRnd: Array.from(aRnd) },
  };
}

// ---------------------------------------------------------------- valutazione
function evaluate(data, cal, heur) {
  const { P, H, N, ev, wd, fp } = data;
  const useT = heur === 'all' || heur === 'timing' || heur === 'noamount';
  const useA = heur === 'all' || heur === 'amount';
  const useF = heur === 'all' || heur === 'feepayer' || heur === 'noamount';
  const bin = makeBinner(P, H);
  const S = useA ? makeSplit(P, ev, wd) : null;
  const fpPop = new Float64Array(P.fpWeights.length); { const s = P.fpWeights.reduce((a, b) => a + b, 0); P.fpWeights.forEach((x, i) => { fpPop[i] = x / s; }); }
  const sum = new Float64Array(N), cnt = new Int32Array(N), touched = new Int32Array(N); const mark = new Uint8Array(N);
  let p = 0;
  const tieRng = makeRng(0xD1E5);
  const res = { n: 0, top1: 0, top1Lineage: 0, claims50: 0, correct50: 0, claims90: 0, correct90: 0, postTrue: 0, as: [], ideal: [], nSelf: 0, top1Self: 0, nPay: 0, top1Pay: 0, funderVisible: 0 };
  wd.forEach((w, wi) => {
    while (p < ev.length && ev[p].t <= w.t) p++;
    let nt = 0;
    for (let e = 0; e < p; e++) {
      const x = ev[e], u = x.user;
      if (x.asset >= 0 && x.asset !== w.asset) continue; // asset visibile e diverso: candidato escluso
      let lr = 1;
      if (useT) lr *= cal.lrT[x.type][bin(w.t - x.t)];
      if (useA && x.type === 0) lr *= cal.lrA[amountClass(x.amount, w.amount, wi, e, S, P.Fmax)];
      if (!mark[u]) { mark[u] = 1; touched[nt++] = u; sum[u] = 0; cnt[u] = 0; }
      sum[u] += lr; cnt[u]++;
    }
    res.n++;
    if (w.self) res.nSelf++; else res.nPay++;
    if (nt === 0) { res.as.push(0); res.ideal.push(0); return; }
    const sc = new Float64Array(nt); let tot = 0;
    for (let k = 0; k < nt; k++) {
      const u = touched[k];
      let s = P.priorSum ? ((1 - cal.piNone) * sum[u] + cal.piNone * cnt[u]) : ((1 - cal.piNone) * (sum[u] / cnt[u]) + cal.piNone);
      if (useF) {
        if (w.cW >= 0) s *= (u === w.cW) ? cal.s : (1 - cal.s) / Math.max(1, nt - 1);
        else s *= cal.s * (cal.pi * (fp[u] === w.fpDest ? 1 : 0) / fpPop[w.fpDest] + (1 - cal.pi)) + (1 - cal.s);
      }
      sc[k] = s; tot += s;
    }
    let H2 = 0, best = -1, bestP = -1, pTrue = 0, nTie = 0;
    for (let k = 0; k < nt; k++) {
      const q = sc[k] / tot;
      if (q > 0) H2 -= q * Math.log(q);
      if (q > bestP) { bestP = q; best = touched[k]; nTie = 1; }
      else if (P.randTie && q === bestP) { nTie++; if (tieRng.u() * nTie < 1) best = touched[k]; }
      if (touched[k] === w.funder) { pTrue = q; res.funderVisible++; }
    }
    for (let k = 0; k < nt; k++) mark[touched[k]] = 0;
    const ok = best === w.funder;
    res.top1 += ok ? 1 : 0;
    res.top1Lineage += (ok || best === w.depUser) ? 1 : 0;
    if (w.self) res.top1Self += ok ? 1 : 0; else res.top1Pay += ok ? 1 : 0;
    if (bestP >= 0.5) { res.claims50++; if (ok) res.correct50++; }
    if (bestP >= 0.9) { res.claims90++; if (ok) res.correct90++; }
    res.postTrue += pTrue;
    res.as.push(Math.exp(H2)); res.ideal.push(nt);
  });
  return res;
}

const median = (a) => { if (!a.length) return NaN; const s = Float64Array.from(a).sort(); const m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
const mean = (a) => a.length ? a.reduce((x, y) => x + y, 0) / a.length : NaN;
const r4 = (x) => (Number.isFinite(x) ? Math.round(x * 1e4) / 1e4 : '');

export function runConfig(over, seed, heurs) {
  const P = { ...DEFAULTS, ...over };
  const train = generate(P, 100000 + seed);
  const cal = calibrate(train);
  const test = generate(P, seed);
  const rows = [];
  for (const h of heurs) {
    const t0 = Date.now();
    const r = evaluate(test, cal, h);
    rows.push({
      N: P.N, relayer_frac: P.relayerFrac, delay_mean_s: P.delayMean, amount_policy: P.amountPolicy, batch_blocks: P.batchBlocks,
      n_assets: P.nAssets, record_asset_public: P.recordAssetPublic ? 1 : 0, p_dest_link: P.pDestLink, p_fp_dest: P.pFpDest, min_delay_s: P.minDelay, exit_unit: P.exitUnit,
      heuristics: h, seed,
      n_deposits: test.ev.filter((e) => e.type === 0).length, n_records: test.recordsTotal, n_records_self: test.recordsSelf,
      n_withdrawals: r.n, n_self: r.nSelf, n_payment: r.nPay,
      funder_visible_frac: r4(r.funderVisible / Math.max(1, r.n)),
      top1_acc: r4(r.top1 / Math.max(1, r.n)),
      top1_acc_self: r4(r.top1Self / Math.max(1, r.nSelf)),
      top1_acc_payment: r4(r.top1Pay / Math.max(1, r.nPay)),
      top1_lineage_acc: r4(r.top1Lineage / Math.max(1, r.n)),
      claims50: r.claims50, precision50: r4(r.claims50 ? r.correct50 / r.claims50 : NaN), recall50: r4(r.correct50 / Math.max(1, r.n)),
      claims90: r.claims90, precision90: r4(r.claims90 ? r.correct90 / r.claims90 : NaN), recall90: r4(r.correct90 / Math.max(1, r.n)),
      mean_post_true: r4(r.postTrue / Math.max(1, r.n)),
      median_as: r4(median(r.as)), mean_as: r4(mean(r.as)), frac_as_lt2: r4(r.as.filter((x) => x < 2).length / Math.max(1, r.as.length)),
      median_ideal_as: r4(median(r.ideal)),
      baseline_transparent_precision: 1, baseline_transparent_recall: 1, baseline_transparent_as: 1,
      cal_s: r4(cal.s), cal_pi: r4(cal.pi), fix_fp_pi: P.fixFpPi ? 1 : 0, prior_sum: P.priorSum ? 1 : 0, cal_pi_none: r4(cal.piNone), cal_lr_exact0: r4(cal.lrA[0]), cal_lr_exact: r4(cal.lrA[1]), cal_lr_split0: r4(cal.lrA[2]), cal_lr_split: r4(cal.lrA[3]), cal_lr_infeas: r4(cal.lrA[4]),
      eval_ms: Date.now() - t0,
    });
  }
  return rows;
}

// ---------------------------------------------------------------- griglia
function grid(quick) {
  const jobs = [];
  const mus = [600, 6 * 3600, 72 * 3600];
  const rhos = [0, 0.5, 0.9, 1.0];
  const Ns = quick ? [10, 100, 1000] : [10, 100, 1000, 10000];
  for (const N of Ns) for (const rho of rhos) for (const mu of mus) {
    const seeds = N >= 10000 ? [1] : [1, 2, 3];
    for (const seed of seeds) jobs.push({ exp: 'main', over: { N, relayerFrac: rho, delayMean: mu }, seed, heurs: N === 1000 && (rho === 0 || rho === 1) ? ['all', 'timing', 'amount', 'feepayer'] : ['all'] });
  }
  // politiche: tagli fissi e batch del relayer (N=1000, rho=1, mu=6h e 10 min)
  for (const mu of [600, 6 * 3600]) for (const seed of [1, 2, 3]) {
    jobs.push({ exp: 'policy_denom', over: { N: 1000, relayerFrac: 1, delayMean: mu, amountPolicy: 'denom' }, seed, heurs: ['all', 'timing', 'amount', 'feepayer'] });
    for (const B of [6, 144]) jobs.push({ exp: 'policy_batch', over: { N: 1000, relayerFrac: 1, delayMean: mu, batchBlocks: B }, seed, heurs: ['all'] });
    jobs.push({ exp: 'policy_nolink', over: { N: 1000, relayerFrac: 1, delayMean: mu, pDestLink: 0, pFpDest: 0 }, seed, heurs: ['all'] });
  }
  return jobs;
}

if (process.argv[1] && fileURLToPath(import.meta.url) === path.resolve(process.argv[1])) {
  const quick = process.argv.includes('--quick');
  const outDir = path.join(HERE, 'results');
  fs.mkdirSync(outDir, { recursive: true });
  const out = path.join(outDir, quick ? 'runs_quick.csv' : 'runs.csv');
  const jobs = grid(quick);
  let header = null; const lines = [];
  const T0 = Date.now();
  for (const j of jobs) {
    const t0 = Date.now();
    const rows = runConfig(j.over, j.seed, j.heurs);
    for (const r of rows) {
      const row = { experiment: j.exp, ...r };
      if (!header) { header = Object.keys(row); lines.push(header.join(',')); }
      lines.push(header.map((k) => row[k]).join(','));
    }
    fs.writeFileSync(out, lines.join('\n') + '\n');
    console.error(`[${((Date.now() - T0) / 1000).toFixed(1)}s] ${j.exp} ${JSON.stringify(j.over)} seed=${j.seed} -> ${rows.map((r) => `${r.heuristics}:top1=${r.top1_acc},AS=${r.median_as}`).join(' ')} (${Date.now() - t0} ms)`);
  }
  console.error(`done: ${jobs.length} jobs, ${lines.length - 1} rows -> ${out}`);
}
