"""Byte-level map of a commit/reveal pair.

usage: python3 -I bytemap.py <commit.hex> <reveal.hex> [<reveal_input_index>]
Prints offsets of every field of the reveal, verifies the taproot commitment
(internal key + tapleaf -> output key of the commit) and the Schnorr signature
against our own BIP341/342 sighash.
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from btclib import *  # noqa

OPNAMES = {0x00: "OP_0/OP_FALSE", 0x63: "OP_IF", 0x68: "OP_ENDIF", 0xAC: "OP_CHECKSIG", 0xAD: "OP_CHECKSIGVERIFY",
           0x4C: "OP_PUSHDATA1", 0x4D: "OP_PUSHDATA2", 0x75: "OP_DROP", 0x6D: "OP_2DROP", 0x51: "OP_1"}


def main():
    commit_raw = bytes.fromhex(open(sys.argv[1]).read().strip())
    reveal_raw = bytes.fromhex(open(sys.argv[2]).read().strip())
    ridx = int(sys.argv[3]) if len(sys.argv) > 3 else 0
    c = parse_tx(commit_raw)
    r = parse_tx(reveal_raw)
    ctx_legacy = None
    # rebuild txids
    def mk(p):
        t = Tx(p["version"], p["locktime"])
        for v in p["vin"]:
            ti = TxIn(v["txid"], v["vout"], v["sequence"], bytes.fromhex(v["scriptSig"]))
            ti.witness = v.get("witness_raw", [])
            t.vin.append(ti)
        for o in p["vout"]:
            t.vout.append(TxOut(o["value"], bytes.fromhex(o["spk"])))
        return t
    ct, rt = mk(c), mk(r)
    print("COMMIT txid  =", ct.txid())
    print("COMMIT wtxid =", ct.wtxid())
    print("COMMIT size/weight/vsize =", len(commit_raw), ct.weight(), ct.vsize())
    print("REVEAL txid  =", rt.txid(), " (= double-SHA256 of serialization WITHOUT marker/flag/witness)")
    print("REVEAL wtxid =", rt.wtxid(), " (= double-SHA256 of full serialization)")
    print("REVEAL size/weight/vsize =", len(reveal_raw), rt.weight(), rt.vsize(),
          " base(non-witness)=", len(rt.ser_legacy()), "witness-bytes(incl. marker/flag)=", len(reveal_raw) - len(rt.ser_legacy()))
    print()
    print("REVEAL byte map (offsets in the full serialization):")
    print("  [0,4)    version =", r["version"])
    print("  [4,6)    marker/flag 00 01 (segwit, excluded from txid)")
    for i, v in enumerate(r["vin"]):
        s, e = v["range"]
        print(f"  [{s},{e}) vin[{i}] prevout={v['txid']}:{v['vout']} scriptSig_len={len(v['scriptSig'])//2} sequence=0x{v['sequence']:08x}")
    for i, o in enumerate(r["vout"]):
        s, e = o["range"]
        print(f"  [{s},{e}) vout[{i}] value={o['value']} spk={o['spk']}")
    for i, v in enumerate(r["vin"]):
        ws, we = v["witness_range"]
        print(f"  [{ws},{we}) witness of vin[{i}]: {len(v['witness'])} items")
        for j, it in enumerate(v["witness"]):
            s, e = it["range"]
            print(f"      item[{j}] [{s},{e}) len={it['len']}")
    s, e = r["offsets"]["locktime"]
    print(f"  [{s},{e}) locktime = {r['locktime']}")
    print()
    v = r["vin"][ridx]
    items = v["witness_raw"]
    annex = None
    if len(items) >= 2 and items[-1][:1] == b"\x50":
        annex = items[-1]
        items = items[:-1]
    control = items[-1]
    script = items[-2]
    stack = items[:-2]
    leaf_ver = control[0] & 0xFE
    parity = control[0] & 1
    internal = control[1:33]
    path = [control[33 + 32 * k: 65 + 32 * k] for k in range((len(control) - 33) // 32)]
    lh = tapleaf_hash(script, leaf_ver)
    k = lh
    for node in path:
        k = tapbranch_hash(k, node)
    q, qpar = taproot_tweak_pubkey(internal, k)
    prev = c["vout"][v["vout"]] if c and v["txid"] == ct.txid() else None
    print("Script-path spend of vin[%d]:" % ridx)
    print("  control block (%d B): leaf_version=0x%02x parity=%d internal_key=%s path_len=%d" % (
        len(control), leaf_ver, parity, internal.hex(), len(path)))
    print("  tapleaf_hash =", lh.hex())
    print("  merkle_root  =", k.hex(), "(single leaf: merkle_root == tapleaf_hash)" if not path else "")
    print("  tweaked output key Q =", q.hex(), "parity", qpar)
    if prev:
        print("  commit vout[%d] spk =" % v["vout"], prev["spk"], " -> match:", prev["spk"] == "5120" + q.hex())
    print("  initial witness stack (excluding script/control):", [x.hex()[:20] + ("..." if len(x) > 10 else "") + f"({len(x)}B)" for x in stack])
    if annex is not None:
        print("  ANNEX present: %d bytes" % len(annex))
    print()
    print("  tapscript (%d bytes) disassembly:" % len(script))
    ops = parse_script(script)
    in_env = False
    for op, data, off in ops:
        name = OPNAMES.get(op, hex(op))
        if data is not None and op != 0:
            enc = "direct" if op <= 75 else name
            txt = ""
            try:
                if len(data) <= 40 and all(32 <= ch < 127 for ch in data):
                    txt = ' "%s"' % data.decode()
            except Exception:
                pass
            print(f"    @{off:5d} PUSH {len(data):4d}B ({enc}){txt} {data[:8].hex()}{'...' if len(data)>8 else ''}")
        else:
            print(f"    @{off:5d} {name}")
    print()
    # signature verification with our own sighash
    if prev:
        spent = [TxOut(prev["value"], bytes.fromhex(prev["spk"]))]
        if len(r["vin"]) == 1:
            for sig in stack:
                if len(sig) in (64, 65):
                    ht = sig[64] if len(sig) == 65 else 0
                    sh = sighash_taproot(rt, ridx, spent, ht, leaf_hash=lh, annex=annex)
                    # key in script: first push of 32B before OP_CHECKSIG
                    pk = [d for op, d, _ in ops if d is not None and len(d) == 32][0]
                    print("  sighash(BIP342, hash_type=0x%02x) =" % ht, sh.hex())
                    print("  schnorr_verify(sig, pk_in_script) =", schnorr_verify(sh, pk, sig[:64]))
                    print("  pk_in_script == internal_key:", pk == internal)


if __name__ == "__main__":
    main()
