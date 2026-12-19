pragma circom 2.2.0;
// R_transfer v0, VE variant: same as transfer2x2 plus in-circuit verifiable encryption of each
// output note (value, rcm, asset) to the recipient's BabyJubJub key bound inside the owner field.
// Bench prototype only: the Poseidon-PRF stream construction below needs cryptographic review.
include "./lib.circom";
include "../node_modules/circomlib/circuits/escalarmulfix.circom";
include "../node_modules/circomlib/circuits/escalarmulany.circom";

template Transfer2x2VE(depth) {
    // ---- public inputs ----
    signal input anchor;
    signal input nf[2];
    signal input cmOut[2];
    signal input vPubIn;
    signal input vPubOut;
    signal input assetPub;
    signal input extHash;
    signal input epk[2];          // ephemeral BabyJubJub key, one per transaction
    signal input ct[2][3];        // per output: (value, rcm, asset) masked by Poseidon PRF
    // ---- private witness ----
    signal input ask;
    signal input nsk;
    signal input pkOwn[2];        // spender's own encryption public key (bound in owner field)
    signal input asset;
    signal input vIn[2];
    signal input rhoIn[2];
    signal input rcmIn[2];
    signal input pathBits[2][depth];
    signal input siblings[2][depth];
    signal input authOut[2];      // recipient's hAuth = H(DS_AUTH, ak, nk)
    signal input pkOut[2][2];     // recipient's encryption public key
    signal input vOut[2];
    signal input rcmOut[2];
    signal input esk;

    var BASE8[2] = [
        5299619240641551281634865583518297030282874472190772894086521144482721001553,
        16950150798460657717958625567821834550301663161624707787222815936182638968203
    ];

    // C1' key derivation: owner = H(DS_OWN, H(DS_AUTH, ak, nk), pk.x, pk.y)
    component hAk = Poseidon(2);  hAk.inputs[0] <== DS_AK(); hAk.inputs[1] <== ask;
    component hNk = Poseidon(2);  hNk.inputs[0] <== DS_NK(); hNk.inputs[1] <== nsk;
    component hAuth = Poseidon(3); hAuth.inputs[0] <== DS_AUTH(); hAuth.inputs[1] <== hAk.out; hAuth.inputs[2] <== hNk.out;
    component hOwn = Poseidon(4); hOwn.inputs[0] <== DS_OWN(); hOwn.inputs[1] <== hAuth.out; hOwn.inputs[2] <== pkOwn[0]; hOwn.inputs[3] <== pkOwn[1];

    component rIn[2]; component cmIn[2]; component mk[2]; component isz[2]; component hNf[2];
    for (var i = 0; i < 2; i++) {
        rIn[i] = Num2Bits(64); rIn[i].in <== vIn[i];
        cmIn[i] = NoteCommit();
        cmIn[i].owner <== hOwn.out; cmIn[i].value <== vIn[i]; cmIn[i].asset <== asset;
        cmIn[i].rho <== rhoIn[i]; cmIn[i].rcm <== rcmIn[i];
        mk[i] = MerkleRoot(depth);
        mk[i].leaf <== cmIn[i].cm;
        for (var k = 0; k < depth; k++) { mk[i].pathBits[k] <== pathBits[i][k]; mk[i].siblings[k] <== siblings[i][k]; }
        isz[i] = IsZero(); isz[i].in <== vIn[i];
        (mk[i].root - anchor) * (1 - isz[i].out) === 0;
        hNf[i] = Poseidon(3); hNf[i].inputs[0] <== DS_NF(); hNf[i].inputs[1] <== hNk.out; hNf[i].inputs[2] <== cmIn[i].cm;
        nf[i] === hNf[i].out;
    }

    // C13 ephemeral key epk = [esk] B8
    component eskBits = Num2Bits(253); eskBits.in <== esk;
    component mulFix = EscalarMulFix(253, BASE8);
    for (var b = 0; b < 253; b++) { mulFix.e[b] <== eskBits.out[b]; }
    epk[0] === mulFix.out[0];
    epk[1] === mulFix.out[1];

    component rOut[2]; component hRho[2]; component cmO[2]; component hOwnO[2];
    component mulAny[2]; component kdf[2]; component prf[2][3];
    for (var j = 0; j < 2; j++) {
        rOut[j] = Num2Bits(64); rOut[j].in <== vOut[j];
        hRho[j] = Poseidon(4);
        hRho[j].inputs[0] <== DS_RHO(); hRho[j].inputs[1] <== nf[0]; hRho[j].inputs[2] <== nf[1]; hRho[j].inputs[3] <== j;
        // owner field binds the recipient's encryption key
        hOwnO[j] = Poseidon(4);
        hOwnO[j].inputs[0] <== DS_OWN(); hOwnO[j].inputs[1] <== authOut[j]; hOwnO[j].inputs[2] <== pkOut[j][0]; hOwnO[j].inputs[3] <== pkOut[j][1];
        cmO[j] = NoteCommit();
        cmO[j].owner <== hOwnO[j].out; cmO[j].value <== vOut[j]; cmO[j].asset <== asset;
        cmO[j].rho <== hRho[j].out; cmO[j].rcm <== rcmOut[j];
        cmOut[j] === cmO[j].cm;
        // C14 shared secret S_j = [esk] pkOut_j, key k_j = H(DS_KDF, S.x, S.y, j)
        mulAny[j] = EscalarMulAny(253);
        for (var b = 0; b < 253; b++) { mulAny[j].e[b] <== eskBits.out[b]; }
        mulAny[j].p[0] <== pkOut[j][0]; mulAny[j].p[1] <== pkOut[j][1];
        kdf[j] = Poseidon(4);
        kdf[j].inputs[0] <== DS_KDF(); kdf[j].inputs[1] <== mulAny[j].out[0]; kdf[j].inputs[2] <== mulAny[j].out[1]; kdf[j].inputs[3] <== j;
        // C15 ct = plaintext + PRF(k_j, ctr)
        for (var c = 0; c < 3; c++) {
            prf[j][c] = Poseidon(3);
            prf[j][c].inputs[0] <== DS_ENC(); prf[j][c].inputs[1] <== kdf[j].out; prf[j][c].inputs[2] <== c;
        }
        ct[j][0] === vOut[j] + prf[j][0].out;
        ct[j][1] === rcmOut[j] + prf[j][1].out;
        ct[j][2] === asset + prf[j][2].out;
    }
    component rPi = Num2Bits(64); rPi.in <== vPubIn;
    component rPo = Num2Bits(64); rPo.in <== vPubOut;
    vIn[0] + vIn[1] + vPubIn === vOut[0] + vOut[1] + vPubOut;
    (asset - assetPub) * (vPubIn + vPubOut) === 0;
    signal extSq;
    extSq <== extHash * extHash;
}

component main {public [anchor, nf, cmOut, vPubIn, vPubOut, assetPub, extHash, epk, ct]} = Transfer2x2VE(32);
