# Equipment duty — utility radial verification
[Successful native run 47289738331](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/47289738331), job 144894982962, tested head 07390d4fe092f0e99e6d6b3bd4868eaf9c2d92f2. Five unit tests passed; 54/54 bus duty cases (162 initial/peak/thermal comparisons); 1968 branch-terminal initial comparisons, max relative bus error 8.808204019405982e-14, max branch absolute error 1.0125233984581428e-13 kA. [Protocol](EQUIPMENT_DUTY_PROTOCOL.md), [log-derived numerical summary](EQUIPMENT_DUTY_NATIVE_RESULTS.json). Full row data and environment in the workflow artifact. Earlier combined export run 47289435503 failed because the ideal switch had no native ikss_ka result; retained in protocol. Switchless equivalent used only for branch initial currents, with fault-current equivalence checked. No bus or physical assumptions altered.

## Normal maximum-source fault screen, 1 s
| Location | Ik'' kA RMS | Peak kA | Ib AC kA | 50 ms DC envelope kA | Ith kA RMS | I²t million A²s | Equivalent conductor mm² (k=143) |
|---|---:|---:|---:|---:|---:|---:|---:|
| MV-A | 9.650 | 25.494 | 9.650 | 6.403 | 9.985 | 99.699 | 69.82 |
| B01-A-MV | 9.241 | 22.274 | 9.241 | 1.994 | 9.372 | 87.831 | 65.54 |
| B01-A-LV | 57.416 | 131.640 | 57.416 | 6.288 | 58.015 | 3365.791 | 405.70 |

## Through-device current example
Maximum three-phase fault at B01-B-LV after HV transformer B outage and restored MV tie. The sole source is A; T-HV-A HV terminal 0.208784 kA, MV terminal 1.148311 kA; coupler 1.148311 kA analytically inferred; F01-B both ends 1.148311 kA; T-B01-B MV terminal 1.148311 kA, LV terminal 57.415550 kA. Native line and transformer terminal currents agree with independent route and voltage-ratio calculations, off-path energized elements zero. The ideal coupler is not a native measured result. No parallel sources, actual breaker placement or zero-sequence device-current qualification.

## Implications
At LV terminals 57.416 kA initial RMS, 131.640 kA peak and 58.015 kA 1 s thermal RMS. Hypothetical 65/143/65 kA screening class clears these three limited comparisons, but actual breaker Icu/Ics/Icm, DC interruption capability, assembly Icw/Ipk, coordination, withstand time and installation ratings must be checked separately. Do not select a device on these calculations. k=143 assumed adiabatic thermal coefficient; 100 ms / 500 ms / 1 s equivalent copper conductor area 139.67 / 289.81 / 405.70 mm² at LV terminals, not actual cable sizes or ampacity. Actual downstream fault current, parallel conductors, breaker let-through, insulation and installation data required. No generator/UPS contributions, native asymmetrical peak/thermal calculation, actual equipment approval or normative compliance.
