pragma circom 2.2.0;
// Bench prototype for research/D-crypto/relation-draft.md (relation R_transfer v0).
// NOT reviewed, NOT audited. Uses only circomlib gadgets (Poseidon, Num2Bits, IsZero).
include "../node_modules/circomlib/circuits/poseidon.circom";
include "../node_modules/circomlib/circuits/bitify.circom";
include "../node_modules/circomlib/circuits/comparators.circom";

// Domain-separation tags (bench values; the spec fixes final values).
function DS_AK()   { return 1; }
function DS_NK()   { return 2; }
function DS_OWN()  { return 3; }
function DS_CM()   { return 4; }
function DS_NF()   { return 5; }
function DS_RHO()  { return 6; }
function DS_AUTH() { return 7; }
function DS_KDF()  { return 8; }
function DS_ENC()  { return 9; }

// Poseidon(2) binary Merkle path. pathBits[k] = 1 means the current node is the RIGHT child at level k.
template MerkleRoot(depth) {
    signal input leaf;
    signal input pathBits[depth];
    signal input siblings[depth];
    signal output root;
    component h[depth];
    signal cur[depth + 1];
    signal left[depth];
    cur[0] <== leaf;
    for (var k = 0; k < depth; k++) {
        pathBits[k] * (pathBits[k] - 1) === 0;
        left[k] <== cur[k] + pathBits[k] * (siblings[k] - cur[k]);
        h[k] = Poseidon(2);
        h[k].inputs[0] <== left[k];
        h[k].inputs[1] <== cur[k] + siblings[k] - left[k];
        cur[k + 1] <== h[k].out;
    }
    root <== cur[depth];
}

// cm = Poseidon(DS_CM, owner, value, asset, rho, rcm)
template NoteCommit() {
    signal input owner;
    signal input value;
    signal input asset;
    signal input rho;
    signal input rcm;
    signal output cm;
    component h = Poseidon(6);
    h.inputs[0] <== DS_CM();
    h.inputs[1] <== owner;
    h.inputs[2] <== value;
    h.inputs[3] <== asset;
    h.inputs[4] <== rho;
    h.inputs[5] <== rcm;
    cm <== h.out;
}
