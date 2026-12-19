pragma circom 2.2.0;
// R_transfer v0, base variant: note encryption is NOT proven in-circuit.
// Constraint numbering (C1..C14) follows research/D-crypto/relation-draft.md.
include "./lib.circom";

template Transfer2x2(depth) {
    // ---- public inputs ----
    signal input anchor;
    signal input nf[2];
    signal input cmOut[2];
    signal input vPubIn;
    signal input vPubOut;
    signal input assetPub;
    signal input extHash;
    // ---- private witness ----
    signal input ask;
    signal input nsk;
    signal input asset;
    signal input vIn[2];
    signal input rhoIn[2];
    signal input rcmIn[2];
    signal input pathBits[2][depth];
    signal input siblings[2][depth];
    signal input ownerOut[2];
    signal input vOut[2];
    signal input rcmOut[2];

    // C1 key derivation: ak = H(DS_AK, ask), nk = H(DS_NK, nsk), aPk = H(DS_OWN, ak, nk)
    component hAk = Poseidon(2);  hAk.inputs[0] <== DS_AK(); hAk.inputs[1] <== ask;
    component hNk = Poseidon(2);  hNk.inputs[0] <== DS_NK(); hNk.inputs[1] <== nsk;
    component hOwn = Poseidon(3); hOwn.inputs[0] <== DS_OWN(); hOwn.inputs[1] <== hAk.out; hOwn.inputs[2] <== hNk.out;

    component rIn[2]; component cmIn[2]; component mk[2]; component isz[2]; component hNf[2];
    for (var i = 0; i < 2; i++) {
        // C2 range of input value
        rIn[i] = Num2Bits(64); rIn[i].in <== vIn[i];
        // C3 note opening
        cmIn[i] = NoteCommit();
        cmIn[i].owner <== hOwn.out; cmIn[i].value <== vIn[i]; cmIn[i].asset <== asset;
        cmIn[i].rho <== rhoIn[i]; cmIn[i].rcm <== rcmIn[i];
        // C4 membership (skipped iff value == 0: dummy input)
        mk[i] = MerkleRoot(depth);
        mk[i].leaf <== cmIn[i].cm;
        for (var k = 0; k < depth; k++) { mk[i].pathBits[k] <== pathBits[i][k]; mk[i].siblings[k] <== siblings[i][k]; }
        isz[i] = IsZero(); isz[i].in <== vIn[i];
        (mk[i].root - anchor) * (1 - isz[i].out) === 0;
        // C5 nullifier
        hNf[i] = Poseidon(3); hNf[i].inputs[0] <== DS_NF(); hNf[i].inputs[1] <== hNk.out; hNf[i].inputs[2] <== cmIn[i].cm;
        nf[i] === hNf[i].out;
    }

    component rOut[2]; component hRho[2]; component cmO[2];
    for (var j = 0; j < 2; j++) {
        // C6 range of output value
        rOut[j] = Num2Bits(64); rOut[j].in <== vOut[j];
        // C7 output rho derived from this transaction's nullifiers (uniqueness of cm)
        hRho[j] = Poseidon(4);
        hRho[j].inputs[0] <== DS_RHO(); hRho[j].inputs[1] <== nf[0]; hRho[j].inputs[2] <== nf[1]; hRho[j].inputs[3] <== j;
        // C8 output commitment
        cmO[j] = NoteCommit();
        cmO[j].owner <== ownerOut[j]; cmO[j].value <== vOut[j]; cmO[j].asset <== asset;
        cmO[j].rho <== hRho[j].out; cmO[j].rcm <== rcmOut[j];
        cmOut[j] === cmO[j].cm;
    }
    // C9 range of public values
    component rPi = Num2Bits(64); rPi.in <== vPubIn;
    component rPo = Num2Bits(64); rPo.in <== vPubOut;
    // C10 conservation (all terms < 2^64, sums < 2^66 << p: no modular wrap)
    vIn[0] + vIn[1] + vPubIn === vOut[0] + vOut[1] + vPubOut;
    // C11 asset revealed iff public value moves
    (asset - assetPub) * (vPubIn + vPubOut) === 0;
    // C12 explicit use of extHash (binding of message; snarkjs also adds public-input constraints)
    signal extSq;
    extSq <== extHash * extHash;
}

component main {public [anchor, nf, cmOut, vPubIn, vPubOut, assetPub, extHash]} = Transfer2x2(32);
