"""(d) data in output 'keys': OLGA-style fake P2WSH (32 B/output) and bare multisig 1-of-3 (2x32 B/output).
Only checks standardness/weight on our v32.1 node; outputs are UTXO-set bloat and the value is burned."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa
assert_regtest()
res = []
payload = os.urandom(1024)
blob = struct.pack(">H", len(payload)) + payload
blob += b"\x00" * (-len(blob) % 32)
outs = [TxOut(330, b"\x00\x20" + blob[i:i + 32]) for i in range(0, len(blob), 32)]
tx, fee = build_commit(get_utxo(), [], 2.0, extra_outputs=outs)
r = tma([tx])[0]
res.append(dict(test="fake P2WSH (OLGA-style) 1024 B payload", outputs=len(outs), burned_sat=330 * len(outs),
                weight=tx.weight(), vsize=tx.vsize(), allowed=r.get("allowed"), reason=r.get("reject-reason")))
if r.get("allowed"):
    submit(tx)
# bare multisig 1-of-3: real key + 2 fake 33-byte 'keys' (0x02 prefix + 32 data bytes)
real = b"\x02" + USER.xonly
outs = []
for i in range(0, len(blob), 64):
    a, b = blob[i:i + 32], blob[i + 32:i + 64].ljust(32, b"\x00")
    spk = bytes([0x51, 33]) + real + bytes([33]) + b"\x02" + a + bytes([33]) + b"\x02" + b + bytes([0x53, 0xAE])
    outs.append(TxOut(1000, spk))
tx2, fee2 = build_commit(get_utxo(), [], 2.0, extra_outputs=outs)
r2 = tma([tx2])[0]
d = GetDust = None
res.append(dict(test="bare multisig 1-of-3 with 2 fake keys, 1024 B payload", outputs=len(outs), locked_sat=1000 * len(outs),
                weight=tx2.weight(), vsize=tx2.vsize(), allowed=r2.get("allowed"), reason=r2.get("reject-reason")))
# dust threshold for the 105-byte bare multisig spk
for v in (785, 786):
    t3, _ = build_commit(get_utxo(), [(outs[0].spk, v)], 2.0)
    r3 = tma([t3])[0]
    res.append(dict(test=f"bare multisig dust check value {v}", allowed=r3.get("allowed"), reason=r3.get("reject-reason")))
for x in res:
    print(json.dumps(x))
with open(f"{A}/logs/30_policy_results.jsonl", "a") as f:
    for x in res:
        f.write(json.dumps(x) + "\n")
