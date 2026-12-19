# Fonti — agente B

Data di accesso per tutte le fonti web: 2026-12-16 (UTC). I repository di terzi sono cloni `--depth 1` in `research/B-ordinals/src/<nome>@<commit>/`, letti come dati non fidati.

## Repository e commit

| Repository | Commit (data commit) | Uso |
|---|---|---|
| ordinals/ord (copia condivisa `third_party/ord-0.29.2`) | 5df8612aaa25223a1cca9254a2d03ef99e9b9c2b (tag 0.29.2) | runestone, rune_updater, envelope, inscription_updater, chain.rs, docs/src/runes/specification.md |
| bitcoin/bitcoin (`third_party/bitcoin-v32.1`) | f0de87f040621468b956f01f526a43a010310501 | policy/policy.{h,cpp} (OP_RETURN), doc/release-notes.md (bip125) |
| bitcoin/bips (`third_party/bips`) | c383715916d7c25d3840c9689b9c03eb00cfbfe4 | bip-0340/reference.py usato per le firme Schnorr negli esperimenti |
| Fl1ntstowned/shielded-ordinals | 3cdbdfdf87221e41824eca19c20c2b41a546de31 (2026-10-12) | SHORD v1 |
| Scribbitt/Shielded-Degents | 4f7a980 (2026-10-10) | clone SHORD (solo README) |
| altinakseven/zkane | ad7abb630a5fa77c21a10de8930d5b257b6d48a7 (2025-07-01) | ZKane |
| darkswapfoundation/zkane | 658279400aba9a560e19f14d5907d7fc97ad32df (2025-07-15) | fork ZKane |
| 0xcasuwu/zkane | ad7abb6 (identico ad altinakseven) | fork ZKane |
| kungfuflex/alkanes-rs | ea38c87 (2026-10-27) | Alkanes, protorune, fork `ordinals` |
| sandshrewmetaprotocols/metashrew = kungfuflex/metashrew | fb4dd8b04374dcae58c43cfc1341fef2cd909309 (2026-10-17) | METASHREW |
| z0r0z/tacit | 8c3647f (2026-12-16) | SPEC.md, design e security del pool, crate `btc-pool-halo2`, `btc-pool-zk-core`, `cxfer-core`, audit/AUDITS.md |
| bestinslot-xyz/brc20-programmable-module | d3066e9 (2026-11-11) | BRC2.0 |
| bestinslot-xyz/OPI | 91e1123 (2026-12-09) | indexer BRC-20 (non letto in profondità) |
| brc20-devs/brc20-proposals | 76cc1ff (2025-12-22) | bp02 swap module |
| Oracle69digitalmarketing/RunesDAO | 5e87694 (2025-10-16) | documento, escluso |

## Pagine web

| URL | Cosa | Evidenza |
|---|---|---|
| https://docs.sbrc20.com/ | spec sBRC-20 v0.1 (copia: `logs/web/sbrc20-docs.html`, `.txt`) | [TEAM] |
| https://github.com/Fl1ntstowned/shielded-ordinals/blob/main/docs/STATUS.md | stato SHORD (letto dal clone) | [TEAM] |
| https://shielded-public-api-production.up.railway.app/status, /collections | stato indexer ospitato (`logs/web/shord-status.json`, `shord-collections.json`) | [TEAM] (servizio del team) |
| https://mempool.space/api/tx/896803ff66162b1956ccaa3a15723e9c3acd3cbfd81acadbc94812c3ad4fb3cc (+/hex) | reveal del parent SHORD, blocco 969343 (`logs/web/shord-parent-tx.*`) | [CHAIN] |
| https://github.com/z0r0z/tacit/wiki | panoramica Tacit | [TEAM] |
| https://tacit-btc-pool-mainnet.onrender.com/btc-pool/status, /btc-pool/notes | stato del pool (`logs/web/tacit-pool-*.json`) | [TEAM] (servizio del team) |
| https://mempool.space/api/tx/2556426c6dd2a320794e57824954ca399d512ab894937e38e0567d6fc0c9cfe3 (+/hex) | shield Tacit, blocco 969148 (`logs/web/tacit-shield-*.json/.hex`) | [CHAIN] |
| https://eprint.iacr.org/2026/2749 | Shielded Bitcoin, abstract (`logs/web/eprint-2026-2749.html`) | [TEAM] |
| https://docs.ordinals.com/runes/specification.html | spec Runes | [TEAM] |
| https://docs.unisat.io/technical/brc20-swap-introduction | swap module (via ricerca) | [TEAM] (snippet) |
| https://omnitynetwork.notion.site/How-does-RichSwap-work-1c9f39c3121e808e8452d076d3cfa17a | custodia pool RichSwap (via ricerca) | [TEAM] (snippet) |
| https://www.rootdata.com/projects/detail/radFi?k=MjA3MjM%3D | radFi 2-di-2 (via ricerca) | secondaria |
| https://bound-1.gitbook.io/bound-docs/protocol-architecture/runes-amm-technical | Bound FROST (via ricerca) | [TEAM] (snippet) |
| https://blockeden.xyz/blog/2026/03/17/opnet-mainnet-bitcoin-l1-smart-contracts-btc-gas-taproot/ | OP_NET (via ricerca) | secondaria |
| https://www.spark.money/research/tokens-atomicals-arc20-digital-matter-theory | Atomicals (via ricerca) | secondaria |
| https://0xbes.gitbook.io/everything-ordinals/cbrc-20 | CBRC-20 (via ricerca) | secondaria |
| https://bitcoinstamps-xyz.pages.dev/bitcoin-stamps-whitepaper.html | SRC-20 (via ricerca; non ufficiale) | secondaria |
| https://docs.rs/crate/ordinal_crypto/0.6.3 | cifratura contenuti inscription (via ricerca) | [TEAM] (snippet) |
| https://www.bankless.com/read/tacit-a-new-take-on-confidential-bitcoin-defi | copertura Tacit (via ricerca) | secondaria |

Le righe "via ricerca" indicano che ho letto solo la sintesi del motore di ricerca, non la pagina: le uso solo per il catalogo, mai per verdetti.

## Fonti tentate e non lette

- https://ordinals.com/inscription/… — challenge Cloudflare (HTTP 403). Non aggirata.
- https://github.com/kungfuflex/protorune/wiki — HTTP 404.
- PDF ePrint 2026/2749 — non scaricato.
