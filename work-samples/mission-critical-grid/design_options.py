"""Synthetic deterministic design-option screen. No procurement or cost optimum."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import json
from campus import inputs
from distribution_study import solve,summary,outages,network
from contingencies import index
from utility_fault_screen import independent
from pandapower.shortcircuit import calc_sc

# Each alternative is an explicitly hypothetical input set; no OEM nameplate inferred.
OPTIONS={
    'reference':{},
    'fixed_boost':{'tap':-1},
    'hv_50_mva':{'hv_mva':50},
    'hv_10pct_z':{'hv_vk':10},
    'lv_3p15_mva':{'lv_mva':3.15},
    'cooling_pf_0p98':{'cooling_pf':.98},
    'boost_and_hv50':{'tap':-1,'hv_mva':50},
    'boost_and_pf':{'tap':-1,'cooling_pf':.98},
    'boost_hv50_lv315':{'tap':-1,'hv_mva':50,'lv_mva':3.15},
}
def configure(a,o):
    x=deepcopy(a)
    for k,v in o.items():
        if k=='hv_mva':x['hv_transformer']['mva']=v
        elif k=='hv_vk':x['hv_transformer']['vk_percent']=v
        elif k=='lv_mva':x['lv_transformer']['mva']=v
        elif k=='cooling_pf':x['cooling_pf']=v
        elif k!='tap':raise ValueError(k)
    return x,o.get('tap',0)

def metrics(rows):
    s=summary(rows)
    valid=[r for r in rows if r['converged']]
    return dict(states=s['states'],converged=s['converged'],flagged=s['flagged'],
        voltage_violations=s['voltage_violations'],overloads=s['overloads'],
        above_90pct_target=s['above_90pct_target'],balance_violations=s['balance_violations'],
        max_balance_residual=s['max_balance_residual'],
        min_v=min(r['min_vm_pu'] for r in valid),max_v=max(r['max_vm_pu'] for r in valid),
        max_trafo_pct=max(r['max_trafo_pct'] for r in valid),
        max_line_pct=max(r['max_line_pct'] for r in valid),
        min_voltage_margin=min(min(r['min_vm_pu']-.95,1.05-r['max_vm_pu']) for r in valid),
        worst_voltage=min(valid,key=lambda r:r['min_vm_pu']),
        highest_voltage=max(valid,key=lambda r:r['max_vm_pu']))

def faults(a,tap):
    # Actual fixed ratio vs neutral reference: native 3ph utility-only terminal screen.
    # No current from motor/generator/converters, no physical duty assessment.
    n,_,_,_=network(a,tap=tap)
    n.load['in_service']=False;n.line['endtemp_degree']=90.
    buses=[index(n.bus,k) for k in ('MV-A','B01-A-MV','B01-A-LV')]
    d={}
    for case in ('max','min'):
        calc_sc(n,bus=buses,fault='3ph',case=case,lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False,branch_results=False)
        vals=[float(n.res_bus_sc.at[b,'ikss_ka']) for b in buses]
        d[case]=dict(zip(('mv','feeder','lv'),vals))
        if tap==0:
            for level,i in d[case].items():
                assert abs(i-independent(a,level,case))/i<.01
    return d

def main():
    a=inputs();results={}
    for name,o in OPTIONS.items():
        b,tap=configure(a,o); rows=[]
        for vm,cf,outage in product((.98,1.,1.02),(.8,1.,1.2),(None,('hv_transformer','B'),('mv_bus','A'))):
            x=deepcopy(b);x['grid']['vm_pu']=vm;x['cooling_mw_per_block']*=cf
            rows.append(dict(solve(x,outage,tap=tap),cooling_factor=cf))
        m=metrics(rows)
        nominal=next(r for r in rows if r['outage'] is None and r['grid_vm']==1 and r['cooling_factor']==1)
        results[name]=dict(changes=o,metrics=m,nominal=nominal,
            fault=faults(b,tap),rows=rows)
        assert len(rows)==27
        assert m['converged']==27 and m['balance_violations']==0
    # Screen feasibility first; retain 90% design target separately. Ranking is not economics.
    feasible=[k for k,v in results.items() if not v['metrics']['flagged']]
    ranked=sorted(results,key=lambda k:(results[k]['metrics']['flagged'],results[k]['metrics']['above_90pct_target'],-results[k]['metrics']['min_voltage_margin']))
    selected=ranked[0]
    b,tap=configure(a,OPTIONS[selected])
    check=[solve(b,tap=tap)]+[solve(b,o,tap=tap) for o in outages(b)]
    m=metrics(check);assert len(check)==72 and m['converged']==72 and m['balance_violations']==0
    data=dict(classification='synthetic bounded design screen; not approved design or cost optimum',
        criteria='0.95-1.05 pu; nameplate <=100%; separate <=90% transformer target; rank by flagged count, target count, worst voltage margin',
        feasible=feasible,ranking=ranked,selected_for_extended_screen=selected,
        options=results,extended_nominal=dict(metrics=m,rows=check))
    Path('design-options.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(feasible=feasible,ranking=ranked,selected=selected,
        options={k:{'metrics':{x:y for x,y in v['metrics'].items() if x not in ('worst_voltage','highest_voltage')},'nominal_loss_mw':v['nominal']['network_loss_mw'],'fault':v['fault']} for k,v in results.items()},
        extended={k:v for k,v in m.items() if k not in ('worst_voltage','highest_voltage')}),indent=2))
if __name__=='__main__':main()
