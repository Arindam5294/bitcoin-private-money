"""Minimal bitcoind JSON-RPC client (cookie auth), Python 3.9 stdlib only. Refuses non-regtest nodes."""
import base64
import http.client
import json
import os
from decimal import Decimal


class RPCError(Exception):
    pass


class RPC:
    def __init__(self, port: int, datadir: str, wallet: str = None, host: str = "127.0.0.1"):
        cookie = open(os.path.join(datadir, "regtest", ".cookie")).read().strip()
        self.auth = "Basic " + base64.b64encode(cookie.encode()).decode()
        self.host, self.port, self.wallet = host, port, wallet
        self._id = 0

    def call(self, method, *params, wallet=None):
        self._id += 1
        body = json.dumps({"jsonrpc": "1.0", "id": self._id, "method": method, "params": list(params)}, default=str)
        path = "/" if not (wallet or self.wallet) else "/wallet/" + (wallet or self.wallet)
        conn = http.client.HTTPConnection(self.host, self.port, timeout=600)
        conn.request("POST", path, body, {"Authorization": self.auth, "Content-Type": "application/json"})
        resp = conn.getresponse()
        data = json.loads(resp.read(), parse_float=Decimal)
        conn.close()
        if data.get("error"):
            raise RPCError("%s: %s" % (method, data["error"]))
        return data["result"]

    def assert_regtest(self):
        chain = self.call("getblockchaininfo")["chain"]
        if chain != "regtest":
            raise SystemExit("FATAL: node chain=%s, expected regtest" % chain)
