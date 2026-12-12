# MV dynamics and supply resilience — numerical results

[Successful expanded workflow 48952525285](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48952525285), job 150562886751, tested commit 4296b4f635f9cfca8e2f89a34ba3545ad870bb3c. Four tests, 1152 dynamic cases at 10 and 5 ms, four adaptive references, and 1080 separate static restoration scenarios. [Protocol](MV_DYNAMIC_RESILIENCE_PROTOCOL.md), [implementation](mv_dynamic_resilience.py), [log-derived numerical evidence](MV_DYNAMIC_RESILIENCE_NATIVE_RESULTS.json). Full rows, topology assignments, traces and environment in the CI artifact. Initial workflow 48952297130 passed the 768-case 6/10% grid and two references (512 engineering passes); expanded to explicitly test shortlisted 8% without changing prior criteria.

## Scope
Cummins T016 issue4 §5.3.1 p106 and §5.10.2.5 Fig70 motivate local transformation and alternate transfer paths; Eaton Power Distribution Systems August 2017 sheet 01 031 (1.3-3) lists secondary-selective and sparing-transformer arrangements. Dynamic model symmetric common MV bank, identical generator/transformer paths; two constant-PQ loads; exact preloss equilibrium, resistive transformer loss in swing equation, MV regulated at nominal, local LV solved electrically. No identified machine/exciter, voltage-dependent cooling or UPS response, transformer inrush, individual rotor dynamics or dynamic transfer. 11 and 20 kV have same referred pu network in this model. Whole-event continuous duty screen is conservative, not a normative transient withstand criterion.

## Dynamic results
724/1152 engineering passes; 428 failures retained; no model stops. 15/36 groups pass all 32 sampled variants. Each group varies H, T, droop, active derating and link impedance. Charging inhibition modeled at 80 ms, not an actual qualified action time.
| Bank MW | Transformer MVA | vk % | Retain pass /32 | Inhibit pass /32 | Min LV pu | Worst retain nadir Hz | Worst inhibit nadir Hz | Peak transformer current pu |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| 5 × 1.5 | 2.5 | 6 | 28 | 32 | 0.963612 | 48.942421 | 49.396135 | 0.999263 |
| 5 × 1.5 | 2.5 | 8 | 0 | 0 | 0.957051 | 48.942080 | 49.396132 | 1.006113 |
| 5 × 1.5 | 2.5 | 10 | 0 | 0 | 0.949935 | 48.941704 | 49.396134 | 1.013649 |
| 5 × 1.5 | 3.15 | 6 | 28 | 32 | 0.969370 | 48.947607 | 49.396717 | 0.788355 |
| 5 × 1.5 | 3.15 | 8 | 28 | 32 | 0.964489 | 48.947410 | 49.396714 | 0.792344 |
| 5 × 1.5 | 3.15 | 10 | 28 | 32 | 0.959288 | 48.947197 | 49.396712 | 0.796640 |
| 4 × 2 | 2.5 | 6 | 12 | 16 | 0.960449 | 48.611296 | 49.146230 | 1.002554 |
| 4 × 2 | 2.5 | 8 | 0 | 0 | 0.953638 | 48.610785 | 49.146189 | 1.009714 |
| 4 × 2 | 2.5 | 10 | 0 | 0 | 0.946249 | 48.610220 | 49.146148 | 1.017599 |
| 4 × 2 | 3.15 | 6 | 24 | 32 | 0.966361 | 48.619089 | 49.147382 | 0.790810 |
| 4 × 2 | 3.15 | 8 | 24 | 32 | 0.961295 | 48.618797 | 49.147356 | 0.794977 |
| 4 × 2 | 3.15 | 10 | 24 | 32 | 0.955897 | 48.618482 | 49.147330 | 0.799467 |
| 5 × 2 | 2.5 | 6 | 32 | 32 | 0.967922 | 49.247428 | 49.547174 | 0.994813 |
| 5 × 2 | 2.5 | 8 | 16 | 16 | 0.961672 | 49.247312 | 49.547175 | 1.001278 |
| 5 × 2 | 2.5 | 10 | 0 | 0 | 0.954903 | 49.247184 | 49.547180 | 1.008376 |
| 5 × 2 | 3.15 | 6 | 32 | 32 | 0.973485 | 49.249155 | 49.547594 | 0.785023 |
| 5 × 2 | 3.15 | 8 | 32 | 32 | 0.968832 | 49.249088 | 49.547593 | 0.788793 |
| 5 × 2 | 3.15 | 10 | 32 | 32 | 0.963877 | 49.249015 | 49.547594 | 0.792848 |
All 2.5 MVA/10% cases fail whole-event criteria, despite earlier static feasibility. All 2.5 MVA/8% cases in 5×1.5 and 4×2 fail; some 5×2 pass. In 5×1.5 MW, 3.15 MVA/8% with charging inhibition passes 32/32, worst LV .964489 pu, nadir 49.396714 Hz, transformer current .792344 pu. Retain-charge passes 28/32. The 3.15 MVA/10% variant also passes 32/32 with inhibition, but has lower worst LV .959288 pu. 5×2 MW with 3.15 MVA passes all sampled cases even with charging retained. No actual transformer/engine qualification.
Representative H=1.5 s, T=1 s, 5% droop, 95% available MW, .06 pu link, 5×1.5 bank:
| vk % | Action | Min LV | Min MV | Nadir Hz | Final generator MW | Final loss kW | Final reserve MW |
|---:|---|---:|---:|---:|---:|---:|---:|
| 8 | retain | 0.964489 | 0.987079 | 48.947410 | 4.748693 | 38.485 | 0.951307 |
| 8 | inhibit80 | 0.964489 | 0.987079 | 49.396714 | 4.363775 | 32.515 | 1.336225 |
| 10 | retain | 0.959288 | 0.986416 | 48.947197 | 4.749043 | 38.836 | 0.950957 |
| 10 | inhibit80 | 0.959288 | 0.986416 | 49.396712 | 4.364046 | 32.786 | 1.335954 |

## Post-isolation topology
Separate exhaustive assignment of zero or one available transformer per block, no parallel secondary feeds; ideal isolation and available alternate paths; 3.15 MVA/8%, 1 pu MV. Common radial two transformers, common redundant four (dedicated pair per block, not one shared spare), dual independent MV sections four (one path per block from each section). 1080 scenarios across five banks and eight derating/link/charging combinations per topology. The following counts are minimum over sampled variants, per contingency class; generator event types grouped by identical section, not individual asset count or probability.
| Topology | Bank MW | Normal | Generator loss | Transformer loss | MV loss | LV endpoint loss |
|---|---|---:|---:|---:|---:|---:|
| common_radial | 5 × 1.5 | 1/1 | 1/1 | 0/2 | 0/1 | 0/2 |
| common_radial | 4 × 2 | 1/1 | 1/1 | 0/2 | 0/1 | 0/2 |
| common_radial | 5 × 2 | 1/1 | 1/1 | 0/2 | 0/1 | 0/2 |
| common_radial | 6 × 2 | 1/1 | 1/1 | 0/2 | 0/1 | 0/2 |
| common_radial | 6 × 2.5 | 1/1 | 1/1 | 0/2 | 0/1 | 0/2 |
| common_spare | 5 × 1.5 | 1/1 | 1/1 | 4/4 | 0/1 | 0/2 |
| common_spare | 4 × 2 | 1/1 | 1/1 | 4/4 | 0/1 | 0/2 |
| common_spare | 5 × 2 | 1/1 | 1/1 | 4/4 | 0/1 | 0/2 |
| common_spare | 6 × 2 | 1/1 | 1/1 | 4/4 | 0/1 | 0/2 |
| common_spare | 6 × 2.5 | 1/1 | 1/1 | 4/4 | 0/1 | 0/2 |
| dual_section | 5 × 1.5 | 1/1 | 1/2 | 4/4 | 0/2 | 0/2 |
| dual_section | 4 × 2 | 1/1 | 0/2 | 4/4 | 0/2 | 0/2 |
| dual_section | 5 × 2 | 1/1 | 2/2 | 4/4 | 1/2 | 0/2 |
| dual_section | 6 × 2 | 1/1 | 2/2 | 4/4 | 2/2 | 0/2 |
| dual_section | 6 × 2.5 | 1/1 | 2/2 | 4/4 | 2/2 | 0/2 |
6×2 MW is smallest tested dual-section bank that restores both blocks after either entire MV section lost and all transformer/generator event types. At 95% derating, surviving 3×2 MW provides 5.7 MW; generator-side demand 4.748693 MW including 38.485 kW transformer resistive loss, reserve .951307 MW. Independent scalar arithmetic agrees. 12 MW installed vs 7.5 MW original: +60%, not cost estimate. No endpoint LV bus outage recoverable. Static feasibility of alternative feed does not establish dynamic transfer, fault clearing, cooling or battery service. Six-unit banks are NOT simulated dynamically in this work and fault duty not recomputed. No topology approval.

## Verification
Max step nadir difference 0.0000904976796931578 Hz, minimum LV difference 0 pu (minimum occurs at initial postloss point), pass classification changes 0, stop classification changes 0. Max aggregate swing residual 2.6645352591003757e-15 MW s, algebraic residual 2.1039843101064374e-15 pu. Four adaptive references max nadir discrepancy 0.00002056238114533926 Hz; independent scalar final root max voltage difference 1.1324274851176597e-14 pu. Same model RHS in both time integrators; no hardware validation. No new native pandapower cross-check; previous PR12 transformer load-flow reference reused in unit test.

## Next gate
Dynamic transfer of full block after MV section loss for 6×2 MW, UPS walk-in and battery bridge including cooling restart, alternate feeder and LV A/B redundancy, individual machine sharing, transformer energization and updated fault/protection duty for split sections. Actual equipment, switch timing, generator/transformer capability, battery autonomy, thermal continuity, common mode and economics unqualified. No N−1 continuity or settings approval.
