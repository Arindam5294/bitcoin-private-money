//! Test deployment helper for the regtest scenario (C). NOT part of the wallet binary.
//!
//!   keys <out_dir> <seed_hex32>      INSECURE single-party Groth16 setup -> pk.bin, vk.bin;
//!                                    prints vk_id, then pk_sha256 (spec 0.7 §8.5.10)
//!   pk-sha256 <pk.bin>               pk_sha256 of a saved proving key (for a manifest made before Δ7)
//!   manifest <out.json> <activation_height> <issuer_xonly_hex> <vk_sha256_hex> <vk_inscription_id>
//!            <poseidon_params_sha256_hex> <spec_sha256_hex> <pk_sha256_hex>
//!                                    canonical manifest JSON (spec §9) via pbit-core Manifest::canonical_json;
//!                                    prints it, then its SHA256 (the deployment's `manifest_sha256` pin)
use anyhow::{bail, Context, Result};
use bitcoin::hashes::Hash;
use pbit_core::manifest::{AssetInfo, Manifest, VkEntry};
use std::path::PathBuf;

fn main() -> Result<()> {
    let a: Vec<String> = std::env::args().skip(1).collect();
    match a.first().map(String::as_str) {
        Some("keys") if a.len() == 3 => {
            let out = PathBuf::from(&a[1]);
            let seed: [u8; 32] = hex::decode(&a[2])?.try_into().map_err(|_| anyhow::anyhow!("seed must be 32 bytes"))?;
            std::fs::create_dir_all(&out)?;
            let k = pbit_circuit::setup_insecure_single_party(seed);
            pbit_circuit::pk_save(&k.pk, &out.join("pk.bin"))?;
            std::fs::write(out.join("vk.bin"), pbit_circuit::vk_to_bytes(&k.vk))?;
            println!("{}", hex::encode(pbit_circuit::vk_id(&k.vk)));
            println!("{}", hex::encode(pbit_circuit::pk_sha256(&k.pk)));
        }
        Some("pk-sha256") if a.len() == 2 => {
            let pk = pbit_circuit::pk_load(&PathBuf::from(&a[1]))?;
            println!("{}", hex::encode(pbit_circuit::pk_sha256(&pk)));
        }
        Some("manifest") if a.len() == 9 => {
            let m = Manifest {
                activation_height: a[2].parse().context("activation height")?,
                anchor_window: 2016,
                asset: AssetInfo { decimals: 0, issuer_xonly: a[3].clone(), name: "PBIT-TEST".into(), supply_cap: 21_000_000 },
                min_carrier_feerate: 1,
                network: "regtest".into(),
                poseidon_params_sha256: a[6].clone(),
                protocol: "PBIT".into(),
                spec_sha256: a[7].clone(),
                version: 0,
                vks: vec![VkEntry { index: 0, system: "groth16-bls12-381/arkworks-0.6/R_transfer-v0.1".into(), vk_sha256: a[4].clone(), vk_inscription: a[5].clone(), pk_sha256: a[8].clone() }],
            };
            let json = m.canonical_json();
            std::fs::write(&a[1], &json)?;
            println!("{json}");
            println!("{}", bitcoin::hashes::sha256::Hash::hash(json.as_bytes()));
        }
        _ => bail!("usage: keys <out_dir> <seed_hex32> | pk-sha256 <pk.bin> | manifest <out.json> <activation> <issuer_xonly> <vk_sha256> <vk_inscription> <poseidon_sha256> <spec_sha256> <pk_sha256>"),
    }
    Ok(())
}
