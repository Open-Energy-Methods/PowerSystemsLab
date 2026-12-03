# Generator literature supplement — 2 December 2026

Two supplied manufacturer PDFs, 14 physical pages, seven two-page contact sheets rendered and opened. Page text and the visible figures/tables checked. This is supplementary evidence, not a normative standard or complete equipment qualification. Cumulative inventory, assuming distinct additions to the previous 37 PDFs: 39 PDFs / 2861 pages.

## S01: STAMFORD | AvK AGN 005, Fault Currents and Short Circuit Decrement Curves, issue D, copyright 2024

File: 90b92173-ba00-409d-a5df-18b91283e28c.pdf
SHA-256: ef35c41b805249a990e1f9a290e0a759368168669fcb1c4419cfbbb8e625b0f0
Acquisition ID C03. 10 physical pages (9 numbered technical pages and back cover).

| PDF page | Visual review and implication |
|---:|---|
| 1 | Armature reaction; terminal-fault scope and balanced/unbalanced sustained-current interpretation. |
| 2 | Fig 1: generic 50 Hz series-star curve, symmetric and asymmetric curves, minimum followed by recovery, sustained 3600 A example. Distribution/fault/return-path impedance reduces actual current. |
| 3 | Subtransient typically up to two cycles; time-zero symmetric current estimate; self-excited AVR supply limitation. The 1000 kVA/400 V example prints 9619 A; 1443/0.15 = 9620 A; exact nominal current gives 9622.50 A. Minor arithmetic/rounding difference; 6.66*1443 = 9610.38 A. Do not equate the guide's asymmetric multiplier with IEC peak current. |
| 4 | Fig 2: independent AVR supply enables current recovery. Sustained current under field forcing cannot be calculated from Xd alone; generic 300% current expectation rejected. |
| 5 | Notes 1/2: example voltage correction applies to early curve through minimum, not plateau. Fault multipliers differ between initial, minimum and sustained regions. |
| 6 | Worked L-N example; generic initial LL multiplier 0.87 presumes X2=Xdpp, about 0.7 when X2=1.5*Xdpp. Second printed impedance expression includes an inconsistent normalization; use dimensional sequence-network derivation. Connection factors are specific to curve convention. |
| 7 | Fig 3: distinct fault duration endpoints and clearing constraints. 10/5/2 s guidance for 3ph/LL/L-N not approved clearing times; obtain specific thermal damage curve. |
| 8 | Mechanical torque reactions and parallel sources. Typical 12/8 factors discussed relative to power; no dimensionally complete structural loading data. Do not substitute for torsional model. |
| 9 | Site and source branch impedances; 90% parallel-source rule of thumb is not a network solver or guaranteed bound. No universal 3 pu sustained current. |
| 10 | Back cover, copyright 2024. |

### Independent arithmetic comparison (conditional on previously recorded III-16 parameters)
At Sbase=3.555 MVA, VLL=0.4 kV, X1=0.144, X2=0.208, X0=0.028 pu: Ibase=5.1312005 kA. Assume internal E=1 pu, zero R, bolted terminal faults and directly connected neutral return. I3=Ibase/X1=35.633337 kA; ILL=sqrt(3)*Ibase/(X1+X2)=25.248580 kA; ILN=3*Ibase/(X1+X2+X0)=40.509478 kA. Generic factors give 31.001003 and 46.323338 kA, respectively 22.783% and 14.352% above the sequence values. This illustrates a potential minimum-fault sensitivity error; it is not actual genset duty or a validated current waveform. Prior LV804W datasheet's sustained 3ph current 17.703 kA equals 3.4501 pu on the 3.555 MVA base or 3.9248 pu on the proposed 3.125 MVA rating at same voltage. No new winding identification established. Do not extrapolate generic factors to machine-specific excitation recovery or thermal limits.

## S02: Cummins International 50 Hz Generator Range, bulletin 6614069 rev 8/25

File: 10f05539-5a3b-4202-939b-25eb6f15b08a.pdf
SHA-256: d104052993a6639cd7d92ce1b7fc3c900bb460ae0756623fcfaf7b5469bfbd91
Acquisition ID C01. 4 physical pages.

| PDF page | Visual review and implication |
|---:|---|
| 1 | Small-set range, 16.5–200 kVA standby; multiple emissions variants and blank DCC fields. C22D5 row unusually prints 18 kVA standby vs 20 kVA prime, standby 17 kWe; unresolved catalogue anomaly, irrelevant to candidate. |
| 2 | 220–825 kVA standby range, some DCC ratings and multiple alternator/controller pairings. |
| 3 | 825–3000 kVA standby range. C2750D5BE lists LVSI804W with QSK60-G23 and 2500 kVA/2000 kWe prime/DCC; same alternator family does not uniquely determine genset rating. |
| 4 | C3500D5: 3500 kVA/2800 kWe standby, 3125 kVA/2500 kWe prime and DCC, QSK95-G4, LVSI804W, PC 3.3, UR, no listed sound enclosure. C3500D5E same ratings, QSK95-G5/G10, EPA Tier 2. C3750D5 uses LVSI804X, 3350 kVA prime/DCC. Footnote: ratings include radiator fan losses; DCC at standby rating subject to site-specific assessment. |

### Gate disposition
Catalogue confirms C3500D5 as a candidate at intended rating, not exact 400 V winding/excitation variant or European emissions approval. LVSI804W catalogue naming versus earlier LV804W winding 12 datasheet remains to be reconciled via OEM configuration information. Acquire full genset performance datasheet, winding/excitation confirmation, generator thermal damage and negative-sequence limits, diesel governor/AVR parameters, permissible load steps and site derating. Record separately peak/initial/breaking/sustained currents and source impedances. Use manufacturer curves only within applicable conditions. LR0 remains open. No new native solver run, campus assumptions, settings, or equipment selection changed. No source PDFs or screenshots redistributed.
