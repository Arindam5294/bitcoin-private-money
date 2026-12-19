| config | variante | top-1 | round trip | pagamenti | AS eff. | AS ideale | cal_pi |
|---|---|---:|---:|---:|---:|---:|---:|
| R0_ref_relayer mu=600 | orig_unmodified | 37.2% | 69.5% | 14.8% | 71 | 615 |  |
| R0_ref_relayer mu=600 | patched_defaults | 37.2% | 69.5% | 14.8% | 71 | 615 | 0.9297 |
| R0_ref_relayer mu=600 | fixFpPi | 37.2% | 69.4% | 14.8% | 72 | 615 | 0.9049 |
| R0_ref_relayer mu=600 | fixFpPi+priorSum | 37.2% | 70.1% | 14.4% | 67 | 615 | 0.9049 |
| R6_combined mu=600 | orig_unmodified | 11.4% | 20.3% | 3.5% | 145 | 665 |  |
| R6_combined mu=600 | patched_defaults | 11.4% | 20.3% | 3.5% | 145 | 665 | 0.2487 |
| R6_combined mu=600 | fixFpPi | 11.4% | 21.4% | 2.4% | 148 | 665 | 0 |
| R6_combined mu=600 | fixFpPi+priorSum | 12.8% | 24.2% | 2.5% | 150 | 665 | 0 |
| R6_combined mu=600 | pFpDest0.9_orig | 21.5% | 39.7% | 4.5% | 96 | 656 | 0.9306 |
| R6_combined mu=600 | pFpDest0.9_fixFpPi | 21.5% | 39.7% | 4.4% | 97 | 656 | 0.9062 |
| R6_combined mu=21600 | orig_unmodified | 5.0% | 9.4% | 1.1% | 260 | 689 |  |
| R6_combined mu=21600 | patched_defaults | 5.0% | 9.4% | 1.1% | 260 | 689 | 0.2544 |
| R6_combined mu=21600 | fixFpPi | 5.1% | 9.9% | 0.8% | 266 | 689 | 0 |
| R6_combined mu=21600 | fixFpPi+priorSum | 6.1% | 10.9% | 1.8% | 264 | 689 | 0 |
| R6_combined mu=21600 | pFpDest0.9_orig | 9.7% | 18.2% | 1.7% | 199 | 690 | 0.9276 |
| R6_combined mu=21600 | pFpDest0.9_fixFpPi | 9.7% | 18.2% | 1.7% | 202 | 690 | 0.9021 |
