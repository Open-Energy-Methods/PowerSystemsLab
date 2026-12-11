# Literature-derived mitigation, excitation recovery and generator load acceptance

## Evidence
- [Mitigation and recovery run 48817326970](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48817326970), job 150096432832, tested commit d77006ceb2ff9676a77f3cfaee7e7f26f545c8e5: five tests, 216 campus load flows, 54 initial fault comparisons and six envelope energy integrals passed numerical checks.
- [Generator load acceptance run 48817532374](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48817532374), job 150097166643, tested commit f138da6b411f7a56dae9803842169c8dee7765eb: four tests and 96 paired RK4/DOP853 simulations passed numerical checks. Engineering floor violations retained.
- [Mitigation and recovery protocol](MITIGATION_RECOVERY_PROTOCOL.md), [load protocol](GENERATOR_LOAD_PROTOCOL.md), [archived log-derived results](MITIGATION_RECOVERY_NATIVE_RESULTS.json). Full rows in respective workflow artifacts.

## Boutsika & Papathanassiou (2008)
WF3 reactor 9.333333 ohm, no-reactor 24.471158 MVA vs published 24.47; with reactor 16.203616 MVA vs 16.2; reduction 33.7848%. The Eq.25 separate no-load sensitivity uses the measured transformer vk at three taps and three HV voltages; not reproduction of loaded Fig.5. At 150 kV, low/neutral/high tap gives 7.511/6.157/5.212 kA, with 25.455/21/18.667 kV no-load secondary voltages. These are physical sensitivity examples, not admissible operating points or a tap-control strategy.

## Full 68-bus utility distribution screen
| Option | Worst V pu | Voltage violations /27 | Max loading % | Normal loss kW | LV max kA | LV min kA |
|---|---:|---:|---:|---:|---:|---:|
| reference | 0.91951 | 9 | 90.50 | 207.43 | 57.416 | 46.697 |
| voltage_pf | 0.95621 | 0 | 88.35 | 191.95 | 57.416 | 46.697 |
| reactor_0p5 | 0.95527 | 0 | 88.44 | 192.83 | 54.955 | 44.706 |
| reactor_1 | 0.95432 | 0 | 88.53 | 193.71 | 52.694 | 42.876 |
| reactor_2 | 0.95238 | 0 | 88.71 | 195.49 | 48.685 | 39.629 |
| lv_z8 | 0.95029 | 0 | 88.90 | 192.65 | 44.906 | 36.266 |
| lv_z10 | 0.94393 | 2 | 89.50 | 193.38 | 37.026 | 29.646 |
| reactor_1_lv8 | 0.94825 | 1 | 89.09 | 194.43 | 41.954 | 33.910 |

All 216 load flows converged and passed power balance. All 54 native max/min fault comparisons passed; max relative error 7.647732101686508e-15. Fault calculations at neutral ratio; actual operating tap impact not established. Five feasible choices under sampled voltage/loading criteria; all five non-dominated in the two-objective maximum-LV-current vs minimum-voltage screen. 8% LV transformer offers 21.79% reduction from 57.416 to 44.906 kA but only .000291 pu margin above .95. The 2 ohm reactor option gives 48.685 kA and .952380 pu, more margin than LV 8%. 10% and combined alternatives fail sampled voltage screen. Minimum fault currents also decrease; protection sensitivity and actual equipment rating gates remain open. No unique optimum, cost or approval. Reactor modeled as added series equivalent with synthetic resistance; no individual rating.

Hypothetical closed bus tie with both utility sources present gives max MV 19.299 kA vs open 9.650; LV 61.022 vs 57.416 kA. Identical independent utility equivalents and ideal switch, no real paralleling permission or service continuity. No actual source correlation, generator contributions or earth fault qualification.

## OEM terminal-current envelope
Manual digitization of LV804W winding12 p6, solid symmetrical trace, raw pixel readings retained in code and results. The 10 s endpoint uses printed 17,703 A. Separate fixed field model uses p3 values. Numerical integration vs analytical log-log segment integral, worst relative error 3.4977682627055336e-7.
| t s | Digitised current kA | Fixed-field kA | Digitised AC I²t million A²s | Fixed-field AC I²t million A²s |
|---:|---:|---:|---:|---:|
| 0.05 | 21.229 | 21.393 | 34.100 | 35.512 |
| 0.1 | 17.656 | 16.905 | 52.569 | 53.600 |
| 0.5 | 10.905 | 4.033 | 109.874 | 87.817 |
| 1 | 18.057 | 2.031 | 217.273 | 91.521 |
| 5 | 17.836 | 1.833 | 1505.354 | 105.110 |
| 10 | 17.703 | 1.833 | 3082.739 | 121.902 |

Graphically read minimum approx 9.798 kA at .398 s, recovery to printed 17.703 kA. At 1 s the AC-only energy is 2.374x fixed field; at 5 s 14.32x. ±3 pixel reading sensitivity stored; not uncertainty certification. No DC, no extrapolation beyond 10 s, no actual remote fault or AVR parameter identification. No actual generator thermal damage curve or clearing guarantee.

## Cummins T016-derived coherent isolated bus load acceptance
96 cases, 10 ms RK4 against tight DOP853; max difference 0.00031735501112989395 Hz, energy identity residual 3.4350300381902343e-13 MW s. Separate generator candidate 3.125 MVA/2.5 MW; not identified as LV804W. Generic first-order mechanical power response, matched/mismatched 3/5% droop, assumed inertia and response times. No voltage or electrical angle dynamics, no UPS recovery logic, no actual synchronization or load acceptance certification.

| Generators: blocks | Schedule | Cases | Worst nadir Hz | Below assumed 49 Hz |
|---|---|---:|---:|---:|
| 1:1 | simultaneous | 12 | 40.419 | 12 |
| 1:1 | staged | 12 | 45.340 | 12 |
| 2:1 | simultaneous | 18 | 47.476 | 15 |
| 2:1 | staged | 18 | 48.319 | 11 |
| 2:2 | simultaneous | 18 | 41.784 | 18 |
| 2:2 | staged | 18 | 45.652 | 18 |

Representative two-generator/two-block case (H=1.5 s, T=.6 s, 3% droop, final load 4.331261 MW): simultaneous nadir 45.070 Hz, staged 47.042 Hz. Both settle near 48.821 Hz because there is no secondary frequency restoration. Static capacity does not imply acceptable dynamic response. Further isochronous load sharing, fuel-rate limits, true machine/AVR model and actual UPS walk-in qualification needed. 49 Hz floor is chosen solely as sensitivity criterion, not a normative threshold.

## Remaining
No physical equipment or controller approval; no actual transfer logic, generator AVR/governor identification, relay settings, earth fault or ride-through qualification. Next technical work: secondary frequency restoration/load-sharing and UPS walk-in coordination with actual data, or independent published EMT benchmark; retain the literature-to-code traceability and failed design cases.
