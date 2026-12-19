#!/bin/sh
# Comandi eseguiti da D (2026-12-16) per riprodurre bench/. Hardware: Apple M4, 10 core, 16 GB, macOS 25.6.
# Toolchain: rustc/cargo 1.100.1 (~/.cargo/bin), Node v24.15.0. Nessuna installazione globale.
set -e
D=research/D-crypto
# 1) circom ufficiale da sorgente (iden3/circom tag v2.2.3, commit ad44e915a12bb047b05745c2884aad9cc8326bc6)
git clone --depth 1 --branch v2.2.3 https://github.com/iden3/circom.git $D/src/circom-v2.2.3
(cd $D/src/circom-v2.2.3 && cargo build --release --locked -p circom)
# 2) dipendenze JS locali (senza script di installazione)
(cd $D/bench/circom && npm install --ignore-scripts --no-audit --no-fund snarkjs@0.8.0 circomlib@2.0.5 circom2@0.2.23 circomlibjs@0.1.7 @noble/curves @noble/ciphers @noble/hashes)
# 3) conteggio vincoli (BN254, solo strutturale)
(cd $D/bench/circom && for c in poseidon2 poseidon3 poseidon4 poseidon6 merkle32_only transfer2x2 transfer2x2_ve; do ../../src/circom-v2.2.3/target/release/circom circuits/$c.circom --r1cs --wasm --sym --O2 -o build; done)
# 4) Groth16 BLS12-381 (arkworks 0.6): setup + prove + verify + test negativi
(cd $D/bench/ark-bls12-381 && cargo build --release && /usr/bin/time -l ./target/release/d-ark-bench all \
  && RAYON_NUM_THREADS=10 /usr/bin/time -l ./target/release/d-ark-bench prove \
  && RAYON_NUM_THREADS=1 /usr/bin/time -l ./target/release/d-ark-bench prove \
  && /usr/bin/time -l ./target/release/d-ark-bench verify)
# 5) verifica indipendente in JS (snarkjs 0.8.0) delle prove arkworks
(cd $D/bench/ark-bls12-381/out && for k in 0 1 2; do node ../../circom/node_modules/snarkjs/build/cli.cjs groth16 verify vk.snarkjs.json public_tx$k.json proof_tx$k.snarkjs.json; done)
# 6) Halo2-IPA: circuito Orchard di produzione (orchard 0.17.0)
(cd $D/bench/halo2-orchard && cargo build --release && /usr/bin/time -l ./target/release/d-orchard-bench 2 5 && ./target/release/d-orchard-bench 4 5 && RAYON_NUM_THREADS=1 ./target/release/d-orchard-bench 2 3)
# 7) costo di scansione lato ricevente
(cd $D/bench/scan && cargo build --release && ./target/release/d-scan-bench)
# 8) codifica non canonica (x + r) in arkworks
(cd $D/bench/ark-bls12-381 && cargo run --release --example canon)
# 9) verifica Groth16: scomposizione e batch (dopo il passo 4)
(cd $D/bench/ark-bls12-381 && cargo build --release --example batch && RAYON_NUM_THREADS=1 ./target/release/examples/batch && RAYON_NUM_THREADS=10 ./target/release/examples/batch)
# 10) revisione di F: riesecuzione del simulatore (copia) e ricalcolo spam
(cd $D/review-F && node run_review.mjs && node run_review2.mjs && node run_review3.mjs && node spam_recalc.mjs)
