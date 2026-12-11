# ProtectionCoordinationLab — PC01–PC03 initial results
[Successful workflow 48805877039](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48805877039), job 150055943284, tested commit 9d6d220209410da91ba0b4f6436d18549e95ef32. Eight unit tests and the calculation step passed. [Protocol](PROTECTION_PROTOCOL.md), [manufacturer data](micrologic_x_data.json), [log-derived results](PROTECTION_NATIVE_RESULTS.json), [timing screen](protection_timing_screen.svg). Full case output in workflow artifact. Manufacturer data read from DOCA0102 online sections on 2026-12-11. No actual breaker selection, settings, or certified coordination.

## Six alternatives, 12 available-current cases each
| Variant | Timing screen pass | Insufficient margin | Unresolved |
|---|---:|---:|---:|
| reference_delay | 12 | 0 | 0 |
| upstream_0p2 | 0 | 12 | 0 |
| upstream_0p4 | 12 | 0 | 0 |
| upstream_zsi_unrestrained | 0 | 0 | 12 |
| both_instantaneous | 0 | 9 | 3 |
| downstream_instantaneous | 12 | 0 | 0 |

Reference hypothetical series pair (4000/3200 A rating inputs, Ir 3800/2800 A, Isd 7600/5600 A, tsd .3/.1 s, I disabled, restrained ZSI and I²t OFF): upstream non-tripping bound .23 s minus downstream max break .14 s yields .09 s screening margin. At .2 s upstream delay margin becomes zero; at .4 s it becomes .21 s. Downstream-only standard instantaneous anchor extension gives .18 s. Both instantaneous enabled: nine inadequate margins and three unresolved below upstream timing anchor. Unrestrained ZSI: upper break bound only; no lower bound invented. All timing extensions conditional on assumed constant current and no frame override. Manufacturer table S timing at 10 Ir, I at 2 threshold; exact curves, actual frame, Icw/override, CT and selectivity tables required.

## Thermal screening, representative max utility 3ph
| Clearing duration ms | I²t million A²s | Equivalent conductor mm² (k=143) | Hypothetical 240 mm² screen |
|---:|---:|---:|---|
| 50 | 233.48 | 106.85 | pass |
| 140 | 530.76 | 161.11 | pass |
| 200 | 728.55 | 188.75 | pass |
| 320 | 1124.14 | 234.46 | pass |
| 500 | 1717.52 | 289.81 | fail |

At the reference upstream .32 s max breaking bound the adiabatic minimum is 234.46 mm², close to illustrative 240 mm²; increasing upstream delay to .4 s gives .5 s max breaking bound and 289.81 mm² minimum, failing the assumed screen. No actual cable selection, ampacity, breaker let-through, or backup-failure clearing guarantee.

## Separate UPS and earth pickup-only checks
Hypothetical UPS output device In 2500 A, Ir 2200 A, Isd 3300 A, tolerance band 2970–3630 A. Battery samples at 10/30/100 ms above band; 500 ms and later below S and L modeled pickup. Normal samples 3240 A at 500 ms and later inside uncertain S band. No inferred trip time, continuous waveform, guaranteed available current, or actual input/output breaker placement. Hypothetical local minimum AG archived currents 48.936/18.095/4.086/1.035 kA all above upper tolerance of 800/640 A ground pickup inputs under ideal residual measurement. Real CT, neutral/PE routing, sensing power and ground-fault timing not qualified.

## Remaining
Acquire exact IEC frame types and time-current files, instantaneous override and short-time withstand, actual downstream impedances and cable ratings, verified OEM selectivity pair tables, ground sensing and CT characteristics, transformer differential model and source-specific operating topology. Do not equate time-gap pass with selectivity certification. PC01–PC03 first-stage screen complete; full qualification and PC04–PC10 open. The figure is generated from verified table anchors and bounds, not a traced manufacturer curve.
