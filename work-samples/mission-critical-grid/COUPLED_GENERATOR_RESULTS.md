# Coupled generator RMS dynamics and reactive sharing — verification results
[Successful workflow 48837028108](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48837028108), job 150166456421, tested commit a4409a151e517b7155fcde148771758520f20df0. Five unit tests and 192 cases at 10 and 5 ms, three adaptive DOP853 references and independent rectangular KCL endpoint roots passed. [Protocol](COUPLED_GENERATOR_PROTOCOL.md), [implementation](coupled_generator.py), [log-derived numerical evidence](COUPLED_GENERATOR_NATIVE_RESULTS.json). Full rows, traces and environment in the CI artifact. Prior PR #8 merged, main bf31999805448a1e869d6ab03cf2ead4f9b056a3. 
## Literature and model scope
Cummins T016 issue4 §3.4.2.2 pp24–25 and §7.4.3.3 pp224–228 motivates separate real-power/fuel and reactive-power/excitation controls. STAMFORD LV804W winding12 p3 supplies saturated Xd'=0.196 pu at 3.555 MVA, converted to candidate 3.125 MVA base. The code uses a classical two-machine lossless positive-sequence algebraic network and controlled internal EMFs, not a physical field-winding or identified OEM AVR. Separate rotor speeds/angles, measured terminal P and Q, governor antiwindup, reactive sharing, terminal MVA and current are included. Synthetic gains, damping, links, PF, transient Q pulse and criterion thresholds; no actual generator pairing or equipment qualification. 
## Independent nominal equilibrium arithmetic
At V=1 pu, equal P=2.355104 MW per set, terminal Q sharing, unequal .02/.06 pu links, solve q1+q2=Qload/S and q1+Xlink1*(p^2+q1^2)=q2+Xlink2*(p^2+q2^2) by bisection. These are bus-referred quantities in pu on each 3.125 MVA base, not dynamic results.
| Cooling PF | Bus Q MVAr | Bus MVA | Each terminal Q MVAr | Each terminal MVA | Link Q MVAr |
|---:|---:|---:|---:|---:|---:|
| 0.9 | 0.996708 | 4.814508 | 0.572312 | 2.423645 | 0.147916 |
| 0.98 | 0.805449 | 4.778578 | 0.475626 | 2.402652 | 0.145803 |
Active rating utilization 94.204%; terminal apparent-power utilization 77.557% or 76.885%. No rotor-field capability curve or thermal qualification.
## Engineering results
| Control | Pass /64 | Model stops | Worst V pu | Peak terminal MVA | Peak current pu |
|---|---:|---:|---:|---:|---:|
| reactive_droop | 16 | 0 | 0.982423 | 2.449649 | 0.790251 |
| voltage_integral | 24 | 0 | 0.986850 | 2.457565 | 0.784501 |
| voltage_and_share | 32 | 0 | 0.986761 | 2.449849 | 0.781920 |
72/192 pass all illustrative screening criteria; 120 failures retained. No model stops. All 96 ten-second ramp cases fail at least one criterion; no claim that every individual failure is caused by frequency. For 20 s ramp, droop passes 16/32, voltage integral 24/32, explicit sharing 32/32. Worst group nadir at 20 s about 49.1841 Hz; 10 s worst group nadir about 48.8786 Hz. All simulated terminal apparent power and current below candidate ratings. 
| Control | Ramp s | Cooling PF | Q pulse MVAr | Pass /8 | Worst V pu | Worst nadir Hz |
|---|---:|---:|---:|---:|---:|---:|
| reactive_droop | 10 | 0.9 | 0 | 0 | 0.987186 | 48.878586 |
| reactive_droop | 10 | 0.9 | 0.6 | 0 | 0.982423 | 48.878587 |
| reactive_droop | 10 | 0.98 | 0 | 0 | 0.989278 | 48.878587 |
| reactive_droop | 10 | 0.98 | 0.6 | 0 | 0.984587 | 48.878587 |
| reactive_droop | 20 | 0.9 | 0 | 0 | 0.987992 | 49.184100 |
| reactive_droop | 20 | 0.9 | 0.6 | 0 | 0.982423 | 49.184100 |
| reactive_droop | 20 | 0.98 | 0 | 8 | 0.990067 | 49.184100 |
| reactive_droop | 20 | 0.98 | 0.6 | 8 | 0.984587 | 49.184099 |
| voltage_integral | 10 | 0.9 | 0 | 0 | 0.994982 | 48.878584 |
| voltage_integral | 10 | 0.9 | 0.6 | 0 | 0.986850 | 48.878584 |
| voltage_integral | 10 | 0.98 | 0 | 0 | 0.996490 | 48.878585 |
| voltage_integral | 10 | 0.98 | 0.6 | 0 | 0.988465 | 48.878585 |
| voltage_integral | 20 | 0.9 | 0 | 4 | 0.994982 | 49.184100 |
| voltage_integral | 20 | 0.9 | 0.6 | 4 | 0.986850 | 49.184100 |
| voltage_integral | 20 | 0.98 | 0 | 8 | 0.997483 | 49.184100 |
| voltage_integral | 20 | 0.98 | 0.6 | 8 | 0.988465 | 49.184100 |
| voltage_and_share | 10 | 0.9 | 0 | 0 | 0.994948 | 48.878583 |
| voltage_and_share | 10 | 0.9 | 0.6 | 0 | 0.986761 | 48.878583 |
| voltage_and_share | 10 | 0.98 | 0 | 0 | 0.996476 | 48.878583 |
| voltage_and_share | 10 | 0.98 | 0.6 | 0 | 0.988386 | 48.878583 |
| voltage_and_share | 20 | 0.9 | 0 | 8 | 0.994948 | 49.184102 |
| voltage_and_share | 20 | 0.9 | 0.6 | 8 | 0.986761 | 49.184102 |
| voltage_and_share | 20 | 0.98 | 0 | 8 | 0.997469 | 49.184102 |
| voltage_and_share | 20 | 0.98 | 0.6 | 8 | 0.988386 | 49.184102 |
## Representative mismatched-link case
H=1.5 s, mechanical time constant 1 s, .02/.06 pu links, 20 s ramp, PF .9, .6 MVAr triangular pulse. 
| Control | Min V | Final V | Q1 MVAr | Q2 MVAr | Q mismatch kVAr | Result |
|---|---:|---:|---:|---:|---:|---|
| reactive_droop | 0.982424 | 0.989170 | 0.573654 | 0.574262 | 0.607801 | final_voltage |
| voltage_integral | 0.986851 | 1.000000 | 0.610815 | 0.533471 | 77.344493 | sharing |
| voltage_and_share | 0.986761 | 1.000000 | 0.572331 | 0.572333 | 0.001922 | pass |
Droop shares Q closely but misses final voltage tolerance. Voltage integral restores voltage but unequal links produce 77.344 kVAr terminal Q difference, exceeding 2% of 3.125 MVA (62.5 kVAr). Explicit sharing reduces this difference to ~1.922 var at the 90 s endpoint. This very small residual is a numerical property of an idealized controller and network, not a precision claim for physical controls. Separately coded scalar JS RK4 calculation of these three examples agreed with the CI values to displayed precision. 
## Numerical verification
Step refinement max minimum-voltage difference 2.8541558005912293e-10 pu, nadir difference 0.00000847068906750792 Hz, classification changes 0, stop classification changes 0. Max complex-power mismatch 7.113229329843195e-15 pu, aggregate swing integral residual 5.038070655105642e-14 MW s. Adaptive reference max nadir difference 1.0104152181611425e-8 Hz; independent rectangular KCL root endpoint voltage max difference 1.2212453270876722e-15 pu. Same model equations, not independent hardware validation. No generator-loss event in this model; prior contingency study remains separate.
## Next gate
Implement generator-loss topology and load control in the coupled network with verified initialized single-machine states, then examine excitation-supported voltage recovery, voltage-dependent motor/UPS load models, true dq transient states and generator capability limits. Actual inertia, damping, governor/AVR gains, source/connection data, UPS ramp/transfer and motor parameters required. No operational control settings or compliance claims.
