# Generation architecture and online reserve — verified numerical results

[Successful workflow 48846156703](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48846156703), job 150198993026, tested commit 041ae2b9d2ac2e08af344a2446ed0bea89a31f2e. Four tests, 832 dynamic cases at 10 and 5 ms, four adaptive references and 64 independent complex nodal fault comparisons passed. [Protocol](GENERATION_ARCHITECTURE_PROTOCOL.md), [implementation](generation_architecture.py), [log-derived numerical evidence](GENERATION_ARCHITECTURE_NATIVE_RESULTS.json). Full static/dynamic rows, selected traces and environment in the CI artifact. Prior PR #10 merged at f0cfb9c9a213ddeacf55c3b87c7d508259b21ebd.

## Literature and scope
Cummins T016 A040W370 issue4 §5.3.4 pp107–108 and §5.5 pp111–112: generator count/rating, worst-case transient demand and online reserve. STAMFORD AGN005 issue D p9: individual source links and shared distribution impedance. Candidate 1.5/2/2.5/3 MW equal units with representative per-unit impedance family, not manufacturer-specific selections. All units online; installed offline capacity is not spinning reserve. Exact equal-unit symmetric subspace of classical lossless RMS model; identical links, controls, speed and EMF among survivors, no relative-angle/asymmetry claim. All IT/cooling constant PQ retained; compare full 4.710208 MW versus inhibit charging at assumed 80 ms (4.331261 MW). No real UPS response, cooling service or continuity qualification.

## Static and dynamic architecture comparison
64 static variants, 52 pretrip-capacity feasible (832 dynamic cases at 16 parameter/action combinations each). Twelve static variants excluded solely because they cannot carry pretrip demand. In group JSON, cases=0 and zero nadir/voltage/current are placeholders for not simulated, not physical measurements. 504/832 strict passes, 328 failures including 232 model boundary stops. Stop is an algebraic/frequency validity boundary, not a physical trip. Retain all failures. For stopped groups the worst nadir is last valid sample, not the event boundary. Whole-event continuous limits conservative; actual transient capability not known.
| Count × unit MW | Installed MW | Retain charging pass /32 | Inhibit charging pass /32 | Worst nadir retain Hz | Worst nadir inhibit Hz | Max normal bus initial kA | Max remote initial kA |
|---|---:|---:|---:|---:|---:|---:|---:|
| 2 × 1.5 | 3 | not simulated | not simulated | — | — | 36.865 | 35.107 |
| 2 × 2 | 4 | not simulated | not simulated | — | — | 49.153 | 46.071 |
| 2 × 2.5 | 5 | 0 | 0 | 40.01544 | 40.00973 | 61.441 | 56.689 |
| 2 × 3 | 6 | 0 | 0 | 40.00504 | 40.00900 | 73.729 | 66.976 |
| 3 × 1.5 | 4.5 | not simulated | not simulated | — | — | 55.297 | 51.422 |
| 3 × 2 | 6 | 0 | 0 | 40.00316 | 40.00125 | 73.729 | 66.976 |
| 3 × 2.5 | 7.5 | 6 | 18 | 45.79880 | 47.90335 | 92.162 | 81.815 |
| 3 × 3 | 9 | 18 | 24 | 48.05806 | 48.70344 | 110.594 | 95.981 |
| 4 × 1.5 | 6 | 0 | 0 | 40.00004 | 40.00017 | 73.729 | 66.976 |
| 4 × 2 | 8 | 24 | 32 | 48.64634 | 49.15168 | 98.306 | 86.609 |
| 4 × 2.5 | 10 | 32 | 32 | 49.00722 | 49.32134 | 122.882 | 105.070 |
| 4 × 3 | 12 | 32 | 32 | 49.17269 | 49.43445 | 147.458 | 122.451 |
| 5 × 1.5 | 7.5 | 30 | 32 | 48.96572 | 49.39894 | 92.162 | 81.815 |
| 5 × 2 | 10 | 32 | 32 | 49.25542 | 49.54921 | 122.882 | 105.070 |
| 5 × 2.5 | 12.5 | 32 | 32 | 49.40433 | 49.63937 | 153.603 | 126.637 |
| 5 × 3 | 15 | 32 | 32 | 49.50361 | 49.69947 | 184.323 | 146.673 |

Three 2.5 MW sets have only 39.792 kW reserve after derated N−1 at full charge, 418.739 kW with charging inhibited. Even with inhibition they pass only 18/32 and worst nadir 47.90335 Hz; static capacity alone insufficient. Five 1.5 MW sets have the same 7.5 MW installed but 5.7 MW derated N−1 capacity, 989.792 kW full-load reserve, 1368.739 kW with charge inhibited. With 80 ms inhibition pass 32/32, worst nadir 49.398944 Hz and min voltage .989532 pu, peak current .648725 pu. Without inhibition pass 30/32, worst nadir 48.965723 Hz. Four 2 MW sets with inhibition pass 32/32, worst nadir 49.151680 Hz. Smallest installed capacity that passes all sampled cases without charging inhibition is 10 MW (4×2.5 or 5×2); latter has higher worst nadir 49.255417 Hz versus 49.007223. These are sampled engineering screens, not physical design selection.
## Fault-current implications
No-load balanced initial 1 pu generator emf, same representative Xd''/R per-unit family on each assumed rating, individual connection impedance plus fixed shared .2+j.3 milliohm feeder. No utility overlap or converter/motor current. Worst sampled common-bus current for 5×1.5 MW is 92.162 kA, remote 81.815 kA; after loss one unit bus 73.729 kA. Same total installed MW as 3×2.5 MW gives same initial bus fault level by assumed scaling, but postloss current differs. 4×2 MW gives bus 98.306 kA; 5×2 MW gives 122.882 kA. All robust architectures exceed hypothetical 85 kA bus comparison at lowest sampled link reactance. Not breaker selection, peak, breaking or thermal duty. Static and fault studies separate from loaded RMS dynamics. 64 normal remote fault cases agree with prior nodal solver, max difference 7.105427357601002e-14 kA.
## Pareto screen
12 count/rating/action groups pass all 32 sampled variants. 4 non-dominated groups under installed MW, maximum sampled bus initial fault current and worst frequency nadir:
| Count × MW | Action | Installed MW | Worst nadir Hz | Bus fault kA |
|---|---|---:|---:|---:|
| 5 × 1.5 | inhibit80 | 7.5 | 49.398944 | 92.161508 |
| 5 × 2 | inhibit80 | 10 | 49.549208 | 122.882010 |
| 5 × 2.5 | inhibit80 | 12.5 | 49.639367 | 153.602513 |
| 5 × 3 | inhibit80 | 15 | 49.699472 | 184.323015 |
Pareto objectives omit generator count as a separate cost/maintenance criterion, charging interruption, actual cost/fuel, and protection/voltage asymmetry. Consequently an inhibition option can dominate retention even though operational consequences differ. No unique commercial optimum. Smallest robust retain-only group(s): 4×2.5 MW, 5×2 MW. Separate no-inhibition comparison retained.
## Verification
Max step nadir difference 0.0001219715341136407 Hz, min-voltage 0 pu, pass classification changes 0, stop classification changes 0. Max swing residual 1.9246826354901714e-12 MW s and algebraic residual 6.661338147750939e-16. Four adaptive cases max nadir error 0.000016475972685725537 Hz; same equations in two integrators. Independent scalar implementation at 20 ms confirmed selected six architecture pairs' pass counts; not physical validation.
## Next engineering gate
Sectionalized generator buses, fault-limiting reactors or MV generation and distribution should be examined to reduce fault level while preserving postloss reserve and transfer feasibility. Real equipment short-time capability, voltage regulation, actual source parameters and cost, asymmetric machine dynamics, common-mode contingencies, grounding, protection, synchronization and load transfer remain unqualified. No actual N−1 service, installation, breaker or controller approval.
