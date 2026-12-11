# Coupled generator loss — AC recovery and voltage-dependent load sensitivity
[Successful workflow 48839571796](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48839571796), job 150175548450, tested commit 16e0f072852feb3162269dec1e982af947ab9b32. Five unit tests, 576 cases at 10 and 5 ms, six selected adaptive DOP853 cases and independent scalar endpoint roots, two reductions to prior coherent solver passed. [Protocol](COUPLED_CONTINGENCY_PROTOCOL.md), [implementation](coupled_contingency.py), [log-derived numerical evidence](COUPLED_CONTINGENCY_NATIVE_RESULTS.json). Full rows, traces and dependency versions in workflow artifact. Prior PR #9 merged at main e33f8557083505c4e2c5c8afcaf039de2ef7487c.
## Scope and source traceability
Cummins T016 priority control and P/Q sharing as documented in prior protocols; NERC Incident Review – Considering Simultaneous Voltage-Sensitive Load Reductions (2024), p4, and reviewed Zhao/Tang/Zhao EMT paper §II motivate distinct electrical load representations. STAMFORD representative saturated Xd' converted to candidate generator base, not confirmed machine pairing. No manufacturer UPS input-current cap or motor model identified: voltage-dependent load laws are synthetic sensitivities. Initialize both machines at equal terminal P and Q, V=1 pu, retain selected survivor's excitation, mechanical power, speed and controller bias at loss of other machine. Lossless single-survivor classical AC network. Prior governor and controlled EMF; no stator/dq electromagnetic, actual field-current, or protection model.
## Immediate duty
| Model | Worst initial V pu | Peak initial current pu |
|---|---:|---:|
| pq | 0.88893750 | 1.73312806 |
| cooling_z | 0.90280462 | 1.65161596 |
| cooling_z_ups_limit | 0.90945592 | 1.59537415 |
Higher-reactance survivor gives 0.88894 pu and 1.73313 pu current for pure PQ, 0.90280 and 1.65162 for impedance cooling, 0.90946 and 1.59537 for impedance cooling plus conditional UPS current cap. Corresponding initial terminal MVA 4.961791/4.788000/4.653962. A separately implemented scalar high-root bisection gave the same initial results to displayed precision. Current base 3.125 MVA/400 V; nominal phase current approximately 4510.55 A. These are positive-sequence quasi-steady RMS load currents following a topology change, not peak asymmetrical short-circuit current or actual transient generator withstand. All exceed the continuous rating before action. The strict screen is deliberately conservative; failure is not proof of damage.
## Engineering results
| Load model | Recovery pass /192 | Strict pass | Reached model boundary /192 |
|---|---:|---:|---:|
| pq | 28 | 0 | 96 |
| cooling_z | 32 | 0 | 96 |
| cooling_z_ups_limit | 32 | 0 | 96 |
Total 92/576 recovery passes, 0/576 strict passes and 288/576 model stops. All charge-only and single-UPS battery policies reach a model validity boundary; direct shedding and 15 s bridge complete all trajectories. All derated survivor cases fail the recovery screen; retained nominal load 2.365630 MW is above 95% of available 2.375 MW. No full N−1 continuity demonstrated. Model stop at missing algebraic solution/low voltage or 40 Hz, not physical trip; stopped energies truncated. Reported minimum frequency before stop uses last valid sample, not the stop crossing. 
## Rated survivor: action delay and model sensitivity
| Load model | Policy | 20 ms recovery /8 | 80 ms recovery /8 | 200 ms recovery /8 |
|---|---|---:|---:|---:|
| pq | direct_priority | 8 | 6 | 0 |
| pq | bridge15 | 8 | 6 | 0 |
| cooling_z | direct_priority | 8 | 8 | 0 |
| cooling_z | bridge15 | 8 | 8 | 0 |
| cooling_z_ups_limit | direct_priority | 8 | 8 | 0 |
| cooling_z_ups_limit | bridge15 | 8 | 8 | 0 |
20 ms: 48/48 recovery passes. 80 ms: 44/48 recovery passes. 200 ms: 0/48 recovery passes. At 80 ms, constant PQ is not robust, both voltage-dependent alternatives pass sampled rated-survivor groups. This change in classification is model-form sensitivity, not evidence that the actual plant will ride through. All 200 ms rated cases fail. Actual action delay and transient capability unknown.
## Representative higher-reactance survivor, 20 ms trip trigger
H=1.5 s, mechanical response 1 s, droop 5%, 2.5 MW survivor.
| Model | Policy | Frequency nadir Hz | Post-action min V pu | Peak post-action current pu | Battery kWh | Commanded unserved IT kWh |
|---|---|---:|---:|---:|---:|---:|
| pq | direct_priority | 49.747496 | 0.997798 | 0.777980 | 0.000000 | 37.491667 |
| cooling_z | direct_priority | 49.761483 | 0.997776 | 0.777399 | 0.000000 | 37.491667 |
| cooling_z_ups_limit | direct_priority | 49.773414 | 0.997742 | 0.777416 | 0.000657 | 37.491667 |
| pq | bridge15 | 49.742651 | 0.992747 | 0.794906 | 8.116980 | 31.241667 |
| cooling_z | bridge15 | 49.762164 | 0.992861 | 0.790923 | 8.116980 | 31.241667 |
| cooling_z_ups_limit | bridge15 | 49.774170 | 0.992743 | 0.790953 | 8.117637 | 31.241667 |
All six recovery pass and strict fail; estimated above-continuous-current/MVA duration .02 s and post-action duration zero. Bridge retains both cooling loads for 15 s and avoids 6.25 kWh commanded unserved IT, conditional battery demand ~8.117 kWh. At 90 s all recover to 2.365630 MW, 0.650078 MVAr, 2.453326 MVA, current .776267 pu, 134.370 kW active reserve. Instantaneous cooling removal at IT shutdown idealized; reduced cooling electrical energy not evidence of thermal service. Battery current-limiting model adds very small pre-action battery draw in the representative direct shedding case, not measured UPS behavior.
## Numerical verification
Step refinement max minimum voltage difference 0 pu, nadir 0.00010589680024253312 Hz, stop-time difference 0.010000000000000009 s, recovery classification changes 0, stop classification changes 0. Max algebraic residual 8.881784197001252e-16 pu-squared, swing integral residual 1.2168044349891716e-13 MW s. Selected adaptive maximum nadir discrepancy 0.000008860380553699088 Hz; endpoint independent scalar root voltage discrepancy 1.3877787807814457e-14 pu. Two selected pure PQ nadir and battery-energy results reproduce prior coherent solver exactly. These verify the numerical implementation and reduction, not physical generator/UPS behavior.
## Open physical design gates
Actual generator overload duration/current capability and field limits, protection, governor/AVR parameters, UPS DC power and SOC, voltage-dependent motor/VFD response and cooling dependencies. Study additional online generator reserve and modified partitioning to address the immediate duty rather than tuning controller delays alone. Physical induction-machine and EMT benchmark remain open. No operating settings, generator qualification, safe switching or service continuity approved.
