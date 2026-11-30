"""LR0 equipment-data sensitivity; not an approved change to campus baseline.
Only published efficiency points in utility-fed normal-mode steady state.
No battery/inverter fault extrapolation, generator operation or protection setting."""
import json
import math
from pathlib import Path
from campus import inputs, demand

def equipment():
    return json.loads(Path(__file__).with_name('literature_equipment.json').read_text())

def path_demand(a,share,e=None):
    if share==0: return (0.,0.,0.)
    e=equipment() if e is None else e
    output=a['it_mw_per_block']*share
    f=output*1000/e['ups']['rating_kw']
    key=str(f)
    if key not in e['ups']['normal_efficiency']: raise ValueError('only exact published load fractions supported')
    inp=output/e['ups']['normal_efficiency'][key]
    parts=[(inp,a['ups_pf']),(a['cooling_mw_per_block']*share,a['cooling_pf']),(a['aux_mw_per_block']*share,a['aux_pf'])]
    return sum(p for p,pf in parts),sum(p*math.tan(math.acos(pf)) for p,pf in parts),inp-output

def static_screen(a):
    e=equipment(); p0,q0=demand(a)
    half=path_demand(a,.5,e);full=path_demand(a,1.,e)
    i=a['hv_transformer']['mva']*1000/(math.sqrt(3)*a['hv_transformer']['lv_kv'])
    m=e['alternator']; s=a['generator_candidate']['mva']
    return dict(original_p_mw=p0*a['blocks'],original_ups_loss_mw=a['blocks']*a['it_mw_per_block']*(1/a['ups_efficiency']-1),
        two_half_p_mw=2*half[0]*a['blocks'],two_half_ups_loss_mw=2*half[2]*a['blocks'],
        one_full_p_mw=full[0]*a['blocks'],one_full_ups_loss_mw=full[2]*a['blocks'],
        mv_required_a=i,mv_candidate_a=e['mv']['max_continuous_a'],mv_full_rating_screen_pass=e['mv']['max_continuous_a']>=i,
        alternator_rebased_xdpp=m['xdpp']*s/m['base_mva'],
        ideal_initial_ka=m['base_mva']/(math.sqrt(3)*m['voltage_kv']*m['xdpp']),
        alternator_sustained_ka=m['sustained_3ph_ka'])

def native_case(a,outage=None):
    import pandapower as pp
    from contingencies import case_network
    n,frac,live=case_network(a,outage,'restored' if outage else 'normal')
    old_p,_=demand(a); loss=0.; counts={'half':0,'full':0}
    for idx,row in n.load.iterrows():
        if not row.in_service: continue
        share=float(row.p_mw)/old_p
        if not any(math.isclose(share,x,abs_tol=1e-10) for x in (.5,1.)): raise ValueError('unexpected path share')
        share=.5 if share<.75 else 1.
        p,q,l=path_demand(a,share)
        n.load.at[idx,'p_mw']=p;n.load.at[idx,'q_mvar']=q
        loss+=l;counts['half' if share==.5 else 'full']+=1
    pp.runpp(n,algorithm='nr',calculate_voltage_angles=True,numba=False,tolerance_mva=1e-8)
    assert n.converged
    pl=float(n.res_load.p_mw.sum());ql=float(n.res_load.q_mvar.sum())
    ps=float(n.res_ext_grid.p_mw.sum());qs=float(n.res_ext_grid.q_mvar.sum())
    lp=float(n.res_line.pl_mw.sum()+n.res_trafo.pl_mw.sum())
    lq=float(n.res_line.ql_mvar.sum()+n.res_trafo.ql_mvar.sum())
    assert abs(ps-pl-lp)<1e-6 and abs(qs-ql-lq)<1e-6
    v=n.res_bus.loc[list(live),'vm_pu'];t=n.res_trafo.loc[n.trafo.in_service,'loading_percent'];f=n.res_line.loc[n.line.in_service,'loading_percent']
    assert all(math.isfinite(x) for x in [*v,*t,*f])
    flags=[]
    if v.min()<.95 or v.max()>1.05:flags.append('voltage outside study range')
    if t.max()>100:flags.append('transformer overload')
    if t.max()>90:flags.append('transformer above 90% design target')
    if f.max()>100:flags.append('feeder overload')
    if sum(frac)<a['blocks']:flags.append('unserved load')
    return dict(outage=outage,counts=counts,served_it_mw=sum(frac)*a['it_mw_per_block'],load_mw=pl,load_mvar=ql,ups_loss_mw=loss,source_mw=ps,network_loss_mw=lp,min_vm_pu=float(v.min()),max_trafo_pct=float(t.max()),max_line_pct=float(f.max()),flags=flags)

def main():
    from contingencies import inventory
    a=inputs(); cases=[native_case(a)]+[native_case(a,c) for c in inventory(a)]
    assert len(cases)==42
    result=dict(classification='synthetic steady-state sensitivity only',static=static_screen(a),cases=cases,summary=dict(states=len(cases),flagged=sum(bool(x['flags']) for x in cases),worst=min(cases,key=lambda x:x['min_vm_pu'])))
    s=json.dumps(result,indent=2,allow_nan=False);Path('literature-sensitivity-results.json').write_text(s+'\n')
    print(json.dumps(dict(static=result['static'],baseline=cases[0],summary=result['summary']),indent=2))
if __name__=='__main__':main()
