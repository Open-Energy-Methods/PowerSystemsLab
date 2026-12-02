"""Idealised Boolean connectivity screen, not probability or service continuity."""
from itertools import combinations
from collections import Counter
from pathlib import Path
import json

def assets():
    return [(kind,s) for kind in ('source','hv_transformer','mv_bus') for s in 'AB'] + [('coupler','MV coupler')] + [(kind,f'B{b:02}-{s}') for kind in ('feeder','lv_transformer') for b in range(1,17) for s in 'AB']

def state(failed):
    failed=set(failed)
    bus={s:('mv_bus',s) not in failed for s in 'AB'}
    incoming={s:bus[s] and ('source',s) not in failed and ('hv_transformer',s) not in failed for s in 'AB'}
    tie=all(bus.values()) and sum(incoming.values())==1 and ('coupler','MV coupler') not in failed
    energized={s:bus[s] and (incoming[s] or tie) for s in 'AB'}
    paths=[]
    for b in range(1,17):
        paths.append(sum(energized[s] and ('feeder',f'B{b:02}-{s}') not in failed and ('lv_transformer',f'B{b:02}-{s}') not in failed for s in 'AB'))
    return dict(unserved_blocks=paths.count(0),reduced_paths_blocks=paths.count(1),unserved_it_mw=1.5*paths.count(0),utility_incomers=sum(incoming.values()),coupler_closed=tie)

def run():
    a=assets(); assert len(set(a))==71
    singles=[state([x]) for x in a]; pairs=[]
    for x,y in combinations(a,2):
        s=state([x,y]); pairs.append(dict(failed=[x,y],**s))
    assert len(pairs)==2485
    assert all(s['unserved_blocks']==0 for s in singles)
    hist=Counter(s['unserved_it_mw'] for s in pairs)
    assert sum(hist.values())==2485
    return dict(classification='idealized connectivity counts, not probability or thermal/electrical feasibility',single_cases=len(singles),double_cases=len(pairs),pairs_with_unserved_it=sum(s['unserved_blocks']>0 for s in pairs),unserved_histogram=dict(sorted(hist.items())),examples=[r for r in pairs if r['unserved_blocks']>0][:5],failed_pair_records=[r for r in pairs if r['unserved_blocks']>0])

if __name__=='__main__':
    d=run(); Path('topology-resilience.json').write_text(json.dumps(d,indent=2)+'\n'); print(json.dumps({k:v for k,v in d.items() if k!='failed_pair_records'},indent=2))
