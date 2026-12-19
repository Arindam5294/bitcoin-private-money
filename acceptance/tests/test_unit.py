"""Unit tests of the F reader (Python 3.9 stdlib unittest). Run from .:
    python3 -m unittest acceptance.tests.test_unit -v
"""
import csv
import hashlib
import json
import os
import struct
import unittest

from acceptance.reader import bls, grain, record as rec, secp
from acceptance.reader.field import R
from acceptance.reader.poseidon import Poseidon
from acceptance.tools import btc

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
J = lambda *p: os.path.join(ROOT, *p)
D_OUT = J("research", "D-crypto", "bench", "ark-bls12-381", "out")


class TestPoseidon(unittest.TestCase):
    def test_grain_regeneration_matches_D_pbit_core(self):
        p = J("acceptance", "logs", "D-poseidon-params.from-pbit-core.json")
        if not os.path.exists(p):
            self.skipTest("D export not available")
        d = {int(w["width"]): w for w in json.load(open(p))["widths"]}
        for t in (2, 3, 4, 5, 6):
            lf = grain.GrainLFSR(1, 0, 255, t, 8, {2: 56, 3: 57, 4: 56, 5: 60, 6: 60}[t])
            ark = grain.round_constants(lf, 255, t, 8, {2: 56, 3: 57, 4: 56, 5: 60, 6: 60}[t])
            mds = grain.mds_first_candidate(lf, 255, t)[0]
            self.assertEqual(ark, [int(x) for row in d[t]["ark"] for x in row], "ark t=%d" % t)
            self.assertEqual(mds, [[int(x) for x in row] for row in d[t]["mds"]], "mds t=%d" % t)

    def test_hash_vectors_from_D(self):
        p = J("acceptance", "logs", "D-poseidon-vectors.from-pbit-core.json")
        if not os.path.exists(p):
            self.skipTest("D vectors not available")
        P = Poseidon()
        for e in json.load(open(p)):
            self.assertEqual(P.h(e["tag"], [int(x) for x in e["inputs"]]), int(e["out"]), e["tag"])

    def test_mds_reference_algorithms_pass(self):
        rep = json.load(open(J("acceptance", "results", "poseidon-regen-report.json")))
        for t, e in rep["widths"].items():
            self.assertTrue(e["first_candidate_passes_reference_tests"], t)


class TestSecp(unittest.TestCase):
    def test_bip340_vectors(self):
        for row in csv.DictReader(open(J("third_party", "bips", "bip-0340", "test-vectors.csv"))):
            exp = row["verification result"] == "TRUE"
            self.assertEqual(secp.schnorr_verify(bytes.fromhex(row["message"]), bytes.fromhex(row["public key"]),
                                                 bytes.fromhex(row["signature"])), exp, row["index"])
            if row["secret key"]:
                s = secp.schnorr_sign(bytes.fromhex(row["message"]), int(row["secret key"], 16), bytes.fromhex(row["aux_rand"]))
                self.assertEqual(s.hex().upper(), row["signature"].upper())

    def test_bip341_vectors(self):
        j = json.load(open(J("third_party", "bips", "bip-0341", "wallet-test-vectors.json")))
        n = 0
        for v in j["scriptPubKey"]:
            st = v["given"]["scriptTree"]
            if not isinstance(st, dict):
                continue
            leaf = bytes.fromhex(st["script"])
            spk, control = btc.commit_spk_and_control(leaf, int(v["given"]["internalPubkey"], 16))
            self.assertEqual(spk.hex(), v["expected"]["scriptPubKey"])
            self.assertEqual(control.hex(), v["expected"]["scriptPathControlBlocks"][0])
            self.assertEqual(btc.segwit_address("bc", 1, spk[2:]), v["expected"]["bip350Address"])
            n += 1
        self.assertGreater(n, 0)
        kp = j["keyPathSpending"][0]
        raw = bytes.fromhex(kp["given"]["rawUnsignedTx"])
        version, vins, vouts, lock = _parse_tx(raw)
        spent = [(u["amountSats"], bytes.fromhex(u["scriptPubKey"])) for u in kp["given"]["utxosSpent"]]
        checked = 0
        for s in kp["inputSpending"]:
            ht = s["given"]["hashType"]
            if ht & 0x80 or ht & 3 == 3:
                continue
            sh, msg = btc.sighash_taproot(version, vins, vouts, lock, spent, s["given"]["txinIndex"], ht)
            self.assertEqual("00" + msg.hex(), s["intermediary"]["sigMsg"])  # vector includes the epoch byte
            self.assertEqual(sh.hex(), s["intermediary"]["sigHash"])
            checked += 1
        self.assertGreater(checked, 0)


def _parse_tx(b):
    off = 4
    version = struct.unpack_from("<i", b, 0)[0]
    n, off = rec.read_varint(b, off)
    vins = []
    for _ in range(n):
        txid = b[off:off + 32][::-1].hex(); vout = struct.unpack_from("<I", b, off + 32)[0]
        sl, off2 = rec.read_varint(b, off + 36)
        seq = struct.unpack_from("<I", b, off2 + sl)[0]
        vins.append((txid, vout, seq)); off = off2 + sl + 4
    n, off = rec.read_varint(b, off)
    vouts = []
    for _ in range(n):
        v = struct.unpack_from("<q", b, off)[0]
        sl, off2 = rec.read_varint(b, off + 8)
        vouts.append((v, b[off2:off2 + sl])); off = off2 + sl
    return version, vins, vouts, struct.unpack_from("<I", b, off)[0]


class TestBLS(unittest.TestCase):
    def test_decode_matches_arkworks_affine(self):
        if not os.path.exists(D_OUT):
            self.skipTest("D research outputs missing")
        vk = bls.vk_to_snarkjs(open(os.path.join(D_OUT, "vk.bin"), "rb").read())
        dj = json.load(open(os.path.join(D_OUT, "vk.snarkjs.json")))
        for k in ("vk_alpha_1", "vk_beta_2", "vk_gamma_2", "vk_delta_2", "IC"):
            self.assertEqual(vk[k], dj[k])
        p = bls.proof_to_snarkjs(open(os.path.join(D_OUT, "proof_tx1.bin"), "rb").read())
        pj = json.load(open(os.path.join(D_OUT, "proof_tx1.snarkjs.json")))
        self.assertEqual([p["pi_a"], p["pi_b"], p["pi_c"]], [pj["pi_a"], pj["pi_b"], pj["pi_c"]])

    def test_rejects_bad_points(self):
        g = open(os.path.join(D_OUT, "proof_tx1.bin"), "rb").read() if os.path.exists(D_OUT) else None
        if g is None:
            self.skipTest("no sample proof")
        a = bytearray(g[:48])
        a[0] &= 0x7F  # uncompressed flag
        with self.assertRaises(bls.InvalidPoint):
            bls.decode_g1(bytes(a))
        # find an x on the curve whose point is NOT in the r-subgroup (cofactor != 1)
        x = 5
        while bls.fq_sqrt(x ** 3 + 4) is None:
            x += 1
        enc = bytearray((x).to_bytes(48, "big")); enc[0] |= 0x80
        with self.assertRaises(bls.InvalidPoint):
            bls.decode_g1(bytes(enc))
        self.assertIsNotNone(bls.decode_g1(bytes(enc), check_subgroup=False))
        inf = bytes([0xC0]) + bytes(47)                         # point at infinity: rejected (spec 0.4 V2)
        with self.assertRaises(bls.InvalidPoint):
            bls.decode_g1(inf)


def sample_record(kind=rec.KIND_TRANSFER, nf=(1, 2), **kw):
    fe = lambda x: x.to_bytes(32, "little")
    epk = b"\x02" + secp.G[0].to_bytes(32, "big")
    proof = bytes(192)
    return rec.encode_record(kind, 0, 100, rec.EXPIRY_NONE, [fe(nf[0]), fe(nf[1])], [fe(3), fe(4), fe(5)], epk,
                             [bytes([j]) * 89 for j in range(3)], proof, **kw)


class TestRecord(unittest.TestCase):
    def test_roundtrip_sizes(self):
        self.assertEqual(len(sample_record()), 664)
        self.assertEqual(len(sample_record(rec.KIND_MINT, v_pub_in=5)), 736)
        r = rec.decode_record(sample_record(rec.KIND_BURN, v_pub_out=7, dest=b"\x00\x14" + bytes(20)))
        self.assertEqual((r.kind, r.v_pub_out, len(r.dest)), (rec.KIND_BURN, 7, 22))

    def test_strictness(self):
        raw = sample_record()
        with self.assertRaises(rec.Reject):
            rec.decode_record(raw + b"\x00")                      # trailing byte
        with self.assertRaises(rec.Reject):
            rec.decode_record(raw[:-1])                            # truncated
        bad = bytearray(raw); bad[11:43] = (R).to_bytes(32, "little")
        with self.assertRaises(rec.Reject) as c:
            rec.decode_record(bytes(bad))                          # nf = r (non-canonical)
        self.assertEqual(c.exception.code, "V2_NONCANONICAL")
        nonmin = raw[:-1] + b"\xfd\x00\x00"                        # memo length 0 as non-minimal varint
        with self.assertRaises(rec.Reject):
            rec.decode_record(nonmin)
        with self.assertRaises(rec.Reject):
            rec.decode_record(sample_record(memo=b"x" * 513))
        with self.assertRaises(rec.Reject):
            rec.decode_record(sample_record(rec.KIND_BURN, v_pub_out=1, dest=bytes(81)))
        for b0, code in ((1, "V1_UNKNOWN_VERSION"),):
            x = bytearray(raw); x[0] = b0
            with self.assertRaises(rec.Reject) as c:
                rec.decode_record(bytes(x))
            self.assertEqual(c.exception.code, code)
        x = bytearray(raw); x[1] = 4
        with self.assertRaises(rec.Reject):
            rec.decode_record(bytes(x))

    def test_message_binding(self):
        r = rec.decode_record(sample_record())
        m = rec.message_m(r, rec.MAGIC_REGTEST, bytes(32), bytes(32))
        self.assertEqual(len(m), 4 + 1 + 1 + 32 + 4 + 32 + 4 + 33 + 3 * 89 + 1)
        e0 = rec.ext_hash(m)
        self.assertLess(e0, 1 << 253)
        for i in range(len(m)):  # T32 at the hash level: every byte of M changes ext_hash
            mm = bytearray(m); mm[i] ^= 1
            self.assertNotEqual(rec.ext_hash(bytes(mm)), e0, i)

    def test_envelope(self):
        key = bytes(range(32))
        payload = rec.encode_payload([sample_record(), sample_record(nf=(7, 8))])
        s = rec.build_envelope_script(key, payload)
        self.assertEqual(rec.parse_envelope(s), payload)
        self.assertEqual(len(rec.decode_payload(payload)), 2)
        bad = s[:-1] + b"\x50" + b"\x68"                             # OP_SUCCESS80 byte outside a push
        with self.assertRaises(rec.Reject):
            rec.parse_envelope(bad)
        with self.assertRaises(rec.Reject):
            rec.parse_envelope(s + b"\x00")                          # bytes after OP_ENDIF
        nonmin = s[:36] + b"\x4c\x04PBIT" + s[41:]                  # PUSHDATA1 for a 4-byte push
        with self.assertRaises(rec.Reject):
            rec.parse_envelope(nonmin)
        with self.assertRaises(rec.Reject):
            rec.decode_payload(payload + b"\x00")


class TestMerkle(unittest.TestCase):
    def test_incremental_equals_naive(self):
        from acceptance.reader.ledger import Ledger
        P = Poseidon()
        L = Ledger.__new__(Ledger)
        L.P = P
        L.zeros = [0]
        for k in range(32):
            L.zeros.append(P.h("MT", [L.zeros[k], L.zeros[k]]))
        L.filled, L.leaf_count, L.root = [0] * 32, 0, L.zeros[32]
        leaves = [11, 22, 33, 44, 55]
        for x in leaves:
            L._append(x)
        level = leaves + [0] * (8 - len(leaves))
        for k in range(32):
            if len(level) % 2:
                level.append(L.zeros[k])
            level = [P.h("MT", [level[i], level[i + 1]]) for i in range(0, len(level), 2)]
            if len(level) == 1 and k < 31:
                level = [level[0]]
        self.assertEqual(L.root, level[0])


class TestInputFilter07(unittest.TestCase):
    """spec 0.7 §7.1: only taproot script-path inputs are read."""
    def test_filter(self):
        script = rec.build_envelope_script(b"\x11" * 32, rec.encode_payload([b"x"]))
        cb = (b"\xc0" + b"\x22" * 32).hex()
        p2tr = "5120" + "33" * 32
        p2wsh = "0020" + "33" * 32
        sig = "44" * 64
        self.assertEqual(rec.tapscript_of_input([sig, script.hex(), cb], p2tr), script)
        self.assertEqual(rec.tapscript_of_input([sig, script.hex(), (b"\xc1" + b"\x22" * 64).hex()], p2tr), script)
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex(), cb], p2wsh))           # P2WSH: never read
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex()], p2tr))                # last is not a control block
        self.assertIsNone(rec.tapscript_of_input([sig], p2tr))                              # key path
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex(), cb, "50aa"], p2tr))    # annex
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex(), (b"\xc2" + b"\x22" * 32).hex()], p2tr))  # leaf version
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex(), (b"\xc0" + b"\x22" * 33).hex()], p2tr))  # length
        self.assertIsNone(rec.tapscript_of_input([sig, script.hex(), (b"\xc0" + b"\x22" * 32 * 130).hex()], p2tr))  # k > 128


if __name__ == "__main__":
    unittest.main()
