# Generator contingency and priority load control — numerical results
[Successful workflow 48827053697](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48827053697), job 150131027912, tested commit 78f595dffb110b21b4090564441fd12c0dcb312f. Four tests and 864 cases at 10 and 5 ms, six adaptive reference comparisons passed numerical checks. [Protocol](GENERATOR_CONTINGENCY_PROTOCOL.md), [implementation](generator_contingency.py), [log-derived results](GENERATOR_CONTINGENCY_NATIVE_RESULTS.json). Full rows, representative traces and environment in the workflow artifact. Prior restoration PR #7 merged into main 2c0cfbb. Previous run 48826817206 passed tests and numerical assertions but failed strict JSON serialization; fixed Python bool conversion, added regression assertion and retained failure in protocol. No changes to physical model or tolerances.

## Capacity and priority control
Cummins T016 A040W370 issue4 pp109–110 and 195 motivates priority shedding and underfrequency backup, not the numerical settings. Before trip 4.710208 MW, two equal machines at 2.355104 MW each. Following trip, stop charging only leaves 4.331261 MW; low-priority UPS battery transfer with both cooling demands retained leaves 2.755630 MW. Both exceed surviving 2.5 MW rating. Direct priority shed leaves 2.365630 MW, 134.370 kW reserve (5.375% of rated capacity); at 95% available power reserve only 9.370 kW (.395%). All derated cases fail the assumed 5% reserve gate. With H=1.5 or 3 s, immediately after trip frequency derivative -12.5606 or -6.2803 Hz/s from swing equation. Coherent active-power model only, no frequency-dependent loads or protection action other than modeled control.

## Verification and engineering screen
Max surviving-case nadir difference after step refinement 0.00006179343180434671 Hz, stop-time difference 0.0050000000000001155 s, stopped classification changes 0, screen classification changes 0. Six selected adaptive cases with exact event boundaries: stop-time error at most 0.008697652703880121 s (grid quantization), surviving nadir error at most 0.000002221219617126735 Hz. Integrated swing identity and battery-energy arithmetic checked. Both solvers share the RHS; no physical validation.
| Policy | Pass /144 | Reached model stop /144 |
|---|---:|---:|
| charge_only | 0 | 144 |
| battery_only | 0 | 144 |
| direct_priority | 34 | 0 |
| bridge5 | 34 | 0 |
| bridge15 | 34 | 0 |
| bridge30 | 34 | 0 |

Total 136/864 pass, 728 engineering failures retained. Reaching 40 Hz stops the simulation; this is a validity boundary, not a generator trip or blackout prediction. Unserved IT and battery energy for stopped trajectories are truncated and not comparable with full-horizon results. 49–51 Hz, final 50±.05 Hz, final power mismatch .005 MW and 5% active reserve are hypothetical criteria, not OEM relay settings.

## Direct priority shedding with full-rated survivor
| Trigger | Additional action delay ms | Pass /12 | Worst nadir Hz |
|---|---:|---:|---:|
| trip | 20 | 12 | 49.74750 |
| trip | 80 | 8 | 48.99723 |
| trip | 200 | 0 | 47.50155 |
| uf | 20 | 12 | 49.12844 |
| uf | 80 | 2 | 48.39244 |
| uf | 200 | 0 | 46.94085 |

Eight policy/trigger combinations pass all 12 sampled H/T/R variants at full capacity and 20 ms *assumed additional action delay*: direct shedding and three bridge durations, each with trip and UF trigger. No 80 or 200 ms delay group robust. UF uses first crossing of 49.5 Hz (rounded up to 10 ms) plus action delay, no sustained timer, instrumentation, actual switch or communications qualification. A 20 ms modeled action is not necessarily feasible in actual equipment. With 20 ms trip trigger, worst direct nadir 49.7475 Hz, worst bridge 49.7427 Hz. UF worst 49.1284 Hz, less margin.

## Conditional battery bridge trade-off
| Strategy (rated survivor, 20 ms trip trigger) | Battery-side energy kWh | Commanded unserved IT energy over 90 s kWh | Worst nadir Hz |
|---|---:|---:|---:|
| direct_priority | 0.000 | 37.492 | 49.74750 |
| bridge5 | 2.706 | 35.408 | 49.74265 |
| bridge15 | 8.117 | 31.242 | 49.74265 |
| bridge30 | 16.234 | 24.992 | 49.74265 |

Bridge requires 1.948075 MW battery-side power across two UPSs at full generator rating; critical UPS input 1.195 MW; low-priority UPS fully battery fed. 30 s bridge avoids 12.5 kWh of commanded unserved IT compared with direct shedding, at conditional battery energy cost 16.234 kWh. At derated power bridge requires 2.066328 MW battery-side, and subsequent critical-only reserve fails. No verified battery autonomy, partial rectifier/battery power sharing or safe shutdown. No load continuity guarantee. Cooling retained while both blocks active, instantaneous cooling demand drop after lower IT block shutdown idealized.

## Representative comparison
H=1.5 s, T=.6 s, R=.03, full rating, 20 ms trip trigger. Exact adaptive model stop for charge-only 0.981302 s, battery-only 6.839841 s. These are validity-boundary crossings, not actual generator trip times.
| Policy | Grid-sampled nadir Hz | Model stop s | Final Hz |
|---|---:|---:|---:|
| charge_only | 40 (stop) | 0.99 | — |
| battery_only | 40 (stop) | 6.84 | — |
| direct_priority | 49.74846 | — | 49.99856 |
| bridge5 | 49.74596 | — | 49.99843 |
| bridge15 | 49.74596 | — | 49.99850 |
| bridge30 | 49.74596 | — | 49.99868 |

## Next gate
Actual capacity, action delays, generator underfrequency protection and load acceptance; verify real battery power/SOC and UPS behavior, IT shutdown and cooling dependencies. Study additional standby generator capacity and alternative critical-load partitioning before claiming N−1 continuity. Coupled AVR/reactive sharing and voltage recovery remain open. No normative compliance, equipment approval or commissioning settings.
