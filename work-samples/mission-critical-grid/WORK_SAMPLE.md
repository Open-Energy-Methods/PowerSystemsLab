# MissionCriticalGrid — engineering work sample
Independent AI-assisted educational case study of a synthetic 24 MW IT campus, 110/20/0.4 kV. Not affiliated with a client, consultancy, or operating facility; not a construction design.

## Scope and evidence
- 38-bus reference network: 41 single-component outages, 124 solved states. [Native evidence](W3_NATIVE_EVIDENCE.md).
- Manufacturer-based UPS efficiency update: 42 steady states passed the predefined capacity screen; worst restored voltage 0.950815 pu. [Evidence](LR0_DESIGN_SENSITIVITY.md).
- Expanded model: 68 buses, 34 transformers, 32 MV feeders and 32 equivalent loads. All LV transformer paths represented. [Study protocol](DISTRIBUTION_STUDY_PROTOCOL.md).
- Independent AC solver and historical CT158/cable benchmarks: [shared verified engineering methods](https://github.com/Open-Energy-Methods/PowerSystemsLab/pull/2).
- Double-outage Boolean screen: 71 singles and 2485 pairs; 128 pairs disconnect one 1.5 MW IT block, nine disconnect all 24 MW. No reliability probability or continuity claim. [Evidence](W6_TOPOLOGY_SCREEN.md).

## Engineering decisions
The 38-bus result concealed the impact of missing downstream transformer losses. The expanded model's diagnostic run found 0.945437 pu following MV-section outage at nominal input, below assumed 0.95 threshold; 2 of 72 nominal/restored cases violate voltage. The 81-case sweep over upstream voltage, cooling and fixed synthetic tap positions produced 29 voltage violations. At tap -1: 1/27 violations, neutral: 9/27, +1: 19/27. Fixed ratio change is a promising option, not a qualified tap-control design. All 153 states subsequently passed power balance with tighter internal solver tolerance, with design flags unchanged. Fault reference corrections: transformer correction applies only in maximum case, and LV minimum voltage factor .90 matches the chosen 10% convention. Corrected fault run passed 18/18 comparisons (max relative discrepancy 1.1534e-14). [Run history](DISTRIBUTION_RUN_HISTORY.md), [diagnostic evidence](DISTRIBUTION_DIAGNOSTIC_RESULTS.json).

Continuous-current screening rejects 630 A MV switchgear for full 40 MVA transformer-rated 20 kV incomer (1154.7 A). UPS, generator and utility fault characteristics differ; prospective initial current alone cannot establish protection coordination. Exact equipment data, sequence networks, actual cable and breaker duty, source-dependent coordination and current standards review remain required. No settings selected.

## Recommendations
Investigate voltage regulation and transformer/cable impedance alternatives; compare load-dependent UPS conversion losses and cooling demand; assess protection under each supply mode, verify equipment and transfer constraints; extend reliability assessment with common-cause failures and battery/generator/cooling service limits. Do not equate converged power flows with service continuity or certified resilience.

The historical numerical checks and the topology screen are usable as a portfolio of engineering methods. The full corrected distribution verification workflow passed; physical design and actual equipment qualification remain open. No native commercial software, hardware validation, standards compliance or engineering certification claimed.

[Equipment and protection screen protocol](W4_W5_SCREEN_PROTOCOL.md): generic rating classes, synthetic inverse-time coordination, representative fixed-field generator current and manufacturer UPS sample comparisons. Calculation step passed in run 46769925809. [Results and limitations](W4_W5_SCREEN_RESULTS.md). No approved equipment or settings.

## W7 — Design alternatives
[Nine-option design study](DESIGN_OPTIONS_RESULTS.md): native 243/243 sensitivity states and 72/72 extended nominal states converged and passed numerical balance. Three combined alternatives passed the tested voltage and loading screens. The 40/2.5 MVA option with fixed ratio boost and cooling PF 0.98 retains capacity and avoids the larger LV transformer fault-current penalty in the equivalent-source screen. The higher-capacity option has the largest voltage margin but 71.925 kA prospective LV initial symmetrical current, above a hypothetical 65 kA class. Neither is an approved design. Full integrated verification of prior distribution workflow: [46770023874](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/46770023874).

## G01–G08 — initial grounding and asymmetrical faults
[Grounding study results](GROUNDING_RESULTS.md): 18 campus line-to-line native comparisons and 12 separate synthetic source/line fault comparisons passed. Independent sequence and phase-domain solutions agree for 112 hypothetical local grounding/fault cases, including BCG. Under assumed solidly grounded Dyn LV equivalent, minimum-case AG is 48.936 kA versus 46.697 kA three-phase; changing neutral resistance materially changes fault current. No actual campus zero-sequence network, earthing system design, protection settings, or native transformer-zero-sequence validation claimed. See [protocol](GROUNDING_PROTOCOL.md).

## Equipment short-circuit duty
[Utility duty verification](EQUIPMENT_DUTY_RESULTS.md): 54/54 radial utility-only cases, 162 bus initial/peak/thermal comparisons and 1968 native line/transformer terminal initial current comparisons passed. Maximum LV initial 57.416 kA RMS, peak 131.640 kA, 1 s thermal 58.015 kA. Restored LV fault path traced through surviving source and transformer, ideal MV coupler, feeder and LV transformer. Hypothetical equipment and conductor withstand screens only. Generator and UPS duties are distinct; no final equipment ratings or protection settings. [Protocol](EQUIPMENT_DUTY_PROTOCOL.md).

Separate [generator AC duty evidence](GENERATOR_AC_DUTY_RESULTS.json): analytical fixed-field AC envelope and midpoint quadrature verified; no DC or AVR recovery. Repeat utility and generator calculation workflow passed at tested commit 25ab8b3. Actual generator/UPS breaking and thermal duty remain open.

## Protection coordination (manufacturer-table screen)
[MicroLogic X protection study](PROTECTION_RESULTS.md): eight tests and 72 conditional timing comparisons passed execution, not all engineering screens. Six configurations across 12 available-current cases; three configurations pass the assumed time-margin screen, one fails all, one unresolved all, one fails nine/unresolved three. Reference margin 90 ms. Hypothetical 240 mm² conductor thermal screen fails at .5 s backup clearing bound. UPS and ground pickup-only checks retain source and measurement limitations. No actual breaker selection or settings.

## CT saturation and differential security
[CT differential study](CT_DIFFERENTIAL_RESULTS.md): six tests and 108 hypothetical external-fault cases at two timesteps. 56 saturation threshold crossings, 18 false assertions at generic lower slope, zero at higher slope in tested external cases; no classification changes with refinement. Manufactured harmonic cases demonstrate limitations of simple blocking. No actual CT qualification, proprietary relay reproduction or internal-fault dependability claim.

## Literature-derived multiple-source short circuits
[Published benchmark and multi-source study](MULTI_SOURCE_RESULTS.md): Boutsika & Papathanassiou Table 2 reconstructed five source contributions and 299.28 MVA hybrid total within .5% (actual combined 299.306 MVA). Thurner/Braun-inspired source-resolved network verified via augmented nodal equations and four native synthetic comparisons; 48 campus-inspired source/impedance cases. Two-generator representative 60.376 kA exceeds utility-only 51.613 kA; hypothetical overlap 103.963 kA. No actual source paralleling, generator/UPS dynamic qualification or equipment approval.

## Literature mitigation and generator dynamics
[Mitigation/recovery/load acceptance](MITIGATION_RECOVERY_RESULTS.md): reproduce published WF3 reactor fault level 24.47→16.2 MVA; 216 native campus load flows, 54 fault comparisons, five feasible mitigation alternatives under sampled constraints. Closed-tie sensitivity doubles MV initial current. Digitised OEM generator terminal envelope shows substantial excitation recovery and AC heating above fixed-field model. 96 coherent-bus droop/load-acceptance simulations independently checked; engineering frequency failures retained. No actual AVR, governor, switching or equipment approval.

## Generator restoration and UPS ramp-in
[Restoration study](GENERATOR_RESTORATION_RESULTS.md): Cummins T016 and Galaxy VX 1500 kW pp56–57 motivate 432 synthetic cases at two timesteps, 12 adaptive reference cases; numerical checks passed. 74/432 passed illustrative engineering criteria; two 20 s ramp schedules pass all 12 sampled parameter variants with explicit sharing. Active demand 4.710208 MW, no actual voltage, reserve, battery, engine/AVR or OEM transfer qualification.

## Generator-loss contingency and priority shedding
[Contingency results](GENERATOR_CONTINGENCY_RESULTS.md): Cummins T016-informed 864 cases at two timesteps and six adaptive reference comparisons, four tests passed. 136 pass the illustrative engineering screen; 728 failures retained. Charge-only and single UPS battery transfer cannot balance surviving capacity. Eight sampled policy/trigger groups pass all 12 rated-capacity variants at assumed 20 ms additional delay; derating fails reserve gate. Conditional battery bridge retains low-priority IT temporarily at battery energy cost. No actual UPS, breaker, generator, cooling or continuity qualification.

## Coupled voltage-frequency and reactive sharing
[Coupled RMS results](COUPLED_GENERATOR_RESULTS.md): Cummins T016 and STAMFORD representative reactance motivate classical two-machine AC network and separate P/Q control. 192 cases at two steps, five tests, three adaptive and rectangular KCL endpoint comparisons passed numerical gates. 72/192 engineering passes, including all 32 sampled explicit sharing cases with 20 s ramp. No model stops; 120 engineering failures retained. Generic controlled EMF only, no identified AVR, actual generator pairing, full capability curve or generator-loss voltage qualification.

## Coupled generator-loss and voltage-dependent loads
[Coupled contingency results](COUPLED_CONTINGENCY_RESULTS.md): five tests, 576 cases at two steps, six adaptive/scalar root comparisons and two exact prior coherent reductions passed numerical checks. 92 recovery passes, zero strict whole-event duty passes; 288 model stops. Worst initial current 1.733 pu PQ vs 1.595 pu conditional current-limited model. Model-form sensitivity changes 80 ms recovery classification. Actual transient withstand, UPS support, thermal service and generator N−1 continuity unqualified.

## Generation architecture and online reserve
[Architecture results](GENERATION_ARCHITECTURE_RESULTS.md): 64 static variants, 832 paired dynamic cases, four unit tests and adaptive references, 64 independent nodal fault checks passed. 504 strict engineering passes; 5×1.5 MW with charging inhibition passes all 32 sampled variants, but worst sampled bus initial current 92.162 kA. Smallest robust retain-charging capacity 10 MW. Symmetric generic model, no actual N−1 service or equipment qualification.

## Sectionalised generation and MV distribution
[Sectionalised generation results](SECTIONALISED_GENERATION_RESULTS.md): 432 LV and 1152 MV static/fault cases, five tests and 30 native pandapower comparisons passed. Six LV groups pass all sampled states at 85 kA initial-current screen, none at 65 kA; all 144 MV groups pass the sampled 65 kA LV/16 kA MV screen. Representative 5×1.5 MW, 20 kV, 3.15 MVA/8% local transformer yields 35.173 kA local initial current and .977764 pu minimum LV voltage. Static equilibria only, not transfer dynamics or actual equipment/continuity qualification.

## MV dynamics and supply resilience
[MV resilience results](MV_DYNAMIC_RESILIENCE_RESULTS.md): 1152 cases at two steps, four tests and four adaptive references passed numerical gates; 724 engineering passes. 5×1.5 MW with 3.15 MVA/8% transformer and charge inhibition passes all 32 sampled dynamic cases. 1080 separate static topology cases show 6×2 MW dual sections can restore both blocks after either MV section loss in sampled conditions; shared final LV bus remains failure point. No dynamic transfer or actual service qualification.
