"""Application-focused distribution study, synthetic data, not a design approval.
Preserve the historical 38-bus baseline; explicitly represent all LV transformers.
"""
from copy import deepcopy
from itertools import product
from pathlib import Path
import math
import json
import pandapower as pp
from campus import build,inputs,demand
from contingencies import case_network,index,inventory
from literature_sensitivity import path_demand

def expanded(a):
    n=build(a);t=a['lv_transformer']
    for block in range(2,a['blocks']+1):
        for side in 'AB':
            prefix=f'B{block:02}-{side}'
            mv=index(n.bus,prefix+'-MV')
            lv=pp.create_bus(n,vn_kv=t['lv_kv'],name=prefix+'-LV')
            pp.create_transformer_from_parameters(n,mv,lv,sn_mva=t['mva'],vn_hv_kv=t['hv_kv'],vn_lv_kv=t['lv_kv'],vk_percent=t['vk_percent'],vkr_percent=t['vkr_percent'],pfe_kw=t['pfe_kw'],i0_percent=t['i0_percent'],shift_degree=t['shift_degree'],name='T-'+prefix)
            n.load.at[index(n.load,prefix+'-load'),'bus']=lv
    return n

def outages(a):
    return [x for x in inventory(a) if x[0]!='lv_transformer']+[('lv_transformer',f'B{b:02}-{s}') for b in range(1,a['blocks']+1) for s in 'AB']

def network(a,outage=None,phase='restored',tap=0):
    n,frac,live=case_network(a,outage,phase if outage else 'normal',builder=expanded)
    # Synthetic fixed HV ratio positions, not actual OLTC model.
    if tap not in (-1,0,1): raise ValueError('unsupported tap')
    h=n.trafo.name.str.startswith('T-HV-')
    n.trafo.loc[h,'tap_side']='hv'
    n.trafo.loc[h,'tap_changer_type']='Ratio'
    n.trafo.loc[h,'tap_neutral']=0
    n.trafo.loc[h,'tap_pos']=tap
    n.trafo.loc[h,'tap_min']=-1
    n.trafo.loc[h,'tap_max']=1
    n.trafo.loc[h,'tap_step_percent']=2.5
    n.trafo.loc[h,'tap_step_degree']=0.
    p0,_=demand(a); loss=0.
    for i,r in n.load.iterrows():
        if not r.in_service: continue
        share=float(r.p_mw)/p0
        assert any(math.isclose(share,k,abs_tol=1e-10) for k in (.5,1.))
        p,q,l=path_demand(a,.5 if share<.75 else 1.)
        n.load.at[i,'p_mw']=p;n.load.at[i,'q_mvar']=q;loss+=l
    return n,frac,live,loss

def solve(a,outage=None,phase='restored',tap=0):
    n,frac,live,ul=network(a,outage,phase,tap)
    base=dict(outage=outage,phase=phase if outage else 'normal',tap=tap,grid_vm=a['grid']['vm_pu'],cooling_mw_per_block=a['cooling_mw_per_block'],served_it_mw=sum(frac)*a['it_mw_per_block'],unserved_it_mw=(a['blocks']-sum(frac))*a['it_mw_per_block'],ups_loss_mw=ul)
    try: pp.runpp(n,algorithm='nr',calculate_voltage_angles=True,numba=False,tolerance_mva=1e-10)
    except pp.LoadflowNotConverged: return dict(base,converged=False,flags=['nonconvergence'])
    v=n.res_bus.loc[sorted(live),'vm_pu'];t=n.res_trafo.loc[n.trafo.in_service,'loading_percent'];f=n.res_line.loc[n.line.in_service,'loading_percent']
    assert all(math.isfinite(x) for x in [*v,*t,*f])
    pl=float(n.res_load.p_mw.sum());ql=float(n.res_load.q_mvar.sum())
    ps=float(n.res_ext_grid.p_mw.sum());qs=float(n.res_ext_grid.q_mvar.sum())
    lp=float(n.res_line.pl_mw.sum()+n.res_trafo.pl_mw.sum());lq=float(n.res_line.ql_mvar.sum()+n.res_trafo.ql_mvar.sum())
    p_res=ps-pl-lp; q_res=qs-ql-lq
    flags=[]
    if max(abs(p_res),abs(q_res))>=1e-6: flags.append('power balance')
    if v.min()<.95 or v.max()>1.05:flags.append('voltage')
    if t.max()>100:flags.append('transformer overload')
    if f.max()>100:flags.append('feeder overload')
    if base['unserved_it_mw']>1e-9:flags.append('unserved IT')
    return dict(base,converged=True,p_balance_mw=p_res,q_balance_mvar=q_res,min_vm_pu=float(v.min()),min_bus=str(n.bus.at[v.idxmin(),'name']),max_vm_pu=float(v.max()),max_trafo_pct=float(t.max()),max_line_pct=float(f.max()),above_90pct_target=bool(t.max()>90),load_mw=pl,source_mw=ps,source_mvar=qs,network_loss_mw=lp,flags=flags)

def summary(rows):
    live=[r for r in rows if r['converged']]
    return dict(states=len(rows),converged=len(live),flagged=sum(bool(r['flags']) for r in rows),voltage_violations=sum('voltage' in r['flags'] for r in rows),overloads=sum(any('overload' in f for f in r['flags']) for r in rows),above_90pct_target=sum(r['above_90pct_target'] for r in live),balance_violations=sum('power balance' in r['flags'] for r in rows),max_balance_residual=max((max(abs(r['p_balance_mw']),abs(r['q_balance_mvar'])) for r in live),default=0),worst_voltage=min(live,key=lambda r:r['min_vm_pu']) if live else None,highest_loading=max(live,key=lambda r:r['max_trafo_pct']) if live else None)

def main():
    a=inputs(); inv=outages(a)
    assert len(set(inv))==len(inv)==71
    baseline=solve(a)
    restored=[baseline]+[solve(a,o) for o in inv]
    assert all(r['served_it_mw']==24 for r in restored) # assumed transferable demand
    # 3 grid voltages x 3 fixed ratio positions x 3 cooling multipliers x 3 topologies.
    sweep=[]
    for vm,tap,cf,o in product((.98,1.,1.02),(-1,0,1),(.8,1.,1.2),(None,('hv_transformer','B'),('mv_bus','A'))):
        x=deepcopy(a);x['grid']['vm_pu']=vm;x['cooling_mw_per_block']*=cf
        sweep.append(dict(solve(x,o,tap=tap),cooling_factor=cf))
    by_tap={str(k):summary([r for r in sweep if r['tap']==k]) for k in (-1,0,1)}
    data=dict(classification='synthetic steady-state capacity and robustness screen only',baseline=baseline,restored_summary=summary(restored),sweep_summary=summary(sweep),by_tap=by_tap,restored=restored,sweep=sweep)
    assert len(restored)==72 and len(sweep)==81
    Path('distribution-study.json').write_text(json.dumps(data,indent=2,allow_nan=False)+'\n')
    print(json.dumps({k:v for k,v in data.items() if k not in ('restored','sweep')},indent=2,allow_nan=False))
    for r in restored+sweep:
        if 'power balance' in r['flags'] or not r['converged']: print('FAILED_NUMERICAL_CASE',json.dumps(r,allow_nan=False))
    assert all(r['converged'] and 'power balance' not in r['flags'] for r in restored+sweep), 'numerical failures retained in JSON'
if __name__=='__main__':main()
