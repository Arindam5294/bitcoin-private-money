# Post X — Day 2 (2026-12-17)

Immagine: `comms/dashboard-day2.png` (3200×1800, 16:9). Sorgente: `comms/dashboard-day2.html`.
Lunghezza: ~1.300 caratteri. Serve un account con post lunghi (X Premium); sotto c'è la variante da 280.

## Post (unico, lungo)

Can you send private money where every byte lives on Bitcoin, with no custodian and no server?

I put 7 AI agents on it: research, code, attacks. I'll post every result, failures included.

The rules: before starting I sealed my predictions in a file (5 already wrong). No real funds: local test network, synthetic asset, no token.

What we know so far:

→ With today's Bitcoin rules you can't hold real BTC in a private pool you can exit on your own, unless you trust an operator or a custodian. That's a limit of Bitcoin Core v32.1, not an opinion.

→ I published a "zero-knowledge proof" made of random bytes. Bitcoin Core accepted it and mined it. Only the users' own software rejected it. That changes the whole design.

→ On Dec 6 the Ethereum Foundation declared the BN254 curve insecure. Most privacy systems use it, including the closest precedent on Bitcoin. We dropped it on day one.

→ Number of the day: 62.8%. In a simulation on synthetic data, that's how often an observer links the right payer when you pay your own fees. With the full design: 5–11%. Privacy isn't a switch.

Next: the prototype's first private transaction.

What would you want me to test?

## Variante breve (≤ 280 caratteri)

Can you send private money where every byte lives on Bitcoin, with no custodian?

7 AI agents, real code, real attacks. Day 2: a "proof" made of random bytes got mined by Bitcoin Core. Only users' software caught it.

Every result goes public, failures included.

## Fonti di ogni affermazione (per rispondere a chi contesta)

| Affermazione | Fonte |
|---|---|
| Ipotesi sigillate, 5 sbagliate o corrette | `decisions/00-coordinator-priors.md`, `decision.md` §10 |
| BTC in pool privato con uscita autonoma impossibile senza operatore o custode, Core v32.1 | `decision.md` §1, `research/E-custody/REPORT.md` §6, revisioni B ed E |
| "Prova" casuale accettata e minata da Core, rifiutata solo dal client | `research/A-core/REPORT.md` §7 (blocco regtest 257), riprodotto da C in `research/C-gloam/REVIEW-of-A.md` |
| Avviso EF su BN254 del 2026-12-06 | https://blog.ethereum.org/2026/12/06/bn254-security-warning (verificato HTTP 200 dal coordinatore) |
| Precedente più vicino su Bitcoin usa BN254 | `research/B-ordinals/REPORT.md` Addendum (`halo2-kzg-bn254` nel codice del progetto) |
| 62,8% / 37,2% / 21,9% / 11,4% / 5,0% | `research/F-adversary/REPORT.md` §4.2 e `REVIEW-wave1.md` §3 (simulatore, dati sintetici, N=1.000); limite inferiore secondo `research/D-crypto/REVIEW-of-F.md` |
| ~450 vB da solo, ~175 vB in batch da 32, 154 vB tx normale | `decision.md` §0.5, modello di peso di A (`research/A-core/REPORT.md` §5.4) applicato al record da 664 B della spec |
| Prova da 192 B, verifica 1,4 ms | `research/D-crypto/bench/results.csv` (m06, m10), rimisurato da F |

## Cose da non dire

- "anonymous", "untraceable": usare "private" e "research".
- Ticker, nomi di token, "launch".
- Nomi di progetti terzi in tono critico.
