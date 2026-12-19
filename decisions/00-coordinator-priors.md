# Ipotesi a priori del coordinatore (sigillate prima delle prove)

Scritte il 2026-12-16 ~13:15Z, prima di leggere qualsiasi risultato degli agenti. Servono a misurare quanto le prove cambiano il quadro e a evitare che il coordinatore confermi le proprie idee. Non sono state comunicate agli agenti.

## Verdetti attesi (da confermare o falsificare)

| Bene | G1 | G2 | G3 | G4 | G5 | Motivo atteso |
|---|---|---|---|---|---|---|
| Satoshi nativi in pool privato | sì | sì | **no** | **no** senza custode o BitVM | sì | Nessuno script può verificare una prova ZK né vincolare l'uscita a una nota |
| Rune esistente | sì | sì | no | no | sì | La riserva è un UTXO controllato da chiavi; ord continua a vedere il titolare della riserva |
| Inscription per ID | sì | sì | no | no | sì | Come sopra; il sat resta tracciato da ord |
| BRC-20 esistente | sì | sì | no | dipende da adozione degli indexer | sì | BRC-20 è solo stato di indexer: un modulo di deposito/prelievo richiede che gli indexer adottino le regole |
| Nuovo asset fungibile | sì | sì | **no in principio** | sì (nessun operatore) | sì | Validità imposta dai client, come Runes/BRC-20; Bitcoin impone solo ordine e disponibilità |
| Credito su riserva | sì | sì | no | no | sì | Custodiale per definizione |

## Ipotesi tecniche

1. Groth16 su BN254 minimizza i byte on-chain (~128 B compressi); il costo è il setup per circuito e una proving key di diversi MB da pubblicare.
2. Il trasporto migliore per payload > ~300 B è il witness tapscript (sconto 4x), sotto quella soglia OP_RETURN può competere perché evita la coppia commit/reveal.
3. La perdita di privacy principale su Bitcoin sarà **chi paga la fee BTC**: l'UTXO che finanzia la pubblicazione collega il pagatore al fatto di aver speso (non a chi né quanto).
4. Una commissione interna al relayer vincolata nella prova rende inutile il front-running: chi ricopia il record paga la fee BTC e la commissione resta al relayer scelto.
5. La consegna on-chain delle note può essere molto più compatta di Zcash (~580 B per output): una chiave effimera per trasferimento e randomness derivata dal segreto condiviso potrebbero ridurre a ~40–50 B per output.
6. La coordinata del destinatario può essere autenticata da Bitcoin stesso tramite parent-child di ord: solo chi controlla il parent può pubblicare figli (aggiornamenti). On-chain risolve disponibilità e continuità, non l'identità iniziale.
7. Throughput realistico: con l'1% del peso dei blocchi, qualche decina di trasferimenti per blocco.

## Cosa mi farebbe cambiare idea

- Un meccanismo verificato che permetta a uno script attuale di vincolare un'uscita BTC a una prova (falsifica 1 su G3/G4 per i sats).
- Un indexer BRC-20 diffuso che abbia già adottato un modulo di verifica ZK (cambia il verdetto G4 per BRC-20).
- Misure che mostrino proving key Groth16 ricostruibile o prove PLONK/Halo2 sotto ~300 B.
