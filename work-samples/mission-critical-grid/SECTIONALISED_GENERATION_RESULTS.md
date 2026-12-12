# Sectionalised generation and MV distribution — verified numerical results

[Successful workflow 48851400255](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/48851400255), job 150217511725, tested commit 40306923c5820e8eff93c91c3554d726eea7aa50. Five unit tests passed; 432 LV and 1152 MV cases evaluated. [Protocol](SECTIONALISED_GENERATION_PROTOCOL.md), [implementation](sectionalised_generation.py), [log-derived numerical evidence](SECTIONALISED_GENERATION_NATIVE_RESULTS.json). Full scenario rows and environment in the CI artifact. PR #11 merged at main b442f85e1c6e2d7d10d5ac0062f210b312dcac2b. First run 48851094538 failed the native transformer calculation due to positional parameter ordering (vk/vkr); corrected using named parameters without changing physical inputs or screening criteria. Four other tests passed in failed run; no result JSON was exported then.

## Literature and scope
Cummins T016 A040W370 issue4 §5.3.1 discusses higher-voltage generation with local transformation or sectionalised distribution when LV bus current or available fault level becomes impractical. Boutsika & Papathanassiou (2008) EPSR 78 pp1181–1191 §6 discusses fault-level reduction. Prior AGN005-derived source path model retained. Three banks, equal-load sections, all IT/cooling retained, 95/100% active capacity and .02/.06 pu source links; loss of one generator only. In every grouped comparison normal charging retained and the specified action applies after generator loss. The LV calculation is a scheduled AC equilibrium with both buses regulated at 1 pu, not evidence that the actual excitation/load-sharing controllers can achieve the equilibrium or that transient response is adequate. All transformer and reactor data and current envelopes are hypothetical. Generator impedance family scaled to unit ratings and MV voltage, not actual machine selection.

## LV static and fault screen
| Bank MW | Tie mΩ | Postloss action | AC pass | 65 kA pass | 85 kA pass | Max initial kA | Max tie A | Max section injection A |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| 5 × 1.5 | open | retain | 8/12 | 8/12 | 8/12 | 55.297 | 0.0 | 3474.6 |
| 5 × 1.5 | open | inhibit | 8/12 | 8/12 | 8/12 | 55.297 | 0.0 | 3474.6 |
| 5 × 1.5 | 0.25 | retain | 8/12 | 2/12 | 6/12 | 90.747 | 1700.0 | 5145.1 |
| 5 × 1.5 | 0.25 | inhibit | 12/12 | 4/12 | 10/12 | 90.747 | 1563.2 | 4733.7 |
| 5 × 1.5 | 0.50 | retain | 8/12 | 2/12 | 6/12 | 89.438 | 1700.0 | 5145.3 |
| 5 × 1.5 | 0.50 | inhibit | 12/12 | 4/12 | 10/12 | 89.438 | 1563.3 | 4733.9 |
| 5 × 1.5 | 1.00 | retain | 8/12 | 2/12 | 6/12 | 87.088 | 1700.1 | 5145.8 |
| 5 × 1.5 | 1.00 | inhibit | 12/12 | 4/12 | 10/12 | 87.088 | 1563.3 | 4734.3 |
| 5 × 1.5 | 2.00 | retain | 8/12 | 4/12 | 8/12 | 83.242 | 1700.2 | 5146.9 |
| 5 × 1.5 | 2.00 | inhibit | 12/12 | 6/12 | 12/12 | 83.242 | 1563.4 | 4735.2 |
| 5 × 1.5 | 4.00 | retain | 8/12 | 6/12 | 8/12 | 77.796 | 1700.4 | 5148.9 |
| 5 × 1.5 | 4.00 | inhibit | 12/12 | 8/12 | 12/12 | 77.796 | 1563.6 | 4737.0 |
| 4 × 2 | open | retain | 4/12 | 4/12 | 4/12 | 49.153 | 0.0 | 3474.6 |
| 4 × 2 | open | inhibit | 4/12 | 4/12 | 4/12 | 49.153 | 0.0 | 3474.6 |
| 4 × 2 | 0.25 | retain | 12/12 | 4/12 | 10/12 | 95.823 | 1133.3 | 4585.8 |
| 4 × 2 | 0.25 | inhibit | 12/12 | 4/12 | 10/12 | 95.823 | 1042.2 | 4219.7 |
| 4 × 2 | 0.50 | retain | 12/12 | 4/12 | 10/12 | 93.580 | 1133.3 | 4585.9 |
| 4 × 2 | 0.50 | inhibit | 12/12 | 4/12 | 10/12 | 93.580 | 1042.2 | 4219.8 |
| 4 × 2 | 1.00 | retain | 12/12 | 4/12 | 10/12 | 89.682 | 1133.3 | 4586.1 |
| 4 × 2 | 1.00 | inhibit | 12/12 | 4/12 | 10/12 | 89.682 | 1042.2 | 4220.0 |
| 4 × 2 | 2.00 | retain | 12/12 | 4/12 | 12/12 | 83.631 | 1133.4 | 4586.6 |
| 4 × 2 | 2.00 | inhibit | 12/12 | 4/12 | 12/12 | 83.631 | 1042.2 | 4220.5 |
| 4 × 2 | 4.00 | retain | 12/12 | 6/12 | 12/12 | 75.702 | 1133.5 | 4587.6 |
| 4 × 2 | 4.00 | inhibit | 12/12 | 6/12 | 12/12 | 75.702 | 1042.3 | 4221.3 |
| 5 × 2 | open | retain | 8/12 | 6/12 | 8/12 | 73.729 | 0.0 | 3474.6 |
| 5 × 2 | open | inhibit | 8/12 | 6/12 | 8/12 | 73.729 | 0.0 | 3474.6 |
| 5 × 2 | 0.25 | retain | 8/12 | 0/12 | 2/12 | 120.400 | 1700.0 | 5145.1 |
| 5 × 2 | 0.25 | inhibit | 12/12 | 0/12 | 4/12 | 120.400 | 1563.2 | 4733.7 |
| 5 × 2 | 0.50 | retain | 8/12 | 0/12 | 2/12 | 118.156 | 1700.0 | 5145.3 |
| 5 × 2 | 0.50 | inhibit | 12/12 | 0/12 | 4/12 | 118.156 | 1563.3 | 4733.9 |
| 5 × 2 | 1.00 | retain | 8/12 | 0/12 | 2/12 | 114.258 | 1700.1 | 5145.8 |
| 5 × 2 | 1.00 | inhibit | 12/12 | 0/12 | 4/12 | 114.258 | 1563.3 | 4734.3 |
| 5 × 2 | 2.00 | retain | 8/12 | 0/12 | 4/12 | 108.208 | 1700.2 | 5146.9 |
| 5 × 2 | 2.00 | inhibit | 12/12 | 0/12 | 6/12 | 108.208 | 1563.4 | 4735.2 |
| 5 × 2 | 4.00 | retain | 8/12 | 2/12 | 6/12 | 100.278 | 1700.4 | 5148.9 |
| 5 × 2 | 4.00 | inhibit | 12/12 | 2/12 | 8/12 | 100.278 | 1563.6 | 4737.0 |

6/36 groups pass all 12 sampled states at 85 kA; zero at 65 kA. Independent open 3/2 sections of 5×1.5 MW give max 55.297 kA, but fail four of twelve states because loss on the two-unit side leaves insufficient local capacity. A 2 mΩ closed reactor tie with charging inhibition gives 83.242 kA and 12/12 passes; 4 mΩ gives 77.796 kA and 12/12. The latter requires max tie 1563.58 A, max aggregate section generator injection 4737.02 A, tie resistive loss 0.587 kW under assumed R/X=.02. No individual reactor thermal, short-circuit force, losses beyond series R, switching or protection qualification. Four 2 MW sets with 2 or 4 mΩ tie also pass 85 kA with or without charging inhibition. No dynamic claim from these scheduled states; prior common-bus symmetric model does not verify tied unequal sections.

## MV local transformation
144/144 groups pass all eight sampled normal/one-generator-loss states at 65 kA LV and 16 kA MV initial-current screens. This reflects the particular bounded parameters, not unrestricted feasibility. 11/20 kV variants have identical LV results for identical pu machine/transformer data; MV current scales inversely with voltage. Selected 5×1.5 MW, 20 kV, charge inhibition, normal regulated MV bus 1 pu:
| Transformer MVA | vk % | Max LV fault kA | Min LV V pu | Max LV A | Max MV A | Max total transformer resistive loss kW |
|---:|---:|---:|---:|---:|---:|---:|
| 2.5 | 6 | 36.445 | 0.976767 | 3557.2 | 142.29 | 48.59 |
| 2.5 | 8 | 30.299 | 0.971197 | 3577.6 | 143.10 | 49.15 |
| 2.5 | 10 | 25.936 | 0.965162 | 3600.0 | 144.00 | 49.77 |
| 3.15 | 6 | 41.647 | 0.981910 | 3538.6 | 141.54 | 38.16 |
| 3.15 | 8 | 35.173 | 0.977764 | 3553.6 | 142.14 | 38.49 |
| 3.15 | 10 | 30.452 | 0.973345 | 3569.7 | 142.79 | 38.84 |
Common MV bus maximum no-load initial 1.84323 kA at 20 kV, 3.35133 kA at 11 kV; not a full IEC fault duty or actual MV switchgear selection. Local 3.15 MVA / 8% alternative has 35.173 kA max local fault vs 92.162 kA prior common LV bus, minimum V .977764, 38.49 kW max total modeled transformer series loss. 2.5 MVA / 10% reduces fault to 25.936 kA but minimum voltage .965162 and maximum LV current 3599.99 A vs nameplate 3608.44 A, very little continuous current margin. No iron loss or magnetizing current, transformer inrush, actual thermal capacity or dynamic voltage response. Common MV bus and dedicated transformer remain single points of failure; no bus or transformer loss modeled. Retain-charge static feasibility does not imply dynamic feasibility (prior 5×1.5 common bus failed 2/32 retain-charge dynamic cases). No unique preferred voltage or transformer size without costs, cable lengths, actual machine data, protection and reliability constraints.

## Verification
8 native tied LV load flows, max tie active-flow difference 1.0245404524766855e-10 MW; 16 physical voltage-ratio MV/LV transformer load flows, maximum numerical difference in separately compared voltage/active/reactive values 7.239508992284982e-11 (mixed pu/MW/MVAr maximum, not a physical combined unit); 6 LV-equivalent native fault comparisons, max difference 5.684341886080802e-14 kA after explicit removal of pandapower's 1.1 voltage factor for the 1 pu no-load benchmark. Max independent analytical versus nodal fault phasor discrepancy 4.389195423578223e-11 A across all calculated cases. No IEC transformer correction factor in the independent no-load fault calculation. All native fault checks are LV equivalent networks; physical MV/LV transformer native verification is load flow, not native transformer short-circuit verification. 

## Next gate
Model generator-loss dynamics in the candidate MV architecture with transformer losses and voltage-dependent loads, and unequal-section LV dynamic sharing with tie impedance, then transformer and bus contingencies, explicit alternate feeds and protection zone/duty checks. Actual generator/transformer/reactor ratings, earth fault, peak/breaking/thermal duty, common-mode failures, transfer synchronization, dynamic load acceptance and cost open. No N−1 continuity, hardware or commissioning approval.
