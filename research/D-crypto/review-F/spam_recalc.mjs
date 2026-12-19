// D: ricalcolo FC-DOS-1 / FC-G2-4 con le misure di D (logs/groth16-batch-verify.log, logs/scan-bench.log)
// Struttura del modello identica a F (econ_review.mjs): spam impacchettato nel reveal standard più grande.
const MAXW = 4_000_000, MAX_TX_WU = 400_000, COMMIT_VB = 154;
const DESER = 0.165, VERIFY = 1.307, BATCH668 = 0.244;        // ms, 1 thread, M4 [REPL]
const SCAN = (16.8 + 2 * 0.33) / 1000;                       // ms: 1 ECDH per record (epk condiviso) + 2 AEAD [REPL]
const records = [
  { name: 'F/A 592 B', bytes: 592, perReveal: 668 },          // A §5.4 via F
  { name: 'D 541 B', bytes: 541, perReveal: Math.floor(668 * 592 / 541) }, // [INF] scala lineare
];
const singleOverheadVb = 110;                                 // A: 110-160 vB per pubblicazione singola (uso il minimo: peggiore per i client)
const rows = [];
for (const r of records) {
  const packedVb = (COMMIT_VB + MAX_TX_WU / 4) / r.perReveal;
  const singleVb = Math.ceil(r.bytes / 4) + singleOverheadVb;
  const strategies = [
    ['S1 verifica individuale, spam impacchettato', packedVb, DESER + VERIFY + SCAN],
    ['S1 verifica individuale, 1 record per tx', singleVb, DESER + VERIFY + SCAN],
    ['S2 batch + tutto-o-niente per tx, spam impacchettato', packedVb, DESER + BATCH668 + SCAN],
    ['S3 campione di 1 record + tutto-o-niente, spam impacchettato', packedVb, (DESER + VERIFY) / r.perReveal + SCAN],
  ];
  for (const [s, vb, ms] of strategies) {
    const perBlock = Math.floor(MAXW / (vb * 4));
    const sBlock = perBlock * ms / 1000;
    const sPerBtc1 = (ms / 1000) * 1e8 / vb;               // a 1 sat/vB
    const feeCede = sPerBtc1 / 1000;                         // sat/vB sotto il quale s/BTC > 1000
    const yearFullH = 52560 * sBlock / 3600;                 // un anno di blocchi pieni di spam, 1 core
    const shareG24 = Math.min(1, 24 / yearFullH);            // quota di peso dei blocchi oltre la quale il ripristino supera 24 h
    rows.push({ record: r.name, strategia: s, vB_per_record: vb.toFixed(1), record_per_blocco: perBlock, ms_per_record: ms.toFixed(3), s_per_blocco: sBlock.toFixed(1), s_per_BTC_a_1satvB: Math.round(sPerBtc1), cede_sotto_satvB: feeCede.toFixed(2), FC_DOS_1_a_1satvB: (sBlock <= 15 && sPerBtc1 <= 1000) ? 'supera' : 'fallisce', ore_ripristino_anno_spam_pieno_1core: yearFullH.toFixed(0), quota_spam_che_rompe_24h: (100 * shareG24).toFixed(0) + '%', BTC_anno_spam_pieno_a_1satvB: (52560 * perBlock * vb / 1e8).toFixed(1) });
  }
}
const hdr = Object.keys(rows[0]);
const csv = [hdr.join(';'), ...rows.map((x) => hdr.map((k) => x[k]).join(';'))].join('\n') + '\n';
(await import('node:fs')).writeFileSync('spam_recalc_D.csv', csv);
console.log(csv);
