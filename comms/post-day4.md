# Post X — Day 4 (2026-12-19)

Post lungo unico, in inglese, tono informale (serve X Premium). Sotto c'è la variante da 280 caratteri.
Il link funziona solo quando il repository è pubblico.

## Post (unico, lungo)

Ordinals / Bitcoin ecosystem, I want your attention for a minute.

This experiment is way more fun than you'd think. Ordinals people, read till the end.

Day 4: private money that lives entirely on Bitcoin.

Short version: it works. On a local test network, for now.

What runs today:

- every private transfer is a 664-byte record inside a Taproot envelope (commit/reveal). No sidechain, no bridge, no server you have to trust. With a Bitcoin node and the reader you rebuild the whole state from the chain

- notes with commitments and nullifiers in a Merkle tree, plus a Groth16 proof on BLS12-381. 2 notes in, 3 out. Amounts and who pays whom aren't in the clear (metadata like who pays the fee is another story, see day 2)

- records are encrypted to the recipient. A wallet restored from just its seed, reading only the chain, finds its balance again

- two readers written separately, one in Rust and one in Python. They have to agree block by block, reorgs included. So far they do: 22/22 in the full scenario, 100+ tests green

Numbers (regtest): ~454 vB for a single transfer, ~177 vB each when you batch 32.

What's not solved:

- the proving keys come from a dev setup. Before any real use Groth16 needs a multi-party ceremony. I'm still comparing it with Halo2: no setup at all, but a transfer takes 3 to 7 times more block space

- no audit. Stuff will break

It's all on GitHub: code, spec, and the reports of the 7 AI agents doing the work (transport, Ordinals, wallet, crypto, Halo2, custody, attacker). They review and try to break each other's work. The mistakes are in there too.

Side idea I want to try, still on regtest: an experimental Ordinals collection. Art inscribed in the open, provenance anyone can check, but who owns what stays private. A trade between two people settles in one Bitcoin tx, with both sides hidden. Shielded Ordinals and Tacit already cover parts of this, so first I'm checking what's actually new.

It's an experiment. It could fail. Way too early for conclusions. Nothing to buy, no token, not financial advice.

https://github.com/RAF-BTC/bitcoin-private-money

## Variante breve (≤ 280 caratteri)

Day 4: private transfers that live entirely on Bitcoin work, on regtest. 664-byte records in Taproot, Groth16 on BLS12-381, wallet restorable from seed by reading only the chain. No audit, dev setup, no token.

Private Ordinals? I want to try that too 👀

Still an experiment.

(276 caratteri: il link va in risposta al post.)

## Fonti di ogni affermazione

| Affermazione | Fonte |
|---|---|
| Record da 664 B, envelope Taproot commit/reveal | `spec/PBIT-v0.md` §6.2 (Sizes) e §7.1, `transport/README.md` |
| Stato ricostruibile da nodo + lettore | `acceptance/` (lettore Python), `crates/pbit-ledger` (lettore Rust) |
| Note, nullifier, albero Merkle, Groth16 BLS12-381, 2 in / 3 out | `spec/PBIT-v0.md` §4–5, `crates/pbit-circuit` |
| Metadati di chi paga la fee | post day 2, `research/F-adversary/REPORT.md` §4.2 |
| Ripristino da seed leggendo solo la chain | `infra/logs/coordinator-scenario-rerun-20261217T1125Z.log` riga 8 ("ripristino di Bob da zero: 25") |
| Due lettori concordi, reorg compreso, 22/22 | stesso log (rerun del coordinatore, 2026-12-17) |
| 100+ test | `cargo test --lib` del 2026-12-19: 95 unitari, più 6 regtest di pbit-btc e 2 e2e del relayer (`research/A-core/logs/wave2/`) |
| ~454 vB singolo, ~177 vB in batch da 32 | `benchmarks/results/fees.csv` (E) |
| Halo2: nessun setup, da 3 a 7 volte lo spazio | `research/D2-halo2/REPORT.md`: 1.462 vB singolo contro 454 (×3,2); 1.185 vB in batch contro 177 (×6,7) |
| Chiavi da setup di sviluppo, serve cerimonia | `decision.md`, `params/` |
| 7 agenti e ruoli | `research/CHARTER.md` |
| Shielded Ordinals e Tacit coprono parti dell'idea | `research/B-ordinals/projects.csv`, `decisions/03-private-collection.md` |

## Cose da non dire

- "anonymous", "untraceable": usare "private".
- "roadmap", "coming soon", "launch", "mint", date, prezzi, ticker, whitelist.
- Qualunque frase che suoni come invito a comprare o a investire.
- "Maybe mint" o simili in apertura: contraddice "Nothing to buy" e si legge come annuncio di una vendita.
- Nomi di progetti terzi in tono critico.
