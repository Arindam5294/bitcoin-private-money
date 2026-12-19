"""Bridge to the snarkjs 0.8.0 verifier (Node). One process per batch of proofs."""
import json
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))


def verify_batch(vk_json, items):
    """items: list of (public_inputs: list[int], proof_json). Returns list[bool]."""
    if not items:
        return []
    payload = {"vk": vk_json, "items": [{"public": [str(x) for x in pub], "proof": pj} for pub, pj in items]}
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump(payload, f)
        name = f.name
    try:
        r = subprocess.run(["node", os.path.join(HERE, "snarkjs_verify.cjs"), name], capture_output=True, text=True, timeout=600)
        if r.returncode != 0:
            raise RuntimeError("snarkjs bridge failed: %s" % r.stderr.strip())
        res = json.loads(r.stdout)
        if len(res) != len(items):
            raise RuntimeError("snarkjs bridge returned %d results for %d items" % (len(res), len(items)))
        return [bool(x) for x in res]
    finally:
        os.unlink(name)
