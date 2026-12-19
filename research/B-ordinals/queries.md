# Registro query — agente B

Data di tutte le query: 2026-12-16 (UTC). Motori: WebSearch (strumento della sessione, risultati USA, sintesi automatica dei risultati), WebFetch, GitHub REST API `search/repositories` senza autenticazione (limite 10 richieste/min: le ultime due sono state rifiutate), `git clone --depth 1`, `curl` su API pubbliche in sola lettura.

Legenda esito: **U** utile (entra nel catalogo), **E** escluso (motivo), **0** nessun risultato pertinente.

## Passata 1 — riferimenti obbligatori e famiglie note

| # | Query / URL | Motore | Esito | Risultati utili | Esclusi e motivo |
|---|---|---|---|---|---|
| 1 | https://docs.sbrc20.com/ | WebFetch + curl | U | sBRC-20 draft v0.1 (salvato `logs/web/sbrc20-docs.txt`) | — |
| 2 | Fl1ntstowned/shielded-ordinals | git clone @3cdbdfd | U | SHORD v1, STATUS.md, PROTOCOL-v1.md | — |
| 3 | altinakseven/zkane | git clone @ad7abb6 | U | contratto, circuito Noir | — |
| 4 | kungfuflex/alkanes-rs | git clone @ea38c87 | U | spec v2.1.8, protorune | — |
| 5 | sandshrewmetaprotocols/metashrew | git clone @fb4dd8b | U | stesso commit di kungfuflex/metashrew HEAD (verificato con `git ls-remote`) | — |
| 6 | https://github.com/kungfuflex/protorune/wiki | WebFetch | 0 | — | HTTP 404; usata la spec in `alkanes-rs/docs/SPECIFICATION.md` |
| 7 | https://docs.ordinals.com/runes/specification.html | WebFetch | U | coincide con `third_party/ord-0.29.2/docs/src/runes/specification.md` sulle condizioni di cenotaph, Pointer, tag/flag | — |
| 8 | `zkane alkanes privacy pool` | WebSearch | U | fork darkswapfoundation/zkane, 0xcasuwu/zkane (trovati via mirror github.qingwei-s.workers.dev; clonati da github.com) | 12 risultati su Privacy Pools Ethereum/Stellar/zkFi: altra rete |
| 9 | `"shielded BRC-20" OR "shielded brc20" zero knowledge` | WebSearch | U | Shielded Bitcoin (ePrint 2026/2749) | articoli KuCoin/cryptonomist/cointelegraph: fonti secondarie dello stesso paper; TRON shielded: altra rete |
| 10 | `"private runes" OR "confidential runes" OR "shielded runes" bitcoin zero-knowledge` | WebSearch | U | **Tacit** (z0r0z/tacit) — nuova famiglia | arXiv 2109.07634 (survey generica) |
| 11 | https://github.com/z0r0z/tacit/wiki | WebFetch | U | rimandi a SPEC.md, DEPLOYMENTS, AUDITS | — |
| 12 | https://eprint.iacr.org/2026/2749 | WebFetch (403) poi curl | U | titolo, autori, abstract (`logs/web/eprint-2026-2749.html`) | PDF non scaricato (limite di tempo) |
| 13 | `BRC2.0 programmable module brc20 prog EVM indexer github bestinslot` | WebSearch | U | bestinslot-xyz/brc20-programmable-module, OPI | merlinprotocol/OPI (fork) non analizzato |
| 14 | `brc-20 swap module deposit withdraw indexer "module" unisat specification custody` | WebSearch | U | brc20-devs/brc20-proposals bp02, docs UniSat | DotSwap FAQ: nessun dettaglio di custodia |
| 15 | `比特币 铭文 隐私转账` | WebSearch | U (nessuna nuova famiglia) | articolo aicoin (traduzione Bankless) su Tacit | chaincatcher/tokenpocket/kucoin: introduzioni a Ordinals |
| 16 | `符文 零知识证明` | WebSearch | 0 | — | solo introduzioni generali a ZK (ethereum.org, Helius) |
| 17 | `BRC20 隐私` | WebSearch | 0 | — | BRC20-S staking OKX, Lava: non privacy |
| 18 | `铭文 隐私 零知识 协议 比特币 nullifier` | WebSearch | E | — | "Compact Shielded CSV" arXiv 2609.32015 e "The Anonymity Gap" arXiv 2608.22987: non metaprotocolli Ordinals/Runes → segnalati a E/F |

## Passata 2 — termini ricavati dal codice e dai risultati della passata 1

| # | Query / URL | Motore | Esito | Risultati utili | Esclusi e motivo |
|---|---|---|---|---|---|
| 19 | GitHub `shielded+runes` | GitHub API | 0 | — | 9 repo di videogiochi/UI ("runic shields", Svelte runes) |
| 20 | GitHub `private+runes+bitcoin` | GitHub API | U/E | Oracle69digitalmarketing/RunesDAO (documento, Starknet) | ligulfzhou/bitcoin-related: script di mint, non privacy |
| 21 | GitHub `shielded+brc20`, `private+brc20`, `confidential+runes`, `runes+zk+proof`, `inscription+nullifier` | GitHub API | 0 | — | 0 risultati ciascuna |
| 22 | GitHub `ordinals+shielded` | GitHub API | U | Scribbitt/Shielded-Degents (clone SHORD) | — |
| 23 | GitHub `brc20+zk`, `zk+ordinals+privacy` | GitHub API | non eseguite | — | rate limit API non autenticata; non ritentate |
| 24 | `BRC2.0 privacy pool OR mixer OR shielded contract brc20-prog zero knowledge` | WebSearch | 0 | — | solo Tornado/Privacy Pools/Stellar e di nuovo Tacit |
| 25 | `Atomicals ARC-20 privacy OR confidential OR zero-knowledge` | WebSearch | U (riga di catalogo, nessuna privacy) | descrizioni ARC-20 | ERC-8086: Ethereum |
| 26 | `"shielded ordinals" OR "private ordinals" OR "ordinals privacy" nullifier zk proof inscription` | WebSearch | 0 nuove famiglie | Shielded Bitcoin (già visto) | — |
| 27 | `"Bitcoin inscriptions" zk verifier OR "zk proof inscribed" OR "verifier inscription" ordinals` | WebSearch | E | — | BitcoinOS/BitSNARK, ZeroSync, Groth16 in Script su BSV, BTCDomain/Bnzk: verificatori o rollup, non note private su Ordinals/Runes → competenza A/E |
| 28 | `runes AMM pool custody ... RichSwap OR Radfi OR Liquidium OR DotSwap` | WebSearch | U | RichSwap/REE (chain-key ICP), radFi (2-di-2 con scadenza), Bound (FROST) | Liquidium: nessun risultato; DotSwap: nessun dettaglio di custodia |
| 29 | `CBRC-20 cybord OR "SRC-20" stamps privacy indexer specification` | WebSearch | U (righe senza privacy) | CBRC-20 (uso del campo metaprotocol), SRC-20 whitepaper non ufficiale | — |
| 30 | `OP_NET bitcoin L1 smart contracts metaprotocol WASM privacy zk` | WebSearch | U (riga, nessuna privacy) | OP_NET mainnet marzo 2026 (fonti secondarie) | — |
| 31 | `"zkRunes" OR "zk-runes" OR "zkBRC" OR "zkBRC20" OR "zkOrdinals" bitcoin` | WebSearch | 0 | — | token "ZKRUNE" su CoinGecko senza descrizione; post zkBTC su scalabilità |
| 32 | `"encrypted inscription" ordinals OR "encrypted ordinals" ...` | WebSearch | U (riga "contenuto cifrato") | crate `ordinal_crypto` | articoli su inscription cifrate anonime 2024: nessun protocollo |
| 33 | `Tacit "Secret Sats" bitcoin shielded pool review OR audit OR criticism` | WebSearch | U | Bankless, KuCoin (secondarie); nessun audit umano indipendente trovato | Silent Protocol audit, Zcash Orchard bug: altri progetti |

## Passata 3 — verifica, nessuna nuova famiglia

| # | Query / URL | Motore | Esito |
|---|---|---|---|
| 34 | `https://tacit-btc-pool-mainnet.onrender.com/btc-pool/status` e `/btc-pool/notes` | curl (API pubblica in sola lettura) | U: 794 leaf, tip 980413, vk_hash identico a `pin.json` |
| 35 | `https://mempool.space/api/tx/2556426c…cfe3` (+ `/hex`) | curl | U: envelope TACIT 0x6C |
| 36 | `https://mempool.space/api/tx/896803ff…4fb3cc` (+ `/hex`) | curl | U: parent SHORD, contenuto JSON regole |
| 37 | `https://ordinals.com/inscription/896803ff…i0` | curl | E: pagina di challenge Cloudflare (403); non aggirata |
| 38 | `https://shielded-public-api-production.up.railway.app/status`, `/collections` | curl | U: 16.332 note a 980414, 6 collezioni |

Criterio di arresto: la passata 2 ha aggiunto famiglie (Tacit come pool nativo, OP_NET, AMM Runes con custodia), la passata 3 (verifiche e query 24–33 per derivazione) non ha aggiunto famiglie pertinenti a "note private su Ordinals/Runes/BRC-20". Due passate consecutive senza nuove famiglie pertinenti **non** sono state completate in senso stretto (la 2 ne ha aggiunte); dichiaro il limite di tempo. Non dichiaro copertura universale. Query non eseguite che andrebbero fatte: Discord/Telegram di progetti (non accessibili senza account), Devpost/ETHGlobal/Bitcoin hackathon per "runes privacy", ricerca GitHub autenticata, siti cinesi (Bitget/Odaily/PANews) con termini "符文 隐私 转账", "BRC2.0 隐私".
