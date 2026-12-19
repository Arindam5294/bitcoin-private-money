# URGENT — agente E (Bitcoin e custodia)

Data di riferimento 2026-12-16 UTC. Ogni voce: fatto, evidenza, chi deve leggerla.

## U1 — Liquid: la federazione ha pagato ~3.996 BTC reali contro L-BTC non coperti da riserva (2026-09-06)

- Fatto: un bug di Elements nella cache di verifica delle range proof ha permesso di creare ~4.000 L-BTC senza copertura; SideSwap (membro con chiave PAK) li ha bruciati con un peg-out valido e le funzionarie 11-di-15 hanno firmato il rilascio di ~3.996 BTC 23 minuti dopo. Nessuna chiave compromessa. Restituiti ~3.400 BTC il 2026-09-07; ~600 BTC ancora fuori al 2026-09-17. Peg-out sospesi; Elements 23.3.4 rilasciato il 2026-09-09. Post successivi (non datati nella pagina): riserve "fully restored", peg-out "under enhanced controls" in attesa di audit. `[TEAM]` canale ufficiale https://t.me/s/liquid/104 (accesso 2026-12-16); `[TEAM]`/analisi TRM Labs https://trmlabs.com/resources/blog/2026s-biggest-hack-to-date-attackers-drained-usd-319-million-in-bitcoin-from-liquid-network-then-returned-85-of-funds (blocco Liquid 4,050,336 secondo TRM). Non ho visto il post-mortem tecnico di Blockstream.
- Perché conta per noi: è il precedente più vicino a "custode che verifica un registro con importi nascosti". Con importi nascosti, un errore di solidità del verificatore crea inflazione invisibile che si scopre solo al riscatto; il custode paga BTC veri. Qualsiasi opzione (a) federazione per il nostro pool eredita questo rischio, aggravato se la federazione verifica prove ZK.
- Chi: **D** (solidità del verificatore, test di non-inflazione), **F** (avversario "falsificatore di stato" + custode onesto ma bacato), **coordinatore** (opzione 7).

## U2 — Il bridge BitVM2 in produzione (Citrea Clementine) ha un "security council" che può spendere ogni vault, e verifica Groth16 su BN254

- `[CODE]` chainwayxyz/clementine@a35129b (2026-11-23), `core/src/builder/transaction/mod.rs` `create_move_to_vault_txhandler`: l'output del vault è un Taproot con due foglie `[CheckSig(N-of-N), Multisig::from_security_council(..)]`. `THREAT_MODEL.md` righe 18 e 77: il security council, l'owner del contratto `Bridge`, il suo proxy admin sono **fidati**; "The security council can also spend every vault directly"; l'aggregatore può inviare in ogni momento `EmergencyStop` che sposta il deposito al council.
- `[CODE]` stesso repo `docs/sp1.md` riga 16: "Work-only and bridge proofs are Groth16 proofs, because they are checked on Bitcoin"; `Cargo.toml` dipende da `ark-bn254`. `[CODE]` BitVM/BitVM@c620dbf `README.md`: verificatore Groth16 su BN254, script "around 1 GB" spezzato in chunk.
- Combinato con U1 dell'agente C (avviso EF 2026-12-06 su BN254, non verificato da me): un falsificatore BN254 potrebbe produrre una prova che il disprove BitVM non riesce a confutare. Il "1-di-n" dichiarato è quindi condizionato a: solidità di BN254 + assenza di abuso del council.
- Chi: **coordinatore** (opzione 7: "bridge ottimistico" non equivale a "nessun custode"), **C**, **D**, **F**.

## U3 — Nessuna modifica del consenso attiva o vicina su mainnet; il client CTV usa il bit 5 che Core v32.1 ora ignora

- `[CODE]` bitcoin v32.1 (`src/kernel/chainparams.cpp`): l'unico deployment versionbits è `DEPLOYMENT_TESTDUMMY`. `src/script/script.cpp::IsOpSuccess`: 0x7e (OP_CAT) è OP_SUCCESS in tapscript.
- `[TEAM]` client di attivazione CTV (Delving, 2026-02-09): bit 5, start 2026-03-30, timeout 2027-03-30, `min_activation_height` 1001952, soglia 90%. `[CHAIN]` mempool.space, blocchi 980204–980413 (2026-12-16): 0/210 segnalano il bit 5. `[CODE]` `doc/release-notes.md` di v32.1: "BIP 9 bits 5 to 28 inclusive are now ignored for soft fork signaling, as per BIP 323" (BIP 323 Draft, 2026-04-22). Il bit scelto dal client CTV cade nell'intervallo riservato al nonce.
- BIP-110 (riduzione temporanea dei dati: OP_RETURN ≤ 83 byte, alcuni campi ≤ 256 byte) è fallito: i nodi BIP-110 hanno rifiutato il blocco non segnalante 961,632 (AntPool) il 2026-08-08 e sono rimasti su una catena minoritaria; nell'ultimo periodo prima della separazione segnalavano 51 blocchi su 2016 (2,53%). Il BIP è "Closed" (`[CODE]` bips@c383715). Fonte stampa letta: The Block, 2026-08-08 (https://theblock.co/news/ecosystems/2026-08-08-bitcoins-bip-110-supporters-split-onto-minority-chain-as-main-network-pulls-ahead-411213).
- Chi: **A/B** (le regole di trasporto di oggi restano quelle valide nel prossimo anno; esiste però una minoranza attiva che vuole limitare i dati), **coordinatore** (opzione 7 "modifica futura del consenso": nessuna finestra prima del 2027).

## U4 — OP_SUCCESS in una foglia = output spendibile da chiunque (prova su regtest)

- `[REPL]` `logs/regtest_exp_2026-12-16.log`, E1: un output P2TR la cui unica foglia è il byte `0x7e` viene speso con un witness `[script, control block]` senza firma. `testmempoolaccept` lo rifiuta (`mempool-script-verify-flag-failed (OP_SUCCESSx reserved for soft-fork upgrades)`), ma `generateblock` lo include: per il consenso è valido.
- Conseguenza: se un formato di trasporto mette byte di dati **come opcode** (non dentro un push) in una foglia di commit, e uno di quei byte è un OP_SUCCESS (80, 98, 126–129, 131–134, 137–138, 141–142, 149–153, 187–254), l'output di commit diventa prendibile da qualsiasi miner. Gli envelope `OP_FALSE OP_IF <push>... OP_ENDIF` di ord e di zkCoins mettono i dati in push e non hanno il problema.
- Chi: **A** (tabella regola→controllo), **B**.

## U5 — zkCoins: il trasporto è riconoscibile e il "bundle" della moneta sta fuori da Bitcoin

- `[CODE]` zk-coins/node@166d2b6 (develop = main del 2026-06-09) e `staging`@c0f429e (2026-08-21), `node/src/publisher.rs`: envelope `<pk> OP_CHECKSIG OP_FALSE OP_IF <chunks> OP_ENDIF` **senza** tag `ord`; il txid del reveal viene "minato" finché inizia con `0x4242` (`INSCRIPTION_MARKER_PREFIX`). Ogni pubblicazione zkCoins è quindi identificabile da chiunque per prefisso del txid (16 bit).
- `[TEAM]` https://docs.zkcoins.com/risks/ : "Losing your coin data means losing the coins"; i `CoinProof` viaggiano su relay Nostr/blob store; zkCoins non sposta BTC nativi ("Carrying real Bitcoin value in and out requires a bridge"). Il README del nodo dichiara che il prover del nodo vede in chiaro mittente, destinatario e importo.
- Chi: **A/B** (confronto envelope), **F** (impronta del prefisso txid, publisher che vede la linkage D-19), **coordinatore** (precedente più vicino all'opzione 5, non soddisfa G1).

## U6 — Uscite "senza custode" che dipendono comunque da dati dell'operatore

- `[TEAM]` caso Blink su Spark (uscita reale 2026-07-08): 100.000 sat in 22 foglie; uscire da tutte costava 78.573 sat a 1 sat/vB; recuperati 89.668 sat uscendo solo da 4 foglie. Il pacchetto di recupero va costruito **mentre gli operatori sono online**; "seed-only recovery is not possible once they are offline". https://raw.githubusercontent.com/blinkbitcoin/spark-unilateral-exit/d47fe9b209cf57ca26a6fd7a855ef47388384182/docs/mainnet-exit-case-study.md
- `[TEAM]` Botanix (federazione) ha chiuso: prelievo entro il 2026-07-09, poi la federazione "spazza" i fondi residui (The Block, 2026-06-10).
- Chi: **F** (perdita del telefono, polvere), **C/coordinatore** (G4: "uscita unilaterale" sulla carta vs costo reale).
