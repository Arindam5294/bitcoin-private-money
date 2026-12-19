# Fonti — agente C

Tutte consultate il 2026-12-16 (UTC). Copie locali in `logs/web/` (HTML e testo estratto) e `logs/chain/` (risposte JSON degli explorer).

## Repository (clone `--depth 1` in `src/`)

| Repository | Commit | Data commit | File letti principali |
|---|---|---|---|
| https://github.com/gloamtrade/gloam | fe67a8312259035af1760e6577632041bac4761f | 2026-12-16 | `contracts/src/ShieldPoolCore.sol`, `ShieldPoolCore2.sol`, `ShieldPoolPayments.sol`, `GloamPayMemo.sol`, `VaultOwnerGuard.sol`, `lib/IncrementalMerkleTreePoseidon.sol`, `contracts/ARCHITECTURE.md`, `contracts/AUDIT.md`, `contracts/ceremony/README.md`, `contracts/ceremony/TRANSCRIPT.md`, `contracts/deployments/pq-plan.json`, `DEPLOY-PQ.md`, `packages/pq-prover/README.md`, `packages/pq-prover/DESIGN.md`, `packages/sdk/src/incoming.ts`, `receiveTag.ts`, `walletNotes.ts`, `walletScan.ts`, `app/src/lib/relay/server.ts` (intestazione), `app/src/lib/receiveTag.ts`, `app/src/lib/walletNotesFlag.ts` |
| https://github.com/Railgun-Privacy/contract | 36bcf5e | 2026-08-15 | `contracts/logic/Globals.sol`, `RailgunLogic.sol`, `RailgunSmartWallet.sol`, `Verifier.sol`, `Commitments.sol`, `TokenBlocklist.sol`, `contracts/proxy/Proxy.sol`, `ProxyAdmin.sol`, `contracts/governance/Voting.sol` |
| https://github.com/0xbow-io/privacy-pools-core | 6f82c0b | 2026-12-13 | `packages/contracts/src/contracts/Entrypoint.sol`, `PrivacyPool.sol`, `State.sol`, `lib/ProofLib.sol`, `interfaces/IPrivacyPool.sol`, `packages/sdk/src/core/account.service.ts` |
| https://github.com/tornadocash/tornado-core | 1ef6a26 | 2022-03-24 | `contracts/Tornado.sol`, `ETHTornado.sol`, `MerkleTreeWithHistory.sol`, `circuits/withdraw.circom` |
| https://github.com/ScopeLift/umbra-protocol | 8def54a | 2026-11-23 | `contracts-core/contracts/Umbra.sol`, `umbra-js/src/classes/Umbra.ts` |
| https://github.com/starkware-libs/starknet-privacy | 11664fbc19c92457b8b08219a2c0276fa8c187d6 | 2026-11-30 | `packages/privacy/src/privacy.cairo` (AdminImpl), `interface.cairo` |

## Gloam (sito ufficiale)

- https://www.gloam.trade/blog/live-on-mainnet
- https://www.gloam.trade/blog/private-after-quantum
- https://www.gloam.trade/blog/live-on-solana
- https://www.gloam.trade/blog/live-on-starknet
- https://www.gloam.trade/docs/privacy-model
- https://www.gloam.trade/docs/threat-model
- https://www.gloam.trade/docs/production
- https://www.gloam.trade/docs/private-pay
- https://www.gloam.trade/docs/bridge
- https://www.gloam.trade/docs/starknet
- https://www.gloam.trade/docs/compare
- https://www.gloam.trade/docs/proofs
- https://www.gloam.trade/docs/encryption
- https://www.gloam.trade/docs/data
- https://www.gloam.trade/security
- https://www.gloam.trade/verify

Scaricate ma non citate nel rapporto: docs, docs/chain, docs/product, docs/quickstart, docs/integrate, docs/payroll, docs/private-swaps, docs/sdk/reference, docs/sdk/disclosure, docs/agents, whitepaper, transparency, sdk, compliance, research, token, stats, disclosures.

## Explorer (sola lettura)

Base URL: https://eth.blockscout.com/api/v2/

| Richiesta | Oggetto |
|---|---|
| `addresses/0x39E28Cde55CAB798874746ac52cb4B5Cc99a0194` (+ `/logs`) | vault Gloam originale, Ethereum |
| `smart-contracts/0x39E28Cde55CAB798874746ac52cb4B5Cc99a0194` | metadati del sorgente verificato |
| `addresses/0x0754b84232f18f6718cf4b7fc6463863a7dae51d` (+ `/logs`) | vault Gloam PQ, Ethereum |
| `addresses/0x183e915113cbeF42Bc15a342EC48307e184ECEAB/logs` | VaultOwnerGuard |
| `addresses/0x8E74b2b85b40f36771f92392b42BBaeacDC75507` (+ `/logs`) | Gloam Owner Safe |
| `addresses/0x8699D015087dE6D25d55d5ceB63b34b9d773f135/logs` | GloamPayMemo, Ethereum |
| `transactions/0xc27612d953be1fa38b4be683917ca34d48d3473550817428a9fc6c9daf4779aa` | transfer |
| `transactions/0x2675d3a1ffb7f69a3d8ed0e66f4cca97f658b8ff5a92c8694dbf61615faec8d6` | migrazione |
| `transactions/0x1386ea94b0b8ed9370804cef5919e7a5a46754a24eec82ff1762e29cee7fc8bf` | shieldBound |
| `transactions/0x599ce44c71df1e330bce16f8652e52e30668e089336a033bc83948edf1f320f6` | postMemo |
| `addresses/0xFA7093CDD9EE6932B4eb2c9e1cde7CE00B1FA4b9` | proxy RAILGUN |

Non riusciti: `eth.blockscout.com/api/eth-rpc` (rate limit), `base.blockscout.com` (sfida Cloudflare, non aggirata).

## Terzi e progetti di confronto

- https://blog.ethereum.org/2026/12/06/bn254-security-warning (EF, Drake e Sanso, 2026-12-06)
- https://cointelegraph.com/news/bn254-explained-what-ethereums-warning-means-for-crypto (2026-12-07)
- https://l2beat.com/privacy
- https://eprint.iacr.org/2026/2831 (Botrel, "Twisted Towers"; letto l'abstract il 2026-12-16 alle 13:35 UTC; copia in logs/web/eprint_2026_2831.*)

Pagine di progetto L2BEAT:
- https://l2beat.com/privacy/projects/strk20
- https://l2beat.com/privacy/projects/railgun
- https://l2beat.com/privacy/projects/privacy-pools
- https://l2beat.com/privacy/projects/privacy-pools-v2
- https://l2beat.com/privacy/projects/tornado-cash
- https://l2beat.com/privacy/projects/zkmoneyv6
- https://l2beat.com/privacy/projects/umbra
- https://l2beat.com/privacy/projects/hinkal

Documentazione dei progetti:
- https://docs.railgun.org/wiki/learn/privacy-system/community-broadcasters
- https://docs.aztec.network/developers/docs/foundational-topics/advanced/storage/note_discovery
- https://docs.aztec.network/developers/docs/foundational-topics/fees
- https://www.helius.dev/docs/privacy/concepts

Stampa:
- https://coinstats.app/news/509b29957cf1d5406bec84996954b65d4674b0888b74410e25481c64c0fdb44b_Aztec-Tierra-Upgrade-Fixes-Critical-Proving-Vulnerability-and-Speeds-Private-Ethereum-Transactions/ (2026-11-07)
- https://solanacompass.com/news/confidential-transfers-return-to-solana-mainnet-after-year-long-security-pause (2026-06-18)

Viste solo come risultato di ricerca (titolo o estratto, pagina non letta o non accessibile):
- https://medium.com/elusiv-privacy/sunsetting-elusiv-transitioning-towards-the-future-of-privacy-and-confidentiality-0b078e9bcfac (403)
- https://eprint.iacr.org/2026/1776 (403)
- https://solana.com/ja/news/post-mortem-june-25-2025
- https://cointelegraph.com/news/vitalik-buterin-nocturne-labs-shuts-down
- https://www.globenewswire.com/news-release/2026/05/07/3290754/0/en/programmable-privacy-is-live-panther-protocol-deploys-on-polygon.html
- https://forum.zcashcommunity.com/t/proposal-ztarknet-a-starknet-l2-for-zcash/52926
- https://www.theblock.co/news/ecosystems/2026-05-12-starknet-launches-strkbtc-to-bring-zk-powered-shielded-bitcoin-to-its-layer-2-network-400903
- https://www.theblock.co/news/ecosystems/2026-06-09-starknet-rolls-out-zk-privacy-layer-for-erc20-balances-and-transfers-404008
- https://www.openzeppelin.com/news/privacy-contracts-audit
- https://www.karmahq.xyz/project/zkbob-1/about
- https://solana.com/news/solana-privacy-rings-bring-programmable-privacy-onchain
- https://theblock.co/news/ecosystems/2026-11-26-the-time-to-prepare-for-a-cryptographic-breakthrough-is-before-it-happens-zcash-team-urges-faster-deprecation-of-legacy-shielded-pool-447000
