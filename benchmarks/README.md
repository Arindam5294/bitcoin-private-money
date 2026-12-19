# benchmarks/ — misure di PrivateBIT v0 (ruolo E)

Solo regtest isolato. Python 3.9 di sistema con la sola libreria standard, `bitcoind`/`bitcoin-cli` v32.1.0. Le tabelle stanno in `results/`. Ogni riga dichiara se il valore è **MEASURED**, cioè letto dal nodo o da un processo, oppure **MODEL**, cioè aritmetica su valori misurati con l'ipotesi scritta nella riga.

## Comandi (da un ambiente pulito)

```sh
export DATADIR=$PWD/research/E-custody/regtest-bench RPCPORT=18505 P2PPORT=18515
infra/regtest.sh start E-bench                       # verifica chain == regtest
python3 -I benchmarks/bench_transport.py $DATADIR 18505 1
python3 -I benchmarks/scan_blocks.py $DATADIR 18505 "$(python3 -I -c "import json;print(json.load(open('benchmarks/results/transport_meta.json'))['first_height'])")"
python3 -I benchmarks/bench_fullblock.py $DATADIR 18505 44
python3 -I benchmarks/bench_fetch.py $DATADIR 18505 <altezza_del_blocco_pieno>
python3 -I benchmarks/bench_crypto.py <cartella_di_lavoro_temporanea> 10 3 40
python3 -I benchmarks/model.py
infra/regtest.sh stop E-bench
```

## File

| Script | Cosa fa | Output |
|---|---|---|
| `pbit_tx.py` | Envelope §7.1, commit/reveal, firme BIP340/BIP341, peso dalla serializzazione. Solo stdlib. | — |
| `regtest_rpc.py` | Wrapper di `bitcoin-cli`, pubblicazione commit + reveal. | — |
| `bench_transport.py` | N = 1, 2, 8, 32, 128 pagamenti: N coppie in autopubblicazione e 1 batch relayer da N record. Trasmette e mina, poi rilegge peso e vsize dal nodo. | `transport_txs.csv`, `transport_summary.csv` |
| `scan_blocks.py` | Lettore rigoroso (righe 2, 3 e 5 di `research/E-custody/REVIEW-of-spec.md`) via JSON-RPC `getblock` verbosity 3; conta i record trovati. | `scan_blocks.csv`, `scan_summary.json` |
| `bench_fullblock.py` | Un blocco quasi pieno (44 carrier da 128 record) e il tempo del lettore su quel blocco. | `fullblock.json` |
| `bench_crypto.py` | Riesegue i binari già compilati da D: setup, prova, verifica, batch, scansione. Mediana e p95, RSS da `/usr/bin/time -l`, load average. | `crypto_samples.csv`, `crypto_summary.csv`, `crypto_meta.json` |
| `bench_fetch.py` | `getblock` con verbosity 0, 1, 2 e 3 su due blocchi pieni (altezze 229 e 231 nella corsa registrata). | `fetch_verbosity.json` |
| `model.py` | Fee a 1/5/10/25/50/100 sat/vB (costo fisso, marginale, relayer); throughput allo 0,1%, 1% e 5% del peso dei blocchi con intervallo medio di 600 s; latenza; componenti; crescita del DB; ripristino. | `fees.csv`, `throughput.csv`, `latency.csv`, `components.csv`, `per_n.csv`, `storage_model.csv`, `restore_model.csv`, `cost_model.csv` |

## Stato

| Voce | Stato | Nota |
|---|---|---|
| Peso e vsize di tutte le tx (N = 1…128, due modalità) | **eseguito** | `vsize == ceil(weight/4)` per tutte; il peso calcolato dalla serializzazione coincide con quello del nodo; tutte minate. |
| Byte delle componenti | **eseguito** | Campi del record dalla spec §6.2; framing e overhead del leaf misurati. |
| Fee e throughput | **eseguito (MODEL su misure)** | Fee = `ceil(feerate × vsize misurata)` per tx. |
| Lettore rigoroso sui blocchi | **eseguito** | Trovati tutti i record pubblicati. Lettore Python, non il lettore Rust. |
| Latenza di prova e verifica, RAM | **eseguito su proxy** | Relazione **R_transfer v0 (2×2, 9 input)** dei binari di D, non v0.1 (2×3, 10 input, C13, C14). La macchina è condivisa con altri agenti: vedi `crypto_meta.json` (`contaminated`). |
| Scansione e ripristino | **MODEL** su componenti misurati | Per record: ECDH + 3 tentativi AEAD + parsing; per blocco: lettura di un blocco regtest pieno. Un blocco mainnet ha un'altra composizione. |
| Crescita del DB | **simulato (MODEL dalla spec)** | Da sostituire con la misura di `pbit-ledger::save()`. |
| Prove reali v0.1, wallet e relayer end-to-end | **non verificato** | I binari `pbit-*` non esistono ancora. Quando ci saranno: prova, verifica, `save()` e `pbit restore` misurati per N = 1…128. |

## Limiti dichiarati

- **La CPU è condivisa con altri sei agenti.** Durante le misure il load average era fra 10 e 60 su 10 core, quindi le latenze di prova e verifica sono contaminate (`crypto_meta.json`).
  - La prima esecuzione, senza registrazione del carico, è in `crypto_summary_run1.csv` e `fullblock_run1.json`. Coincide con i valori di D: prova 302 ms, verifica 1,26 ms.
  - Le dimensioni (WU, vsize, byte) non dipendono dal carico.

- I record contengono byte casuali della lunghezza esatta della spec, quindi si misura il trasporto, non la prova. Nessuna prova finta passa da un verificatore.
- Il vsize del commit dipende dalla scelta delle monete del wallet: 154 vB con 1 input P2TR e 2 output, di più con 2 input. `cost_model.csv` usa il minimo misurato.
- Due punti in cui la spec DRAFT 0.2 è ambigua, scelti qui come proposto nella revisione:
  - il push della versione è `01 00`, non `OP_0`;
  - template del leaf rigido.
- La fee di 1 sat/vB rispetta il floor V-1 sulla tx portante stessa (riga 8 della revisione).
