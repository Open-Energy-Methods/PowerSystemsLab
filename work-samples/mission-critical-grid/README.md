# MissionCriticalGrid — electrical infrastructure engineering work sample

**Status: ongoing educational engineering work sample. Verified preliminary studies and explicit open design/verification issues. Not a completed or approved design.**

Independent educational case study of a synthetic 110/20/0.4 kV data-centre campus. No affiliation with a consultancy, operator or client. The design is not approved, certified or suitable for construction. The long-term PowerSystemsLab curriculum is independent of this work sample.

Start with [engineering work-sample brief](WORK_SAMPLE.md), [design basis](../../applications/mission-critical-grid/DESIGN_BASIS.md), [preliminary results](PRELIMINARY_SCREEN.md), [study plan](STUDY_PLAN.md) and [evidence register](EVIDENCE.md). The public work sample will link to qualified shared methods instead of duplicating code.

## Reference topology (conceptual; not an engineering SLD)

```mermaid
flowchart TD
  A[110 kV utility A] --> TA[40 MVA transformer A]
  B[110 kV utility B] --> TB[40 MVA transformer B]
  TA --> MA[20 kV bus A]
  TB --> MB[20 kV bus B]
  MA -.-|Normally open coupler| MB
  MA --> LA[400 V path A]
  MB --> LB[400 V path B]
  GA[Standby genset A] -.-> LA
  GB[Standby genset B] -.-> LB
  LA --> UA[UPS A]
  LB --> UB[UPS B]
  UA --> IT[Dual-corded IT load]
  UB --> IT
  MA --> OA[Aggregated blocks A paths]
  MB --> OB[Aggregated blocks B paths]
```

Switches, breakers, cooling feeders, earthing and protection are omitted in this conceptual diagram; these must be specified in the full SLD. Utility independence is not established.

## Reproduce
```sh
python -m pip install pandapower==3.5.6
python -m unittest discover -s work-samples/mission-critical-grid -v
python work-samples/mission-critical-grid/distribution_study.py
python work-samples/mission-critical-grid/utility_fault_screen.py
python work-samples/mission-critical-grid/topology_resilience.py
```
AI-assisted research and implementation, independently reviewable. Native pandapower results are linked from the brief. No PowerFactory/PSCAD native work-sample results claimed.
