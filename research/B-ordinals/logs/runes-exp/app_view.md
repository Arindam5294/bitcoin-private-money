| S00-split | v0:K1(Alice)=0 v1:K1(Alice)=0 v2:K1(Alice)=0 v3:K1(Alice)=0 v4:K1(Alice)=0 v5:K1(Alice)=0 v6:K1(Alice)=0 v7:K1(Alice)=0 v8:K1(Alice)=0 v9:K1(Alice)=0 v10:K1(Alice)=0 v11:K1(Alice)=0 v12:K1(Alice)=0 v13:K1(Alice)=0 v14:K1(Alice)=0 v15:K1(Alice)=0 | - |
| S01a-baseline-pointer | v0:K2(Bob)=37 v1:K1(Alice)=63 | - |
| S01b-baseline-no-pointer | v0:K2(Bob)=100 v1:K1(Alice)=0 | - |
| S02-second-opreturn-appdata | v1:K2(Bob)=37 v2:K1(Alice)=63 | vout0:PBIT-note(64B) |
| S03-unknown-odd-tag | v0:K2(Bob)=37 v1:K1(Alice)=63 | vout2:tag33x2 |
| S04-unknown-even-tag | v0:K2(Bob)=0 v1:K1(Alice)=0 | - |
| S05-trailing-ints-after-edicts | v0:K2(Bob)=0 v1:K1(Alice)=0 | - |
| S06-raw-bytes-appended | v0:K2(Bob)=0 v1:K1(Alice)=0 | - |
| S07-opcode-in-runestone | v0:K2(Bob)=0 v1:K1(Alice)=0 | - |
| S08a-two-runestones-valid-first | v0:K2(Bob)=37 v1:K1(Alice)=63 | - |
| S08b-two-runestones-invalid-first | v0:K2(Bob)=0 v1:K1(Alice)=0 | - |
| S09-edict-to-appdata-opreturn | v1:K1(Alice)=63 | vout0:PBIT-note(32B) |
| S10-pointer-to-opreturn | v0:K2(Bob)=37 v2:K1(Alice)=0 | vout1:PBIT-note(32B) |
| S12-only-opreturn-outputs |  | vout0:PBIT-note(64B) |
| S14a-naive-pool-deposit | v0:K3(pool)=0 v2:K1(Alice)=0 | vout1:PBIT-note(32B) |
| S14b-pool-key-spends-out-of-protocol | v0:K2(Bob)=100 v1:K1(Alice)=0 | - |
| S13a-mint-with-odd-appdata | v0:K1(Alice)=0 v1:K1(Alice)=0 | vout2:tag33x1 |
| S13b-mint-in-cenotaph | v0:K1(Alice)=0 v1:K1(Alice)=0 | - |
| S11a-inscription-plus-runestone | v0:K2(Bob)=37 v1:K1(Alice)=63 | inscription(input0,metaprotocol=privatebit-test) |
| S11b-inscription-no-runestone | v0:K2(Bob)=100 v1:K1(Alice)=0 | inscription(input0,metaprotocol=privatebit-test) |
