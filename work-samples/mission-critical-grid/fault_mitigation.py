"""Literature-derived mitigation; full campus PF and neutral-ratio utility SC."""
from copy import deepcopy
from itertools import product
from pathlib import Path
import math,json
import pandapower as pp
from pandapower.shortcircuit import calc_sc
from campus import inputs
from contingencies import index
from distribution_study import network,solve,summary
from utility_fault_screen import independent

def literature():
    # Table 2 WF3: printed rounded impedances, reactor on 20 kV/6 MVA base.
    z=(complex(6.055,60.552)+complex(4.441,23.812))/6+complex(2.312,3.455)
    xr=.14*20**2/6
    mva=lambda x:1.1*20**2/abs(z+1j*x)
    before,after=mva(0),mva(xr)
    assert abs(before-24.47)/24.47<.005 and abs(after-16.2)/16.2<.005
    # Eq.25: no-load physical sensitivity, NOT Fig.5 loaded operating points.
    Zq=8.25*complex(.1,math.sqrt(.99))
    tap=[]
    for hv,(p,vk) in product((135,150,165),((-.175,19.5),(0,20.5),(.125,22))):
        ratio=150/21*(1+p);r=.160*21**2/50**2
        mag=vk/100*21**2/50
        zt=complex(r,math.sqrt(mag**2-r**2))
        ik=hv/math.sqrt(3)/ratio/abs(Zq/ratio**2+zt)
        tap.append(dict(hv_kv=hv,tap_fraction=p,measured_vk_percent=vk,no_load_secondary_kv=hv/ratio,ik_ka=ik))
    return dict(reactor_ohm=xr,before_mva=before,after_mva=after,reduction_fraction=1-after/before,tap_no_load=tap)

OPTIONS={'reference':(0,6,0,.9),'voltage_pf':(0,6,-1,.98),
         'reactor_0p5':(.5,6,-1,.98),'reactor_1':(1,6,-1,.98),'reactor_2':(2,6,-1,.98),
         'lv_z8':(0,8,-1,.98),'lv_z10':(0,10,-1,.98),'reactor_1_lv8':(1,8,-1,.98)}
def config(a,o):
    x=deepcopy(a);xr,vk,tap,pf=o;f=x['mv_feeder']
    f['x_ohm_per_km']+=xr/f['length_km']
    f['r_ohm_per_km']+=.02*xr/f['length_km']
    x['lv_transformer']['vk_percent']=vk;x['cooling_pf']=pf
    return x,tap

def native_fault(a,closed=False):
    n,_,_,_=network(a,tap=0);n.load['in_service']=False;n.line['endtemp_degree']=90.
    if closed:n.switch.loc[:,'closed']=True
    rows=[]
    for c in ('max','min'):
        for level,name in [('mv','MV-A'),('feeder','B01-A-MV'),('lv','B01-A-LV')]:
            b=index(n.bus,name)
            calc_sc(n,bus=b,fault='3ph',case=c,lv_tol_percent=10,ip=False,ith=False,use_pre_fault_voltage=False,branch_results=False)
            k=float(n.res_bus_sc.at[b,'ikss_ka'])
            if not closed:ref=independent(a,level,c)
            else:
                from utility_fault_screen import zsource,ztrafo
                z=(zsource(a,c)+ztrafo(a,a['hv_transformer'],c))/2
                kv=20.
                if level in ('feeder','lv'):
                    f=a['mv_feeder'];z+=complex(f['r_ohm_per_km']*(1.28 if c=='min' else 1),f['x_ohm_per_km'])*f['length_km']*a['base_mva']/400
                if level=='lv':z+=ztrafo(a,a['lv_transformer'],c);kv=.4
                v=1.1 if c=='max' else .9 if level=='lv' else 1
                ref=v*a['base_mva']/(math.sqrt(3)*kv*abs(z))
            err=abs(k-ref)/ref
            rows.append(dict(case=c,level=level,native_ka=k,reference_ka=ref,error=err))
    assert max(r['error'] for r in rows)<.01
    return rows

def run():
    a=inputs();results={}
    for name,o in OPTIONS.items():
        b,tap=config(a,o);rows=[]
        for vm,cf,outage in product((.98,1.,1.02),(.8,1.,1.2),(None,('hv_transformer','B'),('mv_bus','A'))):
            x=deepcopy(b);x['grid']['vm_pu']=vm;x['cooling_mw_per_block']*=cf
            rows.append(dict(solve(x,outage,tap=tap),cooling_factor=cf))
        s=summary(rows);assert s['converged']==27 and s['balance_violations']==0
        f=native_fault(b);normal=next(r for r in rows if r['outage'] is None and r['grid_vm']==1 and r['cooling_factor']==1)
        results[name]=dict(inputs=o,metrics=s,normal_loss_kw=normal['network_loss_mw']*1000,
            lv_max_ka=next(r['native_ka'] for r in f if r['case']=='max' and r['level']=='lv'),
            lv_min_ka=next(r['native_ka'] for r in f if r['case']=='min' and r['level']=='lv'),fault=f,rows=rows)
    # Strictly hypothetical two independent identical grid equivalents tied together.
    # No approved paralleling or continuity inference.
    tie=native_fault(a,closed=True)
    feasible=[k for k,r in results.items() if not r['metrics']['flagged'] and not r['metrics']['above_90pct_target']]
    frontier=[k for k in feasible if not any(results[j]['lv_max_ka']<=results[k]['lv_max_ka'] and results[j]['metrics']['worst_voltage']['min_vm_pu']>=results[k]['metrics']['worst_voltage']['min_vm_pu'] and (results[j]['lv_max_ka']<results[k]['lv_max_ka'] or results[j]['metrics']['worst_voltage']['min_vm_pu']>results[k]['metrics']['worst_voltage']['min_vm_pu']) for j in feasible if j!=k)]
    return dict(literature=literature(),options=results,tie_closed=tie,feasible=feasible,frontier=frontier)
def main():
    d=run();Path('fault-mitigation-results.json').write_text(json.dumps(d,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(literature=d['literature'],options={k:dict(states=v['metrics']['states'],voltage_violations=v['metrics']['voltage_violations'],above90=v['metrics']['above_90pct_target'],flagged=v['metrics']['flagged'],min_v=v['metrics']['worst_voltage']['min_vm_pu'],max_loading=v['metrics']['highest_loading']['max_trafo_pct'],loss_kw=v['normal_loss_kw'],lv_max_ka=v['lv_max_ka'],lv_min_ka=v['lv_min_ka'],fault_error=max(x['error'] for x in v['fault'])) for k,v in d['options'].items()},tie_closed=d['tie_closed'],feasible=d['feasible'],frontier=d['frontier']),indent=2))
if __name__=='__main__':main()
