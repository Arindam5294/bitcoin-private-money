// F acceptance: Groth16 verification with snarkjs 0.8.0 (JS, ffjavascript) — NOT arkworks.
// Usage: node snarkjs_verify.cjs <input.json>
// input: {"vk": <snarkjs vk json>, "items": [{"public": [dec strings], "proof": <snarkjs proof json>}, ...]}
// output (stdout): JSON array of booleans, one per item.
// snarkjs location: env SNARKJS_MAIN, default = D's local install (read-only use, version pinned 0.8.0).
const fs = require("fs");
const path = require("path");
const main = process.env.SNARKJS_MAIN ||
  path.resolve(__dirname, "../../research/D-crypto/bench/circom/node_modules/snarkjs/build/main.cjs");
const pkg = JSON.parse(fs.readFileSync(path.join(path.dirname(main), "..", "package.json"), "utf8"));
if (pkg.version !== "0.8.0") { console.error(`snarkjs version ${pkg.version} != 0.8.0`); process.exit(3); }
const snarkjs = require(main);
const quiet = { debug() {}, info() {}, warn() {}, error() {} };
(async () => {
  const inp = JSON.parse(fs.readFileSync(process.argv[2], "utf8"));
  const out = [];
  for (const it of inp.items) {
    let ok = false;
    try { ok = await snarkjs.groth16.verify(inp.vk, it.public, it.proof, quiet); } catch (e) { ok = false; }
    out.push(ok === true);
  }
  process.stdout.write(JSON.stringify(out));
  process.exit(0);
})().catch((e) => { console.error(String(e)); process.exit(2); });
