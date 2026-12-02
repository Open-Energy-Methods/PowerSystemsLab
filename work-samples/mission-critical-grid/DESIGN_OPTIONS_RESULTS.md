# W7 — Design alternative comparison
[Successful native run 46771090962](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/46771090962), job 143084472823, tested head e30c8be278cd445c18b34a0b5e42cd76a34040c5. All 3 option tests, 243 sensitivity load flows and 72 extended nominal load flows passed numerical convergence and power-balance checks. All nine options produced native utility-only max/min 3ph currents at three locations (54 location/case results); neutral-tap independent comparison gates passed. Design violations retained. [Protocol](DESIGN_OPTIONS_PROTOCOL.md), [native summary](DESIGN_OPTIONS_NATIVE_RESULTS.json), [independent arithmetic](ANALYTICAL_DESIGN_SCREEN.json). Full state JSON and environment in workflow artifact.
 
| Option | Voltage violations /27 | Min V pu | Max V pu | Max transformer % | Normal network loss kW | Max LV initial kA |
|---|---:|---:|---:|---:|---:|---:|---:|
| reference | 9 | 0.91951 | 1.02000 | 90.50 | 207.43 | 57.416 |
| fixed_boost | 1 | 0.94705 | 1.03388 | 90.12 | 196.66 | 57.416 |
| hv_50_mva | 6 | 0.92873 | 1.02000 | 89.60 | 192.93 | 58.647 |
| hv_10pct_z | 7 | 0.92649 | 1.02000 | 89.82 | 206.48 | 58.374 |
| lv_3p15_mva | 7 | 0.92572 | 1.02000 | 89.89 | 179.22 | 70.081 |
| cooling_pf_0p98 | 6 | 0.92899 | 1.02000 | 88.67 | 202.38 | 57.416 |
| boost_and_hv50 | 0 | 0.95578 | 1.03651 | 87.07 | 182.99 | 58.647 |
| boost_and_pf | 0 | 0.95621 | 1.03569 | 88.35 | 191.95 | 57.416 |
| boost_hv50_lv315 | 0 | 0.96132 | 1.03667 | 71.03 | 156.53 | 71.925 |

All three combined options also meet the separate 90% transformer target. The predeclared ranking selects boost_hv50_lv315 for maximum worst voltage margin after flags/90% target. All 72 extended nominal states pass the bounded voltage/loading screen; min 0.985914 pu, max 1.015839 pu, max transformer 66.8134%. The independent grouped radial calculation reproduces this result and the original nominal worst voltage, and indicates that both other combined options also pass all five symmetry classes representing 72 nominal states under the identical feeder assumption. The latter is not a native full outage rerun.

The independent analytic and native summary metrics agree across all nine options: worst abs min voltage difference 2.476e-11 pu, max voltage difference 7.394e-14 pu, max transformer loading difference 8.618e-9 percentage points, nominal network loss difference 6.180e-13 MW. Counts of voltage violations and >90% target match. This is aggregate comparison, not executed per-state cross-check of the Python companion script.

## Engineering recommendation
Retain boost_and_pf as the first capacity-preserving alternative for further study: 40/2.5 MVA, synthetic fixed -2.5% HV ratio change, cooling PF .98. Nominal cooling Q reduction 1.530073 Mvar at fixed 5.44 MW demand; this is a load-PF assumption, not capacitor sizing or VFD specification. It achieves 0.956213 pu worst voltage and 88.3505% max transformer loading in the representative sensitivity matrix. Native equivalent-source max LV fault current 57.416 kA, unchanged from baseline for this calculation. No actual tap fault impact established. By contrast boost_hv50_lv315 improves voltage margin and loss but 71.925 kA initial LV fault exceeds hypothetical 65 kA comparison. It also changes full-rated 20 kV incomer current and 400 V transformer current. No cost or lifecycle optimum claimed. Do not select real equipment before current and thermal duty, harmonics, inrush, grounding, cable data, actual tap control and site constraints are assessed. Full W4/W5 and design qualification remain open. No source/assumptions baseline changed.
