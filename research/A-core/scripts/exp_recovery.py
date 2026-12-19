"""Commit confirmed but reveal never published; anyone-can-reveal commits.

R1 ord-style commit (internal key == leaf key). Reveal never sent. The holder of the
   ephemeral key (ord backs up the TWEAKED key as rawtr() in the Core wallet) spends via key path.
R2 'publish-by-anyone' commit: internal key = user's key, single leaf =
   OP_0 OP_IF <PBM1> <payload> OP_ENDIF OP_1   (no signature in the leaf)
   - a third party (relayer) reveals without any key
   - the same reveal with outputs redirected is equally valid (no signature binds outputs)
   - before reveal, the user can still sweep by key path
Output: logs/70_recovery.jsonl
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transport import *  # noqa

OUT = f"{A}/logs/70_recovery.jsonl"


def record(test, **kw):
    kw["test"] = test
    print(json.dumps(kw)[:500])
    with open(OUT, "a") as f:
        f.write(json.dumps(kw) + "\n")


def tmr(txs):
    return [(x.get("allowed"), x.get("reject-reason")) for x in tma(txs)]


def keypath_sweep(commit, txid, vout, val, rate=2.0):
    """Spend a commit output via key path with the tweaked internal key (merkle root = leaf hash)."""
    tx = Tx(); tx.vin.append(TxIn(txid, vout)); tx.vout.append(TxOut(0, USER.keypath_spk()))
    tx.vin[0].witness = [b"\x00" * 64]
    fee = fee_for(tx.vsize(), rate)
    tx.vout[0].value = val - fee
    tsk = taproot_tweak_seckey(commit.key.sk, commit.leaf_hash)
    sh = sighash_taproot(tx, 0, [TxOut(val, commit.spk)], 0)
    tx.vin[0].witness = [schnorr_sign(sh, tsk)]
    return tx


def r1():
    k = Key()
    c = Commit(leaf_for("ord", os.urandom(1024), k.xonly), k)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 10_000)], 2.0)
    submit(ctx); mine(1)
    sweep = keypath_sweep(c, ctx.txid(), 0, 10_000)
    m = tmr([sweep])
    submit(sweep); mine(1)
    record("R1 commit confirmed, reveal abandoned, key-path sweep with tweaked key", mempool=m,
           sweep_vsize=sweep.vsize(), sweep_weight=sweep.weight(), mined=block_position(sweep.txid()),
           note="ord 0.29.2 imports exactly this tweaked key as rawtr(WIF) labelled 'commit tx recovery key' unless --no-backup")


def r2():
    payload = os.urandom(1024)
    leaf = generic_envelope(payload) + bytes([OP_1])
    c = Commit.__new__(Commit)
    c.key = Key(USER.sk)
    c.leaf = leaf
    c.leaf_hash = tapleaf_hash(leaf)
    c.out_key, c.parity = taproot_tweak_pubkey(USER.xonly, c.leaf_hash)
    c.spk = p2tr_spk(c.out_key)
    c.cb = control_block(USER.xonly, c.parity)
    ctx, _ = build_commit(get_utxo(), [(c.spk, 2_000)], 2.0)
    submit(ctx); mine(1)
    relayer, thief = Key(), Key()
    rv = Tx(); rv.vin.append(TxIn(ctx.txid(), 0)); rv.vout.append(TxOut(546, relayer.keypath_spk()))
    rv.vin[0].witness = [c.leaf, c.cb]
    fee = 2000 - 546
    alt = Tx(); alt.vin.append(TxIn(ctx.txid(), 0)); alt.vout.append(TxOut(1000, thief.keypath_spk()))
    alt.vin[0].witness = [c.leaf, c.cb]
    m1, m2 = tmr([rv]), tmr([alt])
    # compare with a checksig leaf of the same payload
    kk = Key()
    cs = Commit(leaf_for("generic", payload, kk.xonly), kk)
    _, w_checksig = reveal_fee_estimate(cs, [USER.keypath_spk()], 1)
    submit(rv); mine(1)
    record("R2 anyone-can-reveal leaf (no signature): relayer reveal", mempool=m1, reveal_weight=rv.weight(),
           reveal_vsize=rv.vsize(), same_payload_checksig_reveal_weight=w_checksig, mined=block_position(rv.txid()),
           fee_paid_by_commit_value=fee)
    record("R2 same commit, outputs redirected by a third party", mempool=m2,
           note="no signature commits to outputs: whoever broadcasts/mines first chooses where the commit value goes; payload is identical")
    # key-path sweep before reveal (cooperative/abort path)
    ctx2, _ = build_commit(get_utxo(), [(c.spk, 2_000)], 2.0)
    submit(ctx2); mine(1)
    tsk = taproot_tweak_seckey(USER.sk, c.leaf_hash)
    sw = Tx(); sw.vin.append(TxIn(ctx2.txid(), 0)); sw.vout.append(TxOut(2000 - 200, USER.keypath_spk()))
    sh = sighash_taproot(sw, 0, [TxOut(2000, c.spk)], 0)
    sw.vin[0].witness = [schnorr_sign(sh, tsk)]
    record("R2 user aborts: key-path sweep of an anyone-can-reveal commit before anyone reveals", mempool=tmr([sw]))


if __name__ == "__main__":
    assert_regtest()
    r1()
    r2()
