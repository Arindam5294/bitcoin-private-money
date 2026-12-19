"""Poseidon H_tag (spec PBIT-v0 §2.1) over the BLS12-381 scalar field. Python 3.9 stdlib only.

Permutation (Hades structure, spec §2.1): state = (tag, x_1..x_n), width t = n + 1;
R_F/2 full rounds, R_P partial rounds (S-box x^5 on state[0] only), R_F/2 full rounds;
each round: add round constants of that round, S-box, then state <- MDS * state. Output: state[1].
Parameters come from params JSON (our own regeneration by default, see regen_params.py).
"""
import json
import os

from .field import R

TAGS = {"AK": 1, "NK": 2, "OWN": 3, "CM": 4, "NF": 5, "RHO": 6, "MT": 7, "ASSET": 8}
ARITY = {"AK": 1, "NK": 1, "OWN": 2, "CM": 5, "NF": 2, "RHO": 3, "MT": 2, "ASSET": 1}
R_F = 8
R_P = {2: 56, 3: 57, 4: 56, 5: 60, 6: 60}
ALPHA = 5

_DEFAULT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "params", "poseidon-bls12-381-v0.F.json")


class Poseidon:
    def __init__(self, params_path: str = _DEFAULT):
        with open(params_path) as f:
            j = json.load(f)
        self.cfg = {}
        for w in j["widths"]:
            t = int(w["width"])
            ark = [[int(x) for x in row] for row in w["ark"]]
            mds = [[int(x) for x in row] for row in w["mds"]]
            assert int(w["full_rounds"]) == R_F and int(w["partial_rounds"]) == R_P[t] and int(w["alpha"]) == ALPHA
            assert len(ark) == R_F + R_P[t] and all(len(r) == t for r in ark) and len(mds) == t
            self.cfg[t] = (ark, mds)

    def permute(self, state):
        t = len(state)
        ark, mds = self.cfg[t]
        rp = R_P[t]
        half = R_F // 2
        s = [x % R for x in state]
        for rnd in range(R_F + rp):
            c = ark[rnd]
            s = [(s[i] + c[i]) % R for i in range(t)]
            if rnd < half or rnd >= half + rp:
                s = [pow(x, ALPHA, R) for x in s]
            else:
                s[0] = pow(s[0], ALPHA, R)
            s = [sum(mds[i][j] * s[j] for j in range(t)) % R for i in range(t)]
        return s

    def h(self, tag: str, xs):
        if len(xs) != ARITY[tag]:
            raise ValueError("arity mismatch for H_%s" % tag)
        return self.permute([TAGS[tag]] + [int(x) % R for x in xs])[1]
