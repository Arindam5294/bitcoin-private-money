# Query — agente C

Data di tutte le query: 2026-12-16 (UTC).

Motori e strumenti:
- **WS**: WebSearch, modalità standard.
- **WF**: WebFetch, con riassunto prodotto da un modello piccolo. Le cifre chiave sono state ricontrollate sul testo scaricato con curl quando possibile (`logs/web/*.txt`).
- **curl**: scaricamento diretto della pagina.
- **BS**: API v2 di eth.blockscout.com.

## Ricerche web

| # | Query / URL | Strumento | Risultati utili | Esclusi / motivo |
|---|---|---|---|---|
| 1 | https://www.gloam.trade/blog/live-on-mainnet e tutti i link interni docs/blog/security/verify | curl | 34 pagine Gloam (vedi sources.md) | pagine di marketing (pitch, brand, contest) non scaricate: non tecniche |
| 2 | https://blog.ethereum.org/2026/12/06/bn254-security-warning | WF + curl | testo integrale dell'avviso | — |
| 3 | `BN254 insecure December 2026 attack discrete logarithm alt_bn128 Tornado Cash withdraw` | WS | Cointelegraph 2026-12-07, eprint 2026/1776 (403), The Register (non letto) | babygiant-alt-bn128 (libreria, non pertinente), Obscura/Algorand (non pertinente) |
| 4 | https://cointelegraph.com/news/bn254-explained-what-ethereums-warning-means-for-crypto | WF + curl | reazioni di RAILGUN, Privacy Pools, Aztec, Umbra (Solana), stima ~78 bit | — |
| 5 | https://eprint.iacr.org/2026/1776 | WF | — | 403 |
| 6 | `Aztec network mainnet status 2026 private transactions enabled alpha` | WS | cronologia Ignition / Alpha / V5 / V6 | pagine KuCoin/Bitrue (aggregatori, usate solo per incrociare) |
| 7 | https://aztec.network/blog/road-to-mainnet | WF | — | post del 2024, non pertinente allo stato 2026 |
| 8 | `Aztec critical vulnerability V5 alpha proving system July 2026 withdraw freeze` | WS | vulnerabilità V5 del 27 lug 2026; Tierra v6.0.0 | notizie sulla scadenza V4 (contesto diverso) |
| 9 | https://coinstats.app/news/…Aztec-Tierra-Upgrade… | WF | Tierra v6.0.0 del 2026-11-03 | — |
| 10 | https://docs.aztec.network/…/note_discovery | WF | schema di tagging, finestra 20, handshake | — |
| 11 | https://docs.aztec.network/…/fees | WF | Fee Juice, FPC | — |
| 12 | `Solana confidential transfers ZK ElGamal proof program re-enabled 2026 Token-2022` | WS | Solana Compass 2026-06-18; post-mortem giugno 2025 | copie localizzate del post-mortem (duplicati) |
| 13 | https://solanacompass.com/news/confidential-transfers-return-… | WF | riattivazione del 17 giugno 2026, Agave 2.1.21 | — |
| 14 | `Starknet STRK20 privacy pool starknet-privacy auditor key launch 2026` | WS | The Block, OpenZeppelin, L2BEAT | Bankless (paywall, versioni multilingue) |
| 15 | `Helius Privacy Rings Solana shielded payments enclave prover launch` | WS | blog Helius, docs Solana | pagine localizzate duplicate |
| 16 | https://www.helius.dev/docs/privacy/concepts | WF | Default Ring vs Custom | — |
| 17 | https://l2beat.com/privacy (+ 8 pagine di progetto) | curl | tabella comparativa di terzi, poteri, TVL, insiemi di anonimato | — |
| 18 | https://docs.railgun.org/wiki/learn/privacy-system/community-broadcasters | WF | meccanismo della fee del broadcaster | — |
| 19 | `Elusiv sunset Solana privacy withdraw Arcium; zkBob shutdown; Nocturne shut down; Panther Protocol status 2026` | WS | Elusiv (Medium), Arcium | nessun risultato su zkBob/Panther/Nocturne in questa query |
| 20 | https://medium.com/elusiv-privacy/sunsetting-elusiv-… | WF | — | 403 |
| 21 | `zkBob sunset withdraw only; Nocturne Labs shutting down protocol withdraw; Panther Protocol zone mainnet 2026` | WS | Nocturne (chiusura, prelievo via CLI) | **zkBob e Panther: nessun risultato** |
| 22 | `Ztarknet Zcash Starknet L2 status 2026` | WS | proposta Ztarknet, TZE, strkBTC | report Nansen (non letto) |
| 23 | `zkBob privacy pool status 2025 2026 sunset` | WS | solo profilo Karma non datato | **nessuno stato 2025–2026 trovato** |
| 24 | `Panther Protocol zkPrivacy zones launch mainnet 2025 2026` | WS | comunicato Polygon 2026-05-07, espansione su Base | solo comunicati stampa: evidenza debole |

## Explorer (BS) e git

| # | Richiesta | Esito |
|---|---|---|
| 25 | `addresses/{vault old, vault PQ}` | ok: verificati, non proxy |
| 26 | `smart-contracts/{addr}/methods-read` | "Page not found" (endpoint non disponibile) |
| 27 | `api?module=proxy&action=eth_call` | "Unknown module", poi rate limit |
| 28 | `api/eth-rpc` (eth_call) | "Too many requests" ripetuto anche dopo 30–60 s |
| 29 | `base.blockscout.com/api/eth-rpc` | sfida Cloudflare: abbandonato, non aggirato |
| 30 | logs di vault, guard, Safe, memo; transazioni campione | ok, vedi `logs/chain/` |
| 31 | `addresses/0xFA70…A4b9` (RAILGUN, indirizzo da memoria) | ok: confermato `PausableUpgradableProxy` → `RailgunSmartWallet` |
| 32 | `git clone` dei 6 repository | ok; `starknet-privacy` è pubblico, anche se Gloam dice che l'SDK è distribuito solo su GitHub Packages |

## Ricerche non fatte o fuori perimetro

- Query in cinese: non eseguite per C. I termini del mandato riguardano inscription e rune (ruolo B).
- Penumbra e Namada MASP: non analizzati. Sono catene proprie, non contratti; li tratta D.
- Report PDF di audit (Kann, OpenZeppelin, `Privacy V1.pdf`): non letti per tempo.

## Aggiunte dopo il messaggio del coordinatore (13:35 UTC)

| # | Query / URL | Strumento | Esito |
|---|---|---|---|
| 33 | https://eprint.iacr.org/2026/2831 | curl | HTTP 200. Abstract di Botrel, "Twisted Towers": BN254 ≈ 2^95.4, BLS12-381 ≈ 2^120.4 istruzioni. Nella prima sessione eprint aveva risposto 403, ma a /2026/1776, che era un altro numero. |
