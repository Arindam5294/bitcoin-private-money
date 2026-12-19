"""Task 3 (+2, 6): consensus vs policy experiments on regtest (Core v32.1).

Each test records: what testmempoolaccept says (local policy) and whether the
tx can be mined via generateblock (consensus: TestBlockValidity).
Output: logs/30_policy_results.jsonl
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

OUT = f"{A}/logs/30_policy_results.jsonl"
RATE = 2.0
results = []


def record(test, **kw):
    kw["test"] = test
    results.append(kw)
    print(json.dumps(kw)[:300])
    with open(OUT, "a") as f:
        f.write(json.dumps(kw) + "\n")


def gen_block_with(txs):
    """Try to mine a block with the given raw txs (consensus check). Returns (ok, msg)."""
    addr = rpc("getnewaddress", wallet="funder")
    try:
        r = rpc("generateblock", addr, [t.hex() for t in txs], stdin_args=True)
        return True, r["hash"] if isinstance(r, dict) else r
    except RuntimeError as e:
        return False, str(e).replace("\n", " ")[:300]


def tma_reason(txs):
    r = tma(txs)
    return [(x.get("allowed"), x.get("reject-reason"), x.get("reject-details")) for x in r]


def make_commit(leaf, rate=RATE, extra=0, key=None, version=2):
    rk = key or Key()
    c = Commit(leaf, rk)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 20000 + extra)], rate, version=version)
    submit(ctx)
    return c, ctx, 20000 + extra


def custom_leaf_commit(leaf_script, key):
    c = Commit.__new__(Commit)
    c.key = key
    c.leaf = leaf_script
    c.leaf_hash = tapleaf_hash(leaf_script)
    c.out_key, c.parity = taproot_tweak_pubkey(key.xonly, c.leaf_hash)
    c.spk = p2tr_spk(c.out_key)
    c.cb = control_block(key.xonly, c.parity)
    return c


def spend_custom(c, ctxid, val, stack, fee=1000, outputs=None, version=2, sign=True, hash_type=0):
    tx = Tx(version=version)
    tx.vin.append(TxIn(ctxid, 0))
    for o in (outputs or [TxOut(val - fee, USER.keypath_spk())]):
        tx.vout.append(o)
    spent = [TxOut(val, c.spk)]
    if sign:
        sh = sighash_taproot(tx, 0, spent, hash_type, leaf_hash=c.leaf_hash)
        sig = sig_with_type(schnorr_sign(sh, c.key.sk), hash_type)
        tx.vin[0].witness = list(stack) + [sig, c.leaf, c.cb]
    else:
        tx.vin[0].witness = list(stack) + [c.leaf, c.cb]
    return tx


def t_push_521():
    """Push of 521 bytes inside an unexecuted OP_IF branch."""
    k = Key()
    body = os.urandom(521)
    leaf = checksig_leaf(k.xonly) + bytes([OP_0, OP_IF]) + push_raw(b"ord") + push_raw(b"") + push_raw(body) + bytes([OP_ENDIF])
    c = custom_leaf_commit(leaf, k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], RATE)
    submit(ctx); mine(1)
    tx = spend_custom(c, ctx.txid(), 20000, [])
    save_tx("policy_push521_reveal", tx)
    ok, msg = gen_block_with([tx])
    record("tapscript push 521 B in unexecuted branch", mempool=tma_reason([tx]), consensus_block=ok, detail=msg,
           rule="EvalScript: vchPushValue.size() > MAX_SCRIPT_ELEMENT_SIZE (520) checked before fExec")
    # and 520 exactly
    body = os.urandom(520)
    leaf = checksig_leaf(k.xonly) + bytes([OP_0, OP_IF]) + push_raw(b"ord") + push_raw(b"") + push_raw(body) + bytes([OP_ENDIF])
    c = custom_leaf_commit(leaf, k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], RATE)
    submit(ctx); mine(1)
    tx = spend_custom(c, ctx.txid(), 20000, [])
    record("tapscript push 520 B in unexecuted branch", mempool=tma_reason([tx]))


def stack_item_leaf(k, n_items):
    s = checksig_leaf(k.xonly)[:-1] + bytes([OP_CHECKSIGVERIFY])
    s += bytes([OP_2DROP]) * (n_items // 2) + (bytes([OP_DROP]) if n_items % 2 else b"") + bytes([OP_1])
    return s


def t_stack_items():
    k = Key()
    for item_size, n in ((80, 4), (81, 4), (520, 2), (521, 1)):
        leaf = stack_item_leaf(k, n)
        c = custom_leaf_commit(leaf, k)
        ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], RATE)
        submit(ctx); mine(1)
        items = [os.urandom(item_size) for _ in range(n)]
        tx = spend_custom(c, ctx.txid(), 20000, items)
        save_tx(f"policy_stackitem_{item_size}", tx)
        m = tma_reason([tx])
        ok, msg = gen_block_with([tx]) if not m[0][0] else (None, "not tried (standard)")
        if m[0][0]:
            submit(tx)
        record(f"tapscript witness stack items {n} x {item_size} B (data outside the leaf)", mempool=m,
               consensus_block=ok, detail=msg, weight=tx.weight())


def t_annex():
    for n in (1, 200, 4000):
        utxo = get_utxo()
        txid, vout, val = utxo
        tx = Tx()
        tx.vin.append(TxIn(txid, vout))
        tx.vout.append(TxOut(val - 5000 - 2 * n, USER.keypath_spk()))
        annex = b"\x50" + os.urandom(n - 1) if n > 1 else b"\x50"
        spent = [TxOut(val, USER.keypath_spk())]
        tx.vin[0].witness = [USER.sign_keypath(tx, 0, spent, annex=annex), annex]
        save_tx(f"policy_annex_{n}", tx)
        m = tma_reason([tx])
        # tamper annex: signature must fail (annex is committed by sighash)
        bad = Tx(); bad.vin = [TxIn(txid, vout)]; bad.vout = tx.vout
        bad.vin[0].witness = [tx.vin[0].witness[0], annex[:-1] + bytes([annex[-1] ^ 1]) if n > 1 else b"\x50\x00"]
        okb, msgb = gen_block_with([bad])
        ok, msg = gen_block_with([tx])
        record(f"key-path spend with annex of {n} B", mempool=m, consensus_block=ok, detail=msg, weight=tx.weight(),
               tampered_annex_block=okb, tampered_detail=msgb)


def t_op_success():
    """Raw OP_SUCCESS80 (0x50) byte inside an 'envelope' outside a push: script succeeds unconditionally."""
    k = Key()
    leaf = bytes([OP_0, OP_IF, 0x50, OP_ENDIF]) + checksig_leaf(k.xonly)
    c = custom_leaf_commit(leaf, k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], RATE)
    submit(ctx); mine(1)
    thief = Key()
    tx = Tx(); tx.vin.append(TxIn(ctx.txid(), 0)); tx.vout.append(TxOut(19000, thief.keypath_spk()))
    tx.vin[0].witness = [c.leaf, c.cb]  # no signature at all
    save_tx("policy_opsuccess_theft", tx)
    m = tma_reason([tx])
    ok, msg = gen_block_with([tx])
    record("OP_SUCCESS80 byte in envelope -> spend without signature", mempool=m, consensus_block=ok, detail=msg)


def t_tx_weight():
    """Largest standard reveal and a non-standard one (> MAX_STANDARD_TX_WEIGHT)."""
    out = {}
    for target, label in ((400000, "max_standard"), (400004, "over_by_4")):
        # find the largest payload n whose reveal weight is <= 400000
        k = Key()
        n = 399000
        for _ in range(50):
            leaf = leaf_for("generic", b"\x00" * n, k.xonly)
            c = Commit(leaf, k)
            _, w = reveal_fee_estimate(c, [USER.keypath_spk()], 1)
            if w > 400000:
                n -= max(1, w - 400000)
            elif w < 400000:
                leaf2 = leaf_for("generic", b"\x00" * (n + 1), k.xonly)
                _, w2 = reveal_fee_estimate(Commit(leaf2, k), [USER.keypath_spk()], 1)
                if w2 > 400000:
                    break
                n += max(1, 400000 - w)
            else:
                break
        if label == "over_by_4":
            n += 4
        payload = os.urandom(n)
        leaf = leaf_for("generic", payload, k.xonly)
        c = Commit(leaf, k)
        ctx, _ = build_commit(get_utxo(), [(c.spk, 500_000)], RATE)
        submit(ctx); mine(1)
        rtx, fee = build_reveal([(c, ctx.txid(), 0, 500_000)], [TxOut(0, USER.keypath_spk())], RATE)
        save_tx(f"policy_weight_{label}", rtx)
        m = tma_reason([rtx])
        ok, msg = (None, "standard") if m[0][0] else gen_block_with([rtx])
        if m[0][0]:
            submit(rtx); mine(1)
        record(f"reveal weight {rtx.weight()} WU (payload {n} B)", mempool=m, consensus_block=ok, detail=msg,
               weight=rtx.weight(), vsize=rtx.vsize(), payload=n, fee=fee)


def t_opreturn_limits():
    # max single OP_RETURN payload under 400k WU with 1-in/1-change
    for n in (99_800, 99_900, 100_000):
        utxo = get_utxo()
        tx, fee = build_commit(utxo, [], RATE, extra_outputs=[TxOut(0, bytes([OP_RETURN]) + push_raw(os.urandom(n)) if n <= 65535 else bytes([OP_RETURN, 0x4E]) + struct.pack('<I', n) + os.urandom(n))])
        m = tma_reason([tx])
        record(f"OP_RETURN single output payload {n} B", mempool=m, weight=tx.weight(), spk_len=len(tx.vout[0].spk))
        if m[0][0]:
            submit(tx)
    mine(1)


def t_dust():
    cases = [("P2TR", USER.keypath_spk(), (329, 330)),
             ("P2WPKH", b"\x00\x14" + b"\x11" * 20, (293, 294)),
             ("P2PKH", b"\x76\xa9\x14" + b"\x11" * 20 + b"\x88\xac", (545, 546)),
             ("P2SH", b"\xa9\x14" + b"\x11" * 20 + b"\x87", (539, 540)),
             ("P2WSH", b"\x00\x20" + b"\x11" * 32, (329, 330)),
             ("P2A", bytes.fromhex("51024e73"), (239, 240))]
    for name, spk, (below, at) in cases:
        for v in (below, at):
            tx, fee = build_commit(get_utxo(), [(spk, v)], RATE)
            m = tma_reason([tx])
            record(f"dust {name} value {v}", mempool=m)


def t_minrelay():
    for fee in (15, 16, 0):
        txid, vout, val = get_utxo()
        tx = Tx(); tx.vin.append(TxIn(txid, vout)); tx.vout.append(TxOut(val - fee, USER.keypath_spk()))
        tx.vin[0].witness = [USER.sign_keypath(tx, 0, [TxOut(val, USER.keypath_spk())])]
        record(f"minrelay: 1-in-1-out vsize {tx.vsize()} fee {fee} sat ({fee / tx.vsize():.3f} sat/vB)", mempool=tma_reason([tx]))


def t_sighash_relayer():
    """Reveal signed SIGHASH_SINGLE|ANYONECANPAY by the inscriber; a relayer adds a fee input + change."""
    k = Key()
    payload = os.urandom(1024)
    leaf = leaf_for("generic", payload, k.xonly)
    c = Commit(leaf, k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 1000)], RATE)  # commit value == postage, no fee inside
    submit(ctx); mine(1)
    ht = SIGHASH_SINGLE | SIGHASH_ANYONECANPAY
    tx = Tx(); tx.vin.append(TxIn(ctx.txid(), 0)); tx.vout.append(TxOut(1000, USER.keypath_spk()))
    sh = sighash_taproot(tx, 0, [TxOut(1000, c.spk)], ht, leaf_hash=c.leaf_hash)
    user_sig = sig_with_type(schnorr_sign(sh, k.sk), ht)
    tx.vin[0].witness = [user_sig, c.leaf, c.cb]
    record("ACP|SINGLE reveal alone (0 fee)", mempool=tma_reason([tx]), txid=tx.txid())
    txid_before = tx.txid()
    # relayer completes it
    relayer = Key()
    rtxid, rvout, rval = get_utxo()
    tx.vin.append(TxIn(rtxid, rvout))
    tx.vout.append(TxOut(0, relayer.keypath_spk()))
    spent = [TxOut(1000, c.spk), TxOut(rval, USER.keypath_spk())]
    tx.vin[1].witness = [b"\x00" * 64]
    fee = fee_for(tx.vsize(), RATE)
    tx.vout[1].value = rval - fee
    tx.vin[1].witness = [USER.sign_keypath(tx, 1, spent)]  # the 'relayer' UTXO here is owned by USER key
    save_tx("sighash_acp_single_relayed", tx)
    m = tma_reason([tx])
    record("ACP|SINGLE reveal + relayer fee input/change added after user signature", mempool=m,
           txid_before=txid_before, txid_after=tx.txid(), user_sig_unchanged=tx.vin[0].witness[0] == user_sig)
    if m[0][0]:
        submit(tx); mine(1)
    # NONE|ACP: anyone can redirect outputs
    k2 = Key()
    c2 = Commit(leaf_for("generic", os.urandom(64), k2.xonly), k2)
    ctx2, _ = build_commit(get_utxo(), [(c2.spk, 5000)], RATE)
    submit(ctx2); mine(1)
    ht = SIGHASH_NONE | SIGHASH_ANYONECANPAY
    tx2 = Tx(); tx2.vin.append(TxIn(ctx2.txid(), 0)); tx2.vout.append(TxOut(4000, USER.keypath_spk()))
    sh = sighash_taproot(tx2, 0, [TxOut(5000, c2.spk)], ht, leaf_hash=c2.leaf_hash)
    s2 = sig_with_type(schnorr_sign(sh, k2.sk), ht)
    thief = Key()
    tx2.vout = [TxOut(4000, thief.keypath_spk())]
    tx2.vin[0].witness = [s2, c2.leaf, c2.cb]
    record("NONE|ACP reveal: third party replaces outputs (redirects postage)", mempool=tma_reason([tx2]))


def t_malleability():
    """(1) stack-item data is NOT covered by the signature: third party swaps data, same txid.
       (2) envelope-in-leaf: changing one payload byte breaks the taproot commitment.
       (3) DEFAULT sig -> append 0x01 (SIGHASH_ALL byte): breaks the signature."""
    k = Key()
    leaf = stack_item_leaf(k, 2)
    c = custom_leaf_commit(leaf, k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 20000)], RATE)
    submit(ctx); mine(1)
    items = [os.urandom(80), os.urandom(80)]
    tx = spend_custom(c, ctx.txid(), 20000, items)
    tx_m = Tx(); tx_m.vin = [TxIn(ctx.txid(), 0)]; tx_m.vout = tx.vout
    tx_m.vin[0].witness = [b"\xEE" * 80, b"\xEE" * 80] + tx.vin[0].witness[2:]
    record("stack-item data swapped by third party", original=(tx.txid(), tx.wtxid()), mutated=(tx_m.txid(), tx_m.wtxid()),
           mempool_original=tma_reason([tx]), mempool_mutated=tma_reason([tx_m]))
    save_tx("malleability_stackitem_original", tx); save_tx("malleability_stackitem_mutated", tx_m)
    # (2)
    k2 = Key()
    payload = os.urandom(300)
    c2 = Commit(leaf_for("ord", payload, k2.xonly), k2)
    ctx2, _ = build_commit(get_utxo(), [(c2.spk, 20000)], RATE)
    submit(ctx2); mine(1)
    good = spend_custom(c2, ctx2.txid(), 20000, [])
    bad_leaf = bytearray(c2.leaf); bad_leaf[-5] ^= 1
    bad = Tx(); bad.vin = [TxIn(ctx2.txid(), 0)]; bad.vout = good.vout
    bad.vin[0].witness = [good.vin[0].witness[0], bytes(bad_leaf), c2.cb]
    okb, msgb = gen_block_with([bad])
    record("envelope byte flipped in leaf (third party)", mempool=tma_reason([bad]), consensus_block=okb, detail=msgb)
    bad2 = Tx(); bad2.vin = [TxIn(ctx2.txid(), 0)]; bad2.vout = good.vout
    bad2.vin[0].witness = [good.vin[0].witness[0] + b"\x01", c2.leaf, c2.cb]
    okb2, msgb2 = gen_block_with([bad2])
    record("64B DEFAULT sig re-encoded as 65B with 0x01 (third party)", mempool=tma_reason([bad2]), consensus_block=okb2, detail=msgb2)
    record("original envelope reveal", mempool=tma_reason([good]))


if __name__ == "__main__":
    assert_regtest()
    which = sys.argv[1:] or ["push", "stack", "annex", "opsuccess", "weight", "opreturn", "dust", "minrelay", "sighash", "mall"]
    fns = {"push": t_push_521, "stack": t_stack_items, "annex": t_annex, "opsuccess": t_op_success,
           "weight": t_tx_weight, "opreturn": t_opreturn_limits, "dust": t_dust, "minrelay": t_minrelay,
           "sighash": t_sighash_relayer, "mall": t_malleability}
    for w in which:
        fns[w]()
