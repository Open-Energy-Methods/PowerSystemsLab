"""Closed-form independent check of symmetric radial design alternatives.
Reads native JSON only for comparison; no pandapower import."""
import math
import json
import sys
from pathlib import Path
from campus import inputs

def exact(a,changes,vm,cf,top):
    h=a['hv_transformer'];l=a['lv_transformer'];f=a['mv_feeder'];s=a['base_mva']
    assert h['pfe_kw']==h['i0_percent']==l['pfe_kw']==l['i0_percent']==f['c_nf_per_km']==0
    assert h['shift_degree']==l['shift_degree']==0
    hv=changes.get('hv_mva',h['mva']);lv=changes.get('lv_mva',l['mva'])
    tap=1+.025*changes.get('tap',0)
    n=2*a['blocks'] if top==1 else a['blocks']
    share=1 if top==2 else .5
    eta=.952 if share==1 else .963
    terms=[(a['it_mw_per_block']/eta,a['ups_pf']),(a['cooling_mw_per_block']*cf,changes.get('cooling_pf',a['cooling_pf'])),(a['aux_mw_per_block'],a['aux_pf'])]
    S=n*share/s*complex(sum(p for p,pf in terms),sum(p*math.tan(math.acos(pf)) for p,pf in terms))
    def z(t,rating,vk):
        r=t['vkr_percent']/100
        return s/rating*complex(r,math.sqrt((vk/100)**2-r*r))
    zh=z(h,hv,changes.get('hv_vk',h['vk_percent']))
    zl=z(l,lv,l['vk_percent'])
    zf=complex(f['r_ohm_per_km'],f['x_ohm_per_km'])*f['length_km']*s/h['lv_kv']**2
    Z=zh+(zl+zf)/n
    # E=V+ZI, S=V I*, V chosen real. Solve for v^2 on high-voltage branch.
    B=(vm/tap)**2-2*(Z*S.conjugate()).real
    D=B**2-4*abs(Z*S)**2
    if D<0 or B<=0:raise ValueError('no positive high-voltage root')
    V=math.sqrt((B+math.sqrt(D))/2)
    I=S.conjugate()/V
    assert abs(abs(V+Z*I)-vm/tap)<1e-10
    v=[vm,V,abs(V+zl*I/n),abs(V+(zl+zf)*I/n)]
    return dict(min_vm_pu=min(v),max_vm_pu=max(v),
        max_trafo_pct=100*max(abs(I)*s/hv*max(1,1/tap),abs(I)/n*s/lv),
        max_line_pct=100*abs(I)/n*s/(math.sqrt(3)*h['lv_kv']*f['max_i_ka']),
        network_loss_mw=s*abs(I)**2*Z.real*(2 if top==0 else 1))

def compare(native):
    a=inputs();err={};count=0
    for name,o in native['options'].items():
        for r in o['rows']:
            top=0 if r['outage'] is None else 1 if r['outage']==['hv_transformer','B'] else 2 if r['outage']==['mv_bus','A'] else -1
            if top<0:raise ValueError(r['outage'])
            v=exact(a,o['changes'],r['grid_vm'],r['cooling_factor'],top)
            for k,x in v.items():err[k]=max(err.get(k,0),abs(x-r[k]))
            count+=1
    assert count==243
    # Loading in percent; voltages in pu; losses MW.
    thresholds={'min_vm_pu':1e-7,'max_vm_pu':1e-7,'max_trafo_pct':1e-4,'max_line_pct':1e-4,'network_loss_mw':1e-6}
    return dict(states=count,max_absolute_errors=err,thresholds=thresholds,passed=all(err[k]<thresholds[k] for k in thresholds))
if __name__=='__main__':
    d=compare(json.loads(Path(sys.argv[1]).read_text()));print(json.dumps(d,indent=2));assert d['passed']
