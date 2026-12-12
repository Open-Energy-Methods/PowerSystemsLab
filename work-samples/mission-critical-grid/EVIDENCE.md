# Evidence register

| Claim | Evidence | Status |
|---|---|---|
| Preliminary nameplate arithmetic | screening.py, PRELIMINARY_SCREEN.md | local analytical checks passed; review pending |
| Network solver qualification | W0, PR #2 | initial balanced and synthetic fault benchmarks passed; full W0 open |
| Equipment selection | W1 | not qualified |
| Solved AC load flow | W2_NATIVE_EVIDENCE.md | native smoke tests passed; design review open |
| Contingencies | W3_NATIVE_EVIDENCE.md | 41 outages, 124 states passed capacity screen; no service continuity claim |
| IEC 60909 faults | shared faultphysics benchmark (PR #2) | five native synthetic benchmark comparisons passed; campus duty model blocked |
| Selectivity and protection | shared relay benchmark (PR #2) | 11 analytical unit tests passed across faults and relays; generic relay model only; campus settings unqualified |
| Resilience | W6 | not available |
| Design alternatives | W7 | not available |
| PowerFactory cross-check | W8 | not available; licence pending |
| PSCAD native studies | W9 | not available in this project |
| Dynamics and thermal continuity | W10 | not available |
| Consolidated report | W11 | not available |

This folder is the work-sample entry point, not evidence of completed studies. Release a reviewed, immutable version only when the gate requirements are met. Record commits, input hashes, solver settings, reviewer and AI assistance. Keep commercial materials private unless permitted.

Shared native evidence: [fault and relay qualification run](https://github.com/Open-Energy-Methods/PowerSystemsLab/actions/runs/45723843118). See [representative generator data](W4_GENERATOR_DATA.md) for the fixed-field limitation.

LR0 literature-driven sensitivity: [design basis and results](LR0_DESIGN_SENSITIVITY.md). Original v0.1 results retained. 42 steady-state cases passed; narrow voltage margin requires additional robustness study. No equipment qualification or service continuity claim.

Application-focused extension: [68-bus study protocol](DISTRIBUTION_STUDY_PROTOCOL.md), [run history](DISTRIBUTION_RUN_HISTORY.md), [W4/W5 results](W4_W5_SCREEN_RESULTS.md). Numerical load-flow gate passed for 153 states; 2 nominal contingency voltage failures and 29 sweep voltage failures retained. Utility-only initial symmetrical 3ph comparisons 18/18 passed. Generic equipment/protection screen executed; not actual breaker duty or settings. W6 Boolean connectivity 2485 double-outage pairs, no probabilities. Overall integrated design gates open.

GroundingLab initial scope: [results](GROUNDING_RESULTS.md), [protocol](GROUNDING_PROTOCOL.md). 30 native comparisons and 112 independent phase-domain checks pass; local hypothetical zero-sequence equivalents only. Full W4/W5/grounding design qualification open.

Utility radial equipment duty: [results](EQUIPMENT_DUTY_RESULTS.md), 54 bus cases and 1968 terminal comparisons passed. Initial/peak/thermal numerical consistency established for bounded utility-only three-phase model. Breaking AC and DC envelope illustrative; full equipment and W4/W5 gates open.

ProtectionCoordinationLab initial manufacturer-table screening: [results](PROTECTION_RESULTS.md), [protocol](PROTECTION_PROTOCOL.md). 72 timing cases executed; no full selectivity or settings approval. Stacked PR #6 depends on PR #5.

CT/differential initial sensitivity: [results](CT_DIFFERENTIAL_RESULTS.md), [protocol](CT_DIFFERENTIAL_PROTOCOL.md). Six tests, 108 cases x two timesteps, four manufactured harmonic examples. Numerical gate passed; actual CT and relay qualification open.

B08/B09 and AGN005 multi-source implementation: [results](MULTI_SOURCE_RESULTS.md), [protocol](MULTI_SOURCE_PROTOCOL.md). Published reduced-impedance reconstruction, 5 tests, 48 synthetic operating cases and 4 native equivalent comparisons passed. Actual transfer, generator dynamics and equipment gates open.

Literature mitigation and generator dynamics: [results](MITIGATION_RECOVERY_RESULTS.md), [mitigation/recovery protocol](MITIGATION_RECOVERY_PROTOCOL.md), [load protocol](GENERATOR_LOAD_PROTOCOL.md). Runs 48817326970 and 48817532374 passed numerical checks; published reactor reconstruction, 216 load flows, 54 fault comparisons, six digitised-envelope integrals, 96 paired generator simulations. Physical design gates remain open.

Generator restoration: [results](GENERATOR_RESTORATION_RESULTS.md), [protocol](GENERATOR_RESTORATION_PROTOCOL.md), run 48821749225. Four tests, 432 cases at two timesteps and 12 adaptive references passed numerical checks; 358 engineering failures retained. No actual settings or acceptance approval.

Generator contingency: [results](GENERATOR_CONTINGENCY_RESULTS.md), [protocol](GENERATOR_CONTINGENCY_PROTOCOL.md), run 48827053697. Four tests, 864 cases at two timesteps and six adaptive references; failed initial JSON export recorded. Numerical gate passed; 728 engineering failures retained. No actual controller or service qualification.

Coupled RMS dynamics: [results](COUPLED_GENERATOR_RESULTS.md), [protocol](COUPLED_GENERATOR_PROTOCOL.md), run 48837028108. Five tests, 192 cases at two timesteps and three adaptive references plus rectangular KCL endpoint checks. Numerical gates passed; 120 engineering failures retained. Actual machine/excitation parameters and physical design gates open.

Coupled generator contingency: [results](COUPLED_CONTINGENCY_RESULTS.md), [protocol](COUPLED_CONTINGENCY_PROTOCOL.md), run 48839571796. Five tests, 576 cases at two steps, six adaptive references, two exact coherent reductions. Numerical checks passed; no strict whole-event duty passes. Physical design gates open.

Generation architecture: [results](GENERATION_ARCHITECTURE_RESULTS.md), [protocol](GENERATION_ARCHITECTURE_PROTOCOL.md), run 48846156703. Four tests, 832 cases at two timesteps, four adaptive references and 64 nodal fault checks passed; 328 engineering failures retained. Physical design gates open.

Sectionalised generation: [results](SECTIONALISED_GENERATION_RESULTS.md), [protocol](SECTIONALISED_GENERATION_PROTOCOL.md), corrected successful run 48851400255. Five tests, 1584 static/fault cases, 30 native comparisons; first failed native transformer argument order retained. Physical design gates open.

MV dynamics and resilience: [results](MV_DYNAMIC_RESILIENCE_RESULTS.md), [protocol](MV_DYNAMIC_RESILIENCE_PROTOCOL.md), run 48952525285, initial grid 48952297130. Four tests, 1152 paired cases, four adaptive references and 1080 static restoration cases. 428 dynamic engineering failures retained. Physical design gates open.
