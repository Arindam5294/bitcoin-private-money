# 03 — Experimental private collection

Status: idea to study after v0 is closed. Regtest only, synthetic assets. Not scheduled.

## Goal

An Ordinals collection whose artwork is public (parent/child inscriptions, provenance anyone can check) while ownership is held as notes in the PBIT pool. A trade between two holders settles in one Bitcoin transaction, with both legs private: the item going one way and the payment going the other.

## What v0 already gives

- The circuit uses one hidden `asset` witness for every input and output note (C3, C8). TRANSFER has `asset_pub = 0`. On chain, moving a one-of-one item looks the same as a payment.
- A batch in one envelope is accepted all or nothing.
- `expiry_height` is part of M and bound to the proof through `ext_hash`.
- An integer value of 1 cannot be split, so a note with `v = 1` can only move whole.

## Changes needed

Spec and reader only. No circuit change is expected, so the choice between Groth16 and Halo2 is unaffected.

1. **Several assets in one pool.** One asset per item, for example `asset_id = int_LE(SHA256("PBIT/v0/asset" ‖ manifest_id_bytes ‖ u32 item_index)) mod r`, with `supply_cap = 1` and MINT signed by the collection issuer key. The `asset_hint` field in the note plaintext was reserved for this.
2. **Binding the two legs.** Both parties first exchange the nullifiers and output commitments of their leg. Each computes `swap_id = SHA256("PBIT/v0/swap" ‖ sorted nf ‖ sorted cm)` over both legs and puts it in its own M. New reader rule: a record that carries `swap_id` is valid only if the same envelope holds a second record, and the public `nf`/`cm` of the two records hash to that `swap_id`. Removing `swap_id` changes M, so the proof no longer verifies. Without this rule, whoever receives the other party's leg could publish it alone and take the item without paying.
3. **Wallet.** The offer and the acceptance travel off chain (a file or a QR code). Use a short `expiry_height`: whoever holds both legs has a free option to publish or not until expiry, or until the other party spends the note.

## Out of scope

Making inscriptions that already exist private. Bitcoin has no covenants, so this needs either a custodian or a one-way burn that the reader would have to verify through sat tracking.

## Before claiming anything is new

- SHORD (Shielded Ordinals) is on mainnet with private ownership of unique pieces (`research/B-ordinals/projects.csv`).
- Tacit runs a native shielded pool.

Check in their code whether either one settles the payment leg privately, in the same transaction.
