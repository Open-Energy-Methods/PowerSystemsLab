# Generator restoration and UPS ramp-in — literature-based screening

[Successful workflow 48821749225](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48821749225), job 150112190139, tested commit 07c0ec60369454767bed476f313d03b11fc176b6. Four unit tests passed; all 432 cases at 20 and 10 ms RK4, plus 12 selected tight DOP853 references passed numerical gates. [Protocol](GENERATOR_RESTORATION_PROTOCOL.md), [implementation](generator_restoration.py), [log-derived numerical evidence](GENERATOR_RESTORATION_NATIVE_RESULTS.json). Full rows, time traces and environment in the workflow artifact. Prior PRs #2–#6 merged, baseline main 1e6d8a9ae94341c977ee868cf97f19303d430d97.

Source basis: Cummins T016 A040W370 issue4 pp22–24,227–228; Schneider Galaxy VX 990-5850N-001 pp56–57 (1500 kW, 400 V). OEM ramp-in range 1–300 s adaptive; 180 kW full-load battery charging per unit. Linear restoration ramp, .95 charging efficiency, 2 s cooling/charging ramps and controller gains are synthetic. Final active demand 4.710208 MW on two 2.5 MW sets, 94.204% active capacity. No apparent capacity, actual load acceptance or controller validation.

## Numerical verification
Max absolute nadir change at step refinement 0.0001922190852283734 Hz, classification changes 0; largest selected adaptive-reference nadir discrepancy 0.00007239845465534245 Hz; final-frequency discrepancy 6.568118919858534e-7 Hz; final sharing discrepancy 1.5353841642529176e-8 pu. Exact ramp battery energy and integrated swing identity checked on every case at both timesteps. Same RHS in independent integrators; mathematical numerical verification, not physical validation.

## Engineering screen
| Control | Passed /144 |
|---|---:|
| droop | 0 |
| frequency_integral | 26 |
| frequency_and_share | 48 |

Total 74/432 pass; 358 fail at least one illustrative criterion (49–51 Hz, final 50±.05 Hz at t=90 s, final mechanical-power spread <=1% rating, power mismatch <=.005 MW). The 90 s horizon is common to all cases, not common time after load restoration. A failure at the final-time threshold need not indicate asymptotic instability.

### Frequency and sharing control: 12 parameter combinations per schedule
| UPS ramp s | Charge delay s | Pass /12 | Worst nadir Hz | Max final frequency error Hz | Max final sharing difference % | Battery kWh | Full charging power reached s |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0 | 0 | 44.78335 | 0.10306 | 0.1038 | 3.051 | 6 |
| 1 | 10 | 0 | 45.30101 | 0.08683 | 0.0861 | 3.051 | 16 |
| 3 | 0 | 0 | 48.30569 | 0.02952 | 0.0316 | 3.923 | 8 |
| 3 | 10 | 0 | 48.32367 | 0.03008 | 0.0330 | 3.923 | 18 |
| 5 | 0 | 0 | 48.59258 | 0.02806 | 0.0313 | 4.794 | 10 |
| 5 | 10 | 0 | 48.60097 | 0.02972 | 0.0339 | 4.794 | 20 |
| 10 | 0 | 6 | 48.87270 | 0.03143 | 0.0362 | 6.974 | 15 |
| 10 | 10 | 6 | 48.87864 | 0.03352 | 0.0397 | 6.974 | 25 |
| 20 | 0 | 12 | 49.12230 | 0.04021 | 0.0500 | 11.332 | 25 |
| 20 | 10 | 12 | 49.18414 | 0.04350 | 0.0561 | 11.332 | 35 |
| 30 | 0 | 6 | 49.26745 | 0.05274 | 0.0716 | 15.690 | 35 |
| 30 | 10 | 6 | 49.37202 | 0.05791 | 0.0823 | 15.690 | 45 |

Two non-dominated robust sampled alternatives: 20 s ramp with charging initiated at ramp completion or 10 s later. Immediate charge ramp reaches full power at 25 s (time origin is simulation start) and worst nadir 49.1223 Hz; delayed reaches full power at 35 s and nadir 49.1841 Hz. Both estimated 11.332 kWh battery-side discharge in this idealized model. "full_charge_time_s" field means time at which commanded full charging power is reached, NOT battery fully recharged. 30 s ramp improves worst nadir but misses the fixed 90 s final-frequency criterion in six of 12 cases for either charging delay; do not conclude that slower ramps are universally inferior. The 20 s result is a discrete sampled optimum conditional on the chosen synthetic controls and criteria, not optimal continuous ramp or approved setting.

## Representative mismatched-droop case
H=1.5 s, T=1 s, 3/5% droop, 10 s UPS ramp, 10 s charge delay.
| Control | Nadir Hz | Final Hz | G1 MW | G2 MW | Final sharing difference % |
|---|---:|---:|---:|---:|---:|
| droop | 47.77775 | 47.98979 | 2.50000 | 2.21021 | 11.5917 |
| frequency_integral | 48.78698 | 49.97265 | 2.21067 | 2.50000 | 11.5730 |
| frequency_and_share | 48.87985 | 49.98387 | 2.35480 | 2.35575 | 0.0377 |

Integral frequency restoration alone does not assure proportional load sharing when saturation and unequal droop bias references differently. Explicit sharing drives mechanical outputs close to equal. No actual electrical kW, power angles, voltage, reactive power, communications, fuel-rate or converter dynamics. This study is not a verified OEM isochronous controller. No claim about battery autonomy or interruption. Further work: generator loss and reserve, frequency-dependent load shedding, measured/identified engine and AVR, reactive-power sharing and voltage, actual ramp and battery discharge data. All prior physical gates remain open.
