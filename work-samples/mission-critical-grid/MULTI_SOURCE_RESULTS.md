# Literature-derived multi-source fault engineering
[Successful native run 48808378350](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48808378350), job 150064892495, tested head e9f029ac5d99519e39a8e2559eb15bf03f18b223. Five unit tests passed; all 48 source/impedance cases and four native synthetic network comparisons passed. [Protocol](MULTI_SOURCE_PROTOCOL.md), [implementation](multi_source_faults.py), [log-derived numerical evidence](MULTI_SOURCE_NATIVE_RESULTS.json). Full rows in workflow artifact. No normative compliance or equipment approval.

## Published benchmark B08
Boutsika & Papathanassiou (2008), Electric Power Systems Research 78, pp.1187–1188, Fig.4/Table 1 and Table 2. Reconstructed from printed rounded intermediate impedances, not independently from every nameplate and correction factor. WF1 current source referred through 20/.4 kV ratio. Historical converter magnitude addition retained separately from full inductive phasor sum.
| Source | Published kA | Reconstructed kA | Relative error % |
|---|---:|---:|---:|
| grid | 6.889 | 6.890075 | 0.0156 |
| WF1 | 0.156 | 0.155880 | 0.0769 |
| WF2 | 0.605 | 0.604884 | 0.0191 |
| WF3 | 0.468 | 0.467764 | 0.0505 |
| SHEP | 0.541 | 0.541326 | 0.0603 |
Published algebraic 299.96 MVA, reconstructed 299.988756; published hybrid phasor 299.28 MVA, reconstructed 299.306268. Explicit inductive current-source phasor sum gives 299.298227 MVA; not the historical reported hybrid convention. Largest component discrepancy 0.076923%; all predefined .5% gates pass. B09 Thurner/Braun equations 7–14 implemented in generalized complex Norton/impedance form, cross-checked against augmented nodal equations; the supplied six-page paper lacks the referenced appendix with full three-bus inputs, so its example is not claimed reproduced.

## Source-specific 400 V extension
| Mode | Min initial kA | Max initial kA | Representative bolted downstream kA |
|---|---:|---:|---:|
| utility | 34.787 | 52.504 | 51.613 |
| gen1 | 24.207 | 32.947 | 31.995 |
| gen2 | 36.780 | 62.556 | 60.376 |
| overlap | 49.389 | 106.631 | 103.963 |
Ranges are across the assumed 3 source-link scales, 2 shared impedances and 2 fault resistances per mode, not universal maximum/minimum duty or statistical confidence intervals. Max-case utility equivalent; generator no-load emf and saturated Xd''/20 C winding R from LV804W winding12 sheet p3. Representative case source link scale 1, common feeder .0002+j.0003 ohm, bolted fault. Two generators deliver 60.376 kA vs utility-only 51.613 kA. Hypothetical overlap 103.963 kA, physical U/G1/G2 terminal magnitudes 47.897/28.512/27.642 kA; distinguish from superposition fault contributions 47.507/28.719/27.842 kA. Their magnitudes cannot be added exactly; phasor sum gives the common-feeder current. Generator terminal current reduced by unequal connection and shared impedance (AGN005 p9). Overlap conditional fault sensitivity only, not permitted transfer operation. 65 and 85 kA hypothetical comparisons can be exceeded in overlap. No loaded emf, generator correction factor, AVR, peak, breaking or thermal duty qualified. UPS capability points retained separately, not added to generator/utility current.

## Native cross-check
| Source count | Fault bus | Native kA | Independent kA |
|---:|---:|---:|---:|
| 1 | 2 | 38.432712 | 38.432712 |
| 1 | 3 | 30.617633 | 30.617633 |
| 2 | 2 | 64.074533 | 64.074533 |
| 2 | 3 | 44.738962 | 44.738962 |
Max relative discrepancy 1.4790374272309228e-15; synthetic equal-emf external-grid equivalents only. Max absolute augmented equation discrepancy in campus 48 cases 2.6484885490501325e-11 (mixed numerical voltage/current vector). Independent star reduction and KCL also passed. No actual generator native solver validation. Boutsika §5 discusses reactor and bus reconfiguration approaches; next substantive work should quantify these mitigation alternatives together with voltage regulation and load acceptance, and implement machine-specific excitation/governor behavior or reproduce a published EMT benchmark. No arbitrary assumed sustained 3 pu.
