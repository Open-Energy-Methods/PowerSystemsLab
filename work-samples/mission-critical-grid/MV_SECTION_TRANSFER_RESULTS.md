# MV section transfer: verified synthetic RMS screen
[Protocol](MV_SECTION_TRANSFER_PROTOCOL.md) · [Model](mv_section_transfer.py) · [Compact numerical evidence](MV_SECTION_TRANSFER_NATIVE_RESULTS.json)

[CI run 50189076844](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/50189076844), tested commit 5f6a12144de478955990cbfb433bd9e2788f1368; full 2304 rows, traces and environment in [artifact 17179820847](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/50189076844/artifacts/17179820847) (expires per Actions retention). Local reproduction on Python 3.12.16, NumPy 2.3.5, SciPy 1.17.0. CI log independently confirms 7 tests, 1562/2304 passes, 0 stops and identical timestep results. Compact archive derived from local run.

## Results
Proposed 6 × 2 MW in two independent 3-unit MV sections, 4 × 3.15 MVA / 8% transformers, two 1.5 MW IT blocks, one selected transformer per block. Model assumes instantaneous fault isolation, immediate charger inhibition, pre-energised alternate transformer and prescribed finite dead-feed delay. The surviving bank starts carrying its original load, then takes failed-block AC load asymmetrically. Prescribed UPS battery/rectifier sharing and cooling restoration are not physical service continuity models.

1562/2304 pass (67.8%); 742 fail, no invalid-root or frequency validity stops. Frequency transient violations in 544 cases and 60 s settling violations in 374 (overlap). No other flag triggered at nominal assumed resource budgets. 24/72 policy-delay combinations pass every sampled electrical/resource corner. No failure probabilities or real transfer reliability are inferred.

### Fastest passing policy at each delay
All chosen optima have parallel 3 s UPS rectifier and 2 s cooling ramps. Full restoration is time from section loss to 100% scheduled AC IT rectifier and cooling, not recharge completion. Per group, 32 synthetic electrical variants.
| Assumed alternate-feed delay | Recharge | Passes | Full restore (s) | Battery (kWh) | Cooling deficit (equiv. s) | Worst nadir (Hz) | Min energized LV (pu) |
|---:|---|---:|---:|---:|---:|---:|---:|
| 0.25 | inhibit | 32/32 | 3.25 | 0.763 | 1.25 | 49.008346 | 0.972070 |
| 0.25 | resume | 32/32 | 3.25 | 0.763 | 1.25 | 49.008346 | 0.972070 |
| 1 | inhibit | 32/32 | 4 | 1.090 | 2 | 49.007704 | 0.971995 |
| 1 | resume | 32/32 | 4 | 1.090 | 2 | 49.007704 | 0.971995 |
| 3 | inhibit | 32/32 | 6 | 1.961 | 4 | 49.033859 | 0.971887 |
| 3 | resume | none robust | — | — | — | — | — |

At 3 s delay and 3 s parallel walk-in with recharge resumed, 24/32 pass; all eight failures are final frequency just below the 49.95 Hz recovery bound (worst 49.948248 Hz at 60 s), NOT an additional transient frequency violation or insufficient capacity. Resume rules should be assessed against explicit recovery requirements; the 60 s horizon is a new screening assumption, not a normative recovery-time requirement. The preceding 90 s study used a different time window. No inference about eventual settling from this run. Full recharge demand retains 0.951307 MW available active reserve at 95% derate, consistent with PR13 static screen; charge inhibited retains 1.336225 MW.

### Margin matters more than earliest restore
Across all three transfer delays (96 cases per policy; recharge inhibited):
| Walk-in (s) | Order | Passes | Worst nadir (Hz) | Max full restoration (s) | Max battery (kWh) | Max cooling deficit (s) |
|---:|---|---:|---:|---:|---:|---:|
| 0 | parallel | 48/96 | 47.809531 | 5 | 1.308 | 4 |
| 1 | parallel | 52/96 | 48.081528 | 5 | 1.525 | 4 |
| 3 | parallel | 96/96 | 49.007704 | 6 | 1.961 | 4 |
| 3 | UPS first | 96/96 | 49.208263 | 8 | 1.961 | 7 |
| 6 | parallel | 96/96 | 49.257912 | 9 | 2.615 | 4 |
| 6 | UPS first | 96/96 | 49.350255 | 11 | 2.615 | 10 |

The 3 s parallel policy is the discrete time-optimum but the worst nadir margin is only 0.007704 Hz; **not a defensible robust equipment setting**. The 6 s parallel policy has >0.25 Hz sampled margin, with longer bridge energy and recovery; the 3 s UPS-first trades increased cooling deficit for a better nadir than speed-optimal parallel. Carry 3 s and 6 s parallel and 3 s UPS-first forward as comparison policies, not operating instructions. No actual battery or thermal capacity established. A bridge consuming a few kWh at full load still requires megawatt-class electrical delivery capability (modeled 1.569 MW per failed block); energy-only screening is insufficient.

### Resource budget sensitivity (synthetic)
| Usable battery energy (kWh) | Cooling deficit proxy (equiv. s) | Case passes | Robust sampled groups |
|---:|---:|---:|---:|
| 2 | 3 | 770 | 10 |
| 2 | 10 | 1230 | 18 |
| 5 | 3 | 866 | 12 |
| 5 | 10 | 1562 | 24 |
| 10 | 20 | 1562 | 24 |

## Numerical checks
Seven unit tests (exact equilibrium; switch schedule; independent quadrature; symmetric PR13 equivalence; independent complex nonlinear solve; adaptive reference; grid). 25/12.5 ms RK4 paired, 0 pass/stop changes; max nadir difference 0.000766203 Hz, max peak frequency difference 0.000071198 Hz, max energized LV minimum difference 1.1335e-8 pu, max swing algebraic residual 4.774e-15 MW s, max network residual 2.220e-16 pu squared. Four independent adaptive stepping references using same RHS, maximum reported nadir error 6.4011e-5 Hz and final MV root error 1.1214e-14 pu. Verification demonstrates numerical consistency, not hardware validation.

## Gate
Keep PR14 stacked on unmerged draft PR13. Retain the 6 × 2 MW architecture as a candidate, not qualified continuity. Next compare feedback-gated/staged recharge and relaxing the 60 s observation window separately from the transient event; then LV A/B endpoint redundancy, breaker fail-to-transfer, source isolation, transformer energisation/inrush and renewed fault/protection duty of the 6-unit split topology. Cooling thermal state and vendor UPS battery/dc/inverter models are still needed; no actual transfer settings, Tier or N−1 continuity claims.
