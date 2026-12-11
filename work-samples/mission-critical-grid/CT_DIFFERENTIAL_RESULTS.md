# PC04 / PC06 — CT saturation and differential sensitivity
[Successful CI run 48807123463](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48807123463), job 150060394268, tested head 610fb2e91f98822b0108f5f904da87d84ca88597. Six unit tests passed; all 108 scenarios at both 25 and 12.5 microseconds executed. Max absolute change in maximum operate/restraint ratio 0.00029557898585830245; no assertion classification changes at timestep refinement. [Protocol](CT_DIFFERENTIAL_PROTOCOL.md), [archived log summary](CT_DIFFERENTIAL_RESULTS.json), [full scenario artifact](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48807123463/artifacts/16534549377). Numerical verification only, not hardware or OEM validation.

| Total secondary resistance (ohm) | Cases | Saturation threshold exceeded | False assertions, slope .30 | False assertions, slope .75 |
|---:|---:|---:|---:|---:|
| 0.1 | 36 | 4 | 0 | 0 |
| 0.5 | 36 | 22 | 4 | 0 |
| 1.0 | 36 | 30 | 14 | 0 |

Total 56/108 saturation threshold crossings, 18/108 lower-slope false assertion screens, zero at higher slope in tested cases. Not probabilities; grid points have equal weight and no field frequency inference. An assertion in a one-cycle DFT window is not a trip or breaker clearing. Increasing restraint may reduce internal-fault sensitivity; actual adaptive external fault detection and internal fault dependability are untested. In a separate illustrative phasor example with inward currents 10 and -5 A, operate 5 A and sum restraint 15 A; slope .30 asserts, .75 does not. This is arithmetic, not a physical internal fault model. Do not select slopes.

## Controlled comparison
Same max prospective LV fault current 57.416 kA, initial linkage -60% knee, knee .2 V s, fully offset inception. At .1 ohm total burden the first threshold crossing occurs 10.025 ms, max differential ratio 8.803%; at 1 ohm crossing 4.350 ms, ratio 49.481%. No true remanence/hysteresis; illustrative single-phase compensated currents with one ideal CT, not real HV and LV CT set.

## Harmonic blocking illustration
| Manufactured signal label | Second harmonic | Comparator after 15% blocking |
|---|---:|---|
| internal_fundamental | 0.0% | asserts |
| synthetic_inrush_low_h2 | 5.0% | asserts |
| synthetic_inrush_high_h2 | 25.0% | blocked |
| synthetic_internal_with_h2 | 25.0% | blocked |

The low-harmonic signal labelled inrush is not blocked; identical 25% harmonic signals with different labels are both blocked. This demonstrates ambiguity of a single harmonic ratio, not reproduction of physical transformer inrush or proprietary SEL-487E behavior. Sources identified in protocol. Actual transformer winding compensation, CT excitation and burden measurements, EFD, REF, hardware and validation remain open.

## Application relevance
This lab connects verified available fault currents to measurement fidelity, differential security and protection trade-offs. It is an educational design investigation rather than a device qualification. Stop expanding generic relay models for the immediate Frankfurt application; consolidate the verified studies into a concise engineering portfolio, then prioritize native industrial-software evidence and actual source topology if further time is available.
