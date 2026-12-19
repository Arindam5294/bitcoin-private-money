#!/usr/bin/env python3
"""Agent E regtest experiments (Bitcoin Core v32.1, regtest only).

E1  OP_CAT (0x7e) in a tapleaf is OP_SUCCESS126: consensus-valid anyone-can-spend,
    rejected only by mempool policy. Shows OP_CAT is not an active opcode.
E2  HTLC (hashlock+CSV) taproot: claim with preimage vs CSV refund; vsize and
    what the witness reveals (preimage on chain).
E3  Federation-style custody: multi_a(11 of 15) vs emergency multi_a(2 of 3)+older(4032).
E4  Ark-style VTXO script (Arkade NewDefaultVtxoScript shape):
    leaf A = owner after CSV; leaf B = owner+server 2-of-2.

No private key, seed or preimage-generating secret is written to the log except
the HTLC preimage, which is public by construction once the claim confirms.
"""
import hashlib, json, re, subprocess, sys, base64, os, time

DATADIR = "research/B-ordinals/regtest"
CLI = ["bitcoin-cli", "-regtest", f"-datadir={DATADIR}", "-rpcport=18502"]
NUMS = "50929b74c1a04954b78b4b6035e97a5e078a5a0f28ec96d547bfee9ace803ac0"


def cli(*args, wallet=None, raw=False):
    cmd = list(CLI)
    if wallet:
        cmd.append(f"-rpcwallet={wallet}")
    cmd += [a if isinstance(a, str) else json.dumps(a) for a in args]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"{args[0]} failed: {r.stderr.strip()}")
    out = r.stdout.strip()
    if raw:
        return out
    try:
        return json.loads(out)
    except json.JSONDecodeError:
        return out


def log(*a):
    print(*a, flush=True)

# ---------------- minimal secp256k1 / BIP340-341 helpers (own code) -------------
P = 2**256 - 2**32 - 977
N = 0xFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141
G = (0x79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798,
     0x483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8)

def padd(a, b):
    if a is None: return b
    if b is None: return a
    if a[0] == b[0] and a[1] != b[1]: return None
    if a == b:
        l = 3 * a[0] * a[0] * pow(2 * a[1], P - 2, P) % P
    else:
        l = (b[1] - a[1]) * pow(b[0] - a[0], P - 2, P) % P
    x = (l * l - a[0] - b[0]) % P
    return (x, (l * (a[0] - x) - a[1]) % P)

def pmul(k, pt):
    r = None
    while k:
        if k & 1: r = padd(r, pt)
        pt = padd(pt, pt); k >>= 1
    return r

def lift_x(x):
    y2 = (pow(x, 3, P) + 7) % P
    y = pow(y2, (P + 1) // 4, P)
    if y * y % P != y2: raise ValueError("not on curve")
    return (x, y if y % 2 == 0 else P - y)

def thash(tag, msg):
    t = hashlib.sha256(tag.encode()).digest()
    return hashlib.sha256(t + t + msg).digest()

def cs(n):
    if n < 0xfd: return bytes([n])
    if n <= 0xffff: return b"\xfd" + n.to_bytes(2, "little")
    return b"\xfe" + n.to_bytes(4, "little")

# ---------------- helpers ---------------------------------------------------
def desc_with_checksum(d):
    return d + "#" + cli("getdescriptorinfo", d)["checksum"]

def new_wallet(name):
    try:
        cli("createwallet", name)
    except RuntimeError as e:
        if "already exists" in str(e):
            cli("loadwallet", name)
        else:
            raise

def account_keys(wallet):
    """Return (tprv_with_origin, tpub_with_origin) for the BIP86 account of a fresh wallet.
    Values stay in memory; never logged."""
    priv = cli("listdescriptors", True, wallet=wallet)["descriptors"]
    pub = cli("listdescriptors", False, wallet=wallet)["descriptors"]
    dp = [d["desc"] for d in priv if d["desc"].startswith("tr(") and "/0/*" in d["desc"]][0]
    du = [d["desc"] for d in pub if d["desc"].startswith("tr(") and "/0/*" in d["desc"]][0]
    # private form: tr(tprv.../86h/1h/0h/0/*) ; public form: tr([fp/86h/1h/0h]tpub.../0/*)
    kp = re.match(r"tr\((tprv[^/]+/86h/1h/0h)/0/\*\)", dp).group(1)
    ku = re.match(r"tr\((\[[^\]]+\][^/]+)/0/\*\)", du).group(1)
    return kp, ku

def import_desc(wallet, desc):
    d = desc_with_checksum(desc)
    r = cli("importdescriptors", [{"desc": d, "timestamp": "now", "active": False,
                                    "range": [0, 3], "internal": False}], wallet=wallet)
    if not r[0]["success"]:
        raise RuntimeError(f"import failed: {r}")
    return d

def first_address(desc):
    return cli("deriveaddresses", desc_with_checksum(desc), [0, 0])[0]

def fund(addr, btc):
    txid = cli("sendtoaddress", addr, btc, wallet="miner")
    cli("generatetoaddress", 1, MINER_ADDR)
    tx = cli("getrawtransaction", txid, True)
    vout = [o["n"] for o in tx["vout"] if o["scriptPubKey"].get("address") == addr][0]
    return txid, vout, int(round(tx["vout"][vout]["value"] * 1e8))

def psbt_add_sha256_preimage(psbt_b64, preimage):
    """Insert PSBT_IN_SHA256 (0x0b) into the first input map (works for PSBT v0 and v2)."""
    raw = bytearray(base64.b64decode(psbt_b64))
    assert raw[:5] == b"psbt\xff"
    i = 5
    def read_cs(i):
        b = raw[i]
        if b < 0xfd: return b, i + 1
        if b == 0xfd: return int.from_bytes(raw[i+1:i+3], "little"), i + 3
        if b == 0xfe: return int.from_bytes(raw[i+1:i+5], "little"), i + 5
        return int.from_bytes(raw[i+1:i+9], "little"), i + 9
    def skip_map(i):
        while True:
            kl, i = read_cs(i)
            if kl == 0: return i  # i points after the 0x00 separator
            i += kl
            vl, i = read_cs(i)
            i += vl
    i = skip_map(i)              # global map
    j = skip_map(i) - 1          # position of first input map separator
    key = b"\x0b" + hashlib.sha256(preimage).digest()
    pair = cs(len(key)) + key + cs(len(preimage)) + preimage
    raw[j:j] = pair
    return base64.b64encode(bytes(raw)).decode()

def spend_and_measure(label, wallet, txid, vout, amount, dest, sequence=0xfffffffd,
                      preimage=None, mine_before=0):
    if mine_before:
        cli("generatetoaddress", mine_before, MINER_ADDR)
    fee = 2000
    psbt = cli("createpsbt", [{"txid": txid, "vout": vout, "sequence": sequence}],
               [{dest: f"{(amount - fee) / 1e8:.8f}"}], 0, True, 2, 0)
    psbt = cli("walletprocesspsbt", psbt, False, wallet=wallet)["psbt"]   # update only
    if preimage is not None:
        psbt = psbt_add_sha256_preimage(psbt, preimage)
    res = cli("walletprocesspsbt", psbt, True, "DEFAULT", True, True, wallet=wallet)
    if not res.get("complete"):
        log(f"[{label}] PSBT incomplete")
        return None
    hexx = res["hex"]
    tma = cli("testmempoolaccept", [hexx])[0]
    if not tma["allowed"]:
        log(f"[{label}] testmempoolaccept REJECT: {tma.get('reject-reason')}")
        return None
    sent = cli("sendrawtransaction", hexx)
    cli("generatetoaddress", 1, MINER_ADDR)
    d = cli("getrawtransaction", sent, True)
    wit = d["vin"][0]["txinwitness"]
    log(f"[{label}] txid={sent} vsize={d['vsize']} weight={d['weight']} "
        f"witness_items={len(wit)} witness_item_sizes={[len(w)//2 for w in wit]}")
    return d

# ---------------- main --------------------------------------------------------
if __name__ == "__main__":
    info = cli("getblockchaininfo")
    if info["chain"] != "regtest":
        sys.exit("NOT REGTEST - abort")
    log(f"# chain={info['chain']} start_height={info['blocks']} core={cli('getnetworkinfo')['subversion']}")
    log(f"# utc={time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())}")

    new_wallet("miner")
    MINER_ADDR = cli("getnewaddress", wallet="miner")
    if True:  # B: always fund the fresh miner wallet (chain already > 110)
        cli("generatetoaddress", 110, MINER_ADDR)

    # ---------------- E1: OP_CAT is OP_SUCCESS126 ----------------
    log("\n## E1 OP_CAT (0x7e) tapleaf")
    leaf = bytes([0x7e])                          # script: OP_CAT
    Pk = lift_x(int(NUMS, 16))
    leaf_hash = thash("TapLeaf", bytes([0xc0]) + cs(len(leaf)) + leaf)
    t = int.from_bytes(thash("TapTweak", Pk[0].to_bytes(32, "big") + leaf_hash), "big")
    Q = padd(Pk, pmul(t, G))
    qx = Q[0].to_bytes(32, "big").hex()
    control = bytes([0xc0 | (Q[1] & 1)]) + Pk[0].to_bytes(32, "big")
    addr = cli("deriveaddresses", desc_with_checksum(f"rawtr({qx})"))[0]
    txid, vout, amt = fund(addr, 0.001)
    dest_spk = bytes.fromhex(cli("getaddressinfo", MINER_ADDR, wallet="miner")["scriptPubKey"])
    tx = (b"\x02\x00\x00\x00" + b"\x00\x01" + b"\x01" + bytes.fromhex(txid)[::-1]
          + vout.to_bytes(4, "little") + b"\x00" + (0xfffffffd).to_bytes(4, "little")
          + b"\x01" + (amt - 1000).to_bytes(8, "little") + cs(len(dest_spk)) + dest_spk
          + b"\x02" + cs(len(leaf)) + leaf + cs(len(control)) + control
          + b"\x00\x00\x00\x00")
    rawhex = tx.hex()
    tma = cli("testmempoolaccept", [rawhex])[0]
    log(f"[E1] testmempoolaccept allowed={tma['allowed']} reason={tma.get('reject-reason')}")
    blk = cli("generateblock", MINER_ADDR, [rawhex])
    b = cli("getblock", blk["hash"])
    log(f"[E1] generateblock (consensus only) hash={blk['hash']} txs_in_block={len(b['tx'])} "
        f"spend_included={any(True for x in b['tx'] if x != b['tx'][0])}")
    log("[E1] => a witness with NO signature and NO data spends an output whose only leaf is OP_CAT: "
        "consensus treats it as anyone-can-spend; only policy (non-mandatory flag) blocks relay.")

    # ---------------- parties ----------------
    for w in ["alice", "bob", "server", "fed", "emerg"]:
        new_wallet(w)
    KA = account_keys("alice"); KB = account_keys("bob"); KS = account_keys("server")
    KF = account_keys("fed"); KE = account_keys("emerg")

    # ---------------- E2: HTLC ----------------
    log("\n## E2 HTLC tr(NUMS,{and_v(v:pk(B),sha256(H)), and_v(v:pk(A),older(10))})")
    preimage = hashlib.sha256(b"agent-E-regtest-htlc-public-demo").digest()  # demo, public
    H = hashlib.sha256(preimage).hexdigest()
    tmpl = "tr(%s,{and_v(v:pk(%s/0/*),sha256(%s)),and_v(v:pk(%s/0/*),older(10))})"
    d_bob = tmpl % (NUMS, KB[0], H, KA[1])      # bob private, alice public
    d_alice = tmpl % (NUMS, KB[1], H, KA[0])    # alice private, bob public
    d_pub = tmpl % (NUMS, KB[1], H, KA[1])
    import_desc("bob", d_bob); import_desc("alice", d_alice)
    a_htlc = first_address(d_pub)
    log(f"[E2] htlc address={a_htlc}")
    t1 = fund(a_htlc, 0.01)
    d = spend_and_measure("E2 claim(preimage,Bob)", "bob", *t1, cli("getnewaddress", wallet="bob"),
                          preimage=preimage)
    if d:
        wit = d["vin"][0]["txinwitness"]
        log(f"[E2] preimage visible in witness: {preimage.hex() in wit} (sha256 = {H})")
    t2 = fund(a_htlc, 0.01)
    spend_and_measure("E2 refund-too-early(Alice,seq=10,0 blocks)", "alice", *t2,
                      cli("getnewaddress", wallet="alice"), sequence=10)
    spend_and_measure("E2 refund(Alice,CSV10)", "alice", *t2, cli("getnewaddress", wallet="alice"),
                      sequence=10, mine_before=10)

    # ---------------- E2b: plain key-path P2TR spend (what an adaptor-signature swap looks like) ----
    log("\n## E2b key-path P2TR spend (cooperative / adaptor-signature case looks like this)")
    a_kp = cli("getnewaddress", wallet="alice")
    t3 = fund(a_kp, 0.01)
    spend_and_measure("E2b keypath(Alice)", "alice", *t3, cli("getnewaddress", wallet="bob"))

    # ---------------- E3: federation 11-of-15 / emergency 2-of-3 after 4032 ----------------
    log("\n## E3 tr(NUMS,{multi_a(11,F0..F14), and_v(v:multi_a(2,E0,E1,E2),older(4032))})")
    fk_priv = ",".join(f"{KF[0]}/{i}/*" for i in range(15))
    fk_pub = ",".join(f"{KF[1]}/{i}/*" for i in range(15))
    ek_priv = ",".join(f"{KE[0]}/{i}/*" for i in range(3))
    ek_pub = ",".join(f"{KE[1]}/{i}/*" for i in range(3))
    tm = "tr(%s,{multi_a(11,%s),and_v(v:multi_a(2,%s),older(4032))})"
    import_desc("fed", tm % (NUMS, fk_priv, ek_pub))
    import_desc("emerg", tm % (NUMS, fk_pub, ek_priv))
    a_fed = first_address(tm % (NUMS, fk_pub, ek_pub))
    t4 = fund(a_fed, 0.05)
    spend_and_measure("E3 federation 11-of-15 peg-out input", "fed", *t4, cli("getnewaddress", wallet="bob"))
    t5 = fund(a_fed, 0.05)
    spend_and_measure("E3 emergency 2-of-3 too early", "emerg", *t5, cli("getnewaddress", wallet="bob"),
                      sequence=4032)
    spend_and_measure("E3 emergency 2-of-3 after 4032 blocks", "emerg", *t5,
                      cli("getnewaddress", wallet="bob"), sequence=4032, mine_before=4032)

    # ---------------- E4: Ark-style VTXO ----------------
    log("\n## E4 Arkade-shaped VTXO tr(NUMS,{and_v(v:pk(Owner),older(144)), and_v(v:pk(Owner),pk(Server))})")
    tv = "tr(%s,{and_v(v:pk(%s/1/*),older(144)),and_v(v:pk(%s/1/*),pk(%s/1/*))})"
    import_desc("alice", tv % (NUMS, KA[0], KA[0], KS[1]))   # owner alone
    import_desc("server", tv % (NUMS, KA[1], KA[1], KS[0]))
    a_v = first_address(tv % (NUMS, KA[1], KA[1], KS[1]))
    t6 = fund(a_v, 0.002)
    spend_and_measure("E4 owner-alone exit leaf before CSV", "alice", *t6, cli("getnewaddress", wallet="alice"),
                      sequence=144)
    spend_and_measure("E4 owner-alone exit leaf after CSV144", "alice", *t6,
                      cli("getnewaddress", wallet="alice"), sequence=144, mine_before=144)
    log(f"\n# end_height={cli('getblockcount')}")
