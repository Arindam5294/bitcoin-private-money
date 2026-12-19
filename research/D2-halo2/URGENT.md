<!-- Trascritto dal coordinatore il 2026-12-19 dal messaggio finale di D2 (Write rifiutato dal harness). Testo non modificato. -->

# URGENT — D2

1. Se si passa a P2, V1 deve rifiutare ogni prova halo2 di lunghezza diversa da quella fissa (3.232 o 4.224 B). Il verificatore accetta byte in coda [REPL].
2. Il passaggio va legato al **layout k=11 a 2 corsie**: quello k=12 non rispetta ≤ 10 µs/vB.
3. Un reveal halo2 singolo pesa più di 1.000 vB: se si usa il TRUC, il commit deve essere confermato prima (riguarda A ed E, e i tempi visti dall'utente).
4. Con entrambi gli input dummy l'anchor non è vincolato dal circuito (vale per entrambi i sistemi): V3 è necessario.
