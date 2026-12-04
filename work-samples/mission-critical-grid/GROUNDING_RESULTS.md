# GroundingLab initial verification results
[Native run 47118942874](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/47118942874), job 144297465302, tested head 21188b59a82230898c33499aff5668d007fba4b0. Ran 7 tests in 0.005s. All 18 campus utility-fed LL and 12 separate synthetic source/line native comparisons passed; 112 local scenario phase-domain comparisons passed. Max relative native error 1.1542176978641108e-14, max normalized phase error 5.463964498059323e-15. [Full state artifact](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/47118942874/artifacts/15727385907), [log-derived summary](GROUNDING_NATIVE_RESULTS.json), [protocol](GROUNDING_PROTOCOL.md).
 
| Location | Maximum LL (kA) | Minimum LL (kA) |
|---|---:|---:|
| 20 kV main bus | 8.357 | 6.820 |
| 20 kV feeder end | 8.003 | 6.544 |
| 400 V transformer terminals | 49.723 | 40.441 |
 
| Hypothetical location | Neutral resistor ohm | Minimum-case bolted AG current A | Resistor power kW |
|---|---:|---:|---:|
| feeder | 0 | 4596.770 | 0.000 |
| feeder | 10 | 1047.147 | 10965.167 |
| feeder | 40 | 282.776 | 3198.480 |
| lv | 0 | 48936.311 | 0.000 |
| lv | 0.01 | 18095.465 | 3274.458 |
| lv | 0.05 | 4086.036 | 834.785 |
| lv | 0.2 | 1035.408 | 214.414 |
 
Key finding: solidly grounded LV local equivalent produces 48.936 kA AG vs 46.697 kA 3ph in minimum case. Independent local arithmetic in Python also gives maximum-case AG 60.060 kA vs 57.416 kA 3ph under the same hypothetical Z0. A three-phase-only duty screen need not bound every phase fault. Resistance grounding strongly reduces current, but alters detectability and introduces resistor energy/voltage constraints. No resistor selected, no CT/relay pickup or protection clearing times approved. Neutral power is modeled I^2 R at the initial symmetrical current, not time-integrated energy or actual thermal rating. No network capacitance, touch/step potential, return-path detail, zero-sequence transformer native validation, arc or transient behavior. Full site grounding design requires manufacturer Z0 and vector groups, utility zero sequence, cable/sheath/PE and earthing data; no real facility affiliation. 
